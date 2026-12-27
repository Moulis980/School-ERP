"""Only today's assigned trips are available to the signed-in driver."""

import frappe
from frappe.utils import nowdate

from school.campus.trips import drivers, position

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
		if trip.status == "Running":
			trip.located_at = position(name).get("located_at")
			ids_on_bus = [p.student for p in trip.passengers if p.boarding in ("Pending", "Boarded")]
			phones = (
				dict(
					frappe.get_all(
						"Student",
						filters={"name": ["in", ids_on_bus], "status": "Active"},
						fields=["name", "emergency_phone"],
						as_list=True,
					)
				)
				if ids_on_bus
				else {}
			)
			for row in trip.passengers:
				row.emergency_phone = phones.get(row.student)
		context["trips"].append(trip)
	context["notices"] = frappe.get_all(
		"School Circular",
		filters={
			"docstatus": 1,
			"audience": ["in", ["Staff", "Everyone"]],
			"publish_on": ["<=", nowdate()],
			"expires_on": [">=", nowdate()],
		},
		fields=["subject", "message"],
		order_by="publish_on desc",
		limit=5,
	)
