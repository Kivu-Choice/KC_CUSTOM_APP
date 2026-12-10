import frappe
from frappe import _
from frappe.utils import flt


def validate_goal_scores(doc, method=None):
    # Drafts can have empty/0 scores; anything past Draft cannot
    if not doc.workflow_state or doc.workflow_state == "Draft":
        return

    bad_rows = [
        str(row.idx)
        for row in doc.get("goals") or []
        if not (1 <= flt(row.score) <= 5)
    ]

    if bad_rows:
        frappe.throw(
            _("Every goal must have a score between 1 and 5 before it can move to {0}. Check row(s): {1}")
            .format(doc.workflow_state, ", ".join(bad_rows))
        )