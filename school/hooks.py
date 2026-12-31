app_name = "school"
app_title = "School"
app_publisher = "Moulis"
app_description = "School ERP Project"
app_email = "vgmoulis24@gmail.com"
app_license = "mit"

required_apps = ["erpnext"]

jinja = {"methods": ["frappe.utils.print_format_generator.get_qr_code"]}

add_to_apps_screen = [
	{
		"name": "school",
		"logo": "/assets/school/campus/favicon.svg",
		"title": "School ERP",
		"route": "/school",
		"has_permission": "school.api.permission.has_app_permission",
	}
]

app_include_js = ["/assets/school/js/stationery_scan.js"]

website_route_rules = [
	{"from_route": "/school", "to_route": "campus"},
	{"from_route": "/school/<path:path>", "to_route": "campus"},
]

permission_query_conditions = {
	"Bus Trip": "school.campus.trips.trip_query",
	"Uniform Request": "school.campus.common.family_query",
	"Homework Submission": "school.campus.common.family_query",
	"School Homework": "school.campus.common.assigned_query",
	"School Session": "school.campus.common.assigned_query",
	"School Result": "school.campus.common.assigned_query",
	"Stationery Request": "school.stationery.rules.request_query",
	"Student": "school.permissions.get_permission_query_conditions",
	"Student Attendance": "school.permissions.get_permission_query_conditions_attendance",
	"Student Fee": "school.permissions.get_permission_query_conditions_fees",
	"Academic Year": "school.permissions.get_permission_query_conditions_academic_year",
	"School Class": "school.permissions.get_permission_query_conditions_school_class",
	"Section": "school.permissions.get_permission_query_conditions_section",
}

has_permission = {
	"Bus Trip": "school.campus.trips.trip_permission",
	"Uniform Request": "school.campus.common.classroom_permission",
	"Homework Submission": "school.campus.common.classroom_permission",
	"School Homework": "school.campus.common.classroom_permission",
	"School Session": "school.campus.common.classroom_permission",
	"School Result": "school.campus.common.classroom_permission",
	"Stationery Request": "school.stationery.rules.request_permission",
	"Student": "school.permissions.has_permission",
	"Student Attendance": "school.permissions.has_permission_attendance",
	"Student Fee": "school.permissions.has_permission_fees",
	"Academic Year": "school.permissions.has_permission_academic_year",
	"School Class": "school.permissions.has_permission_school_class",
	"Section": "school.permissions.has_permission_section",
}

doc_events = {
	"Item": {"validate": "school.stationery.setup.validate_item"},
	"Product Bundle": {"validate": "school.stationery.setup.validate_bundle"},
	"Sales Order": {
		"validate": "school.campus.uniforms.validate_order",
		"before_cancel": "school.campus.uniforms.release_order",
	},
	"Purchase Invoice": {"validate": "school.campus.residence.validate_vehicle_bill"},
	"Vehicle": {"validate": "school.campus.residence.validate_vehicle"},
	"Student": {
		"validate": "school.campus.academics.check_application",
		"after_insert": "school.campus.academics.link_application",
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
	"Hostel Warden": "school/hostel",
	"Store Manager": "school/uniforms",
	"Parent": "school_portal",
	"Driver": "driver",
	"Teacher": "school_portal",
	"Principal": "school_portal",
	"School Administrator": "school_portal",
}

from school.fixtures import fixtures as fixtures
after_migrate = ["school.stationery.setup.ensure_fields","school.campus.setup.ensure_fields"]

# before_install = "school.install.before_install"
# after_install = "school.install.after_install"
# after_sync = ["school.stationery.setup.ensure_fields","school.campus.setup.ensure_fields"]


fixtures = [
	{"dt":"Student"}
]