# Copyright (c) 2026, Kivu Choice and contributors
# For license information, please see license.txt

import math

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.query_builder import DocType
from frappe.utils import flt
from pypika import Order


class AppraisalPayout(Document):
	def get_emp_list(self):
		"""
		Returns list of eligible active employees based on selected criteria
		"""
		filters = self.make_filters()
		cond = get_filter_condition(filters)
		cond += " and ifnull(t1.custom_not_eligible_for_appraisal_payout, 0) = 0"
		emp_list = get_emp_list(cond)
		emp_list = self.remove_relieved_emp(emp_list)

		return emp_list

	def remove_relieved_emp(self, emp_list):
		new_emp_list = []
		for row in emp_list:
			if row.relieving_date and str(row.relieving_date) < str(self.start_date):
				continue
			new_emp_list.append(row)
		return new_emp_list

	def make_filters(self):
		filters = frappe._dict()
		filters["company"] = self.company
		filters["branch"] = self.branch
		filters["department"] = self.department
		filters["designation"] = self.designation
		filters["grade"] = self.employee_grade
		filters["payout_frequency"] = self.payout_frequency

		return filters

	@frappe.whitelist()
	def fill_employee_details(self):
		self.set("custom_appraisal_payout_details", [])
		employees = self.get_emp_list()
		if not employees:
			error_msg = _("No employees found for the mentioned criteria:<br>Company: {0}").format(
				frappe.bold(self.company)
			)
			if self.payout_frequency:
				error_msg += "<br>" + _("Payout Frequency: {0}").format(frappe.bold(self.payout_frequency))
			if self.branch:
				error_msg += "<br>" + _("Branch: {0}").format(frappe.bold(self.branch))
			if self.department:
				error_msg += "<br>" + _("Department: {0}").format(frappe.bold(self.department))
			if self.designation:
				error_msg += "<br>" + _("Designation: {0}").format(frappe.bold(self.designation))
			if self.employee_grade:
				error_msg += "<br>" + _("Employee grade: {0}").format(frappe.bold(self.employee_grade))
			frappe.throw(error_msg, title=_("No employees found"))

		for d in employees:
			self.append("custom_appraisal_payout_details", d)

	def on_submit(self):
		self.create_additional_salaries()
		frappe.msgprint(_("Additional Salary created based on Appraisal Payout"))

	def get_individual_appraisal_score(self, employee):
		appraisal = DocType("Appraisal")
		appraisal_cycle = DocType("Appraisal Cycle")
		individual_score = (
			frappe.qb.from_(appraisal)
			.inner_join(appraisal_cycle)
			.on(appraisal.appraisal_cycle == appraisal_cycle.name)
			.select(appraisal.total_score)
			.where(
				(appraisal.employee == employee)
				& (appraisal.docstatus == 1)
				& (appraisal_cycle.start_date[self.start_date : self.end_date])
				& (appraisal_cycle.end_date[self.start_date : self.end_date])
			)
		).run(as_list=True)
		individual_score = (
			[item for sublist in individual_score for item in sublist]
			if individual_score
			else individual_score
		)
		raw_score = flt(sum(individual_score) / len(individual_score), 4) if individual_score else 0.0

		return raw_score

	def get_department_appraisal_score(self, department):
		department_appraisal = DocType("Department Appraisal")
		appraisal_cycle = DocType("Appraisal Cycle")
		department_score = (
			frappe.qb.from_(department_appraisal)
			.inner_join(appraisal_cycle)
			.on(department_appraisal.appraisal_cycle == appraisal_cycle.name)
			.select(department_appraisal.total_goal_score_percentage)
			.where(
				(department_appraisal.department == department)
				& (department_appraisal.docstatus == 1)
				& (appraisal_cycle.start_date[self.start_date : self.end_date])
				& (appraisal_cycle.end_date[self.start_date : self.end_date])
			)
		).run(as_list=True)
		department_score = (
			[item for sublist in department_score for item in sublist]
			if department_score
			else department_score
		)
		department_score = flt(sum(department_score) / len(department_score), 2) if department_score else 0.0

		return department_score

	def get_company_appraisal_score(self):
		company_appraisal = DocType("Company Appraisal")
		appraisal_cycle = DocType("Appraisal Cycle")
		company_score = (
			frappe.qb.from_(company_appraisal)
			.inner_join(appraisal_cycle)
			.on(company_appraisal.appraisal_cycle == appraisal_cycle.name)
			.select(company_appraisal.score)
			.where(
				(company_appraisal.company == self.company)
				& (company_appraisal.docstatus == 1)
				& (appraisal_cycle.start_date[self.start_date : self.end_date])
				& (appraisal_cycle.end_date[self.start_date : self.end_date])
			)
		).run(as_list=True)
		company_score = (
			[item for sublist in company_score for item in sublist] if company_score else company_score
		)
		company_score = flt(sum(company_score) / len(company_score), 0) if company_score else 0

		return company_score

	def get_matrix_percent(self, raw_score, settings=None):
		"""Get attained percentage from Appraisal Payout Settings matrix"""
		if not settings:
			settings = frappe.get_cached_doc("Appraisal Payout Settings")

		truncated_score = math.floor(flt(raw_score) * 100) / 100

		for row in settings.get("earned_bonus_vs_attained_score") or []:
			if flt(row.lower_limit_score) <= truncated_score <= flt(row.upper_limit_score):
				return flt(row.attained_score, 2)

		return 0.0

	def get_bonus_percent(self, bonus_potential=0, appraisal_score=0):
		if not flt(bonus_potential):
			return 0.0

		return (flt(appraisal_score) * flt(bonus_potential)) / 100

	def get_amount_used_for_bonus_calculation(self, employee):
		return get_base_from_most_recent_salary_structure_assignment(employee, self.end_date)

	def get_bonus_components(self, settings=None):
		"""Resolve bonus earning & deduction Salary Components from Appraisal Payout Settings."""
		if not settings:
			settings = frappe.get_cached_doc("Appraisal Payout Settings")

		earning_comp = settings.get("bonus_earning_component")
		deduction_comp = settings.get("bonus_deduction_component")

		if not earning_comp:
			frappe.throw(_("Please set the Bonus Earning Component in Appraisal Payout Settings."))
		if not deduction_comp:
			frappe.throw(_("Please set the Bonus Deduction Component in Appraisal Payout Settings."))

		return earning_comp, deduction_comp

	def simulate_bonus_net(self, employee, salary_structure, gross_bonus, earning_comp, struct_cache):
		"""Simulate marginal net bonus: net(base + gross_bonus) - net(base)."""
		gross_bonus = flt(gross_bonus)
		if gross_bonus <= 0 or not salary_structure:
			return 0.0, gross_bonus

		if salary_structure not in struct_cache:
			struct_cache[salary_structure] = frappe.get_cached_doc("Salary Structure", salary_structure)
		struct_doc = struct_cache[salary_structure]

		def _build_slip():
			slip = frappe.new_doc("Salary Slip")
			slip.employee = employee
			slip.company = self.company
			slip.salary_structure = salary_structure
			slip.start_date = self.start_date
			slip.end_date = self.end_date
			slip.posting_date = self.posting_date
			slip._salary_structure_doc = struct_doc
			slip.add_additional_salary_components = lambda *args, **kwargs: None
			return slip

		prev_mute = frappe.flags.mute_messages
		frappe.flags.mute_messages = True
		try:
			base_slip = _build_slip()
			base_slip.get_emp_and_working_day_details()
		except frappe.ValidationError:
			frappe.clear_last_message()
			return 0.0, gross_bonus
		finally:
			frappe.flags.mute_messages = prev_mute

		base_slip._salary_structure_doc = struct_doc
		base_slip.set(
			"deductions",
			[
				d
				for d in base_slip.deductions
				if (d.amount_based_on_formula or d.variable_based_on_taxable_salary)
				and not d.do_not_include_in_total
			],
		)
		base_slip.calculate_net_pay()
		base_net = flt(base_slip.net_pay)

		# Re-run on the same slip setup with the bonus earning included
		combined_slip = _build_slip()
		frappe.flags.mute_messages = True
		try:
			combined_slip.get_emp_and_working_day_details()
		finally:
			frappe.flags.mute_messages = prev_mute

		combined_slip._salary_structure_doc = struct_doc
		combined_slip.set(
			"deductions",
			[
				d
				for d in combined_slip.deductions
				if (d.amount_based_on_formula or d.variable_based_on_taxable_salary)
				and not d.do_not_include_in_total
			],
		)
		updated = False
		for row in combined_slip.earnings:
			if row.salary_component == earning_comp:
				row.amount = gross_bonus
				updated = True
				break
		if not updated:
			combined_slip.append("earnings", {"salary_component": earning_comp, "amount": gross_bonus})

		combined_slip.calculate_net_pay()
		combined_net = flt(combined_slip.net_pay)

		net_bonus = flt(combined_net - base_net)
		deduction_amount = flt(gross_bonus - net_bonus)
		return deduction_amount, net_bonus

	@frappe.whitelist()
	def calculate_scores_and_payout(self):
		settings = frappe.get_cached_doc("Appraisal Payout Settings")
		earning_comp, _ = self.get_bonus_components(settings)
		min_dept_score = flt(settings.get("min_department_score") or 3.0)
		min_indiv_score = flt(settings.get("min_individual_score") or 3.0)

		company_score = self.get_company_appraisal_score()
		total_payout = 0
		total_net_payout = 0
		struct_cache = {}
		dept_score_cache = {}

		for entry in self.custom_appraisal_payout_details:
			ssa = get_most_recent_salary_structure_assignment(entry.employee, self.end_date)
			bonus_calculation_amount = flt(ssa.base) if ssa else 0
			salary_structure = ssa.salary_structure if ssa else None

			company_bonus_potential = flt(entry.get("company_bonus_potential"))

			entry.individual_bonus = 0
			entry.department_bonus = 0
			entry.company_bonus = 0
			entry.bonus_deduction = 0
			entry.net_bonus = 0

			raw_individual_score = self.get_individual_appraisal_score(entry.employee)
			entry.individual_score_value = raw_individual_score
			matrix_percent = self.get_matrix_percent(raw_individual_score, settings)
			entry.individual_score = matrix_percent

			if entry.department not in dept_score_cache:
				dept_score_cache[entry.department] = self.get_department_appraisal_score(entry.department)
			department_score = dept_score_cache[entry.department]
			entry.department_score = department_score
			dept_score_value = flt((department_score * 5) / 100, 3)
			entry.department_score_value = dept_score_value

			entry.company_score = company_score

			# Individual Bonus
			individual_bonus_percent = self.get_bonus_percent(
				entry.get("bonus_potential"), matrix_percent
			)
			if bonus_calculation_amount and individual_bonus_percent:
				entry.individual_bonus = (individual_bonus_percent / 100) * bonus_calculation_amount

			# Department Bonus
			if dept_score_value >= min_dept_score and raw_individual_score >= min_indiv_score:
				department_bonus_percent = self.get_bonus_percent(
					entry.get("bonus_potential_department"), department_score
				)
				if bonus_calculation_amount and department_bonus_percent:
					entry.department_bonus = (department_bonus_percent / 100) * bonus_calculation_amount

			# Company Bonus
			company_bonus_percent = self.get_bonus_percent(
				company_bonus_potential, appraisal_score=company_score
			)
			if bonus_calculation_amount and company_bonus_percent:
				entry.company_bonus = (company_bonus_percent / 100) * bonus_calculation_amount

			entry.total_bonus = (
				flt(entry.individual_bonus) + flt(entry.department_bonus) + flt(entry.company_bonus)
			)

			# Simulate marginal tax deductions & net payout on top of base salary
			deduction_amt, net_amt = self.simulate_bonus_net(
				entry.employee,
				salary_structure,
				entry.total_bonus,
				earning_comp,
				struct_cache,
			)
			entry.bonus_deduction = deduction_amt
			entry.net_bonus = net_amt

			total_payout += entry.total_bonus
			total_net_payout += entry.net_bonus

		self.total_bonus = total_payout
		self.total_net_bonus = total_net_payout

	def create_additional_salaries(self):
		earning_comp, deduction_comp = self.get_bonus_components()

		for entry in self.custom_appraisal_payout_details:
			if flt(entry.total_bonus) > 0:
				create_additional_salaries(
					entry.employee, earning_comp, entry.total_bonus, self.posting_date
				)

			# Deduct the net amount already disbursed mid-month so end-of-month payroll nets out
			if flt(entry.net_bonus) > 0:
				create_additional_salaries(
					entry.employee, deduction_comp, entry.net_bonus, self.posting_date
				)


