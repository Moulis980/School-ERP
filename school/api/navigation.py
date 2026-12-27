"""Permission-derived module navigation and live, bounded Desk lists."""

import frappe
from frappe.rate_limiter import rate_limit
from frappe.sessions import get_csrf_token

from school.api.stationery import navigation_permissions
from school.campus.common import staff
from school.campus.staff import has_hrms
from school.fees import _require

AREAS = {
	"uniforms": [
		"Uniform Request",
		"Student Uniform Size",
		"Item",
		"Item Attribute",
		"Product Bundle",
		"Sales Order",
		"Material Request",
		"Purchase Order",
		"Purchase Receipt",
		"Delivery Note",
		"Sales Invoice",
		"Payment Entry",
	],
	"fees": [
		"Student Fee",
		"Fee Head",
		"Fee Structure",
		"Concession",
		"Fee Adjustment",
		"Refund",
		"Day Closing",
		"Sales Invoice",
		"Payment Entry",
	],
	"library": ["Library Loan", "Library Book", "Library Copy", "School Settings"],
	"transport": [
		"School Bus Route",
		"Vehicle",
		"Driver",
		"Transport Allocation",
		"Transport Document",
		"Bus Trip",
		"Vehicle Log",
		"Vehicle Service",
		"Purchase Invoice",
		"Fee Structure",
	],
	"hostel": [
		"Hostel Allocation",
		"Hostel",
		"Hostel Room",
		"Hostel Roll Call",
		"Hostel Outpass",
		"Mess Menu",
		"Fee Structure",
	],
	"assets": [
		"Asset",
		"Location",
		"Asset Movement",
		"Campus Asset Check",
		"Asset Maintenance",
		"Asset Repair",
		"Asset Depreciation Schedule",
	],
	"hr": [
		"Employee",
		"Department",
		"Designation",
		"Holiday List",
		"School Staff Day",
		"Attendance",
		"Employee Checkin",
		"Leave Application",
		"Leave Allocation",
		"Leave Type",
		"Shift Assignment",
		"Payroll Entry",
		"Salary Slip",
	],
	"teaching": [
		"School Session",
		"School Result",
		"School Homework",
		"Homework Submission",
		"School Certificate",
		"Holiday List",
		"Event",
	],
	"office": ["School Application", "School Visitor", "School Certificate", "Issue", "Issue Type", "Event"],
	"circulars": ["School Circular", "Notification", "Email Queue", "Notification Log"],
	"settings": [
		"School Settings",
		"Academic Year",
		"School Class",
		"Section",
		"User",
		"Role",
		"School Audit Log",
	],
}
ROLES = {
	"uniforms": "Store Manager",
	"fees": "Accountant",
	"library": "Librarian",
	"transport": "Transport Manager",
	"hostel": "Hostel Warden",
	"assets": "Asset Manager",
	"hr": "HR Manager",
	"teaching": "Teacher",
	"office": "Principal",
	"circulars": "Principal",
	"settings": "School Administrator",
}


def allowed(area: str) -> bool:
	"""A module role and native read access are both necessary."""
	return (
		area in AREAS
		and (staff("Principal", ROLES[area]) or (area == "hr" and staff("HR User")))
		and bool(frappe.has_permission(AREAS[area][0], "read"))
	)


def reports() -> list[dict]:
	"""Only surface enabled reports allowed by their native role and reference checks."""
	output = []
	for r in frappe.get_all(
		"Report", filters={"module": "School", "disabled": 0}, fields=["name", "ref_doctype"], order_by="name"
	):
		if (
			frappe.has_permission(r.ref_doctype, "report")
			and frappe.get_cached_doc("Report", r.name).is_permitted()
		):
			output.append({"name": r.name, "source": r.ref_doctype})
	return output


@frappe.whitelist(methods=["GET"])
def session() -> dict:
	"""Provide same-origin clients with current navigation and their session token."""
	user = frappe.session.user
	if user == "Guest":
		frappe.throw(frappe._("Sign in first."), frappe.PermissionError)
	flags = navigation_permissions()
	flags.extend(key + ".view" for key in AREAS if allowed(key))
	if staff("Principal") and frappe.has_permission("Student", "read"):
		flags.append("dashboard.view")
	if staff("Teacher", "Principal"):
		for dt, kind, flag in [
			("Student", "read", "students.view"),
			("Student", "create", "students.manage"),
			("Student Attendance", "read", "attendance.view"),
			("Student Attendance", "create", "attendance.manage"),
			("Student Attendance", "create", "attendance.mark"),
		]:
			if frappe.has_permission(dt, kind):
				flags.append(flag)
	if staff("Principal") and frappe.has_permission("Student", "write"):
		flags.append("students.promote")
	if staff() and frappe.has_permission("Academic Year", "write"):
		flags.append("academic.manage")
	if staff(*ROLES.values(), "Store Keeper", "HR User") and reports():
		flags.append("reports.view")
	return dict(
		user=user,
		roles=frappe.get_roles(),
		permissions=flags,
		csrf_token=get_csrf_token(),
		full_name=frappe.db.get_value("User", user, "full_name"),
	)


@frappe.whitelist(methods=["GET"])
@rate_limit(limit=100, seconds=60, user_based=True)
def area(module: str, record: str = "") -> dict:
	"""Return a fixed app-defined list. Opening the document uses native Desk permissions."""
	if module == "reports":
		_require(staff(*ROLES.values(), "Store Keeper", "HR User"), "Staff access required.")
		return {"reports": reports()}
	if not allowed(module):
		frappe.throw(frappe._("Access denied."), frappe.PermissionError)
	types = [
		dt
		for dt in AREAS[module]
		if not (dt == "School Staff Day" and has_hrms())
		and frappe.db.exists("DocType", dt)
		and frappe.has_permission(dt, "read")
	]
	selected = record or types[0]
	_require(selected in types, "Choose an available record type.")
	meta = frappe.get_meta(selected)
	fields = [
		"name",
		*[
			f.fieldname
			for f in meta.fields
			if f.in_list_view
			and not f.hidden
			and not f.permlevel
			and f.fieldtype in ("Link", "Data", "Select", "Date", "Int", "Datetime", "Currency", "Percent")
		][:4],
	]
	filters: dict = {"custom_school_uniform": 1} if module == "uniforms" and selected == "Item" else {}
	if module == "transport" and selected == "Purchase Invoice":
		filters = {"custom_school_vehicle": ["is", "set"]}
		fields = ["name", "custom_school_vehicle", "custom_school_vehicle_cost", "posting_date", "status"]
	if module == "uniforms" and selected == "Sales Order":
		filters = {"custom_uniform_request": ["is", "set"]}
	rows = (
		[]
		if meta.issingle
		else frappe.get_list(selected, filters=filters, fields=fields, order_by="modified desc", limit=15)
	)
	return dict(
		types=types,
		record=selected,
		columns=fields,
		rows=rows,
		has_hrms=has_hrms(),
		single=meta.issingle,
		create=not meta.issingle and frappe.has_permission(selected, "create"),
	)
