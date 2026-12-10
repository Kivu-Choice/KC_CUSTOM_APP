frappe.ui.form.on("Appraisal Goal", {
    score: function (frm, cdt, cdn) {
        let d = locals[cdt][cdn];

        if (d.score === null || d.score === undefined || d.score === "") return;

        let score = flt(d.score);

        if (score < 1 || score > 5) {
            frappe.model.set_value(cdt, cdn, "score", null); // clear instead of 0
            frappe.throw(__("Score should be between 1 and 5"));
        }

        let rounded_score = Math.round(score);
        if (score !== rounded_score) {
            frappe.model.set_value(cdt, cdn, "score", rounded_score);
        }
    },
});