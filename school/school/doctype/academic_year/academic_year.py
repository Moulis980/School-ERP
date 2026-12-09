import frappe
from frappe.model.document import Document
from frappe import _
from frappe.utils import getdate, nowdate


class AcademicYear(Document):
	# begin: auto-generated types
	# This section is auto-generated from the DocType JSON
	# Do not manually edit this section
	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
	# end: auto-generated types

	def validate(self):
		"""Validate on every save"""
		self.validate_dates()
		self.validate_overlap()
		self.validate_current_year()

	def validate_dates(self):
		if self.year_start_date and self.year_end_date:
			if getdate(self.year_start_date) >= getdate(self.year_end_date):
				frappe.throw(_("Year End Date must be after Year Start Date"))

			for term in self.terms:
				if term.start_date and term.end_date:
					if getdate(term.start_date) >= getdate(term.end_date):
						frappe.throw(_("Term End Date must be after Start Date for {0}").format(term.term_name))

					if getdate(term.start_date) < getdate(self.year_start_date) or getdate(term.end_date) > getdate(self.year_end_date):
						frappe.throw(_("Term dates must be within the academic year range for {0}").format(term.term_name))

	def validate_overlap(self):
		"""Check for overlapping academic years"""
		if self.year_start_date and self.year_end_date:
			filters = {
				"year_start_date": ["<=", self.year_end_date],
				"year_end_date": [">=", self.year_start_date],
				"name": ["!=", self.name]
			}
			overlapping = frappe.get_all("Academic Year", filters=filters, fields=["name", "year_name"], limit=1)
			if overlapping:
				frappe.throw(_("Academic Year dates overlap with existing year: {0}").format(overlapping[0].year_name))

	def validate_current_year(self):
		if self.is_current:
			existing = frappe.db.get_value("Academic Year", {"is_current": 1, "name": ["!=", self.name]}, "name")
			if existing:
				frappe.throw(_("Only one Academic Year can be current. {0} is already set as current.").format(existing))

	def on_submit(self):
		"""Called when document is submitted"""
		pass

	def on_cancel(self):
		"""Called when document is cancelled"""
		if self.is_current:
			frappe.throw(_("Cannot cancel the current academic year"))

	@frappe.whitelist()
	def set_as_current(self):
		"""Set this academic year as current"""
		if not frappe.has_permission("Academic Year", "write"):
			frappe.throw(_("Not permitted"), frappe.PermissionError)

		frappe.db.set_value("Academic Year", {"is_current": 1}, "is_current", 0)
		self.db_set("is_current", 1)
		frappe.db.commit()
		frappe.msgprint(_("Academic Year {0} set as current").format(self.year_name))

	@frappe.whitelist()
	def close_year(self):
		"""Close the academic year"""
		if not frappe.has_permission("Academic Year", "write"):
			frappe.throw(_("Not permitted"), frappe.PermissionError)

		if not self.is_current:
			frappe.throw(_("Only the current academic year can be closed"))

		self.db_set("is_current", 0)
		self.db_set("closed_on", frappe.utils.now())
		frappe.db.commit()
		frappe.msgprint(_("Academic Year {0} closed").format(self.year_name))


@frappe.whitelist()
def get_current_academic_year():
	"""Get the current academic year"""
	year = frappe.db.get_value("Academic Year", {"is_current": 1}, "name")
	if year:
		return frappe.get_doc("Academic Year", year).as_dict()
	return None


@frappe.whitelist()
def get_terms(academic_year: str):
	"""Get terms for an academic year"""
	if not frappe.has_permission("Academic Year", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	return frappe.get_all(
		"Academic Year Term",
		filters={"parent": academic_year},
		fields=["name", "term_name", "sequence", "start_date", "end_date", "fee_due_date", "dues_generated_on"],
		order_by="sequence asc"
	)