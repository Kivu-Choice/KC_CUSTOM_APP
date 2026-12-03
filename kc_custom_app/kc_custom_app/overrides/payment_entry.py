from hrms.overrides.employee_payment_entry import EmployeePaymentEntry

SUPPLIER_ADVANCE_ACCOUNTS = {
    "530006 - Supplier Advances - KC",
    "530009 - Supplier Advances - USD - KC",
}

class CustomPaymentEntry(EmployeePaymentEntry):
    def validate_party_details(self):
        if self.party_type == "Supplier" and self.party_account in SUPPLIER_ADVANCE_ACCOUNTS:
            original = self.book_advance_payments_in_separate_party_account
            self.book_advance_payments_in_separate_party_account = 1
            try:
                super().validate_party_details()
            finally:
                self.book_advance_payments_in_separate_party_account = original
            return

        super().validate_party_details()