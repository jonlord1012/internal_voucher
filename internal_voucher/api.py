import re

import frappe
from frappe import _


def check_app_permission() -> bool:
    """Check whether the logged-in user can see the Internal Voucher app tile."""
    if frappe.session.user == "Administrator":
        return True

    user_roles = set(frappe.get_roles(frappe.session.user))
    allowed_roles = {
        "System Manager",
        "Internal Voucher Requester",
        "Internal Voucher Approver",
    }
    return bool(user_roles.intersection(allowed_roles))


def derive_voucher_group_code(user_group: str) -> str:
    """Strip optional 'VR-' prefix and sanitize into a clean uppercase series token."""
    if not user_group:
        return ""
    cleaned = re.sub(r"^VR[-_\s]*", "", user_group.strip(), flags=re.IGNORECASE)
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "-", cleaned).strip("-").upper()
    return (
        cleaned
        or re.sub(r"[^A-Za-z0-9_-]+", "-", user_group.strip()).strip("-").upper()
    )


def resolve_settings_for_user(
    user: str | None = None, raise_if_missing: bool = True
) -> dict | None:
    """Resolve Internal Voucher Settings for a user via User Group membership."""
    user = user or frappe.session.user

    user_groups = frappe.get_all(
        "User Group Member",
        filters={"parenttype": "User Group", "user": user},
        pluck="parent",
        order_by="creation asc",
    )

    if not user_groups:
        if raise_if_missing:
            frappe.throw(
                _(
                    "User {0} is not assigned to any User Group. Please add the user to a User Group configured in Internal Voucher Settings."
                ).format(frappe.bold(user))
            )
        return None

    settings_names = frappe.get_all(
        "Internal Voucher Settings",
        filters={"user_group": ["in", user_groups]},
        pluck="name",
        order_by="creation asc",
        limit=1,
    )

    if not settings_names:
        if raise_if_missing:
            frappe.throw(
                _(
                    "No Internal Voucher Settings record found for User Group(s): {0}."
                ).format(", ".join(user_groups))
            )
        return None

    settings_doc = frappe.get_cached_doc("Internal Voucher Settings", settings_names[0])
    return {
        "settings_name": settings_doc.name,
        "user_group": settings_doc.user_group,
        "voucher_group": settings_doc.voucher_group,
        "company": settings_doc.company,
        "default_approval_group": settings_doc.default_approval_group,
        "default_request_account": settings_doc.default_request_account,
        "auto_submit_journal_entry": settings_doc.auto_submit_journal_entry,
        "allowed_expense_accounts": [
            row.account
            for row in settings_doc.allowed_expense_accounts
            if row.enabled and row.account
        ],
        "allowed_against_accounts": [
            row.account
            for row in settings_doc.allowed_against_accounts
            if row.enabled and row.account
        ],
    }


@frappe.whitelist()
def get_user_voucher_defaults(voucher_settings: str | None = None) -> dict:
    """Client-callable helper returning group defaults and allowed accounts."""
    if voucher_settings and frappe.db.exists(
        "Internal Voucher Settings", voucher_settings
    ):
        settings_doc = frappe.get_cached_doc(
            "Internal Voucher Settings", voucher_settings
        )
        return {
            "settings_name": settings_doc.name,
            "user_group": settings_doc.user_group,
            "voucher_group": settings_doc.voucher_group,
            "company": settings_doc.company,
            "default_approval_group": settings_doc.default_approval_group,
            "default_request_account": settings_doc.default_request_account,
            "auto_submit_journal_entry": settings_doc.auto_submit_journal_entry,
            "allowed_expense_accounts": [
                row.account
                for row in settings_doc.allowed_expense_accounts
                if row.enabled and row.account
            ],
            "allowed_against_accounts": [
                row.account
                for row in settings_doc.allowed_against_accounts
                if row.enabled and row.account
            ],
        }

    return resolve_settings_for_user(frappe.session.user, raise_if_missing=False) or {}
