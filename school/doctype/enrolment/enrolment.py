import frappe
from frappe.model.document import Document
from frappe import _


class Enrolment(Document):
	# begin: auto-generated types
	# This section is auto-generated from the DocType JSON
	# Do not manually edit this section
	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
	# end: auto-generated types

	def validate(self):
		"""Validate on every save"""
		# Check for duplicate enrolment for same student/year
		existing = frappe.db.get_value(
			"Enrolment",
			{"student": self.student, "academic_year": self.academic_year, "name": ["!=", self.name]},
			"name"
		)
		if existing:
			frappe.throw(_("Enrolment for student {0} in academic year {1} already exists").format(self.student, self.academic_year))


@frappe.whitelist()
def get_enrolment_history(student: str):
	"""Get enrolment history for a student"""
	if not frappe.has_permission("Enrolment", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	return frappe.get_all(
		"Enrolment",
		filters={"student": student},
		fields=["name", "academic_year", "school_class", "section", "enrolment_date", "outcome", "promoted_to_class", "promoted_to_section"],
		order_by="enrolment_date desc"
	)