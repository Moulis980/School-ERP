import frappe
from frappe import _
from frappe.utils import getdate, nowdate, get_first_day, get_last_day
from typing import Dict, Any, List


@frappe.whitelist()
def get_attendance_sheet(school_class: str = None, section: str = None, date: str = None, **kwargs) -> List[Dict[str, Any]]:
	"""Get attendance sheet for a class/section/date"""
	# Handle dict argument from frontend (Frappe passes dict as first arg)
	if isinstance(school_class, dict):
		data = school_class
		school_class = data.get("school_class")
		section = data.get("section")
		date = data.get("date")
	elif school_class is None and isinstance(kwargs.get("data"), dict):
		data = kwargs["data"]
		school_class = data.get("school_class")
		section = data.get("section")
		date = data.get("date")
	
	if not frappe.has_permission("Student Attendance", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	# Get students in the class/section
	students = frappe.get_all(
		"Student",
		filters={"school_class": school_class, "section": section, "status": "Active"},
		fields=["name", "admission_no", "student_name", "roll_no"],
		order_by="roll_no asc"
	)

	# Get existing attendance for the date
	existing_attendance = frappe.get_all(
		"Student Attendance",
		filters={"section": section, "date": date},
		fields=["student", "status", "note", "name"]
	)

	attendance_map = {a.student: a for a in existing_attendance}

	for student in students:
		att = attendance_map.get(student.name)
		student["attendance_status"] = att.status if att else ""
		student["attendance_note"] = att.note if att else ""
		student["attendance_name"] = att.name if att else ""

	return students


@frappe.whitelist()
def bulk_mark_attendance(records: List[Dict[str, Any]]) -> Dict[str, Any]:
	"""Bulk mark attendance for multiple students"""
	if not frappe.has_permission("Student Attendance", "create"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	if not records:
		frappe.throw(_("No attendance records provided"))

	# Validate teacher permission for this section
	section = records[0].get("section")
	if section:
		section_doc = frappe.get_doc("Section", section)
		if section_doc.class_teacher and section_doc.class_teacher != frappe.session.user:
			if "Teacher" in frappe.get_roles() and "School Administrator" not in frappe.get_roles():
				frappe.throw(_("You are not the class teacher for this section"))

	marked = 0
	absent_count = 0

	for record in records:
		student = record.get("student")
		section = record.get("section")
		date = record.get("date")
		status = record.get("status")
		note = record.get("note", "")

		if not all([student, section, date, status]):
			continue

		# Check for existing
		if frappe.db.exists("Student Attendance", {"student": student, "date": date, "docstatus": ["<", 2]}):
			continue

		attendance = frappe.get_doc({
			"doctype": "Student Attendance",
			"student": student,
			"section": section,
			"date": date,
			"status": status,
			"note": note,
			"marked_by": frappe.session.user
		}).insert(ignore_permissions=False)
		attendance.submit()
		marked += 1
		if status == "Absent":
			absent_count += 1

	frappe.publish_realtime("attendance_marked", {"section": section, "date": date})
	return {"marked_count": marked, "absent_count": absent_count}


@frappe.whitelist()
def get_monthly_register(school_class: str, section: str, month: int, year: int) -> Dict[str, Any]:
	"""Get monthly attendance register for a class/section"""
	if not frappe.has_permission("Student Attendance", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	students = frappe.get_all(
		"Student",
		filters={"school_class": school_class, "section": section, "status": "Active"},
		fields=["name", "admission_no", "student_name", "roll_no"],
		order_by="roll_no asc"
	)

	start_date = get_first_day(f"{year}-{month:02d}-01")
	end_date = get_last_day(start_date)

	attendance_records = frappe.get_all(
		"Student Attendance",
		filters={
			"section": section,
			"date": ["between", [start_date, end_date]]
		},
		fields=["student", "date", "status"]
	)

	# Build attendance matrix
	attendance_map = {}
	for record in attendance_records:
		key = (record.student, str(record.date))
		attendance_map[key] = record.status

	return {
		"students": students,
		"attendance": attendance_map,
		"start_date": start_date,
		"end_date": end_date
	}


@frappe.whitelist()
def correct_attendance(attendance_name: str, new_status: str, correction_reason: str) -> Dict[str, Any]:
	"""Correct attendance record"""
	if not frappe.has_permission("Student Attendance", "write"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	attendance = frappe.get_doc("Student Attendance", attendance_name)
	old_status = attendance.status

	# Cancel current record
	attendance.cancel()

	# Create new corrected record
	new_attendance = frappe.get_doc({
		"doctype": "Student Attendance",
		"student": attendance.student,
		"section": attendance.section,
		"date": attendance.date,
		"status": new_status,
		"note": f"Corrected from {old_status}: {correction_reason}",
		"marked_by": frappe.session.user,
		"corrected_on": frappe.utils.now_datetime(),
		"corrected_by": frappe.session.user,
		"correction_reason": correction_reason
	}).insert(ignore_permissions=False)
	new_attendance.submit()

	# Log audit
	log_audit("CORRECT", "Student Attendance", attendance_name,
		before={"status": old_status},
		after={"status": new_status, "reason": correction_reason})

	return {"success": True, "new_attendance": new_attendance.name}


@frappe.whitelist()
def get_attendance_stats(student: str = None, school_class: str = None, section: str = None, from_date: str = None, to_date: str = None) -> Dict[str, Any]:
	"""Get attendance statistics"""
	if not frappe.has_permission("Student Attendance", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	filters = {"docstatus": 1}
	if student:
		filters["student"] = student
	if section:
		filters["section"] = section
	if from_date:
		filters["date"] = [">=", from_date]
	if to_date:
		if "date" in filters:
			filters["date"] = [filters["date"], ["<=", to_date]]
		else:
			filters["date"] = ["<=", to_date]

	records = frappe.get_all(
		"Student Attendance",
		filters=filters,
		fields=["student", "status"]
	)

	stats = {"Present": 0, "Absent": 0, "Leave": 0, "Late": 0, "Half Day": 0, "Total": 0}
	for r in records:
		stats[r.status] = stats.get(r.status, 0) + 1
		stats["Total"] += 1

	if stats["Total"] > 0:
		stats["attendance_percentage"] = round((stats["Present"] + stats["Late"] + stats["Half Day"] * 0.5) / stats["Total"] * 100, 2)
	else:
		stats["attendance_percentage"] = 0

	return stats


def log_audit(action: str, doctype: str, docname: str, before: Dict = None, after: Dict = None):
	"""Log audit trail"""
	frappe.get_doc({
		"doctype": "School Audit Log",
		"action": action,
		"reference_doctype": doctype,
		"reference_name": docname,
		"user": frappe.session.user,
		"before_data": frappe.as_json(before) if before else None,
		"after_data": frappe.as_json(after) if after else None
	}).insert(ignore_permissions=True)