import frappe
from frappe import _
from frappe.model.document import Document

from internal_voucher.api import derive_voucher_group_code


class InternalVoucherSettings(Document):
    def validate(self):
        self.set_voucher_group()
        self.validate_company_accounts()

    def set_voucher_group(self):
        if not self.voucher_group and self.user_group:
            self.voucher_group = derive_voucher_group_code(self.user_group)
        elif self.voucher_group:
            self.voucher_group = derive_voucher_group_code(self.voucher_group)

    def validate_company_accounts(self):
        if not self.company:
            return

        self._validate_single_account(
            self.default_request_account, _("Default Request Account")
        )

        seen_expense = set()
        for row in self.allowed_expense_accounts:
            if row.account in seen_expense:
                frappe.throw(
                    _(
                        "Duplicate account {0} in Allowed Expense / Debit Accounts (Row {1})."
                    ).format(frappe.bold(row.account), row.idx)
                )
            seen_expense.add(row.account)
            self._validate_single_account(
                row.account,
                _("Allowed Expense / Debit Accounts (Row {0})").format(row.idx),
            )

        seen_against = set()
        for row in self.allowed_against_accounts:
            if row.account in seen_against:
                frappe.throw(
                    _(
                        "Duplicate account {0} in Allowed Against / Credit Accounts (Row {1})."
                    ).format(frappe.bold(row.account), row.idx)
                )
            seen_against.add(row.account)
            self._validate_single_account(
                row.account,
                _("Allowed Against / Credit Accounts (Row {0})").format(row.idx),
            )

    def _validate_single_account(self, account: str, label: str):
        if not account:
            return
        acc_info = frappe.db.get_value(
            "Account", account, ["company", "is_group"], as_dict=True
        )
        if not acc_info:
            frappe.throw(_("{0}: Account {1} does not exist.").format(label, account))
        if acc_info.is_group:
            frappe.throw(
                _(
                    "{0}: Account {1} is a Group Account and cannot be posted to."
                ).format(label, frappe.bold(account))
            )
        if acc_info.company != self.company:
            frappe.throw(
                _("{0}: Account {1} belongs to Company {2}, expected {3}.").format(
                    label, frappe.bold(account), acc_info.company, self.company
                )
            )
