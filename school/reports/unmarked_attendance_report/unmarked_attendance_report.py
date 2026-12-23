"""Data provider for Unmarked Attendance Report."""

from collections import defaultdict
from datetime import timedelta

import frappe
from frappe import _
from frappe.utils import getdate

from school.reports.core import (
	chart,
	columns,
	get_holiday_dates,
	metric,
	validate_date_range,
)


def get_data(filters=None):
	"""Unmarked Attendance Report - sections where attendance is not fully marked.

	Retained for backward compatibility. Identifies completely unmarked and
	partially marked section-days. Completely marked section-days are excluded.
	Inactive sections and students are excluded, as are dates before a
	student's admission date. ERPNext holidays are skipped when a Holiday List
	is configured.
	"""
	filters = filters or {}

	if not frappe.has_permission("Section", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	if not frappe.has_permission("Student", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	start, end = validate_date_range(filters)
	holidays = get_holiday_dates(start, end)

	section_filters = {"is_active": 1}
	if filters.get("school_class"):
		section_filters["school_class"] = filters["school_class"]
	if filters.get("section"):
		section_filters["name"] = filters["section"]

	sections = frappe.get_list(
		"Section",
		fields=["name", "section_name", "school_class", "class_teacher"],
		filters=section_filters,
		order_by="school_class asc, section_name asc",
		limit_page_length=0,
	)

	student_filters = {"status": "Active", "docstatus": ["!=", 2]}
	if filters.get("academic_year"):
		student_filters["academic_year"] = filters["academic_year"]
	if filters.get("school_class"):
		student_filters["school_class"] = filters["school_class"]
	if filters.get("section"):
		student_filters["section"] = filters["section"]

	students = frappe.get_list(
		"Student",
		fields=["name", "section", "admission_date"],
		filters=student_filters,
		limit_page_length=0,
	)

	students_by_section = defaultdict(list)
	for s in students:
		students_by_section[s["section"]].append(s)

	section_by_name = {s["name"]: s for s in sections}

	date_condition = {"docstatus": 1, "date": ["between", [start, end]]}
	if filters.get("section"):
		date_condition["section"] = filters["section"]

	marks = frappe.get_list(
		"Student Attendance",
		fields=["student", "section", "date"],
		filters=date_condition,
		limit_page_length=0,
	)

	marked_by_section_date = defaultdict(set)
	for m in marks:
		marked_by_section_date[(m["section"], getdate(m["date"]))].add(m["student"])

	data = []
	pending_by_section = defaultdict(int)
	unmarked_section_days = 0
	partial_section_days = 0

	section_list = [s["name"] for s in sections]
	offset = 0
	while (start + timedelta(days=offset)) <= end:
		day = start + timedelta(days=offset)
		offset += 1
		if day in holidays:
			continue
		day_iso = day.isoformat()
		for section_name in section_list:
			section = section_by_name.get(section_name)
			if not section:
				continue
			eligible = [
				s for s in students_by_section.get(section_name, [])
				if not s["admission_date"] or getdate(s["admission_date"]) <= day
			]
			if not eligible:
				continue
			expected = len(eligible)
			marked = len(marked_by_section_date.get((section_name, day), set()))
			missing = expected - marked
			if missing <= 0:
				continue
			status = _("Unmarked") if missing == expected else _("Partial")
			data.append(dict(
				date=day_iso,
				school_class=section["school_class"],
				section=section_name,
				class_teacher=section["class_teacher"],
				expected=expected,
				marked=marked,
				missing=missing,
				status=status,
			))
			pending_by_section[section_name] += missing
			if status == "Unmarked":
				unmarked_section_days += 1
			else:
				partial_section_days += 1

	fieldnames = "date school_class section class_teacher expected marked missing status"
	result_columns = columns(fieldnames)

	total_pending = sum(pending_by_section.values())
	summary = [
		metric("Total Unmarked Sections", unmarked_section_days, "Red"),
		metric("Partially Marked Sections", partial_section_days, "Orange"),
		metric("Total Pending Attendance", total_pending),
	]

	chart_data = dict(sorted(pending_by_section.items(), key=lambda kv: kv[1], reverse=True))
	message = _("Section-days where attendance has not been fully marked from {0} to {1}").format(start, end)

	return dict(
		columns=result_columns,
		data=data,
		summary=summary,
		chart=chart(chart_data, "Pending Attendance", "bar"),
		message=message,
	)
