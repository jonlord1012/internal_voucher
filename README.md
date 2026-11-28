# Internal Voucher

A custom Frappe / ERPNext v16 application for managing internal petty cash requests, employee reimbursements, advances, and operational claims with department-scoped Chart of Accounts (CoA) controls, multi-currency conversion, line-item approval workflows, and automated `Journal Entry` posting.

---

## Key Features

- **Department / User Group Scoping (`Internal Voucher Settings`):** Maps each Frappe `User Group` to its own voucher series prefix (`VR-{GROUP}-`), default approval group, default request/credit account, allowed expense (debit) accounts, and allowed against (credit) accounts.
- **Multi-Currency Line Items:** Supports foreign currency entry (`Amount Currency` × parent `Exchange Rate`) alongside direct IDR entries, automatically calculating row and header totals in company currency (`IDR`).
- **Role-Based Approval Workflow:**
  - `Draft` → `Waiting Approval` → `Pending` → `Approved` (`docstatus = 1`) / `Denied` (locked) / `Canceled` (`docstatus = 2`).
  - Field-level `permlevel` isolation ensures requesters cannot modify approval fields while allowing `Internal Voucher Approver` users to approve/reject individual rows and assign credit accounts before final submission.
- **Partial Row Approval & Automated `Journal Entry`:** Upon approval, generates and links a `Journal Entry` (visible in the **Connections** tab) exclusively for child rows marked `Approved`, updating `Total Allocated (IDR)` automatically.
- **Urgency Highlighting & Attachment Validation:** Includes an `Is Urgent` flag highlighted in List View and server-side file extension enforcement (`.jpg`, `.jpeg`, `.png`, `.pdf`, `.docx`, `.xlsx`, `.txt`).
- **Custom Print Format:** Ships with `Internal Voucher Standard`, a customizable Jinja/HTML print layout displaying header details, urgent badges, item approval statuses, totals, and signature blocks.

---

## Architecture & DocTypes

| Component                              | Type                | Purpose                                                                                                                                      |
| :------------------------------------- | :------------------ | :------------------------------------------------------------------------------------------------------------------------------------------- |
| **`Internal Voucher Settings`**        | Regular DocType     | Configures allowed Debit/Credit CoA accounts, default request account, and voucher group prefix per `User Group`.                            |
| **`Internal Voucher`**                 | Submittable DocType | Main transaction document (`Advance`, `Payment`, `Reimburse`, `Claim`) tracking requester, dates, currency, urgency, and totals.             |
| **`Internal Voucher Item`**            | Child Table         | Line items containing expense `Account`, `Description`, `Amount Currency`, `Amount IDR`, `Attachment`, `Item Status`, and `Against Account`. |
| **`Internal Voucher Allowed Account`** | Child Table         | Stores permitted CoA accounts inside `Internal Voucher Settings`.                                                                            |
| **`Journal Entry.internal_voucher`**   | Custom Field        | Links auto-generated `Journal Entry` records back to the originating `Internal Voucher`.                                                     |

---

## Roles & Permissions

- **`Internal Voucher Requester`:** Can create, edit, attach supported documents, flag requests as `Is Urgent`, submit vouchers for approval, and delete own `Draft` records.
- **`Internal Voucher Approver`:** Can review `Waiting Approval` and `Pending` vouchers, mark individual rows as `Approved` or `Rejected`, assign row-level `Against Account` (Credit CoA), and finalize approval to trigger `Journal Entry` creation.

---

## Installation

From your `~/frappe-bench` directory:

```bash
# 1. Fetch the app from GitHub
bench get-app https://github.com/jonlord1012/internal_voucher.git

# 2. Install onto your ERPNext v16 site
bench --site your-site.local install-app internal_voucher

# 3. Run migrations to sync DocTypes and import fixtures (Roles, Workflow, Workspace, Custom Fields)
bench --site your-site.local migrate

# 4. Build assets and clear cache
bench build --app internal_voucher
bench --site your-site.local clear-cache
bench restart
```

---

## Initial Setup

1. **Create User Groups:** Open **User Group** in Desk and create groups representing your departments or divisions (e.g., `VR-FINANCE`, `VR-OPS`). Add all requesters and approvers to their respective groups.
2. **Configure `Internal Voucher Settings`:** Create one settings record per `User Group`, assign a `Default Request Account`, and populate `Allowed Expense / Debit Accounts` and `Allowed Against / Credit Accounts` (must use company currency).
3. **Assign User Roles:** Assign `Internal Voucher Requester` to general staff/operators and `Internal Voucher Approver` to authorized finance/approval personnel.
4. **Access the Workspace:** Open **Internal Voucher** from the ERPNext App Switcher or left navigation sidebar.

---

## License

MIT — Developed by **Binjava Makmur Technology, PT**
