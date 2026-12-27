import frappe
from frappe import _
from frappe.model.document import Document


class Section(Document):
	# begin: auto-generated types
	# This section is auto-generated from the DocType JSON
	# Do not manually edit this section
	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)

	# end: auto-generated types

	def validate(self) -> None:
		"""Validate on every save"""
		# Check for duplicate section within the same class
		existing = frappe.db.get_value(
			"Section",
			{"school_class": self.school_class, "section_name": self.section_name, "name": ["!=", self.name]},
			"name",
		)
		if existing:
			frappe.throw(
				_("Section {0} already exists for class {1}").format(self.section_name, self.school_class)
			)

		# Section.class_teacher links to User. Employee IDs are separate.
		if self.class_teacher:
			if not frappe.db.get_value(
				"User", self.class_teacher, "enabled"
			) or "Teacher" not in frappe.get_roles(self.class_teacher):
				frappe.throw(_("Choose an enabled user with the Teacher role."))

			# Check if teacher is already class teacher for another section in the same class
			other_section = frappe.db.get_value(
				"Section",
				{
					"school_class": self.school_class,
					"class_teacher": self.class_teacher,
					"name": ["!=", self.name],
				},
				"name",
			)
			if other_section:
				frappe.throw(_("Teacher is already class teacher for another section in this class"))


@frappe.whitelist()
def get_sections_for_class(school_class: str) -> list:
	"""Get active sections for a class"""
	if not frappe.has_permission("Section", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	return frappe.get_list(
		"Section",
		limit=0,
		filters={"school_class": school_class, "is_active": 1},
		fields=["name", "section_name", "class_teacher", "max_students"],
		order_by="section_name asc",
	)


@frappe.whitelist()
def get_sections_for_teacher(user: str | None = None) -> list:
	"""Get sections where the user is class teacher"""
	if not user:
		user = frappe.session.user

	if not frappe.has_permission("Section", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	return frappe.get_list(
		"Section",
		limit=0,
		filters={"class_teacher": user, "is_active": 1},
		fields=["name", "section_name", "school_class", "max_students"],
		order_by="school_class asc, section_name asc",
	)
