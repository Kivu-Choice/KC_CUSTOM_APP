# Copyright (c) 2026, Kivu Choice and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.query_builder import DocType
from frappe.utils import flt, today
from pypika import Order


class AppraisalPayout(Document):
	def get_emp_list(self):
		"""
		Returns list of active employees based on selected criteria
		"""
		filters = self.make_filters()
		cond = get_filter_condition(filters)
		emp_list = get_emp_list(cond)

		return emp_list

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

		self.calculate_scores_and_payout()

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

	def get_matrix_percent(self, raw_score):
		"""Convert 0-5 individual score to attained percentage"""
		if raw_score < 3.0:
			return 0.0
		elif raw_score >= 5.0:
			return 100.0
		else:
			return flt(40.0 + (round(raw_score - 3.0, 4) * 10) * 3.0, 2)

	def get_bonus_percent(self, individual_bonus_potential=0, appraisal_score=0):
		if not individual_bonus_potential:
			return appraisal_score

		return (appraisal_score * individual_bonus_potential) / 100

	def get_amount_used_for_bonus_calculation(self, employee):
		salary_slip = DocType("Salary Slip")
		salary_details = DocType("Salary Detail")
		sum_basic_salary = frappe.qb.functions("SUM", salary_details.amount).as_("basic_salary")
		basic_salary = (
			frappe.qb.from_(salary_slip)
			.inner_join(salary_details)
			.on(salary_details.parent == salary_slip.name)
			.select(sum_basic_salary)
			.where(
				(salary_slip.employee == employee)
				& (salary_slip.start_date[self.start_date : self.end_date])
				& (salary_slip.docstatus == 1)
				& (salary_details.salary_component.isin(["Basic Salary", "Basic Pay"]))
			)
		).run(as_list=True)

		basic_salary = basic_salary[0][0] if basic_salary and basic_salary[0][0] else 0

		return basic_salary

	@frappe.whitelist()
	def calculate_scores_and_payout(self):
		company_score = self.get_company_appraisal_score()
		total_payout = 0

		for entry in self.custom_appraisal_payout_details:
			bonus_calculation_amount = self.get_amount_used_for_bonus_calculation(entry.employee)
			company_bonus_potential = (
				entry.get("company_bonus_potential")
				or frappe.db.get_value("Employee", entry.employee, "custom_companygroup_bonus")
				or 0
			)

			entry.individual_bonus = 0
			entry.department_bonus = 0
			entry.company_bonus = 0

			raw_individual_score = self.get_individual_appraisal_score(entry.employee)
			matrix_percent = self.get_matrix_percent(raw_individual_score)
			entry.individual_score = matrix_percent

			department_score = self.get_department_appraisal_score(entry.department)
			entry.department_score = department_score

			entry.company_score = company_score

			# Individual Bonus
			individual_bonus_percent = self.get_bonus_percent(
				entry.individual_bonus_potential, matrix_percent
			)
			if bonus_calculation_amount and individual_bonus_percent:
				entry.individual_bonus = (individual_bonus_percent / 100) * bonus_calculation_amount

			# Department Bonus (requires dept >= 60% and individual score >= 3.0)
			if department_score >= 60.0 and matrix_percent > 0:
				department_bonus_percent = self.get_bonus_percent(
					entry.department_bonus_potential, department_score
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
			total_payout += entry.total_bonus

		self.total_bonus = total_payout

	@frappe.whitelist()
	def create_additional_salaries(self):
		for entry in self.custom_appraisal_payout_details:
			if entry.individual_bonus:
				create_additional_salaries(
					entry.employee, "Bonus Individual", entry.individual_bonus, self.posting_date
				)

			if entry.department_bonus:
				create_additional_salaries(
					entry.employee, "Bonus Department", entry.department_bonus, self.posting_date
				)

			if entry.company_bonus:
				create_additional_salaries(
					entry.employee, "Bonus Company", entry.company_bonus, self.posting_date
				)


def create_additional_salaries(employee, salary_component, amount, payroll_date):
	doc = frappe.get_doc(
		{
			"doctype": "Additional Salary",
			"employee": employee,
			"salary_component": salary_component,
			"amount": amount,
			"payroll_date": str(payroll_date),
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
                t1.custom_individual_bonus_potential as individual_bonus_potential,
                t1.custom_department_bonus_potential as department_bonus_potential,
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


def get_base_from_most_recent_salary_structure_assignment(employee):
	salary_structure_assignment = DocType("Salary Structure Assignment")
	base = (
		frappe.qb.from_(salary_structure_assignment)
		.select(salary_structure_assignment.base)
		.where(
			(salary_structure_assignment.employee == employee) & (salary_structure_assignment.docstatus == 1)
		)
		.orderby(salary_structure_assignment.from_date, order=Order.desc)
		.limit(1)
	).run(as_list=True)

	return base[0][0] if base else 0
