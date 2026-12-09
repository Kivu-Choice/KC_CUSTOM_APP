// Copyright (c) 2026, Kivu Choice and contributors
// For license information, please see license.txt

frappe.ui.form.on("Appraisal Payout", {
    refresh: function (frm) {
        if (frm.doc.docstatus === 0 && !frm.is_new()) {
            frm.add_custom_button(__("Get Employees"), function () {
                frm.events.get_employee_details(frm);
            }).toggleClass("btn-primary", !(frm.doc.custom_appraisal_payout_details || []).length);
        }

        if (frm.doc.docstatus === 0 && frm.doc.custom_appraisal_payout_details.length) {
            let total_bonus = 0;
            let show_button = false;

            frm.doc.custom_appraisal_payout_details.forEach((element) => {
                 if (element.individual_bonus_potential > 0) {
            show_button = true;
        }
                total_bonus += element.total_bonus;
                frm.doc.total_bonus = total_bonus;
                cur_frm.refresh_field("total_bonus");
            });
            
             if (show_button) {
        frm.add_custom_button(__("Calculate scores and payout"), function () {
            frm.events.calculate_scores_and_payout(frm);
        }).addClass("btn-primary");
    }
        }
    },

    on_submit: function (frm) {
        return frappe
            .call({
                doc: frm.doc,
                method: "create_additional_salaries",
            })
            .then((r) => {
                if (r.docs && r.docs[0].custom_appraisal_payout_details) {
                    frappe.msgprint("Created additional salaries");
                }
            });
    },

    get_employee_details: function (frm) {
        return frappe
            .call({
                doc: frm.doc,
                method: "fill_employee_details",
            })
            .then((r) => {
                if (r.docs && r.docs[0].custom_appraisal_payout_details) {
                    frm.custom_appraisal_payout_details = r.docs[0].custom_appraisal_payout_details;
                    frm.dirty();
                    frm.refresh();
                    frm.scroll_to_field("custom_appraisal_payout_details");
                }
            });
    },

    calculate_scores_and_payout: function (frm) {
        return frappe
            .call({
                doc: frm.doc,
                method: "calculate_scores_and_payout",
            })
            .then((r) => {
                if (r.docs && r.docs[0].custom_appraisal_payout_details) {
                    frm.custom_appraisal_payout_details = r.docs[0].custom_appraisal_payout_details;
                    frm.dirty();
                    frm.refresh();
                }
            });
    },
});
