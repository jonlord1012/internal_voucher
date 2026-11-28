frappe.ui.form.on("Internal Voucher Settings", {
  setup(frm) {
    const account_filter = () => ({
      filters: {
        company: frm.doc.company || frappe.defaults.get_user_default("Company"),
        is_group: 0,
      },
    });

    frm.set_query("default_request_account", account_filter);
    frm.set_query("account", "allowed_expense_accounts", account_filter);
    frm.set_query("account", "allowed_against_accounts", account_filter);
  },

  user_group(frm) {
    if (frm.doc.user_group && !frm.doc.voucher_group) {
      const cleaned = frm.doc.user_group
        .trim()
        .replace(/^VR[-_\s]*/i, "")
        .replace(/[^A-Za-z0-9_-]+/g, "-")
        .replace(/^-+|-+$/g, "")
        .toUpperCase();
      frm.set_value("voucher_group", cleaned);
    }
  },

  company(frm) {
    frm.set_value("default_request_account", "");
  },
});
