"""Admissions, class activities, examinations, certificates and front office."""

import frappe
from frappe.model.document import Document
from frappe.utils import get_datetime, getdate, now_datetime

from school.campus.common import active_student, guardian_student, locked, staff
from school.campus.rules import grade
from school.fees import _key, _read, _require


def thresholds(raw: str | None) -> list[tuple[float, str]]:
	"""Parse the optional school grade scale."""
	levels = []
	for line in (raw or "").splitlines():
		if line.strip():
			mark, label = line.strip().split(maxsplit=1)
			levels.append((float(mark), label))
	if len({n for n, _ in levels}) != len(levels) or not all(0 <= n <= 100 for n, _ in levels):
		raise ValueError("Invalid thresholds")
	return levels


class SchoolSession(Document):
	room: str

	def validate(self) -> None:
		"""Serialize timetabling and reject conflicting room, class and teacher bookings."""
		_require(get_datetime(self.starts_at) < get_datetime(self.ends_at), "Check session times.")
		_require(
			"Teacher" in frappe.get_roles(self.teacher)
			and frappe.db.get_value("User", self.teacher, "enabled"),
			"Choose an enabled teacher.",
		)
		self.room = self.room.strip()
		_require(self.room, "Enter a room.")
		if self.session_type == "Exam":
			_require(
				self.maximum_marks > 0 and 0 <= self.pass_marks <= self.maximum_marks,
				"Check maximum and pass marks.",
			)
		if self.docstatus == 1:
			frappe.db.get_value("DocType", "School Session", "name", for_update=True)
			for field in ("teacher", "room", "section"):
				clash = frappe.db.get_value(
					"School Session",
					{
						field: self.get(field),
						"docstatus": 1,
						"name": ["!=", self.name],
						"starts_at": ["<", self.ends_at],
						"ends_at": [">", self.starts_at],
					},
					"name",
					for_update=True,
				)
				_require(not clash, "This teacher, room or section has a timetable conflict.")


class SchoolResult(Document):
	def validate(self) -> None:
		"""Use a published exam and calculate marks server-side."""
		exam = _read("School Session", self.exam)
		student = active_student(self.student)
		_require(
			exam.docstatus == 1 and exam.session_type == "Exam" and student.section == exam.section,
			"Choose a submitted exam for the student's section.",
		)
		_require(
			staff("Principal") or exam.teacher == frappe.session.user,
			"Only the assigned teacher can mark this exam.",
		)
		_require(
			self.docstatus != 1 or get_datetime(exam.ends_at) <= now_datetime(),
			"Publish results after the exam.",
		)
		try:
			scale = thresholds(frappe.db.get_single_value("School Settings", "custom_school_grade_scale"))
			self.percentage, self.grade, self.outcome = grade(
				self.marks, exam.maximum_marks, exam.pass_marks, scale
			)
		except ValueError:
			frappe.throw(frappe._("Check marks and grade thresholds in School Settings."))
		self.result_key = _key(self.exam, self.student)

	def before_cancel(self) -> None:
		"""Permit an amended mark sheet."""
		self.result_key = _key("cancelled", self.name)


class SchoolHomework(Document):
	def validate(self) -> None:
		"""Limit class assignments to the section teacher or administration."""
		_require(
			staff("Principal") or _read("Section", self.section).class_teacher == frappe.session.user,
			"Not your section.",
		)
		_require(getdate(self.due_date) >= getdate(), "Select a current or future deadline.")


class HomeworkSubmission(Document):
	def validate(self) -> None:
		"""Accept one response per child and protect educator feedback."""
		educator = staff("Teacher", "Principal")
		student = active_student(self.student) if educator else guardian_student(self.student)
		task = frappe.get_doc("School Homework", self.homework)
		_require(task.docstatus == 1 and task.section == student.section, "Assignment unavailable.")
		if educator:
			task.check_permission("read")
		else:
			_require(
				self.is_new() and not self.feedback and getdate(task.due_date) >= getdate(),
				"Only new responses before the deadline are accepted.",
			)
			self.owner = frappe.session.user
		if not self.is_new():
			_require(
				not any(self.has_value_changed(k) for k in ("student", "homework", "answer")),
				"Only feedback can be changed.",
			)
		self.submission_key = _key(self.homework, self.student)


class SchoolApplication(Document):
	student: str | None

	def validate(self) -> None:
		"""A signed-in applicant cannot approve or enrol themselves."""
		_require(getdate(self.date_of_birth) < getdate(), "Check date of birth.")
		frappe.utils.validate_email_address(self.contact_email, throw=True)
		if not staff("Principal"):
			_require(
				self.is_new() and self.decision == "Pending" and not self.student,
				"Only staff can review applications.",
			)
			self.owner = frappe.session.user
		if not self.is_new():
			linked = frappe.db.get_value("Student", {"custom_school_application": self.name}, "name")
			_require(not linked or self.decision == "Accepted", "This application is already enrolled.")
			self.student = linked
		else:
			self.student = None


def check_application(doc: Document, method: str | None = None) -> None:
	"""Reserve a reviewed application for the standard Student intake form."""
	key = doc.get("custom_school_application")
	if not doc.is_new() and (key or doc.get_doc_before_save().get("custom_school_application")):
		_require(
			not doc.has_value_changed("custom_school_application"), "The admission link cannot be changed."
		)
	if key:
		application = locked("School Application", key)
		application.check_permission("read")
		_require(application.decision == "Accepted", "Approve the admission first.")


def link_application(doc: Document, method: str | None = None) -> None:
	"""Record the admission outcome without creating a second student."""
	if doc.get("custom_school_application"):
		frappe.db.set_value("School Application", doc.custom_school_application, "student", doc.name)


class SchoolCertificate(Document):
	def validate(self) -> None:
		"""Authenticate the signatory and preserve the issued statement."""
		student = _read("Student", self.student)
		self.student_name = student.student_name
		self.admission_number = student.admission_no
		_require(getdate(self.issued_on) <= getdate(), "Check the date of issue.")
		self.issued_by = frappe.session.user


class SchoolVisitor(Document):
	def validate(self) -> None:
		"""Validate actual entrance and departure times for printed passes."""
		_require(
			get_datetime(self.check_in) <= now_datetime()
			and (
				not self.check_out
				or get_datetime(self.check_in) <= get_datetime(self.check_out) <= now_datetime()
			),
			"Check visitor times.",
		)


class CampusAssetCheck(Document):
	def validate(self) -> None:
		"""Snapshot the expected location. Corrections remain ERPNext Asset Movements."""
		asset = _read("Asset", self.asset)
		_require(
			asset.docstatus == 1 and getdate(self.checked_on) <= getdate(), "Check asset submission and date."
		)
		self.expected_location = asset.location


class SchoolCircular(Document):
	def validate(self) -> None:
		"""Only queue published family notices when explicitly requested."""
		_require(getdate(self.publish_on) <= getdate(self.expires_on), "Check publication dates.")
		_require(
			not self.email_guardians
			or (
				self.audience != "Staff" and getdate(self.publish_on) <= getdate() <= getdate(self.expires_on)
			),
			"Email only a currently published family circular.",
		)

	def on_submit(self) -> None:
		"""Enqueue one delivery per opted-in guardian after submission commits."""
		if self.email_guardians:
			frappe.enqueue("school.campus.alerts.send_circular", name=self.name, enqueue_after_commit=True)
