// Copyright (c) 2026, Kivu Choice and contributors
// For license information, please see license.txt

frappe.ui.form.on("Annual Appraisal", {
	refresh(frm) {
		frm.add_custom_button(__("Get Data"), function () {
			frm.call({
				doc: frm.doc,
				method: "get_department_data",
				callback: function () {
					frm.dirty();
				},
			});
		});
	},

	employee(frm) {
		if (frm.doc.employee) {
			frappe.db.get_value(
				"Employee",
				frm.doc.employee,
				[
					"custom_individual_bonus_potential",
					"custom_department_bonus_potential",
					"custom_companygroup_bonus",
					"department",
				],
				function (r) {
					if (r) {
						frm.set_value(
							"individual_bonus_potential",
							r.custom_individual_bonus_potential || 0
						);
						frm.set_value(
							"department_bonus_potential",
							r.custom_department_bonus_potential || 0
						);
						frm.set_value(
							"company_bonus_potential",
							r.custom_companygroup_bonus || 0
						);
						frm.set_value("department", r.department || "");
						frm.refresh_fields();
					}
				}
			);
		} else {
			frm.set_value("individual_bonus_potential", 0);
			frm.set_value("department_bonus_potential", 0);
			frm.set_value("company_bonus_potential", 0);
			frm.set_value("department", "");
			frm.refresh_fields();
		}
	},

	onload(frm) {
		if (frm.doc.employee && !frm.is_new()) {
			frappe.db.get_value(
				"Employee",
				frm.doc.employee,
				[
					"custom_individual_bonus_potential",
					"custom_department_bonus_potential",
					"custom_companygroup_bonus",
				],
				function (r) {
					if (r) {
						if (
							frm.doc.individual_bonus_potential !=
								r.custom_individual_bonus_potential ||
							frm.doc.department_bonus_potential !=
								r.custom_department_bonus_potential ||
							frm.doc.company_bonus_potential !=
								r.custom_companygroup_bonus
						) {
							frm.set_value(
								"individual_bonus_potential",
								r.custom_individual_bonus_potential || 0
							);
							frm.set_value(
								"department_bonus_potential",
								r.custom_department_bonus_potential || 0
							);
							frm.set_value(
								"company_bonus_potential",
								r.custom_companygroup_bonus || 0
							);
						}
					}
				}
			);
		}
	},
});