from erpnext.accounts.doctype.gl_entry.gl_entry import GLEntry
from erpnext.accounts.party import validate_party_frozen_disabled

SUPPLIER_ADVANCE_ACCOUNTS = {
    "530006 - Supplier Advances - KC",
    "530009 - Supplier Advances - USD - KC",
}


class CustomGLEntry(GLEntry):
    def validate_party(self):
        if self.party_type == "Supplier" and self.account in SUPPLIER_ADVANCE_ACCOUNTS:
            # Keep the frozen/disabled supplier check; skip only the account-type check
            validate_party_frozen_disabled(self.party_type, self.party)
            return

        super().validate_party()