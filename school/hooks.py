app_name = "school"
app_title = "School"
app_publisher = "Moulis"
app_description = "School ERP Project"
app_email = "vgmoulis24@gmail.com"
app_license = "mit"

required_apps = ["erpnext"]

add_to_apps_screen = [
	{
		"name": "school",
		"logo": "/assets/school/images/logo.svg",
		"title": "School ERP",
		"route": "/school",
		"has_permission": "school.api.permission.has_app_permission",
	}
]

app_include_css = "/assets/school/css/app.css"
app_include_js = ["/assets/school/js/app.js", "/assets/school/js/stationery_scan.js"]

web_include_css = "/assets/school/css/app.css"
web_include_js = "/assets/school/js/app.js"

website_route_rules = [
	{"from_route": "/school", "to_route": "school/index.html"},
	{"from_route": "/school/<path:path>", "to_route": "school/index.html"},
	{"from_route": "/school/login", "to_route": "school/login.html"},
]

permission_query_conditions = {
	"Stationery Request": "school.stationery.rules.request_query",
	"Student": "school.permissions.get_permission_query_conditions",
	"Student Attendance": "school.permissions.get_permission_query_conditions_attendance",
	"Student Fee": "school.permissions.get_permission_query_conditions_fees",
	"Transport Allocation": "school.permissions.get_permission_query_conditions_transport",
	"Hostel Allocation": "school.permissions.get_permission_query_conditions_hostel",
	"Library Loan": "school.permissions.get_permission_query_conditions_library",
	"Academic Year": "school.permissions.get_permission_query_conditions_academic_year",
	"School Class": "school.permissions.get_permission_query_conditions_school_class",
	"Section": "school.permissions.get_permission_query_conditions_section",
}

has_permission = {
	"Stationery Request": "school.stationery.rules.request_permission",
	"Student": "school.permissions.has_permission",
	"Student Attendance": "school.permissions.has_permission_attendance",
	"Student Fee": "school.permissions.has_permission_fees",
	"Transport Allocation": "school.permissions.has_permission_transport",
	"Hostel Allocation": "school.permissions.has_permission_hostel",
	"Library Loan": "school.permissions.has_permission_library",
	"Academic Year": "school.permissions.has_permission_academic_year",
	"School Class": "school.permissions.has_permission_school_class",
	"Section": "school.permissions.has_permission_section",
}

doc_events = {
	"Item": {"validate": "school.stationery.setup.validate_item"},
	"Product Bundle": {"validate": "school.stationery.setup.validate_bundle"},
	"Uniform Order": {
		"on_submit": "school.doctype.uniform_order.uniform_order.create_sales_order",
	},
	"Transport Allocation": {
		"on_submit": "school.doctype.transport_allocation.transport_allocation.create_transport_fee",
	},
	"Hostel Allocation": {
		"on_submit": "school.doctype.hostel_allocation.hostel_allocation.create_hostel_fee",
	},
	"Library Loan": {
		"on_submit": "school.doctype.library_loan.library_loan.update_copy_status",
		"on_cancel": "school.doctype.library_loan.library_loan.update_copy_status_on_return",
	},
}

scheduler_events = {
	"daily": [
		"school.tasks.daily.send_fee_reminders",
		"school.tasks.daily.process_late_fees",
		"school.tasks.daily.check_transport_documents",
		"school.tasks.daily.send_library_overdue_notices",
		"school.tasks.daily.check_asset_warranty",
		"school.tasks.daily.send_unmarked_attendance_reminders",
	],
	"hourly": [
		"school.tasks.hourly.monitor_hostel_outpasses",
	],
	"weekly": [
		"school.tasks.weekly.generate_weekly_reports",
	],
}

notification_config = "school.notifications.get_notification_config"

override_whitelisted_methods = {
	"frappe.desk.doctype.dashboard_chart.dashboard_chart.get": "school.api.dashboard.get_chart_data",
}

# Website users enter a role-aware portal. Desk workspaces remain unchanged.
role_home_page = {
	"Parent": "school_portal",
	"Teacher": "school_portal",
	"Principal": "school_portal",
	"School Administrator": "school_portal",
}

from school.fixtures import fixtures as fixtures  # noqa: E402

before_install = "school.install.before_install"
after_install = "school.install.after_install"
after_sync = "school.stationery.setup.ensure_fields"
after_migrate = "school.stationery.setup.ensure_fields"

before_tests = "school.install.before_tests"
