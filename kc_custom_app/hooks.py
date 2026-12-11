app_name = "kc_custom_app"
app_title = "KC Custom App"
app_publisher = "Kivu Choice"
app_description = "Custom implementation for Kivu Choice"
app_email = "huwizera@kivuchoice.com"
app_license = "mit"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "kc_custom_app",
# 		"logo": "/assets/kc_custom_app/logo.png",
# 		"title": "KC Custom App",
# 		"route": "/kc_custom_app",
# 		"has_permission": "kc_custom_app.api.permission.has_app_permission"
# 	}
# ]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/kc_custom_app/css/kc_custom_app.css"
# app_include_js = "/assets/kc_custom_app/js/kc_custom_app.js"

# include js, css files in header of web template
# web_include_css = "/assets/kc_custom_app/css/kc_custom_app.css"
# web_include_js = "/assets/kc_custom_app/js/kc_custom_app.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "kc_custom_app/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
doctype_js = {
    "Purchase Receipt": "custom_scripts/client_scripts/purchase_receipt.js",
    "Department Appraisal": "custom_scripts/client_scripts/department_appraisal.js",
    "Salary Structure Assignment": "customization/salary_structure_assignment/salary_structure_assignment.js",
    "Appraisal": "custom_scripts/client_scripts/appraisal.js"
}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "kc_custom_app/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "frontend"

# # Use a specific path for the website to avoid clashing with ERPNext system routes
# website_route_rules = [
#     {"from_route": "/frontend/<path:app_path>", "to_route": "frontend"},
# ]

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "kc_custom_app.utils.jinja_methods",
# 	"filters": "kc_custom_app.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "kc_custom_app.install.before_install"
# after_install = "kc_custom_app.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "kc_custom_app.uninstall.before_uninstall"
# after_uninstall = "kc_custom_app.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "kc_custom_app.utils.before_app_install"
# after_app_install = "kc_custom_app.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "kc_custom_app.utils.before_app_uninstall"
# after_app_uninstall = "kc_custom_app.utils.after_app_uninstall"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "kc_custom_app.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# DocType Class
# ---------------
# Override standard doctype classes

override_doctype_class = {
	"Payroll Entry": "kc_custom_app.customization.payroll_entry.payroll_entry.CustomPayrollEntry",
    "Salary Slip": "kc_custom_app.customization.salary_slip.salary_slip.CustomSalarySlip",
    "Payment Entry": "kc_custom_app.kc_custom_app.overrides.payment_entry.CustomPaymentEntry",
    "GL Entry": "kc_custom_app.kc_custom_app.overrides.gl_entry.CustomGLEntry",
 }

# Document Events
# ---------------
# Hook on document methods and events

doc_events = {
    # --- Security guards (kc_custom_app/guards.py) ---
    "User": {
        "validate": "kc_custom_app.guards.protect_payroll_role"
    },
    "Role Profile": {
        "validate": "kc_custom_app.guards.protect_payroll_role_profile"
    },
    "Custom DocPerm": {
        "validate": "kc_custom_app.guards.protect_custom_docperm",
        "on_trash": "kc_custom_app.guards.protect_custom_docperm",
    },
    "Custom Field": {
        "validate": "kc_custom_app.guards.protect_custom_field",
        "on_trash": "kc_custom_app.guards.protect_custom_field",
    },
    "Property Setter": {
        "validate": "kc_custom_app.guards.protect_property_setter",
        "on_trash": "kc_custom_app.guards.protect_property_setter",
    },
    # --- Existing hooks ---
    "Purchase Order": {
        "on_update": "kc_custom_app.notifications.po_pending_approval.send_po_approved_notification"
    },
	"Purchase Invoice": {
		"on_submit": "kc_custom_app.custom_scripts.server_scripts.purchase_invoice.on_submit"
	},
	# "Delivery Note": {
	# 	"on_submit": "kc_custom_app.custom_scripts.server_scripts.delivery_note.on_submit"
	# },
	"Department Appraisal": {
		"validate": "kc_custom_app.custom_scripts.server_scripts.department_appraisal.validate"
	},
 	# "Stock Entry": {
	# 	"on_submit": "kc_custom_app.custom_scripts.server_scripts.stock_entry.on_submit"
	# },
	"Purchase Receipt": {
		"on_submit": "kc_custom_app.custom_scripts.server_scripts.purchase_receipt.on_submit"
	},
	"Material Request": {
        "on_update": "kc_custom_app.notifications.mr_pending_approval.send_mr_approved_notification",
		"on_submit": "kc_custom_app.notifications.mr_purchase_request_submitted.send_material_request_purchase_submitted_notification",
    },
	"Payment Entry": {
        "on_submit": "kc_custom_app.custom_scripts.server_scripts.payment_entry.on_submit"
    },
    "Salary Structure Assignment": {
        "validate": "kc_custom_app.customization.salary_structure_assignment.salary_structure_assignment.validate"
    },
    "Salary Slip": {
        "validate": "kc_custom_app.customization.salary_slip.salary_slip.validate"
    },
    "Appraisal": {
        "validate": "kc_custom_app.kc_custom_app.overrides.appraisal.validate_goal_scores",
    }
}

