"""Single-day attendance and leave register for sites without Frappe HR."""

import frappe
from frappe.model.document import Document
from frappe.utils import getdate

from school.campus.common import locked
from school.fees import _key, _require


def has_hrms() -> bool:
	"""Use the installed HR app as the source of truth when available."""
	return "hrms" in frappe.get_installed_apps()


class SchoolStaffDay(Document):
	def validate(self) -> None:
		"""Approve full days only, serializing requests against the native Employee."""
		_require(not has_hrms(), "Use Frappe HR Attendance and Leave Application on this site.")
		employee = locked("Employee", self.employee)
		employee.check_permission("read")
		day = getdate(self.work_date)
		_require(
			employee.status == "Active"
			and getdate(employee.date_of_joining) <= day
			and (not employee.relieving_date or day <= getdate(employee.relieving_date)),
			"Select an active employee and a date within employment.",
		)
		_require(day <= getdate() or self.status == "On Leave", "Only leave can be entered in advance.")
		self.day_key = _key(self.employee, str(day))
		self.approved_by = None
		if self.status == "On Leave":
			_require((self.remarks or "").strip(), "Provide a reason for leave.")
			used = frappe.db.get_values(
				"School Staff Day",
				{
					"employee": self.employee,
					"status": "On Leave",
					"docstatus": 1,
					"work_date": ["between", [day.replace(month=1, day=1), day.replace(month=12, day=31)]],
				},
				"name",
				for_update=True,
			)
			_require(
				len(used) < (employee.get("custom_school_leave_days") or 0),
				"Check the employee's annual leave allowance. No days are available.",
			)
		if self.docstatus == 1:
			_require(
				employee.user_id != frappe.session.user, "A different HR manager must approve your entry."
			)
			self.approved_by = frappe.session.user

	def before_cancel(self) -> None:
		"""Release the daily slot for a corrected entry."""
		_require(not has_hrms(), "The pre-HR register is read-only on this site.")
		self.day_key = _key("cancelled", self.name)


def attendance(filters: dict) -> tuple:
	"""Use native Attendance or the school register, never sum both sources."""
	from school.campus.reports import columns

	first, last = getdate(filters.get("from_date")), getdate(filters.get("to_date"))
	_require(first <= last and first.year == last.year, "Choose a date range within one calendar year.")
	native = has_hrms()
	dt, key = ("Attendance", "attendance_date") if native else ("School Staff Day", "work_date")
	frappe.has_permission(dt, ptype="read", throw=True)
	frappe.has_permission("Employee", ptype="read", throw=True)
	query = {"name": filters["employee"]} if filters.get("employee") else {}
	employees = frappe.get_list(
		"Employee",
		filters=query,
		fields=["name", "employee_name", "department"] + ([] if native else ["custom_school_leave_days"]),
		limit=0,
		order_by="employee_name asc",
	)
	totals = {
		e.name: dict(
			employee=e.name,
			employee_name=e.employee_name,
			department=e.department,
			present=0,
			absent=0,
			on_leave=0,
			other=0,
			remaining=e.get("custom_school_leave_days") or 0,
		)
		for e in employees
	}
	if totals:
		start, end = (
			(first, last) if native else (first.replace(month=1, day=1), last.replace(month=12, day=31))
		)
		for row in frappe.get_list(
			dt,
			filters={"docstatus": 1, "employee": ["in", list(totals)], key: ["between", [start, end]]},
			fields=["employee", key, "status"],
			limit=0,
		):
			total = totals[row.employee]
			if not native and row.status == "On Leave":
				total["remaining"] -= 1
			if first <= getdate(row.get(key)) <= last:
				bucket = {"Present": "present", "Absent": "absent", "On Leave": "on_leave"}.get(
					row.status, "other"
				)
				total[bucket] += 1
	schema = dict(
		employee="@Employee",
		employee_name="Data",
		department="@Department",
		present="Int",
		absent="Int",
		on_leave="Int",
		other="Int",
	)
	if not native:
		schema["remaining"] = "Int"
	message = (
		frappe._("Frappe HR attendance. Use Leave Ledger for balances.")
		if native
		else frappe._(
			"Submitted school days. Remaining leave includes approved days for the full calendar year."
		)
	)
	return columns(schema), list(totals.values()), message
