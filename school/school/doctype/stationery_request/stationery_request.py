from decimal import Decimal

import frappe
from frappe.model.document import Document

from school.stationery.rules import (
	APPROVED,
	locked_budget,
	locked_request,
	money,
	open_year,
	prepare_lines,
	quantity,
	require,
	stock_item,
	update_budget,
)


class StationeryRequest(Document):
	"""Submitting a request only queues it for review."""

	section: str | None
	product_bundle: str | None
	student_count: int
	department: str | None

	def validate(self) -> None:
		previous = self.get_doc_before_save()
		self.requested_by = previous.owner if previous else frappe.session.user
		self.owner = self.requested_by
		self.kit = previous.get("kit") if previous else None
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
			if self.product_bundle:
				self.expand_kit()
			else:
				self.student_count = 0
		else:
			require(self.department, "Select the department funding this request.")
			self.section = self.school_class = self.product_bundle = None
			self.student_count = 0
		prepare_lines(self)
		if self.department:
			department = frappe.get_doc("Department", self.department)
			department.check_permission("read")
			require(
				department.company == self.company, "Your department and supplies must use the same company."
			)

	def expand_kit(self) -> None:
		"""Expand a non-stock Product Bundle into physical request rows per student."""
		bundle = frappe.get_doc("Product Bundle", self.product_bundle)
		bundle.check_permission("select")
		require(
			bundle.get("custom_is_stationery_kit")
			and not bundle.disabled
			and (bundle.custom_school_class, bundle.custom_academic_year)
			== (self.school_class, self.academic_year),
			"Choose an enabled stationery Product Bundle for this class and year.",
		)
		parent = frappe.get_doc("Item", bundle.new_item_code)
		require(
			not parent.disabled and not parent.is_stock_item, "Choose an active, non-stock bundle parent."
		)
		require(
			isinstance(self.student_count, int) and self.student_count > 0, "Enter a positive student count."
		)
		totals: dict[str, Decimal] = {}
		for row in bundle.items:
			item = stock_item(row.item_code)
			require(not row.uom or row.uom == item.stock_uom, "Use the component stock UOM in school kits.")
			qty = quantity(row.qty, item.stock_uom)
			totals[item.name] = totals.get(item.name, Decimal(0)) + qty * self.student_count
		self.set("items", [])
		for item_code, qty in totals.items():
			self.append("items", {"item": item_code, "qty_requested": float(qty)})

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
