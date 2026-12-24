import frappe
from frappe.model.document import Document

from school.stationery.rules import (
	APPROVED,
	lines,
	locked_budget,
	locked_request,
	money,
	open_year,
	require,
	update_budget,
)


class StationeryRequest(Document):
	"""Submitting a request only queues it for review."""

	section: str | None
	kit: str | None
	student_count: int
	department: str | None

	def validate(self) -> None:
		previous = self.get_doc_before_save()
		self.requested_by = previous.owner if previous else frappe.session.user
		self.owner = self.requested_by
		require(self.requested_by == frappe.session.user, "Only the requester can change or submit a draft.")
		self.status = "Draft"
		for field in (
			"approved_by",
			"approved_on",
			"issued_by",
			"issued_on",
			"budget",
			"rejection_reason",
			"material_request",
			"stock_entry",
		):
			self.set(field, None)
		self.approved_amount = self.net_amount = 0
		open_year(self.academic_year, self.expected_date)
		require((self.purpose or "").strip(), "Describe the purpose of the request.")
		if self.request_type == "Class":
			self.department = None
			require(self.section, "Choose a section.")
			section = frappe.get_doc("Section", self.section)
			section.check_permission("read")
			require(section.is_active, "Choose an active section.")
			self.school_class = section.school_class
			if self.kit:
				self.expand_kit()
			else:
				self.student_count = 0
		else:
			require(self.department, "Select the department funding this request.")
			self.section = self.school_class = self.kit = None
			self.student_count = 0
		supplies = lines(self, "qty_requested")
		self.company, self.warehouse = supplies[0].company, supplies[0].warehouse
		if self.department:
			department = frappe.get_doc("Department", self.department)
			department.check_permission("read")
			require(
				department.company == self.company, "Your department and supplies must use the same company."
			)
		for row, supply in zip(self.items, supplies, strict=True):
			row.rate = supply.rate
			row.qty_approved = row.qty_issued = row.qty_returned = 0

	def expand_kit(self) -> None:
		kit = frappe.get_doc("Stationery Kit", self.kit)
		kit.check_permission("read")
		require(
			kit.is_active
			and (kit.school_class, kit.academic_year) == (self.school_class, self.academic_year),
			"Choose an active kit for this class and year.",
		)
		require(
			self.student_count and self.student_count > 0, "Enter the number of students receiving a kit."
		)
		self.set("items", [])
		for row in kit.items:
			self.append(
				"items", {"supply": row.supply, "qty_requested": round(row.qty * self.student_count, 3)}
			)

	def before_submit(self) -> None:
		self.status = "Pending"

	def before_cancel(self) -> None:
		current = locked_request(self.name, (*APPROVED, "Pending", "Rejected"), write=True)
		if current.material_request:
			require(
				frappe.db.get_value("Material Request", current.material_request, "docstatus") in (None, 2),
				"Cancel or delete the linked purchase request before cancelling.",
			)
		if current.status in APPROVED:
			update_budget(locked_budget(current.budget), reserved=-money(current.approved_amount))
		self.status = "Cancelled"
