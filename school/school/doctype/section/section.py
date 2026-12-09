import frappe
from frappe.model.document import Document
from frappe import _


class Section(Document):
	# begin: auto-generated types
	# This section is auto-generated from the DocType JSON
	# Do not manually edit this section
	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
	# end: auto-generated types

	def validate(self):
		"""Validate on every save"""
		# Check for duplicate section within the same class
		existing = frappe.db.get_value(
			"Section",
			{"school_class": self.school_class, "section_name": self.section_name, "name": ["!=", self.name]},
			"name"
		)
		if existing:
			frappe.throw(_("Section {0} already exists for class {1}").format(self.section_name, self.school_class))
		
		# Validate class teacher is an active employee
		if self.class_teacher:
			teacher = frappe.get_doc("Employee", self.class_teacher)
			if teacher.status != "Active":
				frappe.throw(_("Class teacher must be an active employee"))
			
			# Check if teacher is already class teacher for another section in the same class
			other_section = frappe.db.get_value(
				"Section",
				{"school_class": self.school_class, "class_teacher": self.class_teacher, "name": ["!=", self.name]},
				"name"
			)
			if other_section:
				frappe.throw(_("Employee is already class teacher for another section in this class"))


@frappe.whitelist()
def get_sections_for_class(school_class: str):
	"""Get active sections for a class"""
	if not frappe.has_permission("Section", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	return frappe.get_all(
		"Section",
		filters={"school_class": school_class, "is_active": 1},
		fields=["name", "section_name", "class_teacher", "max_students"],
		order_by="section_name asc"
	)


@frappe.whitelist()
def get_sections_for_teacher(user: str = None):
	"""Get sections where the user is class teacher"""
	if not user:
		user = frappe.session.user

	if not frappe.has_permission("Section", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	return frappe.get_all(
		"Section",
		filters={"class_teacher": user, "is_active": 1},
		fields=["name", "section_name", "school_class", "max_students"],
		order_by="school_class, section_name asc"
	)