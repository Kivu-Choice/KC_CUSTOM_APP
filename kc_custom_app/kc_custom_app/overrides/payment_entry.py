from erpnext.accounts.doctype.payment_entry.payment_entry import PaymentEntry

SUPPLIER_ADVANCE_ACCOUNTS = {
    "530006 - Supplier Advances - KC",
    "530009 - Supplier Advances - USD - KC",
}

class CustomPaymentEntry(PaymentEntry):
    def validate_party_account_type(self):
        if self.party_type == "Supplier" and (
            self.paid_to in SUPPLIER_ADVANCE_ACCOUNTS
            or self.paid_from in SUPPLIER_ADVANCE_ACCOUNTS
        ):
            return
        super().validate_party_account_type()