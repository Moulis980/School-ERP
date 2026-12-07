import frappe
from frappe.model.document import Document
from frappe import _
from frappe.utils import getdate, nowdate, flt


class Student(Document):
	# begin: auto-generated types
	# This section is auto-generated from the DocType JSON
	# Do not manually edit this section
	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
	# end: auto-generated types

	def validate(self):
		"""Validate on every save"""
		self.validate_guardians()
		self.validate_class_section()
		self.set_full_name()
		self.validate_roll_no()

	def after_insert(self):
		"""Set admission_no after insert"""
		if not self.admission_no:
			self.admission_no = self.name
			self.db_set("admission_no", self.name)

	def on_submit(self):
		"""Called when document is submitted"""
		self.create_customer()
		self.create_enrolment()

	def on_cancel(self):
		"""Called when document is cancelled"""
		self.cancel_enrolment()

	def validate_guardians(self):
		primary_count = sum(1 for g in self.guardians if g.is_primary)
		if primary_count > 1:
			frappe.throw(_("Only one primary guardian allowed"))
		if not self.guardians:
			frappe.throw(_("At least one guardian is required"))

	def validate_class_section(self):
		if self.section and self.school_class:
			section = frappe.get_doc("Section", self.section)
			if section.school_class != self.school_class:
				frappe.throw(_("Section does not belong to selected class"))

	def validate_roll_no(self):
		if self.roll_no and self.school_class and self.section:
			existing = frappe.db.get_value(
				"Student",
				{
					"school_class": self.school_class,
					"section": self.section,
					"roll_no": self.roll_no,
					"name": ["!=", self.name],
					"status": "Active"
				},
				"name"
			)
			if existing:
				frappe.throw(_("Roll number {0} already assigned in this class/section").format(self.roll_no))

	def set_full_name(self):
		self.student_name = f"{self.first_name} {self.last_name or ''}".strip()

	def create_customer(self):
		"""Create ERPNext Customer for fee billing"""
		if not frappe.db.exists("Customer", {"student": self.name}):
			customer = frappe.get_doc({
				"doctype": "Customer",
				"customer_name": self.student_name,
				"customer_type": "Individual",
				"customer_group": "Student",
				"territory": "All Territories",
				"student": self.name
			}).insert(ignore_permissions=True)
			frappe.db.set_value("Student", self.name, "customer", customer.name)

	def create_enrolment(self):
		"""Create enrolment record for current academic year"""
		if not frappe.db.exists("Enrolment", {"student": self.name, "academic_year": self.academic_year}):
			frappe.get_doc({
				"doctype": "Enrolment",
				"student": self.name,
				"academic_year": self.academic_year,
				"school_class": self.school_class,
				"section": self.section,
				"enrolment_date": self.admission_date or nowdate(),
				"outcome": "Active"
			}).insert(ignore_permissions=True)

	def cancel_enrolment(self):
		"""Cancel enrolment record"""
		enrolment = frappe.db.get_value("Enrolment", {"student": self.name, "academic_year": self.academic_year}, "name")
		if enrolment:
			doc = frappe.get_doc("Enrolment", enrolment)
			doc.cancel()


@frappe.whitelist()
def get_student_profile(student: str):
	"""Get student profile with all related data"""
	if not frappe.has_permission("Student", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	student_doc = frappe.get_doc("Student", student)
	data = student_doc.as_dict()

	# Add guardians
	data["guardians"] = frappe.get_all(
		"Student Guardian",
		filters={"parent": student},
		fields=["guardian", "relation", "is_primary", "is_emergency_contact", "receives_notifications"]
	)

	# Add enrolment history
	data["enrolments"] = frappe.get_all(
		"Enrolment",
		filters={"student": student},
		fields=["name", "academic_year", "school_class", "section", "enrolment_date", "outcome"],
		order_by="enrolment_date desc"
	)

	return data


@frappe.whitelist()
def get_students_for_class(school_class: str, section: str = None, status: str = "Active"):
	"""Get students for a class/section"""
	if not frappe.has_permission("Student", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	filters = {"school_class": school_class, "status": status}
	if section:
		filters["section"] = section

	return frappe.get_all(
		"Student",
		filters=filters,
		fields=["name", "admission_no", "student_name", "school_class", "section", "roll_no", "gender", "status"],
		order_by="roll_no asc, admission_no asc"
	)


@frappe.whitelist()
def get_student_count_by_class():
	"""Get student count grouped by class/section"""
	if not frappe.has_permission("Student", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	return frappe.db.sql("""
		SELECT school_class, section, COUNT(*) as count
		FROM `tabStudent`
		WHERE status = 'Active'
		GROUP BY school_class, section
		ORDER BY school_class, section
	""", as_dict=True)


def validate_class_section(doc, method=None):
	"""Module-level wrapper for Student.validate_class_section"""
	doc.validate_class_section()


def create_customer(doc, method=None):
	"""Module-level wrapper for Student.create_customer"""
	doc.create_customer()


def create_enrolment(doc, method=None):
	"""Module-level wrapper for Student.create_enrolment"""
	doc.create_enrolment()