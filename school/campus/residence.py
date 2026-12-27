"""Bus seats and beds share an inclusive, serialized reservation calendar."""

import json

import frappe
from frappe.model.document import Document
from frappe.utils import get_datetime, getdate, now_datetime

from school.campus.common import active_student, locked
from school.campus.rules import peak_occupancy
from school.fees import _key, _read, _require


class SchoolBusStop(Document):
	"""Stop within a route."""


class TransportDocument(Document):
	"""Vehicle permit, insurance or inspection record."""


class Hostel(Document):
	"""Residence policy and warden."""


def intervals(dt: str, filters: dict) -> list:
	"""Read committed allocations under the resource lock."""
	return frappe.db.get_values(
		dt, {**filters, "docstatus": 1}, ["start_date", "end_date"], as_dict=True, for_update=True
	)


def capacity(dt: str, filters: dict, limit: int, extra: list | None = None) -> None:
	"""Sweep the full period, avoiding false conflicts across disjoint bookings."""
	ranges = [(getdate(r.start_date), getdate(r.end_date)) for r in intervals(dt, filters)]
	_require(
		limit > 0 and peak_occupancy(ranges + (extra or [])) <= limit,
		"Insufficient capacity for the selected dates.",
	)


def validate_vehicle(doc: Document, method: str | None = None) -> None:
	"""Prevent reducing the available seats below current bookings."""
	if doc.is_new() or not doc.has_value_changed("custom_school_seats"):
		return
	route = frappe.db.get_value("School Bus Route", {"vehicle": doc.name}, "name")
	if route:
		capacity(
			"Transport Allocation",
			{"bus_route": route, "end_date": [">=", getdate()]},
			doc.custom_school_seats or 0,
		)


class SchoolBusRoute(Document):
	def validate(self) -> None:
		"""Check stop identifiers, location values and active reservations."""
		vehicle = _read("Vehicle", self.vehicle)
		_require(_read("Driver", self.driver).status == "Active", "Select an active driver.")
		names = set()
		for stop in self.stops:
			stop.stop_name = stop.stop_name.strip()
			_require(stop.stop_name and stop.stop_name.casefold() not in names, "Enter distinct stop names.")
			names.add(stop.stop_name.casefold())
			_require(
				-90 <= float(stop.latitude or 0) <= 90 and -180 <= float(stop.longitude or 0) <= 180,
				"Check the stop coordinates.",
			)
		points = [
			[float(s.longitude or 0), float(s.latitude or 0)] for s in self.stops if s.latitude or s.longitude
		]
		features = [
			dict(type="Feature", properties={}, geometry=dict(type="Point", coordinates=p)) for p in points
		]
		if len(points) > 1:
			features.append(
				dict(type="Feature", properties={}, geometry=dict(type="LineString", coordinates=points))
			)
		self.route_map = json.dumps(dict(type="FeatureCollection", features=features)) if points else None
		_require(
			self.stops and (vehicle.get("custom_school_seats") or 0) > 0,
			"Set passenger seats on Vehicle and add route stops.",
		)
		if not self.is_new():
			live = {"bus_route": self.name, "end_date": [">=", getdate()]}
			capacity("Transport Allocation", live, vehicle.custom_school_seats)
			_require(
				not frappe.db.exists(
					"Transport Allocation",
					{**live, "docstatus": 1, "stop_name": ["not in", [s.stop_name for s in self.stops]]},
				),
				"A booked stop cannot be removed.",
			)
			_require(
				not frappe.db.exists(
					"Bus Trip", {"bus_route": self.name, "status": ["in", ["Scheduled", "Running"]]}
				),
				"Finish or cancel open trips before editing the route.",
			)


class HostelRoom(Document):
	def validate(self) -> None:
		"""Enforce one room number per hostel and protect existing beds."""
		self.room_key = _key(self.hostel, self.room_number.strip().casefold())
		_require(self.capacity > 0, "Room capacity must be positive.")
		if not self.is_new():
			_require(not self.has_value_changed("hostel"), "Create a new room to switch hostel.")
			capacity("Hostel Allocation", {"room": self.name, "end_date": [">=", getdate()]}, self.capacity)


