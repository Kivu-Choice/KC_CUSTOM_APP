# Copyright (c) 2026, Kivu Choice and contributors
# For license information, please see license.txt

from datetime import datetime

import frappe
from frappe.model.document import Document
from frappe.utils import (
	flt,
	get_first_day,
	get_quarter_ending,
	get_year_ending,
	get_year_start,
	getdate,
)


class AnnualAppraisal(Document):
	def before_submit(self):
		"""Ensure all scores are calculated before submit"""
		self.get_department_data()

	def on_submit(self):
		self.create_appraisal_payout()

	def create_appraisal_payout(self):
		year_dates = frappe.db.get_value(
			"Fiscal Year", self.fiscal_year, ["year_start_date", "year_end_date"], as_dict=1
		)
		ap_doc = frappe.new_doc("Appraisal Payout")
		ap_doc.posting_date = self.posting_date
		ap_doc.start_date = year_dates.get("year_start_date")
		ap_doc.end_date = year_dates.get("year_end_date")
		ap_doc.payout_frequency = "Annually"
		bonus_calculation_amount = ap_doc.get_amount_used_for_bonus_calculation(self.employee)

		individual_score_value = self.total_individual_score
		individual_score = flt((individual_score_value * 100) / 5, 2)
		matrix_percent = ap_doc.get_matrix_percent(individual_score)
		individual_bonus_percent = ap_doc.get_bonus_percent(self.individual_bonus_potential, matrix_percent)
		individual_bonus = flt((individual_bonus_percent / 100) * bonus_calculation_amount, 3)

		department_score_value = self.total_avg
		department_score = flt((department_score_value * 100) / 5, 2)
		matrix_percent = ap_doc.get_matrix_percent(department_score)
		department_bonus_percent = ap_doc.get_bonus_percent(self.department_bonus_potential, matrix_percent)
		department_bonus = flt((department_bonus_percent / 100) * bonus_calculation_amount, 3)

		company_score_value = self.company_score
		company_score = flt((company_score_value * 100) / 5, 2)
		matrix_percent = ap_doc.get_matrix_percent(company_score)
		company_bonus_percent = ap_doc.get_bonus_percent(self.company_bonus_potential, matrix_percent)
		company_bonus = flt((company_bonus_percent / 100) * bonus_calculation_amount, 3)

		ap_doc.append(
			"custom_appraisal_payout_details",
			{
				"employee": self.employee,
				"individual_score": individual_score,
				"individual_score_value": self.total_individual_score,
				"department_score": department_score,
				"department_score_value": self.total_avg,
				"company_score": company_score,
				"company_score_value": self.company_score,
				"individual_bonus": individual_bonus,
				"department_bonus": department_bonus,
				"company_bonus": company_bonus,
				"total_bonus": individual_bonus + department_bonus + company_bonus,
			},
		)
		ap_doc.flags.ignore_permissions = True
		ap_doc.save()
		self.db_set("appraisal_payout", ap_doc.name)

	def _resolve_quarter(self, start_date, quarter_data):
		for q in ("Q1", "Q2", "Q3", "Q4"):
			if quarter_data[q][0] <= start_date <= quarter_data[q][1]:
				return q
		return None

	@frappe.whitelist()
	def get_department_data(self):
		department_data = self.get_employee_department_data()
		self.department_map = {row.department: row.weightage for row in department_data}
		if not self.department_map and self.department:
			self.department_map = {self.department: 100}

		quarter_data = self._build_quarter_data()

		# 1. Individual scores: works for both quarterly (2026 Q1) and monthly (January 2026) cycles
		indi_rows = self.get_individual_appraisal_rows(quarter_data)
		indi_by_quarter = {"Q1": [], "Q2": [], "Q3": [], "Q4": []}
		for row in indi_rows:
			if row.get("total_score") is None:
				continue
			q = self._resolve_quarter(row.get("start_date"), quarter_data)
			if q:
				indi_by_quarter[q].append(flt(row.get("total_score")))

		for q, scores in indi_by_quarter.items():
			avg_score = flt(sum(scores) / len(scores), 2) if scores else 0
			self.set(f"{q.lower()}_individual", avg_score)

		# 2. Department scores
		dep_score_data = self.get_appraisal_data(quarter_data) if self.department_map else []
		dep_quarter_data = frappe._dict({})
		dep_quarter_count = frappe._dict({})
		self.quarterly_department_details = []

		for row in dep_score_data:
			weightage = self.department_map[row.department]
			self.append(
				"quarterly_department_details",
				{
					"quarter": row.quarter,
					"appraisal_cycle": row.appraisal_cycle,
					"department": row.department,
					"weightage": weightage,
					"score": row.total_goal_score,
				},
			)
			key = (row.quarter, row.department, weightage)
			dep_quarter_data[key] = dep_quarter_data.get(key, 0) + flt(row.total_goal_score)
			dep_quarter_count[key] = dep_quarter_count.get(key, 0) + 1

		self.q1_avg = 0
		self.q2_avg = 0
		self.q3_avg = 0
		self.q4_avg = 0

		for key, total_score in dep_quarter_data.items():
			actual_count = dep_quarter_count.get(key, 1)
			dep_avg = flt((total_score / actual_count) * (key[2] / 100), 3)
			if key[0] == "Q1":
				self.q1_avg += dep_avg
			elif key[0] == "Q2":
				self.q2_avg += dep_avg
			elif key[0] == "Q3":
				self.q3_avg += dep_avg
			else:
				self.q4_avg += dep_avg

		indiv_quarters = [
			flt(self.q1_individual),
			flt(self.q2_individual),
			flt(self.q3_individual),
			flt(self.q4_individual),
		]
		indiv_nonzero = [v for v in indiv_quarters if v > 0]
		self.total_individual_score = flt(sum(indiv_nonzero) / len(indiv_nonzero), 2) if indiv_nonzero else 0

		dept_quarters = [self.q1_avg, self.q2_avg, self.q3_avg, self.q4_avg]
		dept_nonzero = [v for v in dept_quarters if v > 0]
		self.total_avg = flt(sum(dept_nonzero) / len(dept_nonzero), 2) if dept_nonzero else 0

		# 3. Company score
		december_start = datetime(int(self.fiscal_year), 12, 1).date()
		december_end = datetime(int(self.fiscal_year), 12, 31).date()

		appraisal_cycle = frappe.db.get_value(
			"Appraisal Cycle",
			{"start_date": ["<=", december_start], "end_date": [">=", december_end]},
			"name",
		)

		employee_data = (
			frappe.db.get_value(
				"Employee", self.employee, ["custom_appraisal_on_group", "company"], as_dict=1
			)
			or {}
		)

		if employee_data.get("custom_appraisal_on_group"):
			self.company_score = self.get_weighted_company_score(appraisal_cycle)
		else:
			company = employee_data.get("company")
			raw_score = frappe.db.get_value(
				"Company Appraisal",
				{"appraisal_cycle": appraisal_cycle, "docstatus": 1, "company": company},
				"score",
			)

			if not raw_score:
				raw_score = 0
				if flt(self.company_bonus_potential) > 0:
					frappe.msgprint("No Company Appraisal found for the given date range.")

			self.company_score = flt(raw_score * (5 / 100), 3)

		total_potential = (
			flt(self.individual_bonus_potential)
			+ flt(self.department_bonus_potential)
			+ flt(self.company_bonus_potential)
		)
		if total_potential:
			total = flt(
				flt(self.individual_bonus_potential) * flt(self.total_individual_score)
				+ flt(self.department_bonus_potential) * flt(self.total_avg)
				+ flt(self.company_bonus_potential) * flt(self.company_score),
				3,
			)
			self.final_score = flt(total / total_potential, 3)
		else:
			self.final_score = 0

	def get_weighted_company_score(self, appraisal_cycle):
		"""Calculate weighted company score from multiple Company Appraisals."""
		group_companies = frappe.get_all(
			"Employee Group Appraisal Company",
			filters={"parent": self.employee, "parentfield": "custom_group_company_details"},
			fields=["company", "weight"],
		)

		if not group_companies:
			if flt(self.company_bonus_potential) > 0:
				frappe.msgprint("No group companies defined for employee. Using 0 for company score.")
			return 0

		weighted_score = 0
		missing_appraisals = []

		for row in group_companies:
			raw_score = frappe.db.get_value(
				"Company Appraisal",
				{"appraisal_cycle": appraisal_cycle, "docstatus": 1, "company": row.company},
				"score",
			)

			if raw_score is None:
				missing_appraisals.append(row.company)
				raw_score = 0

			score_0_5 = flt(raw_score * (5 / 100), 3)
			weighted_score += flt(score_0_5 * (row.weight / 100), 3)

		if missing_appraisals and flt(self.company_bonus_potential) > 0:
			frappe.msgprint(
				f"No Company Appraisal found for: {', '.join(missing_appraisals)}. Using 0 for missing companies."
			)

		return flt(weighted_score, 3)

	def get_employee_department_data(self):
		return frappe.db.get_all("Department Details", {"parent": self.employee}, ["department", "weightage"])

	def _build_quarter_data(self):
		quarter_data = frappe._dict({"Q1": [], "Q2": [], "Q3": [], "Q4": [], "Year": [], "dates": []})
		for idx, date in enumerate(["01", "04", "07", "10"]):
			from_date = getdate(f"{date}-01-{self.fiscal_year}")
			to_date = get_quarter_ending(from_date)
			if not quarter_data.get("Year"):
				quarter_data["Year"] = [get_year_start(from_date), get_year_ending(from_date)]
			quarter_data["dates"].append(to_date)
			quarter_data[f"Q{idx + 1}"] = [from_date, to_date]

		return quarter_data

	def get_individual_appraisal_rows(self, quarter_data=None):
		if not quarter_data:
			quarter_data = self._build_quarter_data()

		date_of_joining = frappe.db.get_value("Employee", self.employee, "date_of_joining")
		joining_month_start = get_first_day(date_of_joining) if date_of_joining else None

		APC = frappe.qb.DocType("Appraisal Cycle")
		APP = frappe.qb.DocType("Appraisal")

		query = (
			frappe.qb.from_(APP)
			.inner_join(APC)
			.on(APP.appraisal_cycle == APC.name)
			.select(APP.total_score, APP.appraisal_cycle, APC.start_date)
			.where(
				(APP.employee == self.employee)
				& (APP.docstatus == 1)
				& (APC.start_date[quarter_data["Year"][0] : quarter_data["Year"][1]])
			)
		)

		if joining_month_start:
			query = query.where(APC.start_date >= joining_month_start)

		return query.orderby(APC.start_date).run(as_dict=1)

	def get_appraisal_data(self, quarter_data=None):
		if not quarter_data:
			quarter_data = self._build_quarter_data()

		date_of_joining = frappe.db.get_value("Employee", self.employee, "date_of_joining")
		joining_month_start = get_first_day(date_of_joining) if date_of_joining else None

		DPA = frappe.qb.DocType("Department Appraisal")
		APC = frappe.qb.DocType("Appraisal Cycle")

		query = (
			frappe.qb.from_(DPA)
			.inner_join(APC)
			.on(DPA.appraisal_cycle == APC.name)
			.select(
				DPA.department,
				DPA.appraisal_cycle,
				DPA.total_goal_score,
				frappe.qb.terms.Case()
				.when(APC.start_date[quarter_data["Q1"][0] : quarter_data["Q1"][1]], "Q1")
				.when(APC.start_date[quarter_data["Q2"][0] : quarter_data["Q2"][1]], "Q2")
				.when(APC.start_date[quarter_data["Q3"][0] : quarter_data["Q3"][1]], "Q3")
				.when(APC.start_date[quarter_data["Q4"][0] : quarter_data["Q4"][1]], "Q4")
				.else_("No Quarter")
				.as_("quarter"),
			)
			.where(
				(DPA.department.isin(list(self.department_map.keys())))
				& (DPA.docstatus == 1)
				& (APC.start_date[quarter_data["Year"][0] : quarter_data["Year"][1]])
			)
		)

		if joining_month_start:
			query = query.where(APC.start_date >= joining_month_start)

		return query.orderby(APC.start_date).run(as_dict=1)