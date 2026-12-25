"""Permission-filtered pending work for the principal dashboard."""

import frappe
from frappe.utils import add_days


def summary(today: str) -> dict:
	"""Only return counters for documents the current user can read."""
	scopes = {
		"pending_uniforms": ("Uniform Request", {"decision": "Pending"}),
		"overdue_books": ("Library Loan", {"docstatus": 1, "status": "Issued", "due_date": ["<", today]}),
		"late_returns": (
			"Hostel Outpass",
			{
				"docstatus": 1,
				"status": ["in", ["Approved", "Overdue"]],
				"expected_return": ["<", frappe.utils.now_datetime()],
			},
		),
		"transport_expiry": (
			"Transport Document",
			{"status": "Active", "expiry_date": ["between", [today, add_days(today, 30)]]},
		),
		"pending_applications": ("School Application", {"decision": "Pending"}),
		"active_staff": ("Employee", {"status": "Active"}),
	}
	return {
		key: len(frappe.get_list(dt, filters=filters, pluck="name", limit=0))
		for key, (dt, filters) in scopes.items()
		if frappe.has_permission(dt, "read")
	}
