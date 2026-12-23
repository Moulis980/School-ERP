"""Data provider for Low Attendance Report."""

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
	validate_threshold,
)


def get_data(filters=None):
	"""Low Attendance Report - students strictly below the attendance threshold.

	Retained for backward compatibility. Results are sorted ascending by
	attendance percentage. Students without any submitted attendance are
	excluded. Threshold is validated to be between 0 and 100.
	"""
	filters = filters or {}

	if not frappe.has_permission("Student Attendance", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	threshold = validate_threshold(filters.get("attendance_percentage_threshold", 75))

	students = get_students(dict(filters), require_active=True)
	student_ids = [s["name"] for s in students]
	start, end, marks = get_marks(student_ids, filters)
	aggregate = aggregate_by_student(students, marks)

	low_students = []
	for row in aggregate.values():
		total = row["total_marked"]
		if not total:
			continue  # exclude students with no attendance records
		pct = row["attendance_pct"]
		if pct is None or pct >= threshold:
			continue
		low_students.append(dict(
			student=row["student"],
			student_name=row["student_name"],
			admission_no=row["admission_no"],
			school_class=row["school_class"],
			section=row["section"],
			roll_no=row["roll_no"],
			total_marked=total,
			present=row["present"],
			absent=row["absent"],
			leave=row["leave"],
			late=row["late"],
			half_day=row["half_day"],
			attendance_pct=round(pct, 2),
			threshold=threshold,
			shortfall=round(threshold - pct, 2),
		))

	low_students.sort(key=lambda r: r["attendance_pct"])

	fieldnames = "student student_name admission_no school_class section total_marked present absent leave late half_day attendance_pct"
	result_columns = columns(fieldnames)
	result_columns += columns("threshold shortfall")

	summary = [
		metric("Students Below Threshold", len(low_students), "Red"),
		metric("Threshold Percentage", threshold),
	]

	chart_data = {s["student_name"] or s["student"]: s["attendance_pct"] for s in low_students[:10]}
	message = _("Students with attendance below {0}%").format(threshold)

	return dict(
		columns=result_columns,
		data=low_students,
		summary=summary,
		chart=chart(chart_data, "Attendance %", "bar"),
		message=message,
	)
