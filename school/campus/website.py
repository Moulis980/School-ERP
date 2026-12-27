"""Project only student-specific information after existing portal authorization."""

import frappe
from frappe.utils import add_days, getdate, nowdate

from school.campus.trips import position
from school.campus.uniforms import eligible


def enrich(context: dict) -> None:
	"""Attach current circulars, timetable, assignments, results and family records."""
	page = context["portal_page"]
	if page == "school_portal":
		return
	audience = "Families" if page == "parent" else "Staff"
	context["circulars"] = frappe.get_all(
		"School Circular",
		filters={
			"docstatus": 1,
			"publish_on": ["<=", nowdate()],
			"expires_on": [">=", nowdate()],
			"audience": ["in", [audience, "Everyone"]],
		},
		fields=["subject", "message", "publish_on"],
		order_by="publish_on desc",
		limit=20,
	)
	if page != "parent":
		for section in context["sections_data"]:
			section["lessons"] = lessons(section["name"])
		return
	for child in context["children_data"]:
		enrich_child(child)


def lessons(section: str) -> list:
	"""Published calendar for a single permitted section."""
	if not section:
		return []
	return frappe.get_all(
		"School Session",
		filters={
			"docstatus": 1,
			"section": section,
			"starts_at": ["between", [nowdate(), add_days(nowdate(), 8)]],
		},
		fields=["subject", "session_type", "room", "starts_at", "ends_at"],
		order_by="starts_at asc",
	)


def enrich_child(child: dict) -> None:
	"""Read narrowly scoped data for an already authorized Student."""
	student = child["name"]
	student_info = frappe.db.get_value(
		"Student", student, ["school_class", "academic_year", "gender", "status"], as_dict=True
	)
	child["library"] = frappe.get_all(
		"Library Loan",
		filters={"student": student, "status": "Issued", "docstatus": 1},
		fields=["library_copy", "due_date", "fine_amount"],
		order_by="due_date asc",
	)
	if child["library"]:
		copies = dict(
			frappe.get_all(
				"Library Copy",
				filters={"name": ["in", [r.library_copy for r in child["library"]]]},
				fields=["name", "book"],
				as_list=True,
			)
		)
		titles = (
			dict(
				frappe.get_all(
					"Library Book",
					filters={"name": ["in", list(copies.values())]},
					fields=["name", "book_title"],
					as_list=True,
				)
			)
			if copies
			else {}
		)
		for row in child["library"]:
			row.book_title = titles.get(copies.get(row.library_copy), "")
	child["uniforms"] = frappe.get_all(
		"Uniform Request",
		filters={"student": student},
		fields=["name", "item_code", "quantity", "decision"],
		limit=15,
	)
	if child["uniforms"]:
		orders = {
			r.custom_uniform_request: r.status
			for r in frappe.get_all(
				"Sales Order",
				filters={
					"custom_uniform_request": ["in", [r.name for r in child["uniforms"]]],
					"docstatus": 1,
				},
				fields=["custom_uniform_request", "status"],
			)
		}
		for r in child["uniforms"]:
			r.order_status = orders.get(r.name, r.decision)
	child["results"] = frappe.get_all(
		"School Result",
		filters={"student": student, "docstatus": 1},
		fields=["exam", "marks", "grade", "percentage", "outcome", "feedback"],
		order_by="creation desc",
		limit=50,
	)
	if child["results"]:
		exams = {
			e.name: e
			for e in frappe.get_all(
				"School Session",
				filters={"name": ["in", [r.exam for r in child["results"]]], "docstatus": 1},
				fields=["name", "subject", "maximum_marks", "starts_at"],
			)
		}
		for r in child["results"]:
			r.details = exams.get(r.exam)
	child["homework"] = []
	child["lessons"] = []
	child["catalogue"] = []
	child["trips"] = []
	child["passes"] = []
	child["meals"] = []
	if student_info.status != "Active":
		return
	if child["section"]:
		child["lessons"] = lessons(child["section"])
		child["homework"] = frappe.get_all(
			"School Homework",
			filters={
				"section": child["section"],
				"docstatus": 1,
				"due_date": [">=", add_days(nowdate(), -14)],
			},
			fields=["name", "subject", "assignment", "instructions", "due_date"],
			order_by="due_date desc",
			limit=30,
		)
		responses = {
			r.homework: r
			for r in frappe.get_all(
				"Homework Submission", filters={"student": student}, fields=["homework", "feedback"]
			)
		}
		for task in child["homework"]:
			task.response = responses.get(task.name)
			task.open = getdate(task.due_date) >= getdate()
	if student_info.academic_year:
		from frappe.utils import get_datetime, now_datetime

		year = frappe.get_doc("Academic Year", student_info.academic_year)
		if (
			year.preorder_open
			and not year.closed_on
			and (not year.preorder_opens_on or get_datetime(year.preorder_opens_on) <= now_datetime())
		):
			items = frappe.get_all(
				"Item",
				filters={"custom_school_uniform": 1, "disabled": 0, "has_variants": 0, "is_sales_item": 1},
				fields=[
					"name",
					"item_name",
					"custom_uniform_class",
					"custom_uniform_gender",
					"custom_school_uniform",
					"is_sales_item",
					"has_variants",
					"disabled",
				],
				order_by="item_name",
			)
			child["catalogue"] = [r for r in items if eligible(r, student_info)]
	allocations = dict(student=student, docstatus=1, start_date=["<=", nowdate()], end_date=[">=", nowdate()])
	child["trips"] = active_trips(student)
	room = frappe.db.get_value("Hostel Allocation", allocations, "room")
	if room:
		hostel = frappe.db.get_value("Hostel Room", room, "hostel")
		child["meals"] = frappe.get_all(
			"Mess Menu",
			filters={"hostel": hostel, "menu_date": nowdate()},
			fields=["breakfast", "lunch", "dinner"],
		)
		child["passes"] = frappe.get_all(
			"Hostel Outpass",
			filters={"docstatus": 1, "student": student, "status": ["in", ["Approved", "Overdue"]]},
			fields=["departure", "expected_return", "status"],
		)


def active_trips(student: str) -> list:
	"""Project today's active seat, passenger status and eligible location only."""
	trips = []
	allocations = dict(student=student, docstatus=1, start_date=["<=", nowdate()], end_date=[">=", nowdate()])
	route = frappe.db.get_value("Transport Allocation", allocations, "bus_route")
	if route:
		for trip in frappe.get_all(
			"Bus Trip",
			filters={"bus_route": route, "trip_date": nowdate(), "status": "Running"},
			fields=["name", "bus_route", "vehicle", "direction"],
		):
			trip.boarding = frappe.db.get_value(
				"School Passenger",
				{"parent": trip.name, "parenttype": "Bus Trip", "student": student},
				"boarding",
			)
			if trip.boarding:
				if trip.boarding in ("Pending", "Boarded") and frappe.db.get_single_value(
					"School Settings", "enable_driver_portal"
				):
					trip.update(position(trip.name))
				trips.append(trip)
	return trips
