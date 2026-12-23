"""Data provider for Monthly Attendance Register."""

from collections import Counter, defaultdict
from datetime import timedelta

import frappe
from frappe import _
from frappe.utils import getdate

from school.reports.core import (
	STATUSES,
	STATUS_COLOR,
	STATUS_SHORT,
	chart,
	columns,
	get_marks,
	get_students,
	metric,
	percentage,
)


def get_data(filters=None):
	"""Monthly Attendance Register - matrix view of attendance for a month.

	Retained for backward compatibility. Day columns are generated dynamically
	for every day of the selected month (handles 28/29/30/31 days and leap
	years). Unmarked days are left blank.
	"""
	filters = filters or {}

	if not frappe.has_permission("Student Attendance", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	students = get_students(dict(filters), require_active=True)
	student_ids = [s["name"] for s in students]
	start, end, marks = get_marks(student_ids, filters)

	roster = {s["name"]: s for s in students}

	by_student = defaultdict(list)
	for m in marks:
		by_student[m["student"]].append(m)

	day_labels = []
	d = start
	while d <= end:
		day_labels.append(d.day)
		d = d + timedelta(days=1)

	data = []
	aggregate = Counter()
	for student in students:
		records = by_student.get(student["name"], [])
		counts = Counter(m["status"] for m in records)
		total = sum(counts.values())
		pct = percentage(counts)

		row = dict(
			student=student["name"],
			student_name=student.get("student_name"),
			admission_no=student.get("admission_no"),
			roll_no=student.get("roll_no"),
			school_class=student.get("school_class"),
			section=student.get("section"),
			present=counts.get("Present", 0),
			absent=counts.get("Absent", 0),
			leave=counts.get("Leave", 0),
			late=counts.get("Late", 0),
			half_day=counts.get("Half Day", 0),
			total_days=total,
			attendance_pct=round(pct, 2) if pct is not None else None,
		)
		for day in day_labels:
			status = ""
			for m in records:
				if getdate(m["date"]).day == day:
					status = STATUS_SHORT[m["status"]]
					break
			row["day_%02d" % day] = status
		aggregate.update(counts)
		data.append(row)

	base_fields = "student student_name admission_no roll_no school_class section"
	totals_fields = "present absent leave late half_day total_days attendance_pct"
	day_fields = " ".join("day_%02d" % day for day in day_labels)

	result_columns = columns(base_fields)
	for day in day_labels:
		result_columns.append(dict(
			label=str(day), fieldname="day_%02d" % day, fieldtype="Data",
			width=42, align="center",
		))
	result_columns += columns(totals_fields)

	summary = [
		metric("Total Students", len(students)),
		metric("Total Present", aggregate.get("Present", 0), STATUS_COLOR["Present"]),
		metric("Total Absent", aggregate.get("Absent", 0), STATUS_COLOR["Absent"]),
		metric("Total Leave", aggregate.get("Leave", 0), STATUS_COLOR["Leave"]),
		metric("Total Late", aggregate.get("Late", 0), STATUS_COLOR["Late"]),
		metric("Total Half Day", aggregate.get("Half Day", 0), STATUS_COLOR["Half Day"]),
	]
	if sum(aggregate.values()):
		overall_pct = round(100 * (aggregate.get("Present", 0) + aggregate.get("Late", 0) + aggregate.get("Half Day", 0) / 2) / sum(aggregate.values()), 2)
		summary.append(metric("Overall Attendance %", overall_pct))

	message = _("P Present · A Absent · L Leave · LT Late · HD Half Day · Blank means unmarked")

	return dict(
		columns=result_columns,
		data=data,
		summary=summary,
		chart=chart({_(s): aggregate.get(s, 0) for s in STATUSES}, "Records", "bar"),
		message=message,
	)
