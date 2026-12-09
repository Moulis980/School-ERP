import frappe
from frappe.model.document import Document
from frappe import _


class SchoolClass(Document):
	# begin: auto-generated types
	# This section is auto-generated from the DocType JSON
	# Do not manually edit this section
	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
	# end: auto-generated types

	def validate(self):
		"""Validate on every save"""
		if self.grade_level is not None:
			existing = frappe.db.get_value("School Class", {"grade_level": self.grade_level, "name": ["!=", self.name]}, "name")
			if existing:
				frappe.throw(_("School Class with grade level {0} already exists").format(self.grade_level))


@frappe.whitelist()
def get_classes_for_dropdown():
	"""Get active classes for dropdown selection"""
	return frappe.get_all(
		"School Class",
		filters={"is_active": 1},
		fields=["name", "class_name", "grade_level"],
		order_by="grade_level asc"
	)