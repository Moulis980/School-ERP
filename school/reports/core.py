"""Shared helpers for school attendance and enrolment script reports."""

from calendar import monthrange
from collections import Counter, defaultdict
from datetime import date, timedelta

import frappe
from frappe import _
from frappe.utils import getdate, nowdate, get_first_day, get_last_day, flt, add_days

STATUSES = ("Present", "Absent", "Leave", "Late", "Half Day")
STATUS_SHORT = {"Present": "P", "Absent": "A", "Leave": "L", "Late": "LT", "Half Day": "HD"}
STATUS_COLOR = {"Present": "Green", "Absent": "Red", "Leave": "Blue", "Late": "Orange", "Half Day": "Yellow"}

MAX_DAYS = 366

COLUMN_SPECS = {
	"student": dict(label="Student ID", fieldtype="Link", options="Student", width=140),
	"student_name": dict(label="Student Name", fieldtype="Data", width=160),
	"admission_no": dict(label="Admission Number", fieldtype="Data", width=120),
	"gender": dict(label="Gender", fieldtype="Data", width=90),
	"roll_no": dict(label="Roll Number", fieldtype="Data", width=90),
	"academic_year": dict(label="Academic Year", fieldtype="Link", options="Academic Year", width=130),
	"school_class": dict(label="Class", fieldtype="Link", options="School Class", width=120),
	"section": dict(label="Section", fieldtype="Link", options="Section", width=100),
	"admission_date": dict(label="Admission Date", fieldtype="Date", width=120),
	"status": dict(label="Status", fieldtype="Data", width=100),
	"date": dict(label="Date", fieldtype="Date", width=100),
	"marked_by": dict(label="Marked By", fieldtype="Link", options="User", width=130),
	"marked_on": dict(label="Marked On", fieldtype="Datetime", width=150),
	"note": dict(label="Note", fieldtype="Data", width=200),
	"attendance_id": dict(label="Attendance ID", fieldtype="Link", options="Student Attendance", width=130),
	"total_marked": dict(label="Total Marked Days", fieldtype="Int", width=100),
	"present": dict(label="Present", fieldtype="Int", width=80),
	"absent": dict(label="Absent", fieldtype="Int", width=80),
	"leave": dict(label="Leave", fieldtype="Int", width=80),
	"late": dict(label="Late", fieldtype="Int", width=70),
	"half_day": dict(label="Half Day", fieldtype="Int", width=80),
	"attendance_pct": dict(label="Attendance Percentage", fieldtype="Percent", width=130),
	"first_date": dict(label="First Attendance Date", fieldtype="Date", width=120),
	"last_date": dict(label="Last Attendance Date", fieldtype="Date", width=120),
	"threshold": dict(label="Threshold Percentage", fieldtype="Percent", width=120),
	"shortfall": dict(label="Shortfall Percentage", fieldtype="Percent", width=120),
	"class_teacher": dict(label="Class Teacher", fieldtype="Link", options="User", width=130),
	"expected": dict(label="Total Expected Students", fieldtype="Int", width=110),
	"marked": dict(label="Attendance Marked", fieldtype="Int", width=110),
	"missing": dict(label="Attendance Pending", fieldtype="Int", width=110),
	"section_title": dict(label="Section Name", fieldtype="Data", width=140),
}


def metric(label, value, color="Blue"):
	"""Return a Frappe report summary indicator."""
	datatype = "Percent" if "%" in label else "Int"
	return dict(label=_(label), value=value, indicator=color, datatype=datatype)


def percentage(counts):
	"""Weighted attendance percentage over submitted marks.

	Present = 1, Late = 1, Half Day = 0.5, Absent = 0, Leave = 0.
	Returns None when there are no marks (avoids division by zero).
	"""
	total = sum(counts.get(s, 0) for s in STATUSES)
	if not total:
		return None
	return 100 * (counts.get("Present", 0) + counts.get("Late", 0) + counts.get("Half Day", 0) / 2) / total


def chart(counts, title, kind="bar"):
	"""Return a Frappe report chart dict, or None when empty."""
	if not sum(counts.values()):
		return None
	return dict(
		type=kind,
		data=dict(labels=list(counts), datasets=[dict(name=_(title), values=list(counts.values()))]),
	)


def validate_threshold(value):
	"""Validate and return a threshold between 0 and 100."""
	try:
		threshold = flt(value)
	except (ValueError, TypeError):
		frappe.throw(_("Enter a numeric attendance threshold."))
	if not 0 <= threshold <= 100:
		frappe.throw(_("Threshold must be between 0 and 100."))
	return threshold


