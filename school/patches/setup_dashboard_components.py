import frappe
from frappe import _


def execute():
	"""Create Workspace, Number Cards, Dashboard Charts, Dashboard and Reports for School ERP"""
	_create_reports()
	_create_dashboard_charts()
	_create_number_cards()
	_create_dashboard()
	_create_workspace()


def _create_workspace():
	"""Create School ERP Workspace"""
	if frappe.db.exists("Workspace", "School ERP"):
		return

	workspace = frappe.get_doc({
		"doctype": "Workspace",
		"name": "School ERP",
		"label": "School ERP",
		"title": "School ERP",
		"module": "School",
		"public": 1,
		"disable_for_mobile": 0,
		"is_hidden": 0,
		"is_default": 0,
		"pin_to_bottom": 0,
		"sequence": 10,
		"category": "Modules",
		"icon": "school",
		"color": "#3b82f6",
		"shortcuts": [
			{"type": "DocType", "link_to": "School Settings", "label": "School Settings", "icon": "cog"},
			{"type": "DocType", "link_to": "Academic Year", "label": "Academic Year", "icon": "calendar"},
			{"type": "DocType", "link_to": "School Class", "label": "School Class", "icon": "book"},
			{"type": "DocType", "link_to": "Section", "label": "Section", "icon": "layers"},
			{"type": "DocType", "link_to": "Guardian", "label": "Guardian", "icon": "user"},
			{"type": "DocType", "link_to": "Student", "label": "Student", "icon": "student"},
			{"type": "DocType", "link_to": "Enrolment", "label": "Enrolment", "icon": "list"},
			{"type": "DocType", "link_to": "Student Attendance", "label": "Student Attendance", "icon": "calendar-check"},
			{"type": "Dashboard", "link_to": "School ERP", "label": "School ERP Dashboard", "icon": "chart-area"},
			{"type": "Report", "link_to": "Daily Attendance Report", "label": "Attendance Reports", "icon": "chart-bar"},
		],
		"roles": [
			{"role": "School Administrator"},
			{"role": "Principal"},
			{"role": "Teacher"},
			{"role": "Parent"},
		],
	})
	workspace.insert(ignore_permissions=True)
	frappe.db.commit()


def _create_number_cards():
	"""Create Number Cards for School ERP Dashboard"""
	doc_type_cards = [
		{
			"name": "Total Active Students",
			"label": "Total Active Students",
			"type": "Document Type",
			"document_type": "Student",
			"function": "Count",
			"filters_json": '{"status": "Active"}',
			"show_percentage_stats": 1,
			"color": "#3b82f6",
			"width": 1,
		},
		{
			"name": "Total Active Classes",
			"label": "Total Active Classes",
			"type": "Document Type",
			"document_type": "School Class",
			"function": "Count",
			"filters_json": '{"is_active": 1}',
			"show_percentage_stats": 0,
			"color": "#10b981",
			"width": 1,
		},
		{
			"name": "Total Active Sections",
			"label": "Total Active Sections",
			"type": "Document Type",
			"document_type": "Section",
			"function": "Count",
			"filters_json": '{"is_active": 1}',
			"show_percentage_stats": 0,
			"color": "#f59e0b",
			"width": 1,
		},
	]
	custom_cards = [
		{
			"name": "New Admissions This Month",
			"label": "New Admissions This Month",
			"type": "Custom",
			"method": "school.api.dashboard.get_new_admissions_this_month",
			"show_percentage_stats": 1,
			"color": "#8b5cf6",
			"width": 1,
		},
		{
			"name": "Students Present Today",
			"label": "Students Present Today",
			"type": "Custom",
			"method": "school.api.dashboard.get_students_present_today",
			"show_percentage_stats": 0,
			"color": "#10b981",
			"width": 1,
		},
		{
			"name": "Students Absent Today",
			"label": "Students Absent Today",
			"type": "Custom",
			"method": "school.api.dashboard.get_students_absent_today",
			"show_percentage_stats": 0,
			"color": "#ef4444",
			"width": 1,
		},
		{
			"name": "Students On Leave Today",
			"label": "Students On Leave Today",
			"type": "Custom",
			"method": "school.api.dashboard.get_students_on_leave_today",
			"show_percentage_stats": 0,
			"color": "#3b82f6",
			"width": 1,
		},
		{
			"name": "Today's Attendance Percentage",
			"label": "Today's Attendance Percentage",
			"type": "Custom",
			"method": "school.api.dashboard.get_todays_attendance_percentage",
			"show_percentage_stats": 1,
			"color": "#06b6d4",
			"width": 1,
		},
	]

	for card in doc_type_cards:
		if frappe.db.exists("Number Card", card["name"]):
			continue
		doc = frappe.get_doc({
			"doctype": "Number Card",
			"module": "School",
			"is_standard": 1,
			**card,
		})
		doc.insert(ignore_permissions=True)

	for card in custom_cards:
		if frappe.db.exists("Number Card", card["name"]):
			continue
		doc = frappe.get_doc({
			"doctype": "Number Card",
			"module": "School",
			"is_standard": 1,
			**card,
		})
		doc.insert(ignore_permissions=True)

	frappe.db.commit()


