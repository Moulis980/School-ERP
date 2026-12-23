"""Data provider for Student Attendance Summary."""

from collections import Counter, defaultdict

import frappe
from frappe import _

from school.reports.core import (
	STATUSES,
	STATUS_COLOR,
	aggregate_by_student,
	chart,
	columns,
	get_marks,
	get_students,
	metric,
	percentage,
)


def get_data(filters=None):
	"""Student Attendance Summary - per-student attendance statistics.

	Retained for backward compatibility. Includes every active student in the
	roster (students without attendance show zeroes).
	"""
	filters = filters or {}

	if not frappe.has_permission("Student Attendance", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	students = get_students(dict(filters), require_active=True)
	student_ids = [s["name"] for s in students]
	start, end, marks = get_marks(student_ids, filters)
	aggregate = aggregate_by_student(students, marks)
	data = list(aggregate.values())
	data.sort(key=lambda r: (r["school_class"] or "", r["section"] or "", r["roll_no"] or "", r["student_name"] or ""))

	fieldnames = "student student_name admission_no school_class section total_marked present absent leave late half_day attendance_pct first_date last_date"
	result_columns = columns(fieldnames)

	total_counts = Counter()
	total_marked = 0
	for row in data:
		total_counts["Present"] += row["present"]
		total_counts["Absent"] += row["absent"]
		total_counts["Leave"] += row["leave"]
		total_counts["Late"] += row["late"]
		total_counts["Half Day"] += row["half_day"]
		total_marked += row["total_marked"]

	summary = [
		metric("Total Students", len(data)),
		metric("Total Attendance Records", total_marked),
		metric("Total Present", total_counts.get("Present", 0), STATUS_COLOR["Present"]),
		metric("Total Absent", total_counts.get("Absent", 0), STATUS_COLOR["Absent"]),
		metric("Total Leave", total_counts.get("Leave", 0), STATUS_COLOR["Leave"]),
		metric("Total Late", total_counts.get("Late", 0), STATUS_COLOR["Late"]),
		metric("Total Half Day", total_counts.get("Half Day", 0), STATUS_COLOR["Half Day"]),
	]
	overall_pct = percentage(total_counts)
	if overall_pct is not None:
		summary.append(metric("Overall Attendance %", round(overall_pct, 2)))

	message = _("Per-student attendance summary from {0} to {1}").format(start, end)

	return dict(
		columns=result_columns,
		data=data,
		summary=summary,
		chart=chart({_(s): total_counts.get(s, 0) for s in STATUSES}, "Records", "bar"),
		message=message,
	)
