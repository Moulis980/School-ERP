"""Assigned drivers may only operate their own scheduled trips."""

import frappe
from frappe.model.document import Document
from frappe.utils import getdate, now_datetime, nowdate

from school.campus.common import locked, staff
from school.campus.rules import valid_transition
from school.fees import _require


class SchoolPassenger(Document):
	"""Single student's boarding progress on a trip."""


def share_position(trip: str, latitude: float, longitude: float) -> None:
	"""Keep one site-scoped, short-lived fix outside documents and version history."""
	frappe.cache.set_value(
		"school:bus:" + trip,
		dict(latitude=latitude, longitude=longitude, located_at=str(now_datetime().replace(microsecond=0))),
		expires_in_sec=90,
	)


def clear_position(trip: str) -> None:
	"""Stop exposing an earlier fix after consent ends or the trip closes."""
	frappe.cache.delete_value("school:bus:" + trip)


def position(trip: str) -> dict:
	"""Call only after checking active trip and passenger or driver access."""
	return frappe.cache.get_value("school:bus:" + trip, expires=True, use_local_cache=False) or {}


def drivers(user: str | None = None) -> list[str]:
	"""Map session identities through active ERPNext Driver records."""
	user = user or frappe.session.user
	if not (
		"Driver" in frappe.get_roles(user)
		and frappe.db.get_single_value("School Settings", "enable_driver_portal")
	):
		return []
	return frappe.get_all("Driver", filters={"user": user, "status": "Active"}, pluck="name")


def trip_query(user: str | None = None, **kwargs: object) -> str:
	"""Scope list views and REST calls by driver identity."""
	if staff("Transport Manager", "Principal", user=user):
		return ""
	ids = ", ".join(map(frappe.db.escape, drivers(user)))
	if not ids:
		return "1=0"
	day = frappe.db.escape(nowdate())
	return (
		f"`tabBus Trip`.`driver` IN ({ids}) and `tabBus Trip`.`trip_date` = {day} "
		"and `tabBus Trip`.`status` in ('Scheduled','Running')"
	)


def trip_permission(
	doc: Document, user: str | None = None, ptype: str | None = None, **kwargs: object
) -> bool:
	"""Apply the same restriction to direct document requests."""
	if staff("Transport Manager", "Principal", user=user):
		return True
	# On save, allow the assigned driver to complete a previously running trip.
	return (
		doc.driver in drivers(user)
		and getdate(doc.trip_date) == getdate()
		and (
			doc.status in ("Scheduled", "Running")
			or (
				ptype == "write"
				and doc.status == "Completed"
				and frappe.db.get_value("Bus Trip", doc.name, "status") == "Running"
			)
		)
	)


def roster(route: str, day: str) -> list[dict]:
	"""Only include confirmed seats and active students on the trip day."""
	rows = frappe.get_all(
		"Transport Allocation",
		filters={"bus_route": route, "docstatus": 1, "start_date": ["<=", day], "end_date": [">=", day]},
		fields=["student", "stop_name"],
		order_by="stop_name asc, student asc",
	)
	if not rows:
		return []
	names = {
		row.name: row.student_name
		for row in frappe.get_all(
			"Student",
			filters={"name": ["in", [r.student for r in rows]], "status": "Active", "docstatus": ["!=", 2]},
			fields=["name", "student_name"],
		)
	}
	return [
		dict(student=r.student, student_name=names[r.student], stop_name=r.stop_name, boarding="Pending")
		for r in rows
		if r.student in names
	]


class BusTrip(Document):
	def validate(self) -> None:
		"""Build the manifest on the server, then enforce its identity and state."""
		route = locked("School Bus Route", self.bus_route)
		if self.is_new():
			_require(
				staff("Transport Manager") and self.status == "Scheduled",
				"Schedule trips through transport staff.",
			)
			route.check_permission("read")
			self.vehicle, self.driver = route.vehicle, route.driver
			self.started_at = self.ended_at = None
			self.set("passengers", roster(self.bus_route, self.trip_date))
			return
		old = self.get_doc_before_save()
		_require(old and old.status in ("Running", "Scheduled"), "Trip is closed.")
		_require(
			(old.bus_route, old.driver, old.vehicle, getdate(old.trip_date), old.direction)
			== (self.bus_route, self.driver, self.vehicle, getdate(self.trip_date), self.direction),
			"Schedule a new trip instead of changing the assignment.",
		)
		_require(
			(route.driver, route.vehicle) == (self.driver, self.vehicle),
			"The assigned driver or vehicle has changed.",
		)
		_require(
			staff("Transport Manager") or self.driver in drivers(),
			"Only the assigned driver or transport manager can edit this trip.",
		)
		self.started_at, self.ended_at = old.started_at, old.ended_at
		if old.status == "Scheduled":
			_require(self.status in ("Running", "Cancelled"), "Start or cancel the scheduled trip.")
			if self.status == "Running":
				_require(getdate(self.trip_date) == getdate(), "Start trips on their scheduled date.")
				_require(
					not frappe.db.get_value(
						"Bus Trip",
						{"bus_route": self.bus_route, "status": "Running"},
						"name",
						for_update=True,
					),
					"Finish the other trip first.",
				)
				self.started_at = now_datetime()
			self.set("passengers", roster(self.bus_route, self.trip_date))
			return
		_require(
			self.status in ("Running", "Completed"), "Finish the current trip before creating a new one."
		)
		_require(len(self.passengers) == len(old.passengers), "The manifest is fixed during a trip.")
		for row, prev in zip(self.passengers, old.passengers, strict=True):
			_require(
				(row.name, row.student, row.stop_name, row.student_name)
				== (prev.name, prev.student, prev.stop_name, prev.student_name)
				and valid_transition(prev.boarding, row.boarding),
				"Invalid passenger or boarding change.",
			)
		if self.status == "Completed":
			_require(
				all(r.boarding in ("Dropped", "Absent") for r in self.passengers),
				"Account for every passenger before finishing the trip.",
			)
			self.ended_at = now_datetime()
			clear_position(self.name)
