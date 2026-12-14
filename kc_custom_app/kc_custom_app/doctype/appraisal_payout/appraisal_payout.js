// Copyright (c) 2026, Kivu Choice and contributors
// For license information, please see license.txt

frappe.ui.form.on("Appraisal Payout", {
	refresh(frm) {
		frm.clear_custom_buttons();

		if (frm.doc.docstatus !== 0 || frm.is_new()) {
			return;
		}

		const rows = frm.doc.custom_appraisal_payout_details || [];

		frm.add_custom_button(__("Get Employees"), () => {
			frm.events.get_employee_details(frm);
		}).toggleClass("btn-primary", !rows.length);

		if (rows.length) {
			frm.add_custom_button(__("Calculate scores and payout"), () => {
				frm.events.calculate_scores_and_payout(frm);
			}).addClass("btn-primary");
		}
	},

	get_employee_details(frm) {
		return frappe
			.call({
				doc: frm.doc,
				method: "fill_employee_details",
				freeze: true,
				freeze_message: __("Fetching eligible employees..."),
			})
			.then((r) => {
				if (r.docs && r.docs[0]) {
					frm.dirty();
					frm.refresh();
					frm.scroll_to_field("custom_appraisal_payout_details");
				}
			});
	},

	calculate_scores_and_payout(frm) {
		return frappe
			.call({
				doc: frm.doc,
				method: "calculate_scores_and_payout",
				freeze: true,
				freeze_message: __("Calculating scores and payout..."),
			})
			.then((r) => {
				if (r.docs && r.docs[0]) {
					frm.dirty();
					frm.refresh();
				}
			});
	},
});