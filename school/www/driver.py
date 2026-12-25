"""Only today's assigned trips are available to the signed-in driver."""

import frappe
from frappe.utils import nowdate

from school.campus.trips import drivers

no_cache = 1


def get_context(context: dict) -> None:
	"""Validate the driver role and active driver profile before loading manifests."""
	ids = drivers()
	if not ids or not frappe.has_permission("Bus Trip", "read"):
		frappe.throw(
			frappe._("An enabled driver account and assigned driver profile are required."),
			frappe.PermissionError,
		)
	context["no_cache"] = 1
	context["trips"] = []
	for name in frappe.get_list(
		"Bus Trip",
		filters={"driver": ["in", ids], "trip_date": nowdate(), "status": ["in", ["Scheduled", "Running"]]},
		pluck="name",
		limit=0,
	):
		trip = frappe.get_doc("Bus Trip", name)
		trip.check_permission("read")
		context["trips"].append(trip)
