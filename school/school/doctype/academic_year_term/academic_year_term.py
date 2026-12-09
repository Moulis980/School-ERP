import frappe
from frappe.model.document import Document
from frappe import _


class AcademicYearTerm(Document):
    def validate(self):
        if self.start_date and self.end_date:
            if frappe.utils.getdate(self.start_date) >= frappe.utils.getdate(self.end_date):
                frappe.throw(_("End Date must be after Start Date"))

            parent = frappe.get_doc("Academic Year", self.parent)
            if parent.year_start_date and parent.year_end_date:
                if (frappe.utils.getdate(self.start_date) < frappe.utils.getdate(parent.year_start_date) or
                        frappe.utils.getdate(self.end_date) > frappe.utils.getdate(parent.year_end_date)):
                    frappe.throw(_("Term dates must be within the academic year range"))