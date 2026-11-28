app_name = "internal_voucher"
app_title = "Internal Voucher for RE"
app_publisher = "Binjava Makmur Technology, PT"
app_description = "Internal Voucher workflow and automated Journal Entry posting"
app_email = "j.a.pambudi@gmail.com"
app_license = "MIT"
required_apps = ["frappe", "erpnext"]

add_to_apps_screen = [
    {
        "name": app_name,
        "logo": "/assets/internal_voucher/images/logo_light.svg",
        "title": app_title,
        # "route": "/desk/internal-voucher",
        "route": "/app/internal-voucher-re",
        "has_permission": "internal_voucher.api.check_app_permission",
    }
]

fixtures = [
    {
        "dt": "Role",
        "filters": [
            ["name", "in", ["Internal Voucher Requester", "Internal Voucher Approver"]]
        ],
    },
    {
        "dt": "Custom Field",
        "filters": [["name", "in", ["Journal Entry-internal_voucher"]]],
    },
    {
        "dt": "Workflow State",
        "filters": [
            [
                "name",
                "in",
                [
                    "Draft",
                    "Waiting Approval",
                    "Pending",
                    "Approved",
                    "Denied",
                    "Canceled",
                ],
            ]
        ],
    },
    {
        "dt": "Workflow Action Master",
        "filters": [
            [
                "name",
                "in",
                ["Submit for Approval", "Approve", "Mark Pending", "Deny", "Cancel"],
            ]
        ],
    },
    {
        "dt": "Workflow",
        "filters": [["name", "in", ["Internal Voucher Approval"]]],
    },
    {
        "dt": "Workspace",
        "filters": [["name", "in", ["Internal Voucher RE"]]],
    },
]
