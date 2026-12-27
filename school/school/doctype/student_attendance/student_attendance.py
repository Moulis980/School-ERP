import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate, now_datetime, nowdate


class StudentAttendance(Document):
	# begin: auto-generated types
	# This section is auto-generated from the DocType JSON
	# Do not manually edit this section
	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
	# end: auto-generated types

	def validate(self):
		"""Validate on every save"""
		self.set_marked_by()
		self.validate_student_section()
		self.validate_duplicate()

	def on_submit(self):
		"""Called when document is submitted"""
		self.queue_parent_notification()

	def set_marked_by(self) -> None:
		"""Record who finalized the entry, regardless of client-supplied audit fields."""
		if self.is_new() or self.docstatus == 1 or self.has_value_changed("status"):
			self.marked_by = frappe.session.user
			self.marked_on = now_datetime()
		else:
			previous = self.get_doc_before_save()
			self.marked_by = previous.marked_by
			self.marked_on = previous.marked_on

	def validate_student_section(self):
		"""Ensure student belongs to the section"""
		student = frappe.get_doc("Student", self.student, for_update=True)
		student.check_permission("read")
		if student.status != "Active":
			frappe.throw(_("Cannot mark attendance for inactive student"))
		if student.section != self.section:
			frappe.throw(_("Student does not belong to the selected section"))

	def validate_duplicate(self):
		"""Prevent duplicate attendance for same student/date"""
		if frappe.db.exists("Student Attendance", {"student": self.student, "date": self.date, "name": ["!=", self.name], "docstatus": ["<", 2]}):
			frappe.throw(_("Attendance already marked for this student on this date"))

	@frappe.whitelist()
	def correct_attendance(self, new_status: str, correction_reason: str):
		"""Correct attendance record - cancels current and creates new"""
		if not frappe.has_permission("Student Attendance", "write"):
			frappe.throw(_("Not permitted"), frappe.PermissionError)

		# Cancel current record
		self.cancel()

		# Create new corrected record
		new_attendance = frappe.get_doc({
			"doctype": "Student Attendance",
			"student": self.student,
			"section": self.section,
			"date": self.date,
			"status": new_status,
			"marked_by": frappe.session.user,
			"marked_on": now_datetime(),
			"note": f"Corrected from {self.status}: {correction_reason}",
			"corrected_on": now_datetime(),
			"corrected_by": frappe.session.user,
			"correction_reason": correction_reason
		}).insert(ignore_permissions=False)
		new_attendance.submit()

		return new_attendance.name

	def queue_parent_notification(self):
		"""Queue parent notification for absent students"""
		if self.status == "Absent":
			# Find primary guardians who receive notifications
			guardians = frappe.get_all(
				"Student Guardian",
				filters={"parent": self.student, "is_primary": 1, "receives_notifications": 1},
				pluck="guardian"
			)
			for guardian in guardians:
				guardian_doc = frappe.get_doc("Guardian", guardian)
				if guardian_doc.user:
					frappe.enqueue(
						"school.api.notifications.send_absent_notification",
						queue="short",
						enqueue_after_commit=True,
						student=self.student,
						guardian_user=guardian_doc.user,
						date=self.date
					)


@frappe.whitelist()
def get_attendance_sheet(school_class: str, section: str, date: str):
	"""Get attendance sheet for a class/section/date"""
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
def bulk_mark_attendance(records: list):
	"""Bulk mark attendance for multiple students"""
	if not frappe.has_permission("Student Attendance", "create"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	if not records:
		frappe.throw(_("No attendance records provided"))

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
			"marked_by": frappe.session.user,
			"marked_on": now_datetime()
		}).insert(ignore_permissions=False)
		attendance.submit()
		marked += 1
		if status == "Absent":
			absent_count += 1

	frappe.publish_realtime("attendance_marked", {"section": records[0].get("section"), "date": records[0].get("date")})
	return {"marked_count": marked, "absent_count": absent_count}


@frappe.whitelist()
def get_monthly_register(school_class: str, section: str, month: int, year: int):
	"""Get monthly attendance register for a class/section"""
	if not frappe.has_permission("Student Attendance", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	students = frappe.get_all(
		"Student",
		filters={"school_class": school_class, "section": section, "status": "Active"},
		fields=["name", "admission_no", "student_name", "roll_no"],
		order_by="roll_no asc"
	)

	# Get all attendance for the month
	from frappe.utils import get_first_day, get_last_day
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
def get_attendance_stats(student: str | None = None, school_class: str | None = None, section: str | None = None, from_date: str | None = None, to_date: str | None = None):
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
