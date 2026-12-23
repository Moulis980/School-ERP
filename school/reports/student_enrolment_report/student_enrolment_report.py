"""Data provider for Student Enrolment Report."""

from collections import Counter

import frappe
from frappe import _

from school.reports.core import (
	STATUSES,
	STATUS_COLOR,
	chart,
	columns,
	get_students,
	metric,
)


def get_data(filters=None):
	"""Student Enrolment Report - lists enrolled students with class/section details.

	Retained for backward compatibility. Delegates column/summary/chart
	construction to the shared helpers in :mod:`school.reports.core`.
	"""
	filters = filters or {}

	if not frappe.has_permission("Student", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	# Do not force Active here: the Status filter is optional. When no status
	# filter is supplied every student (Active, Left, Graduated, Transferred)
	# is shown, and the summary reports how many are Active.
	students = get_students(filters, require_active=False)
	if filters.get("status"):
		students = [s for s in students if s.get("status") == filters["status"]]

	data = list(students)

	fieldnames = "student admission_no student_name gender roll_no academic_year school_class section admission_date status"
	result_columns = columns(fieldnames)

	gender_counts = Counter(s.get("gender") or "" for s in students)
	status_counts = Counter(s.get("status") or "" for s in students)

	summary = [
		metric("Total Students", len(students)),
		metric("Male Students", gender_counts.get("Male", 0), STATUS_COLOR.get("Present", "Green")),
		metric("Female Students", gender_counts.get("Female", 0), STATUS_COLOR.get("Leave", "Blue")),
		metric("Active Students", status_counts.get("Active", 0)),
	]

	class_counts = Counter(s.get("school_class") or _("Unassigned") for s in students)
	message = _("Showing {0} student enrolment record(s)").format(len(students))

	return dict(
		columns=result_columns,
		data=data,
		summary=summary,
		chart=chart(class_counts, "Students", "bar"),
		message=message,
	)
