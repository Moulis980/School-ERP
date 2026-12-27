"""Narrow, authenticated actions for admissions, family and assigned drivers."""

import frappe
from frappe.rate_limiter import rate_limit
from frappe.utils import getdate

from school.campus.common import guardian_student, locked
from school.campus.trips import clear_position, drivers, share_position
from school.fees import _require


def _insert(dt: str, values: dict) -> str:
	frappe.has_permission(dt, ptype="create", throw=True)
	doc = frappe.new_doc(dt)
	doc.update(values)
	doc.check_permission("create")
	return doc.insert().name


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=5, seconds=60, user_based=True)
def apply(
	applicant_name: str,
	date_of_birth: str,
	requested_class: str,
	guardian_name: str,
	phone: str,
	contact_email: str,
) -> str:
	"""Accept an application from a signed-in family without granting Student access."""
	data = dict(
		applicant_name=applicant_name,
		date_of_birth=date_of_birth,
		requested_class=requested_class,
		guardian_name=guardian_name,
		phone=phone,
		contact_email=contact_email,
	)
	_require(all(v.strip() and len(v) <= 140 for v in data.values()), "Fill in all fields.")
	return _insert("School Application", data)


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=12, seconds=60, user_based=True)
def preorder(student: str, item_code: str, quantity: int) -> str:
	"""Request a uniform for one authorized child."""
	child = guardian_student(student)
	from school.campus.uniforms import eligible

	item = frappe.get_doc("Item", item_code)
	year = frappe.get_doc("Academic Year", child.academic_year)
	from frappe.utils import get_datetime, now_datetime

	_require(
		year.preorder_open
		and not year.closed_on
		and (not year.preorder_opens_on or get_datetime(year.preorder_opens_on) <= now_datetime())
		and eligible(item, child)
		and quantity > 0,
		"This preorder is not available.",
	)
	return _insert("Uniform Request", dict(student=student, item_code=item_code, quantity=quantity))


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=12, seconds=60, user_based=True)
def answer(student: str, homework: str, answer: str) -> str:
	"""Submit a child's answer to a published assignment."""
	child = guardian_student(student)
	task = frappe.get_doc("School Homework", homework)
	_require(
		task.docstatus == 1
		and task.section == child.section
		and getdate(task.due_date) >= getdate()
		and 0 < len(answer.strip()) <= 8000,
		"Check the assignment and answer.",
	)
	return _insert("Homework Submission", dict(student=student, homework=homework, answer=answer))


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=100, seconds=60, user_based=True)
def trip_action(
	trip: str, action: str, passenger: str = "", latitude: float | None = None, longitude: float | None = None
) -> str:
	"""Start, update or complete a driver-assigned trip."""
	frappe.has_permission("Bus Trip", ptype="write", throw=True)
	doc = locked("Bus Trip", trip)
	doc.check_permission("write")
	_require(
		doc.driver in drivers() and getdate(doc.trip_date) == getdate(), "Check today's driver assignment."
	)
	if action == "start":
		_require(doc.status == "Scheduled", "Trip already started.")
		doc.status = "Running"
	else:
		_require(doc.status == "Running", "Start this trip first.")
		if action == "finish":
			doc.status = "Completed"
		elif action == "locate":
			if (
				latitude is None
				or longitude is None
				or not (-90 <= latitude <= 90 and -180 <= longitude <= 180)
			):
				raise frappe.ValidationError(frappe._("Check location values."))
			share_position(doc.name, latitude, longitude)
			return doc.status
		elif action == "stop_location":
			clear_position(doc.name)
			return doc.status
		else:
			row = next((r for r in doc.passengers if r.name == passenger), None)
			if row is None or action not in ("Boarded", "Absent", "Dropped"):
				raise frappe.ValidationError(frappe._("Select a passenger and action."))
			row.boarding = action
	doc.save()
	return doc.status


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=30, seconds=60, user_based=True)
def order_customer(request: str) -> str:
	"""Return just the authorized billing customer for the approved request."""
	from school.campus.common import active_student, staff
	from school.fees import _read

	frappe.has_permission("Sales Order", ptype="create", throw=True)
	order = _read("Uniform Request", request)
	_require(staff("Store Manager") and order.decision == "Accepted", "Accept the request before ordering.")
	customer = active_student(order.student).customer
	_require(
		customer and _read("Customer", customer).get("student") == order.student,
		"Check both sides of the student and customer link.",
	)
	return customer


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=60, seconds=60, user_based=True)
def family_trip(student: str) -> dict:
	"""Refresh the current child's status. The caller cannot choose a route or trip."""
	from school.campus.website import active_trips

	child = guardian_student(student)
	trips = active_trips(child.name)
	if not trips:
		return {}
	trip = trips[0]
	return dict(
		boarding=trip.boarding,
		located_at=trip.get("located_at"),
		latitude=trip.get("latitude"),
		longitude=trip.get("longitude"),
	)
