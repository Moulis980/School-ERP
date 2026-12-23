"""Data provider for Daily Attendance Report."""

from collections import Counter

import frappe
from frappe import _

from school.reports.core import (
	STATUSES,
	STATUS_COLOR,
	chart,
	columns,
	get_marks,
	get_students,
	metric,
	percentage,
)


def get_data(filters=None):
	"""Daily Attendance Report - lists submitted attendance records for a date range.

	Retained for backward compatibility.
	"""
	filters = filters or {}

	if not frappe.has_permission("Student Attendance", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	# Resolve the roster first so we can restrict attendance to permitted
	# students and attach student details to every row.
	student_filters = {k: filters.get(k) for k in ("academic_year", "school_class", "section", "student") if filters.get(k)}
	students = get_students(dict(filters, **student_filters), require_active=True)
	student_ids = [s["name"] for s in students]
	roster = {s["name"]: s for s in students}

	start, end, marks = get_marks(student_ids, filters)

	data = []
	status_counts = Counter()
	for m in marks:
		student = roster.get(m["student"], {})
		data.append(dict(
			date=m["date"],
			student=m["student"],
			student_name=student.get("student_name"),
			admission_no=student.get("admission_no"),
			school_class=student.get("school_class"),
			section=m.get("section") or student.get("section"),
			status=m["status"],
			marked_by=m.get("marked_by"),
			marked_on=m.get("marked_on"),
			note=m.get("note"),
			attendance_id=m.get("name"),
		))
		status_counts[m["status"]] += 1

	data.sort(key=lambda r: (str(r["date"]), r["student"]))

	fieldnames = "date student student_name admission_no school_class section status marked_by marked_on note attendance_id"
	result_columns = columns(fieldnames)

	total = len(data)
	pct = percentage(status_counts)
	summary = []
	for s in STATUSES:
		summary.append(metric(s, status_counts.get(s, 0), STATUS_COLOR[s]))
	summary.append(metric("Total Records", total))
	if pct is not None:
		summary.append(metric("Overall Attendance %", round(pct, 2)))

	message = _("Showing {0} submitted attendance record(s) from {1} to {2}").format(total, start, end)

	return dict(
		columns=result_columns,
		data=data,
		summary=summary,
		chart=chart({_(s): status_counts.get(s, 0) for s in STATUSES}, "Records", "donut"),
		message=message,
	)