def validate_date_range(filters):
	"""Resolve inclusive (start, end) dates with sensible defaults."""
	today = getdate(nowdate())
	start = None
	end = None
	try:
		if filters.get("month") or filters.get("year"):
			month = int(filters.get("month") or today.month)
			year = int(filters.get("year") or today.year)
			start = date(year, month, 1)
			end = date(year, month, monthrange(year, month)[1])
		else:
			start = getdate(filters.get("from_date") or today)
			end = getdate(filters.get("to_date") or today)
	except (ValueError, TypeError, OverflowError):
		frappe.throw(_("Enter a valid date or month and year."))
	if not start or not end or end < start:
		frappe.throw(_("Select an ordered date range (from date must be before to date)."))
	if (end - start).days > MAX_DAYS:
		frappe.throw(_("Date range must not exceed 366 days."))
	return start, end


def get_holiday_dates(start, end):
	"""Return holiday dates within range if ERPNext Holiday List is configured.

	Never fails when holiday configuration is absent (task: do not invent DocTypes).
	"""
	if not frappe.db.exists("DocType", "Holiday List"):
		return set()
	try:
		holiday_lists = frappe.get_all("Holiday List", limit_pluck="name", limit_page_length=1)
		if not holiday_lists:
			return set()
		hdays = frappe.get_all(
			"Holiday",
			filters={"parent": holiday_lists[0], "holiday_date": ["between", [start, end]]},
			pluck="holiday_date",
		)
		return {getdate(d) for d in hdays}
	except Exception:
		return set()


def columns(fieldnames):
	"""Build report column definitions from field names."""
	result = []
	for key in fieldnames.split():
		spec = COLUMN_SPECS.get(key, dict(label=key.replace("_", " ").title(), fieldtype="Data", width=120))
		col = dict(label=_(spec["label"]), fieldname=key, fieldtype=spec.get("fieldtype", "Data"), width=spec.get("width", 120))
		if spec.get("options"):
			col.update(fieldtype="Link", options=spec["options"])
		result.append(col)
	return result


def get_students(filters, require_active=True):
	"""Permission-aware roster of students.

	Uses frappe.get_list so Frappe applies the permission query conditions
	from hooks.py (School Administrator sees all; Teacher sees assigned
	sections; Parent sees linked children).
	"""
	if not frappe.has_permission("Student", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	query = {}
	for key in ("academic_year", "school_class", "section"):
		if filters.get(key):
			query[key] = filters[key]
	if filters.get("gender"):
		query["gender"] = filters["gender"]
	if filters.get("student"):
		query["name"] = filters["student"]
	if require_active:
		query["status"] = "Active"
	query["docstatus"] = ["!=", 2]
	fields = [
		"name", "student_name", "admission_no", "gender", "school_class",
		"section", "roll_no", "admission_date", "status",
	]
	return frappe.get_list(
		"Student", fields=fields, filters=query,
		order_by="school_class asc, section asc, roll_no asc, name asc",
		limit_page_length=0,
	)


def get_marks(student_ids, filters):
	"""Return submitted attendance marks for the given students/date range.

	Only docstatus = 1 records are returned. Permission query conditions for
	Student Attendance are applied automatically by frappe.get_list.
	"""
	start, end = validate_date_range(filters)
	conditions = {"docstatus": 1, "date": ["between", [start, end]]}
	if filters.get("section"):
		conditions["section"] = filters["section"]
	if filters.get("status"):
		if filters["status"] not in STATUSES:
			frappe.throw(_("Invalid attendance status."))
		conditions["status"] = filters["status"]
	fields = ["student", "date", "status", "section", "name", "marked_by", "marked_on", "note"]
	marks = []
	for offset in range(0, len(student_ids), 1000):
		conditions["student"] = ["in", student_ids[offset:offset + 1000]]
		marks.extend(
			frappe.get_list(
				"Student Attendance", fields=fields, filters=conditions,
				order_by="date asc, student asc", limit_page_length=0,
			)
		)
	return start, end, marks


def aggregate_by_student(roster, marks):
	"""Aggregate marks into per-student counts and percentage."""
	by_student = defaultdict(list)
	for mark in marks:
		by_student[mark["student"]].append(mark)
	result = {}
	for student in roster:
		records = by_student.get(student["name"], [])
		counts = Counter(m["status"] for m in records)
		pct = percentage(counts)
		total = sum(counts.values())
		result[student["name"]] = dict(
			student=student["name"],
			student_name=student.get("student_name"),
			admission_no=student.get("admission_no"),
			school_class=student.get("school_class"),
			section=student.get("section"),
			roll_no=student.get("roll_no"),
			admission_date=student.get("admission_date"),
			status=student.get("status"),
			gender=student.get("gender"),
			present=counts.get("Present", 0),
			absent=counts.get("Absent", 0),
			leave=counts.get("Leave", 0),
			late=counts.get("Late", 0),
			half_day=counts.get("Half Day", 0),
			total_marked=total,
			attendance_pct=round(pct, 2) if pct is not None else None,
			first_date=records[0]["date"] if records else None,
			last_date=records[-1]["date"] if records else None,
		)
	return result
