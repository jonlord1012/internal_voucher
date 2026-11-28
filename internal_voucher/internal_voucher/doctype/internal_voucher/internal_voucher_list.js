frappe.listview_settings["Internal Voucher"] = {
  add_fields: ["workflow_state", "is_urgent", "total_idr", "needed_date"],

  get_indicator(doc) {
    const state = doc.workflow_state || "Draft";
    const color_map = {
      Draft: "blue",
      "Waiting Approval": "orange",
      Pending: "yellow",
      Approved: "green",
      Denied: "red",
      Canceled: "darkgrey",
    };

    if (doc.is_urgent && !["Approved", "Denied", "Canceled"].includes(state)) {
      return [__("URGENT · {0}", [state]), "red", "is_urgent,=,1"];
    }

    return [__(state), color_map[state] || "gray", `workflow_state,=,${state}`];
  },

  formatters: {
    is_urgent(val) {
      if (cint(val) === 1) {
        return `<span class="indicator-pill red">${__("URGENT")}</span>`;
      }
      return `<span class="text-muted">${__("Normal")}</span>`;
    },
  },
};
