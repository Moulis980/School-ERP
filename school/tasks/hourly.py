"""Time-sensitive residence alerts."""

import frappe
from frappe.utils import now_datetime

from school.campus.alerts import guardians, notify, users


def monitor_hostel_outpasses() -> None:
	"""Notify a warden and opted-in guardians on the transition to overdue."""
	wardens = users("Hostel Warden")
	filters = {"expected_return": ["<", now_datetime()], "status": "Approved", "docstatus": 1}
	for name in frappe.get_all("Hostel Outpass", filters=filters, pluck="name"):
		student = frappe.db.get_value("Hostel Outpass", {**filters, "name": name}, "student", for_update=True)
		if student:
			frappe.db.set_value("Hostel Outpass", name, "status", "Overdue")
			notify(
				"Hostel Outpass",
				name,
				wardens | guardians(student),
				frappe._("A hostel return is overdue. Please check with the warden."),
			)