class Allocation(Document):
	def validate(self) -> None:
		"""Lock the student, then the vehicle route or room, before booking."""
		first, last = getdate(self.start_date), getdate(self.end_date)
		_require(first <= last, "End date must be on or after start date.")
		locked("Student", self.student)
		student = active_student(self.student)
		period = {"name": ["!=", self.name], "start_date": ["<=", last], "end_date": [">=", first]}
		_require(
			not intervals(self.doctype, {**period, "student": self.student}),
			"The student already has an overlapping allocation.",
		)
		if self.doctype == "Transport Allocation":
			route = locked("School Bus Route", self.bus_route)
			route.check_permission("read")
			_require(self.stop_name in [s.stop_name for s in route.stops], "Select a stop on this route.")
			seats = locked("Vehicle", route.vehicle).custom_school_seats
			capacity(self.doctype, {**period, "bus_route": self.bus_route}, seats or 0, [(first, last)])
		else:
			room = locked("Hostel Room", self.room)
			room.check_permission("read")
			hostel = _read("Hostel", room.hostel)
			_require(hostel.accommodation in ("Mixed", student.gender), "Check residence eligibility.")
			capacity(self.doctype, {**period, "room": self.room}, room.capacity, [(first, last)])
		if self.fee_structure:
			plan = frappe.get_doc("Fee Structure", self.fee_structure)
			plan.check_permission("select")
			_require(
				plan.docstatus == 1
				and plan.custom_school_service == self.doctype.split()[0]
				and (student.school_class, student.academic_year) == (plan.school_class, plan.academic_year),
				"Choose a submitted service fee matching the student's class and year.",
			)

	def before_update_after_submit(self) -> None:
		"""Support transfers by ending a stay, then making a new allocation."""
		self.validate()
		if self.doctype == "Hostel Allocation":
			_require(
				not frappe.db.exists(
					"Hostel Outpass",
					{"allocation": self.name, "docstatus": 1, "status": ["in", ["Approved", "Overdue"]]},
				),
				"Close the open outpass first.",
			)

	def before_cancel(self) -> None:
		"""Leave billed history intact unless another booking covers this plan."""
		if self.fee_structure:
			locked("Fee Structure", self.fee_structure)
			billed = frappe.db.exists(
				"Student Fee",
				{"student": self.student, "fee_structure": self.fee_structure, "docstatus": ["!=", 2]},
			)
			other = frappe.db.exists(
				self.doctype,
				{
					"student": self.student,
					"fee_structure": self.fee_structure,
					"docstatus": 1,
					"name": ["!=", self.name],
				},
			)
			_require(not billed or other, "Resolve linked fees or end the allocation instead.")


class HostelAllocation(Allocation):
	"""Bed booking."""


class TransportAllocation(Allocation):
	"""Seat booking."""


def resident(allocation: str, day: object) -> str:
	"""Find the active resident for an approved bed."""
	booking = _read("Hostel Allocation", allocation)
	_require(
		booking.docstatus == 1 and getdate(booking.start_date) <= getdate(day) <= getdate(booking.end_date),
		"No approved bed for this date.",
	)
	return booking.student


class HostelRollCall(Document):
	def validate(self) -> None:
		"""One morning and evening entry per student."""
		self.student = resident(self.allocation, self.roll_date)
		_require(getdate(self.roll_date) <= getdate(), "Roll call cannot be in the future.")
		self.roll_key = _key(self.student, str(self.roll_date), self.period)


class HostelOutpass(Document):
	def validate(self) -> None:
		"""Submission is the warden approval."""
		self.student = resident(self.allocation, self.departure)
		resident(self.allocation, self.expected_return)
		_require(
			get_datetime(self.departure) < get_datetime(self.expected_return) and not self.returned_at,
			"Check departure and expected return.",
		)
		self.status = "Pending"
		self.approved_by = None
		if self.docstatus == 1:
			locked("Student", self.student)
			_require(
				not frappe.db.exists(
					self.doctype,
					dict(student=self.student, docstatus=1, status=["in", ["Approved", "Overdue"]]),
				),
				"There is already an open outpass.",
			)
			self.status = "Approved"
			self.approved_by = frappe.session.user

	def before_update_after_submit(self) -> None:
		"""Close once with a valid actual return."""
		_require(
			self.returned_at
			and not self.get_doc_before_save().returned_at
			and get_datetime(self.departure) <= get_datetime(self.returned_at) <= now_datetime(),
			"Enter a valid actual return time.",
		)
		self.status = "Returned"


class MessMenu(Document):
	"""Published hostel meals by day."""


def validate_vehicle_bill(doc: Document, method: str | None = None) -> None:
	"""Tag single-vehicle costs on native invoices without touching stock or accounting."""
	vehicle = doc.get("custom_school_vehicle")
	category = doc.get("custom_school_vehicle_cost")
	reading = doc.get("custom_school_odometer") or 0
	if not vehicle:
		_require(not category and not reading, "Select a vehicle or clear the vehicle cost fields.")
		return
	record = frappe.get_doc("Vehicle", vehicle)
	record.check_permission("select")
	_require(not record.company or record.company == doc.company, "Select a vehicle for this company.")
	_require(category and reading >= 0, "Choose a vehicle expense and check the odometer.")
