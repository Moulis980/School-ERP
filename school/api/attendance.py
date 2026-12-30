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
		filters={"section": section, "date": date, "docstatus": ["<", 2]},
		fields=["student", "status", "note", "name", "docstatus"]
	)

	attendance_map = {a.student: a for a in existing_attendance}

	for student in students:
		att = attendance_map.get(student.name)
		student["attendance_status"] = att.status if att else ""
		student["attendance_note"] = att.note if att else ""
		student["attendance_name"] = att.name if att else ""
		student["attendance_draft"] = bool(att and att.docstatus == 0)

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
			"date": ["between", [start_date, end_date]],
			"docstatus": 1
		},
		fields=["student", "date", "status"]
	)

	# Build attendance matrix
	attendance_map = {}
	for record in attendance_records:
		key = f"{record.student}-{record.date}"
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
			filters["date"] = ["between", [from_date, to_date]]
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


@frappe.whitelist()
def get_class_summaries(date: str, school_class: str = None, section: str = None) -> List[Dict[str, Any]]:
	"""Get class-wise attendance summaries for a date"""
	if not frappe.has_permission("Student Attendance", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	# Get all active classes
	class_filters = {"is_active": 1}
	if school_class:
		class_filters["name"] = school_class
	
	classes = frappe.get_all("School Class", filters=class_filters, fields=["name", "class_name"], order_by="grade_level asc")
	
	summaries = []
	
	for cls in classes:
		# Get sections for this class
		section_filters = {"school_class": cls.name, "is_active": 1}
		if section:
			section_filters["name"] = section
		
		sections = frappe.get_all("Section", filters=section_filters, fields=["name", "section_name"])
		
		for sec in sections:
			# Get students in this section
			students = frappe.get_all(
				"Student",
				filters={"school_class": cls.name, "section": sec.name, "status": "Active"},
				fields=["name"]
			)
			
			total_students = len(students)
			
			# Get attendance for this section/date
			attendance_records = frappe.get_all(
				"Student Attendance",
				filters={"section": sec.name, "date": date, "docstatus": 1},
				fields=["student", "status"]
			)
			
			present = 0
			absent = 0
			leave = 0
			late = 0
			half_day = 0
			
			for att in attendance_records:
				if att.status == "Present":
					present += 1
				elif att.status == "Absent":
					absent += 1
				elif att.status == "Leave":
					leave += 1
				elif att.status == "Late":
					late += 1
				elif att.status == "Half Day":
					half_day += 1
			
			marked = len(attendance_records) > 0
			attendance_percentage = 0
			if total_students > 0:
				attendance_percentage = round((present + late + half_day * 0.5) / total_students * 100, 2)
			
			summaries.append({
				"school_class": cls.class_name,
				"section": sec.section_name,
				"total_students": total_students,
				"present": present,
				"absent": absent,
				"leave": leave,
				"late": late,
				"half_day": half_day,
				"attendance_percentage": attendance_percentage,
				"marked": marked
			})
	
	return summaries


@frappe.whitelist()
def get_student_attendance_report(student: str, from_date: str = None, to_date: str = None) -> Dict[str, Any]:
	"""Get detailed attendance report for a student"""
	if not frappe.has_permission("Student Attendance", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	
	student_doc = frappe.get_doc("Student", student)
	if not student_doc.has_permission("read"):
		frappe.throw(_("Not permitted to view this student's attendance"), frappe.PermissionError)
	
	filters = {"student": student, "docstatus": 1}
	if from_date:
		filters["date"] = [">=", from_date]
	if to_date:
		if "date" in filters:
			filters["date"] = ["between", [from_date, to_date]]
		else:
			filters["date"] = ["<=", to_date]
	
	records = frappe.get_all(
		"Student Attendance",
		filters=filters,
		fields=["name", "date", "status", "note", "marked_by", "marked_on", "corrected_on", "corrected_by", "correction_reason"],
		order_by="date desc"
	)
	
	# Calculate stats
	stats = {"Present": 0, "Absent": 0, "Leave": 0, "Late": 0, "Half Day": 0, "Total": 0}
	for r in records:
		stats[r.status] = stats.get(r.status, 0) + 1
		stats["Total"] += 1
	
	if stats["Total"] > 0:
		stats["attendance_percentage"] = round((stats["Present"] + stats["Late"] + stats["Half Day"] * 0.5) / stats["Total"] * 100, 2)
	else:
		stats["attendance_percentage"] = 0
	
	return {
		"student": student_doc.as_dict(),
		"records": records,
		"stats": stats
	}


@frappe.whitelist()
def get_class_attendance_report(school_class: str, section: str, from_date: str, to_date: str) -> Dict[str, Any]:
	"""Get class-wise attendance report"""
	if not frappe.has_permission("Student Attendance", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	
	# Get students in the class/section
	students = frappe.get_all(
		"Student",
		filters={"school_class": school_class, "section": section, "status": "Active"},
		fields=["name", "admission_no", "student_name", "roll_no"],
		order_by="roll_no asc"
	)
	
	# Get attendance records
	attendance_records = frappe.get_all(
		"Student Attendance",
		filters={
			"section": section,
			"date": ["between", [from_date, to_date]],
			"docstatus": 1
		},
		fields=["student", "date", "status"]
	)
	
	# Build attendance matrix
	attendance_map = {}
	for record in attendance_records:
		key = f"{record.student}-{record.date}"
		attendance_map[key] = record.status
	
	# Calculate per-student stats
	student_stats = {}
	for student in students:
		student_records = [r for r in attendance_records if r.student == student.name]
		present = sum(1 for r in student_records if r.status == "Present")
		absent = sum(1 for r in student_records if r.status == "Absent")
		leave = sum(1 for r in student_records if r.status == "Leave")
		late = sum(1 for r in student_records if r.status == "Late")
		half_day = sum(1 for r in student_records if r.status == "Half Day")
		total = len(student_records)
		
		pct = 0
		if total > 0:
			pct = round((present + late + half_day * 0.5) / total * 100, 2)
		
		student_stats[student.name] = {
			"present": present,
			"absent": absent,
			"leave": leave,
			"late": late,
			"half_day": half_day,
			"total": total,
			"percentage": pct
		}
	
	# Overall class stats
	total_present = sum(s["present"] for s in student_stats.values())
	total_absent = sum(s["absent"] for s in student_stats.values())
	total_leave = sum(s["leave"] for s in student_stats.values())
	total_late = sum(s["late"] for s in student_stats.values())
	total_half_day = sum(s["half_day"] for s in student_stats.values())
	total_all = sum(s["total"] for s in student_stats.values())
	
	class_pct = 0
	if total_all > 0:
		class_pct = round((total_present + total_late + total_half_day * 0.5) / total_all * 100, 2)
	
	return {
		"students": students,
		"attendance": attendance_map,
		"student_stats": student_stats,
		"class_stats": {
			"present": total_present,
			"absent": total_absent,
			"leave": total_leave,
			"late": total_late,
			"half_day": total_half_day,
			"total": total_all,
			"percentage": class_pct
		},
		"from_date": from_date,
		"to_date": to_date
	}


@frappe.whitelist()
def get_low_attendance_students(threshold: float = 75, from_date: str = None, to_date: str = None, school_class: str = None, section: str = None) -> List[Dict[str, Any]]:
	"""Get students with attendance below threshold"""
	if not frappe.has_permission("Student Attendance", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	
	if not from_date:
		from_date = frappe.utils.add_days(frappe.utils.nowdate(), -30)
	if not to_date:
		to_date = frappe.utils.nowdate()
	
	filters = {
		"docstatus": 1,
		"date": ["between", [from_date, to_date]]
	}
	if section:
		filters["section"] = section
	elif school_class:
		sections = frappe.get_all("Section", filters={"school_class": school_class}, pluck="name")
		if sections:
			filters["section"] = ["in", sections]
	
	records = frappe.get_all(
		"Student Attendance",
		filters=filters,
		fields=["student", "status", "section"]
	)
	
	# Group by student
	student_records = {}
	for r in records:
		if r.student not in student_records:
			student_records[r.student] = []
		student_records[r.student].append(r)
	
	low_attendance = []
	for student, recs in student_records.items():
		total = len(recs)
		if total == 0:
			continue
		
		present = sum(1 for r in recs if r.status in ["Present", "Late", "Half Day"])
		percentage = round(present / total * 100, 2)
		
		if percentage < threshold:
			student_doc = frappe.get_doc("Student", student)
			low_attendance.append({
				"student": student,
				"student_name": student_doc.student_name,
				"admission_no": student_doc.admission_no,
				"school_class": student_doc.school_class,
				"section": student_doc.section,
				"roll_no": student_doc.roll_no,
				"total_days": total,
				"present_days": present,
				"percentage": percentage
			})
	
	low_attendance.sort(key=lambda x: x["percentage"])
	return low_attendance


@frappe.whitelist()
def get_unmarked_sections(date: str = None) -> List[Dict[str, Any]]:
	"""Get sections that haven't marked attendance for a date"""
	if not frappe.has_permission("Student Attendance", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	
	if not date:
		date = frappe.utils.nowdate()
	
	sections_without_attendance = frappe.db.sql("""
		SELECT s.name, s.section_name, c.class_name, s.class_teacher
		FROM `tabSection` s
		JOIN `tabSchool Class` c ON c.name = s.school_class
		WHERE s.is_active = 1
		AND NOT EXISTS (
			SELECT 1 FROM `tabStudent Attendance` sa
			WHERE sa.section = s.name AND sa.date = %s AND sa.docstatus = 1
		)
		AND EXISTS (
			SELECT 1 FROM `tabStudent` st
			WHERE st.section = s.name AND st.status = 'Active'
		)
	""", date, as_dict=True)
	
	return sections_without_attendance


@frappe.whitelist()
def export_monthly_register(school_class: str, section: str, month: int, year: int) -> Dict[str, Any]:
	"""Export monthly attendance register to CSV"""
	if not frappe.has_permission("Student Attendance", "export"):
		frappe.throw(_("Not permitted to export attendance"), frappe.PermissionError)
	
	register = get_monthly_register(school_class, section, month, year)
	
	import csv
	import io
	output = io.StringIO()
	
	# Headers
	days_in_month = frappe.utils.get_last_day(f"{year}-{month:02d}-01").day
	headers = ["Roll No", "Admission No", "Student Name"] + [str(d) for d in range(1, days_in_month + 1)] + ["P", "A", "L", "LT", "HD", "Total", "%"]
	writer = csv.writer(output)
	writer.writerow(headers)
	
	for student in register["students"]:
		row = [student.roll_no or "", student.admission_no, student.student_name]
		present = absent = leave = late = half_day = 0
		for day in range(1, days_in_month + 1):
			date_str = f"{year}-{month:02d}-{day:02d}"
			status = register["attendance"].get(f"{student.name}-{date_str}", "")
			row.append(getStatusLabel(status))
			if status == "Present":
				present += 1
			elif status == "Absent":
				absent += 1
			elif status == "Leave":
				leave += 1
			elif status == "Late":
				late += 1
			elif status == "Half Day":
				half_day += 1
		total = present + absent + leave + late + half_day
		pct = round((present + late + half_day * 0.5) / total * 100, 2) if total > 0 else 0
		row.extend([present, absent, leave, late, half_day, total, f"{pct}%"])
		writer.writerow(row)
	
	file_doc = frappe.get_doc({
		"doctype": "File",
		"file_name": f"monthly_register_{school_class}_{section}_{year}_{month:02d}.csv",
		"content": output.getvalue(),
		"is_private": 1
	}).insert(ignore_permissions=True)
	
	return {"file_url": file_doc.file_url}


@frappe.whitelist()
def export_student_attendance(student: str, from_date: str, to_date: str) -> Dict[str, Any]:
	"""Export student attendance report to CSV"""
	if not frappe.has_permission("Student Attendance", "export"):
		frappe.throw(_("Not permitted to export attendance"), frappe.PermissionError)
	
	student_doc = frappe.get_doc("Student", student)
	if not student_doc.has_permission("read"):
		frappe.throw(_("Not permitted to view this student's attendance"), frappe.PermissionError)
	
	report = get_student_attendance_report(student, from_date, to_date)
	
	import csv
	import io
	output = io.StringIO()
	writer = csv.writer(output)
	
	# Student info
	writer.writerow(["Student", report["student"].student_name])
	writer.writerow(["Admission No", report["student"].admission_no])
	writer.writerow(["Class", report["student"].school_class])
	writer.writerow(["Section", report["student"].section])
	writer.writerow(["Roll No", report["student"].roll_no])
	writer.writerow(["Period", f"{from_date} to {to_date}"])
	writer.writerow([])
	
	# Summary
	writer.writerow(["Present", "Absent", "Leave", "Late", "Half Day", "Total", "Percentage"])
	writer.writerow([report["stats"].Present, report["stats"].Absent, report["stats"].Leave, report["stats"].Late, report["stats"]["Half Day"], report["stats"].Total, f"{report['stats'].attendance_percentage}%"])
	writer.writerow([])
	
	# Details
	writer.writerow(["Date", "Status", "Note", "Marked By", "Corrected", "Correction Reason"])
	for record in report["records"]:
		writer.writerow([record.date, record.status, record.note or "", record.marked_by, "Yes" if record.corrected_on else "No", record.correction_reason or ""])
	
	file_doc = frappe.get_doc({
		"doctype": "File",
		"file_name": f"attendance_report_{student}_{from_date}_{to_date}.csv",
		"content": output.getvalue(),
		"is_private": 1
	}).insert(ignore_permissions=True)
	
	return {"file_url": file_doc.file_url}


@frappe.whitelist()
def export_class_attendance(school_class: str, section: str, from_date: str, to_date: str) -> Dict[str, Any]:
	"""Export class attendance report to CSV"""
	if not frappe.has_permission("Student Attendance", "export"):
		frappe.throw(_("Not permitted to export attendance"), frappe.PermissionError)
	
	report = get_class_attendance_report(school_class, section, from_date, to_date)
	
	import csv
	import io
	output = io.StringIO()
	writer = csv.writer(output)
	
	# Class info
	class_doc = frappe.get_doc("School Class", school_class)
	section_doc = frappe.get_doc("Section", section)
	writer.writerow(["Class", class_doc.class_name])
	writer.writerow(["Section", section_doc.section_name])
	writer.writerow(["Period", f"{from_date} to {to_date}"])
	writer.writerow([])
	
	# Class summary
	writer.writerow(["Present", "Absent", "Leave", "Late", "Half Day", "Total", "Percentage"])
	writer.writerow([report["class_stats"].present, report["class_stats"].absent, report["class_stats"].leave, report["class_stats"].late, report["class_stats"].half_day, report["class_stats"].total, f"{report['class_stats'].percentage}%"])
	writer.writerow([])
	
	# Student details
	writer.writerow(["Roll No", "Admission No", "Student Name", "Present", "Absent", "Leave", "Late", "Half Day", "Total", "Percentage"])
	for student in report["students"]:
		stats = report["student_stats"][student.name]
		writer.writerow([student.roll_no or "", student.admission_no, student.student_name, stats.present, stats.absent, stats.leave, stats.late, stats.half_day, stats.total, f"{stats.percentage}%"])
	
	file_doc = frappe.get_doc({
		"doctype": "File",
		"file_name": f"class_attendance_{school_class}_{section}_{from_date}_{to_date}.csv",
		"content": output.getvalue(),
		"is_private": 1
	}).insert(ignore_permissions=True)
	
	return {"file_url": file_doc.file_url}


@frappe.whitelist()
def export_low_attendance(threshold: float = 75, from_date: str = None, to_date: str = None, school_class: str = None, section: str = None) -> Dict[str, Any]:
	"""Export low attendance report to CSV"""
	if not frappe.has_permission("Student Attendance", "export"):
		frappe.throw(_("Not permitted to export attendance"), frappe.PermissionError)
	
	if not from_date:
		from_date = frappe.utils.add_days(frappe.utils.nowdate(), -30)
	if not to_date:
		to_date = frappe.utils.nowdate()
	
	students = get_low_attendance_students(threshold, from_date, to_date, school_class, section)
	
	import csv
	import io
	output = io.StringIO()
	writer = csv.writer(output)
	
	writer.writerow(["Low Attendance Report"])
	writer.writerow(["Threshold", f"{threshold}%"])
	writer.writerow(["Period", f"{from_date} to {to_date}"])
	writer.writerow([])
	
	writer.writerow(["Admission No", "Student Name", "Class", "Section", "Roll No", "Total Days", "Present Days", "Percentage"])
	for stu in students:
		writer.writerow([stu.admission_no, stu.student_name, stu.school_class, stu.section, stu.roll_no or "", stu.total_days, stu.present_days, f"{stu.percentage}%"])
	
	file_doc = frappe.get_doc({
		"doctype": "File",
		"file_name": f"low_attendance_{threshold}_{from_date}_{to_date}.csv",
		"content": output.getvalue(),
		"is_private": 1
	}).insert(ignore_permissions=True)
	
	return {"file_url": file_doc.file_url}


def getStatusLabel(status: str) -> str:
	labels: Dict[str, str] = {
		'Present': 'P',
		'Absent': 'A',
		'Leave': 'L',
		'Late': 'LT',
		'Half Day': 'HD'
	}
	return labels.get(status, '')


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