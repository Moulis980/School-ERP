"""Requests record demand. ERPNext owns prices, ordering, returns and stock."""

import frappe
from frappe.model.document import Document
from frappe.utils import get_datetime, getdate, now_datetime, nowdate

from school.campus.common import active_student, guardian_student, locked, staff
from school.fees import _read, _require


def eligible(item: Document, student: Document) -> bool:
	"""Require a sellable variant, single SKU or bundle parent."""
	return bool(
		item.custom_school_uniform
		and not item.disabled
		and item.is_sales_item
		and not item.has_variants
		and item.custom_uniform_class in (None, "", student.school_class)
		and item.custom_uniform_gender in (None, "", student.gender)
	)


class StudentUniformSize(Document):
	def validate(self) -> None:
		"""Store measurements independently of the Student record visible to teachers."""
		active_student(self.student)
		_require(
			getdate(self.measured_on) <= getdate()
			and any((self.shirt_size, self.trouser_size, self.shoe_size, self.measurements)),
			"Enter measurements and a valid date.",
		)


class UniformRequest(Document):
	def validate(self) -> None:
		"""Prevent parent approval and scope requests to the student's current class."""
		manager = staff("Store Manager")
		student = active_student(self.student) if manager else guardian_student(self.student)
		if not manager:
			_require(
				self.is_new() and self.decision == "Pending" and not self.remarks,
				"Only store staff can review preorders.",
			)
			self.owner = frappe.session.user
		if self.is_new():
			self.academic_year = student.academic_year
			self.requested_on = nowdate()
			year = frappe.get_doc("Academic Year", student.academic_year)
			_require(
				manager
				or (
					year.preorder_open
					and not year.closed_on
					and (not year.preorder_opens_on or get_datetime(year.preorder_opens_on) <= now_datetime())
				),
				"Preorders are closed.",
			)
		else:
			old = self.get_doc_before_save()
			self.requested_on = old.requested_on
			_require(
				old
				and all(
					self.get(k) == old.get(k) for k in ("student", "item_code", "quantity", "academic_year")
				),
				"Submit a new request to change order details.",
			)
			_require(
				self.decision == old.decision
				or not frappe.db.exists(
					"Sales Order", {"custom_uniform_request": self.name, "docstatus": ["!=", 2]}
				),
				"Cancel the linked order first.",
			)
		item = frappe.get_doc("Item", self.item_code)
		_require(
			eligible(item, student) and self.quantity > 0,
			"Select an available uniform and positive quantity.",
		)


def validate_order(doc: Document, method: str | None = None) -> None:
	"""Bind at most one open Sales Order to a reviewed request."""
	doc.custom_uniform_key = None
	if (
		not doc.is_new()
		and doc.get_doc_before_save()
		and doc.get_doc_before_save().get("custom_uniform_request")
	):
		_require(
			not doc.has_value_changed("custom_uniform_request"), "Cancel the order before switching requests."
		)
	if not doc.get("custom_uniform_request"):
		return
	req = locked("Uniform Request", doc.custom_uniform_request)
	req.check_permission("read")
	student = active_student(req.student)
	_require(
		req.decision == "Accepted"
		and student.customer == doc.customer
		and _read("Customer", doc.customer).get("student") == student.name,
		"Check the accepted request and Student-Customer link.",
	)
	_require(
		len(doc.items) == 1
		and doc.items[0].item_code == req.item_code
		and doc.items[0].qty == req.quantity
		and doc.items[0].uom == frappe.db.get_value("Item", req.item_code, "stock_uom"),
		"Match the requested uniform, stock unit and quantity.",
	)
	doc.custom_uniform_key = req.name


def release_order(doc: Document, method: str | None = None) -> None:
	"""Keep the cancelled order reference but allow a replacement."""
	doc.custom_uniform_key = None