def create_additional_salaries(employee, salary_component, amount, payroll_date):
	relieving_date = frappe.db.get_value("Employee", employee, "relieving_date")
	doc = frappe.get_doc(
		{
			"doctype": "Additional Salary",
			"employee": employee,
			"salary_component": salary_component,
			"amount": amount,
			"payroll_date": str(relieving_date)
			if relieving_date and str(relieving_date) < str(payroll_date)
			else str(payroll_date),
		}
	)
	doc.insert()


def get_emp_list(cond):
	return frappe.db.sql(
		f"""
            select
                distinct t1.name as employee,
                t1.employee_name,
                t1.department,
                t1.designation,
                t1.grade,
                t1.relieving_date,
                t1.custom_individual_bonus_potential as bonus_potential,
                t1.custom_department_bonus_potential as bonus_potential_department,
                t1.custom_companygroup_bonus as company_bonus_potential
            from
                `tabEmployee` t1
            where
                t1.status != 'Inactive'
        {cond}
        """,
		as_dict=True,
	)


def get_filter_condition(filters):
	cond = ""
	for f in ["company", "branch", "department", "designation", "grade"]:
		if filters.get(f):
			cond += " and t1." + f + " = " + frappe.db.escape(filters.get(f))

	frequency_job_levels = {
		"Monthly": ["Laborer", "Foreman"],
		"Quarterly": ["Supervisor"],
		"Annually": ["Chief", "Director", "Assistant Manager", "Manager"],
	}

	job_levels = frequency_job_levels.get(filters.get("payout_frequency"))
	if job_levels:
		escaped_levels = ", ".join(frappe.db.escape(level) for level in job_levels)
		cond += f" and t1.custom_job_level in ({escaped_levels})"

	return cond


def get_most_recent_salary_structure_assignment(employee, as_of_date=None):
	salary_structure_assignment = DocType("Salary Structure Assignment")
	conditions = (salary_structure_assignment.employee == employee) & (
		salary_structure_assignment.docstatus == 1
	)
	if as_of_date:
		conditions = conditions & (salary_structure_assignment.from_date <= as_of_date)

	rows = (
		frappe.qb.from_(salary_structure_assignment)
		.select(salary_structure_assignment.base, salary_structure_assignment.salary_structure)
		.where(conditions)
		.orderby(salary_structure_assignment.from_date, order=Order.desc)
		.limit(1)
	).run(as_dict=True)

	return rows[0] if rows else None


def get_base_from_most_recent_salary_structure_assignment(employee, as_of_date=None):
	ssa = get_most_recent_salary_structure_assignment(employee, as_of_date)
	return ssa.base if ssa else 0