# Scheduled Tasks
# ---------------

scheduler_events = {
    "cron": {
        # Runs at 7:30 AM on the 30th of Mar, Jun, Sep, Dec
        "30 7 30 3,6,9,12 *": [
            "kc_custom_app.notifications.ldc.send_ldc_reminders"
        ],
        "0 9 * * *": [
            "kc_custom_app.kc_custom_app.utils.bnr_exchange.fetch_bnr_rates"
        ],
        # Runs at 8:10 AM on the 28th of Mar, Jun, Sep, Dec
        "10 8 28 3,6,9,12 *": [
            "kc_custom_app.notifications.ldc.generate_quarterly_ldcs"
        ],
        # Runs at 8:20 AM every Friday
        "20 8 * * 5": [
            "kc_custom_app.notifications.appraisal_pending_approval.process_appraisal_pending_notifications"
        ],
        "0 10 * * 1-5": [
            "kc_custom_app.notifications.pending_po_digest.send_pending_po_digest"
        ],
        "0 13 * * 1-5": [
            "kc_custom_app.notifications.po_pending_approval.send_pending_po_notifications",
			"kc_custom_app.notifications.mr_pending_approval.send_pending_mr_notifications"
        ],
        "0 19 * * 1-6": [
            "kc_custom_app.notifications.se_branch_stock_receipt.send_daily_fish_received_digest",
            "kc_custom_app.notifications.sales_invoice_branch.send_daily_sales_invoice_digest"
        ],
        "30 21 * * 1-6": [
            "kc_custom_app.notifications.se_branch_stock_receipt.send_daily_fish_received_digest_night",
            "kc_custom_app.notifications.sales_invoice_branch.send_daily_sales_invoice_digest_night"
        ]
    },
	# "all": [
	# 	"kc_custom_app.tasks.all"
	# ],
	"daily": [
		"kc_custom_app.customization.leave_type.leave_type.auto_create_leave_allocation"
	]
	# "hourly": [
	# 	"kc_custom_app.tasks.hourly"
	# ],
	# "weekly": [
	# 	"kc_custom_app.tasks.weekly"
	# ],
	# "monthly": [
	# 	"kc_custom_app.tasks.monthly"
	# ],
}

fixtures = [
    {
        "dt": "Custom Field",
        "filters": [["dt", "=", "Job Requisition"]]
    },
    {
        "dt": "Property Setter",
        "filters": [["doc_type", "=", "Job Requisition"]]
    },
    {
        "dt": "Client Script",
        "filters": [["dt", "=", "Job Requisition"]]
    },
    {
        "dt": "Server Script",
        "filters": [["reference_doctype", "=", "Job Requisition"]]
    }
]
# Testing
# -------

# before_tests = "kc_custom_app.install.before_tests"

# Overriding Methods
# ------------------------------
#
override_whitelisted_methods = {
    "erpnext.stock.doctype.material_request.material_request.make_purchase_order":
        "kc_custom_app.custom_scripts.server_scripts.material_request.make_purchase_order",
    "frappe.core.page.permission_manager.permission_manager.add": "kc_custom_app.guards.pm_add",
    "frappe.core.page.permission_manager.permission_manager.update": "kc_custom_app.guards.pm_update",
    "frappe.core.page.permission_manager.permission_manager.remove": "kc_custom_app.guards.pm_remove",
    "frappe.core.page.permission_manager.permission_manager.reset": "kc_custom_app.guards.pm_reset"
}
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "kc_custom_app.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["kc_custom_app.utils.before_request"]
# after_request = ["kc_custom_app.utils.after_request"]

# Job Events
# ----------
# before_job = ["kc_custom_app.utils.before_job"]
# after_job = ["kc_custom_app.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"kc_custom_app.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }