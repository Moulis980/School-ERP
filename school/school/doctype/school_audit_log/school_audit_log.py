import frappe
from frappe.model.document import Document
from frappe import _


class SchoolAuditLog(Document):
	# begin: auto-generated types
	# This section is auto-generated from the DocType JSON
	# Do not manually edit this section
	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
	# end: auto-generated types

	def before_insert(self):
		if not self.timestamp:
			self.timestamp = frappe.utils.now_datetime()