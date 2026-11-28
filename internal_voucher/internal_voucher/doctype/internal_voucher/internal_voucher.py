import os

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, nowdate

from internal_voucher.api import resolve_settings_for_user

ALLOWED_ATTACHMENT_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".pdf",
    ".docx",
    ".xlsx",
    ".txt",
}


class InternalVoucher(Document):
    def before_naming(self):
        self.apply_requester_and_settings_defaults()

    def validate(self):
        self.prevent_denied_edits()
        self.apply_requester_and_settings_defaults()
        self.validate_currency_and_rate()
        self.validate_dates()
        self.validate_items()
        self.calculate_totals()

    def before_submit(self):
        self.approved_by = frappe.session.user
        self.calculate_totals()
        approved_rows = [row for row in self.items if row.item_status == "Approved"]
        if not approved_rows:
            frappe.throw(
                _(
                    "At least one item row must have Item Status set to 'Approved' before finalizing approval."
                )
            )

    def on_submit(self):
        self.create_journal_entry_for_approved_items()

    def on_cancel(self):
        self.cancel_linked_journal_entries()

    def on_trash(self):
        if self.workflow_state and self.workflow_state != "Draft":
            frappe.throw(
                _(
                    "Only vouchers in 'Draft' status can be deleted. Current status: {0}."
                ).format(self.workflow_state)
            )

    def prevent_denied_edits(self):
        if self.is_new():
            return
        previous_state = frappe.db.get_value(
            "Internal Voucher", self.name, "workflow_state"
        )
        if previous_state == "Denied" and self.workflow_state == "Denied":
            frappe.throw(
                _(
                    "This Internal Voucher is Denied and locked from further modifications."
                )
            )

    def apply_requester_and_settings_defaults(self):
        if not self.request_by:
            self.request_by = frappe.session.user

        if not self.base_currency:
            self.base_currency = "IDR"

        if not self.naming_series:
            self.naming_series = "VR-.{voucher_group}.-.YYYY.-.#####"

        if not self.voucher_settings or not self.voucher_group or not self.company:
            settings = resolve_settings_for_user(self.request_by, raise_if_missing=True)
            self.voucher_settings = settings["settings_name"]
            self.voucher_group = settings["voucher_group"]
            self.company = settings["company"]

    def validate_currency_and_rate(self):
        if not self.currency:
            self.currency = "IDR"

        enabled = frappe.db.get_value("Currency", self.currency, "enabled")
        if not enabled:
            frappe.throw(
                _("Currency {0} is not enabled.").format(frappe.bold(self.currency))
            )

        if self.currency == "IDR":
            self.exchange_rate = 1.0
        elif flt(self.exchange_rate) <= 0:
            frappe.throw(
                _(
                    "Exchange Rate (Kurs) must be greater than 0 for currency {0}."
                ).format(self.currency)
            )

    def validate_dates(self):
        if (
            self.request_date
            and self.needed_date
            and self.needed_date < self.request_date
        ):
            frappe.throw(_("Needed Date cannot be earlier than Request Date."))

    def get_settings_doc(self):
        if not self.voucher_settings:
            settings = resolve_settings_for_user(self.request_by, raise_if_missing=True)
            self.voucher_settings = settings["settings_name"]
        return frappe.get_cached_doc("Internal Voucher Settings", self.voucher_settings)

    def validate_items(self):
        if not self.items:
            frappe.throw(_("Please add at least one item row."))

        settings_doc = self.get_settings_doc()
        allowed_expense_accounts = {
            row.account
            for row in settings_doc.allowed_expense_accounts
            if row.enabled and row.account
        }
        allowed_against_accounts = {
            row.account
            for row in settings_doc.allowed_against_accounts
            if row.enabled and row.account
        }

        for row in self.items:
            if allowed_expense_accounts and row.account not in allowed_expense_accounts:
                frappe.throw(
                    _(
                        "Row #{0}: Account {1} is not in Allowed Expense / Debit Accounts for Voucher Group {2}."
                    ).format(
                        row.idx,
                        frappe.bold(row.account),
                        frappe.bold(self.voucher_group),
                    )
                )

            if (
                row.against_account
                and allowed_against_accounts
                and row.against_account not in allowed_against_accounts
            ):
                frappe.throw(
                    _(
                        "Row #{0}: Against Account {1} is not in Allowed Against / Credit Accounts for Voucher Group {2}."
                    ).format(
                        row.idx,
                        frappe.bold(row.against_account),
                        frappe.bold(self.voucher_group),
                    )
                )

            if flt(row.amount_currency) < 0:
                frappe.throw(
                    _("Row #{0}: Amount Currency cannot be negative.").format(row.idx)
                )

            if flt(row.amount_currency) > 0:
                row.amount_idr = flt(
                    flt(row.amount_currency) * flt(self.exchange_rate), 2
                )

            if flt(row.amount_idr) <= 0:
                frappe.throw(
                    _("Row #{0}: Amount IDR must be greater than 0.").format(row.idx)
                )

            self._validate_attachment_extension(row)

    def _validate_attachment_extension(self, row):
        if not row.attachment:
            frappe.throw(_("Row #{0}: Attachment is required.").format(row.idx))

        file_path = row.attachment.strip().split("?")[0]
       # _, ext = os.path.splitext(file_path)
        ext = os.path.splitext(file_path)[1]
        if ext.lower() not in ALLOWED_ATTACHMENT_EXTENSIONS:
            frappe.throw(
                _(
                    "Row #{0}: File '{1}' has an unsupported extension. Allowed formats: {2}"
                ).format(
                    row.idx,
                    row.attachment,
                    ", ".join(sorted(ALLOWED_ATTACHMENT_EXTENSIONS)),
                )
            )

    def calculate_totals(self):
        total_idr = 0.0
        total_allocated_idr = 0.0

        for row in self.items:
            amount = flt(row.amount_idr, 2)
            total_idr += amount
            if row.item_status == "Approved":
                total_allocated_idr += amount

        self.total_idr = flt(total_idr, 2)
        self.total_allocated_idr = flt(total_allocated_idr, 2)

    def create_journal_entry_for_approved_items(self):
        settings_doc = self.get_settings_doc()
        approved_rows = [row for row in self.items if row.item_status == "Approved"]
        if not approved_rows:
            return

        default_cost_center = frappe.get_cached_value(
            "Company", self.company, "cost_center"
        )
        company_currency = (
            frappe.get_cached_value("Company", self.company, "default_currency")
            or "IDR"
        )

        je = frappe.new_doc("Journal Entry")
        je.voucher_type = "Journal Entry"
        je.company = self.company
        je.posting_date = nowdate()
        je.internal_voucher = self.name
        je.user_remark = _(
            "Auto-generated from Internal Voucher {0} ({1}) - {2}"
        ).format(self.name, self.purpose, self.description)

        multi_currency = 0

        for row in approved_rows:
            amount_idr = flt(row.amount_idr, 2)
            credit_account = row.against_account or settings_doc.default_request_account
            if not credit_account:
                frappe.throw(
                    _(
                        "Row #{0}: Neither Against Account nor Default Request Account in Internal Voucher Settings ({1}) is configured."
                    ).format(row.idx, settings_doc.name)
                )

            debit_acc_currency = (
                frappe.get_cached_value("Account", row.account, "account_currency")
                or company_currency
            )
            credit_acc_currency = (
                frappe.get_cached_value("Account", credit_account, "account_currency")
                or company_currency
            )
            if (
                debit_acc_currency != company_currency
                or credit_acc_currency != company_currency
            ):
                # multi_currency = 1
                frappe.throw(
                    _(
                        "Row #{0}: Selected accounts must use company currency ({1}). Found {2} / {3}."
                    ).format(
                        row.idx,
                        company_currency,
                        debit_acc_currency,
                        credit_acc_currency,
                    )
                )

            debit_row = {
                "account": row.account,
                "debit_in_account_currency": amount_idr,
                "credit_in_account_currency": 0,
                "user_remark": row.description,
            }
            credit_row = {
                "account": credit_account,
                "debit_in_account_currency": 0,
                "credit_in_account_currency": amount_idr,
                "user_remark": row.description,
            }
            if default_cost_center:
                debit_row["cost_center"] = default_cost_center
                credit_row["cost_center"] = default_cost_center

            je.append("accounts", debit_row)
            je.append("accounts", credit_row)

        je.multi_currency = multi_currency
        je.insert(ignore_permissions=True)

        if settings_doc.auto_submit_journal_entry:
            je.submit()

        frappe.msgprint(
            _("Journal Entry {0} created for approved items.").format(
                frappe.utils.get_link_to_form("Journal Entry", je.name)
            ),
            alert=True,
            indicator="green",
        )

    def cancel_linked_journal_entries(self):
        linked_jes = frappe.get_all(
            "Journal Entry",
            filters={"internal_voucher": self.name},
            fields=["name", "docstatus"],
        )
        for je_info in linked_jes:
            if je_info.docstatus == 1:
                je_doc = frappe.get_doc("Journal Entry", je_info.name)
                je_doc.flags.ignore_permissions = True
                je_doc.cancel()
            elif je_info.docstatus == 0:
                frappe.delete_doc(
                    "Journal Entry", je_info.name, ignore_permissions=True
                )
