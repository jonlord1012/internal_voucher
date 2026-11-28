frappe.ui.form.on("Internal Voucher", {
  setup(frm) {
    frm.allowed_expense_accounts = [];
    frm.allowed_against_accounts = [];

    frm.set_query("currency", () => ({
      filters: { enabled: 1 },
    }));

    frm.set_query("account", "items", () => {
      if (frm.allowed_expense_accounts && frm.allowed_expense_accounts.length) {
        return {
          filters: {
            name: ["in", frm.allowed_expense_accounts],
            is_group: 0,
          },
        };
      }
      return {
        filters: {
          company: frm.doc.company,
          is_group: 0,
        },
      };
    });

    frm.set_query("against_account", "items", () => {
      if (frm.allowed_against_accounts && frm.allowed_against_accounts.length) {
        return {
          filters: {
            name: ["in", frm.allowed_against_accounts],
            is_group: 0,
          },
        };
      }
      return {
        filters: {
          company: frm.doc.company,
          is_group: 0,
        },
      };
    });
  },

  onload(frm) {
    if (frm.is_new()) {
      if (!frm.doc.request_by) {
        frm.set_value("request_by", frappe.session.user);
      }
      if (!frm.doc.currency) {
        frm.set_value("currency", "IDR");
      }
    }
    load_voucher_settings(frm);
  },

  refresh(frm) {
    load_voucher_settings(frm);
    configure_role_and_state_ui(frm);
  },

  currency(frm) {
    if (frm.doc.currency === "IDR") {
      frm.set_value("exchange_rate", 1);
      recalculate_all_rows(frm);
      return;
    }
    if (!frm.doc.currency) return;

    frappe.call({
      method: "erpnext.setup.utils.get_exchange_rate",
      args: {
        from_currency: frm.doc.currency,
        to_currency: "IDR",
        transaction_date: frm.doc.request_date || frappe.datetime.get_today(),
      },
      callback(r) {
        if (r.message && flt(r.message) > 0) {
          frm.set_value("exchange_rate", flt(r.message));
        }
        recalculate_all_rows(frm);
      },
    });
  },

  exchange_rate(frm) {
    recalculate_all_rows(frm);
  },
});

frappe.ui.form.on("Internal Voucher Item", {
  amount_currency(frm, cdt, cdn) {
    const row = locals[cdt][cdn];
    if (flt(row.amount_currency) > 0) {
      const idr_amount = flt(
        flt(row.amount_currency) * flt(frm.doc.exchange_rate || 1),
        2,
      );
      frappe.model.set_value(cdt, cdn, "amount_idr", idr_amount);
    }
    calculate_parent_totals(frm);
  },

  amount_idr(frm) {
    calculate_parent_totals(frm);
  },

  item_status(frm) {
    calculate_parent_totals(frm);
  },

  items_remove(frm) {
    calculate_parent_totals(frm);
  },
});

function load_voucher_settings(frm) {
  frappe.call({
    method: "internal_voucher.api.get_user_voucher_defaults",
    args: {
      voucher_settings: frm.doc.voucher_settings || null,
    },
    callback(r) {
      const data = r.message || {};
      frm.allowed_expense_accounts = data.allowed_expense_accounts || [];
      frm.allowed_against_accounts = data.allowed_against_accounts || [];

      if (frm.is_new() && data.settings_name) {
        if (!frm.doc.voucher_settings)
          frm.set_value("voucher_settings", data.settings_name);
        if (!frm.doc.voucher_group)
          frm.set_value("voucher_group", data.voucher_group);
        if (!frm.doc.company) frm.set_value("company", data.company);
        if (!frm.doc.naming_series) {
          frm.set_value("naming_series", "VR-.{voucher_group}.-.YYYY.-.#####");
        }
      } else if (frm.is_new() && !data.settings_name) {
        frappe.msgprint({
          title: __("Missing Configuration"),
          indicator: "orange",
          message: __(
            "No Internal Voucher Settings found for your User Group. Please contact an administrator before submitting.",
          ),
        });
      }
    },
  });
}

function configure_role_and_state_ui(frm) {
  frm.toggle_display("signature_box", false);
  const is_approver =
    frappe.user_roles.includes("Internal Voucher Approver") ||
    frappe.user_roles.includes("System Manager") ||
    frappe.session.user === "Administrator";

  // Lock form completely when Denied
  if (frm.doc.workflow_state === "Denied") {
    frm.disable_form();
    frm.dashboard.set_headline_alert(
      __("This voucher has been Denied and is read-only."),
      "red",
    );
  }

  // Highlight Urgent banner
  if (frm.doc.is_urgent) {
    frm.dashboard.add_indicator(__("URGENT REQUEST"), "red");
  }

  // Hide/Lock approval-only columns for pure Requesters
  const grid = frm.fields_dict.items.grid;
  if (grid) {
    grid.update_docfield_property(
      "against_account",
      "hidden",
      is_approver ? 0 : 1,
    );
    grid.update_docfield_property(
      "against_account",
      "read_only",
      is_approver ? 0 : 1,
    );
    grid.update_docfield_property(
      "item_status",
      "read_only",
      is_approver ? 0 : 1,
    );
  }
  frm.refresh_field("items");
}

function recalculate_all_rows(frm) {
  const rate = flt(frm.doc.exchange_rate || 1);
  (frm.doc.items || []).forEach((row) => {
    if (flt(row.amount_currency) > 0) {
      frappe.model.set_value(
        row.doctype,
        row.name,
        "amount_idr",
        flt(flt(row.amount_currency) * rate, 2),
      );
    }
  });
  calculate_parent_totals(frm);
}

function calculate_parent_totals(frm) {
  let total_idr = 0;
  let total_allocated_idr = 0;

  (frm.doc.items || []).forEach((row) => {
    const amount = flt(row.amount_idr);
    total_idr += amount;
    if (row.item_status === "Approved") {
      total_allocated_idr += amount;
    }
  });

  frm.set_value("total_idr", flt(total_idr, 2));
  frm.set_value("total_allocated_idr", flt(total_allocated_idr, 2));
}