def _create_dashboard_charts():
	"""Create Dashboard Charts for School ERP Dashboard"""
	charts = [
		{
			"name": "Class-wise Student Distribution",
			"title": "Class-wise Student Distribution",
			"chart_type": "Count",
			"type": "Bar",
			"function": "school.api.dashboard.get_class_wise_student_distribution",
			"document_type": "Student",
			"colors": '["#3b82f6", "#10b981", "#f59e0b", "#8b5cf6", "#ef4444"]',
			"axis_type": "Category",
		},
		{
			"name": "Gender-wise Student Distribution",
			"title": "Gender-wise Student Distribution",
			"chart_type": "Count",
			"type": "Pie",
			"function": "school.api.dashboard.get_gender_wise_student_distribution",
			"document_type": "Student",
			"colors": '["#3b82f6", "#10b981", "#f59e0b"]',
			"axis_type": "Category",
		},
		{
			"name": "Daily Attendance Trend",
			"title": "Daily Attendance Trend",
			"chart_type": "Count",
			"type": "Line",
			"function": "school.api.dashboard.get_daily_attendance_trend",
			"document_type": "Student Attendance",
			"time_interval": "Daily",
			"timespan": "Last Week",
			"colors": '["#10b981", "#ef4444"]',
			"axis_type": "Category",
		},
		{
			"name": "Today's Attendance Status Distribution",
			"title": "Today's Attendance Status Distribution",
			"chart_type": "Count",
			"type": "Donut",
			"function": "school.api.dashboard.get_todays_attendance_status_distribution",
			"document_type": "Student Attendance",
			"colors": '["#10b981", "#ef4444", "#3b82f6", "#f59e0b", "#eab308"]',
			"axis_type": "Category",
		},
		{
			"name": "Monthly Admission Trend",
			"title": "Monthly Admission Trend",
			"chart_type": "Count",
			"type": "Line",
			"function": "school.api.dashboard.get_monthly_admission_trend",
			"document_type": "Student",
			"time_interval": "Monthly",
			"timespan": "Last Year",
			"colors": '["#3b82f6"]',
			"axis_type": "Category",
		},
	]

	for chart in charts:
		if frappe.db.exists("Dashboard Chart", chart["name"]):
			continue
		chart_data = dict(chart)
		chart_data.setdefault("based_on", "creation")
		chart_data.setdefault("filters_json", "{}")
		doc = frappe.get_doc({
			"doctype": "Dashboard Chart",
			"name": chart["name"],
			"chart_name": chart["name"],
			"module": "School",
			**chart_data,
		})
		doc.insert(ignore_permissions=True)

	frappe.db.commit()


def _create_dashboard():
	"""Create School ERP Dashboard"""
	if frappe.db.exists("Dashboard", "School ERP"):
		return

	dashboard = frappe.get_doc({
		"doctype": "Dashboard",
		"name": "School ERP",
		"dashboard_name": "School ERP",
		"title": "School ERP",
		"module": "School",
		"number_cards": [
			{"number_card": "Total Active Students", "width": "Half"},
			{"number_card": "Total Active Classes", "width": "Half"},
			{"number_card": "Total Active Sections", "width": "Half"},
			{"number_card": "New Admissions This Month", "width": "Half"},
			{"number_card": "Students Present Today", "width": "Half"},
			{"number_card": "Students Absent Today", "width": "Half"},
			{"number_card": "Students On Leave Today", "width": "Half"},
			{"number_card": "Today's Attendance Percentage", "width": "Half"},
		],
		"charts": [
			{"dashboard_chart": "Class-wise Student Distribution", "width": "Half"},
			{"dashboard_chart": "Gender-wise Student Distribution", "width": "Half"},
			{"dashboard_chart": "Daily Attendance Trend", "width": "Full"},
			{"dashboard_chart": "Today's Attendance Status Distribution", "width": "Half"},
			{"dashboard_chart": "Monthly Admission Trend", "width": "Half"},
		],
	})
	dashboard.insert(ignore_permissions=True)
	frappe.db.commit()


def _create_reports():
	"""Create Script Reports"""
	reports = [
		{"name": "Student Enrolment Report", "ref_doctype": "Student"},
		{"name": "Daily Attendance Report", "ref_doctype": "Student Attendance"},
		{"name": "Monthly Attendance Register", "ref_doctype": "Student Attendance"},
		{"name": "Student Attendance Summary", "ref_doctype": "Student"},
		{"name": "Low Attendance Report", "ref_doctype": "Student"},
		{"name": "Unmarked Attendance Report", "ref_doctype": "Section"},
	]

	role_map = {
		"Student Enrolment Report": ["School Administrator", "Principal", "Teacher", "Accountant"],
		"Daily Attendance Report": ["School Administrator", "Principal", "Teacher", "Parent"],
		"Monthly Attendance Register": ["School Administrator", "Principal", "Teacher"],
		"Student Attendance Summary": ["School Administrator", "Principal", "Teacher", "Parent"],
		"Low Attendance Report": ["School Administrator", "Principal", "Teacher", "Parent"],
		"Unmarked Attendance Report": ["School Administrator", "Principal", "Teacher"],
	}

	for r in reports:
		if frappe.db.exists("Report", r["name"]):
			continue
		doc = frappe.get_doc({
			"doctype": "Report",
			"name": r["name"],
			"report_name": r["name"],
			"ref_doctype": r["ref_doctype"],
			"report_type": "Script Report",
			"is_standard": "Yes",
			"disabled": 0,
			"module": "School",
			"roles": [{"role": role} for role in role_map[r["name"]]],
		})
		doc.insert(ignore_permissions=True)

	frappe.db.commit()
