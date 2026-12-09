import frappe
from frappe.model.document import Document
from frappe import _


class Guardian(Document):
	# begin: auto-generated types
	# This section is auto-generated from the DocType JSON
	# Do not manually edit this section
	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
	# end: auto-generated types

	def validate(self):
		"""Validate on every save"""
		self.set_full_name()

	def set_full_name(self):
		"""Set full name from first and last name"""
		self.full_name = f"{self.first_name} {self.last_name or ''}".strip()

	@frappe.whitelist()
	def get_linked_students(self):
		"""Get students linked to this guardian"""
		if not frappe.has_permission("Student", "read"):
			frappe.throw(_("Not permitted"), frappe.PermissionError)

		return frappe.get_all(
			"Student Guardian",
			filters={"guardian": self.name},
			fields=["parent as student", "relation", "is_primary", "is_emergency_contact", "receives_notifications"],
			order_by="is_primary desc"
		)