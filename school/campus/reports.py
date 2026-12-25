"""Campus reports use native list permissions and the current submitted records."""

from collections import Counter

import frappe
from frappe.utils import getdate

from school.fees import _require


def columns(schema: dict) -> list:
	"""Build labelled report metadata."""
	return [
		dict(
			fieldname=k,
			label=frappe._(k.replace("_", " ").title()),
			fieldtype="Link" if typ.startswith("@") else typ,
			options=typ[1:] if typ.startswith("@") else None,
			width=155,
		)
		for k, typ in schema.items()
	]


def occupancy(filters: dict, transport: bool) -> tuple:
	"""List every visible route or room including unoccupied resources."""
	date = getdate(filters.get("on_date"))
	dt, key, master = (
		("Transport Allocation", "bus_route", "School Bus Route")
		if transport
		else ("Hostel Allocation", "room", "Hostel Room")
	)
	frappe.has_permission(dt, ptype="read", throw=True)
	resources = frappe.get_list(
		master, fields=["name", "vehicle"] if transport else ["name", "capacity"], limit=0
	)
	counts = Counter(
		frappe.get_list(
			dt,
			filters={"docstatus": 1, "start_date": ["<=", date], "end_date": [">=", date]},
			pluck=key,
			limit=0,
		)
	)
	vehicles = {r.vehicle for r in resources} if transport else set()
	seats = (
		{
			r.name: r.custom_school_seats
			for r in frappe.get_all(
				"Vehicle", filters={"name": ["in", list(vehicles)]}, fields=["name", "custom_school_seats"]
			)
		}
		if vehicles
		else {}
	)
	rows = []
	for item in resources:
		qty = counts[item.name]
		cap = seats.get(item.vehicle, 0) if transport else item.capacity
		rows.append(
			dict(
				resource=item.name,
				occupied=qty,
				capacity=cap,
				available=cap - qty,
				utilisation=100 * qty / cap if cap else 0,
			)
		)
	return columns(
		dict(resource="@" + master, occupied="Int", capacity="Int", available="Int", utilisation="Percent")
	), rows


def uniform_demand(filters: dict) -> tuple:
	"""Calculate seasonal demand before or after store acceptance."""
	query = {"decision": ["in", ["Accepted", "Pending"]]}
	if filters.get("academic_year"):
		query["academic_year"] = filters["academic_year"]
	totals: dict = {}
	for row in frappe.get_list(
		"Uniform Request",
		filters=query,
		fields=["item_code", "quantity", "decision", "academic_year"],
		limit=0,
	):
		group = totals.setdefault(
			(row.academic_year, row.item_code),
			dict(academic_year=row.academic_year, item_code=row.item_code, pending=0, accepted=0),
		)
		group[row.decision.lower()] += row.quantity
	return columns(
		dict(academic_year="@Academic Year", item_code="@Item", pending="Int", accepted="Int")
	), list(totals.values())


def exams(filters: dict) -> tuple:
	"""Rank published results within each exam, sharing ranks on ties."""
	query = {"docstatus": 1}
	if filters.get("exam"):
		query["exam"] = filters["exam"]
	rows = frappe.get_list(
		"School Result",
		filters=query,
		fields=["exam", "student", "marks", "percentage", "grade", "outcome"],
		order_by="exam asc, marks desc",
		limit=0,
	)
	previous = exam = None
	pos = rank = 0
	for row in rows:
		if row.exam != exam:
			exam, previous, pos = row.exam, None, 0
		pos += 1
		if previous != row.marks:
			rank = pos
		row.rank = rank
		previous = row.marks
	return columns(
		dict(
			exam="@School Session",
			student="@Student",
			marks="Float",
			percentage="Percent",
			rank="Int",
			grade="Data",
			outcome="Data",
		)
	), rows


def overdue_loans(filters: dict) -> tuple:
	"""List open overdue copies with up-to-date fines."""
	from school.campus.rules import overdue

	fields = dict(student="@Student", library_copy="@Library Copy", due_date="Date", fine_amount="Currency")
	query = {"docstatus": 1, "status": "Issued", "due_date": ["<", getdate()]}
	if filters.get("student"):
		query["student"] = filters["student"]
	rows = frappe.get_list(
		"Library Loan", filters=query, fields=[*fields, "daily_rate"], order_by="due_date", limit=0
	)
	for row in rows:
		row.fine_amount = overdue(getdate(row.due_date), getdate(), row.daily_rate)
	return columns(fields), rows


def asset_exceptions(filters: dict) -> tuple:
	"""Report discrepancies needing a repair or Asset Movement."""
	schema = dict(
		asset="@Asset",
		checked_on="Date",
		expected_location="@Location",
		observed_location="@Location",
		condition="Data",
	)
	rows = frappe.get_list(
		"Campus Asset Check",
		filters={"docstatus": 1},
		fields=list(schema),
		limit=0,
		order_by="checked_on desc",
	)
	return columns(schema), [
		r for r in rows if r.condition != "Good" or r.observed_location != r.expected_location
	]


def report_card(filters: dict) -> tuple:
	"""Show only the selected student's published exam results within the term dates."""
	student = filters.get("student")
	_require(
		student and filters.get("from_date") and filters.get("to_date"),
		"Select a student and reporting dates.",
	)
	_require(getdate(filters["from_date"]) <= getdate(filters["to_date"]), "Check the date range.")
	frappe.get_doc("Student", student).check_permission("read")
	from frappe.utils import add_days

	sessions = frappe.get_list(
		"School Session",
		filters={
			"docstatus": 1,
			"session_type": "Exam",
			"starts_at": [">=", filters["from_date"]],
			"ends_at": ["<", add_days(filters["to_date"], 1)],
		},
		fields=["name", "subject", "maximum_marks", "starts_at"],
		limit=0,
	)
	lookup = {r.name: r for r in sessions}
	rows = []
	if lookup:
		rows = frappe.get_list(
			"School Result",
			filters={"student": student, "exam": ["in", list(lookup)], "docstatus": 1},
			fields=["exam", "student", "marks", "percentage", "grade", "outcome", "feedback"],
			order_by="creation asc",
			limit=0,
		)
		for row in rows:
			details = lookup[row.exam]
			row.subject = details.subject
			row.maximum_marks = details.maximum_marks
			row.exam_date = getdate(details.starts_at)
	fields = dict(
		student="@Student",
		exam_date="Date",
		subject="Data",
		marks="Float",
		maximum_marks="Float",
		percentage="Percent",
		grade="Data",
		outcome="Data",
		feedback="Data",
	)
	total = sum(r.maximum_marks for r in rows)
	pct = round(sum(r.marks for r in rows) * 100 / total, 2) if total else 0
	summary = [dict(value=pct, label=frappe._("Overall percentage"), datatype="Percent")] if rows else []
	return columns(fields), rows, None, None, summary
