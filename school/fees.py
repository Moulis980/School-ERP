"""School fee controllers. ERPNext owns all ledger postings."""

import json
from decimal import Decimal
from hashlib import sha256

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_months, cint, getdate, nowdate

from school.fee_math import discount, money, split_amount


def _key(*values: object) -> str:
	return sha256(json.dumps(values).encode()).hexdigest()


def _read(dt: str, name: str) -> Document:
	doc = frappe.get_doc(dt, name)
	doc.check_permission("read")
	return doc


def _require(ok: object, message: str) -> None:
	if not ok:
		frappe.throw(_(message))


def _currency(company: str) -> str:
	currency = frappe.db.get_value("Company", company, "default_currency")
	_require(
		currency and frappe.db.get_value("Currency", currency, "fraction_units") in (100, 100.0, "100"),
		"Select a company with a two-decimal currency.",
	)
	return currency


class FeeHead(Document):
	"""Map a school charge to one ERPNext service item."""

	def validate(self) -> None:
		"""Validate accounting dimensions."""
		self.currency = _currency(self.company)
		item = _read("Item", self.item)
		account = _read("Account", self.income_account)
		center = _read("Cost Center", self.cost_center)
		_require(
			not item.disabled and item.is_sales_item and not item.is_stock_item,
			"Choose an active non-stock sales item.",
		)
		_require(
			account.company == self.company
			and account.root_type == "Income"
			and not account.is_group
			and not account.disabled,
			"Choose an active income ledger for this company.",
		)
		_require(
			center.company == self.company and not center.is_group and not center.disabled,
			"Choose an active cost center for this company.",
		)
		_require(money(self.late_fee_amount) >= 0, "Late fee cannot be negative.")
		if not self.is_new() and self.has_value_changed("company"):
			frappe.throw(_("Company cannot change after setup."))


class FeeStructure(Document):
	"""One charge per company, class, academic year and term."""

	def validate(self) -> None:
		"""Validate the schedule and reserve its unique key."""
		head = _read("Fee Head", self.fee_head)
		_require(head.is_active, "Fee head is disabled.")
		self.company, self.currency = head.company, head.currency
		year = _read("Academic Year", self.academic_year)
		self.term = (self.term or "").strip()
		_require(
			self.term and (not year.terms or self.term in [r.term_name for r in year.terms]),
			"Use an existing academic term.",
		)
		_require(
			1 <= cint(self.interval_months) <= 12
			and 1 <= cint(self.instalments) <= 36
			and money(self.amount) * 100 >= self.instalments,
			"Check amount, instalments (1-36) and interval (1-12 months).",
		)
		self.structure_key = _key(self.academic_year, self.school_class, self.term.casefold(), self.fee_head)

	def before_cancel(self) -> None:
		"""Release the schedule key when cancelled."""
		self.structure_key = _key("cancelled", self.name)


def _schedule(doc: Document) -> tuple[Document, Document, Decimal]:
	plan = _read("Fee Structure", doc.fee_structure)
	student = _read("Student", doc.student)
	_require(
		plan.docstatus == 1 and student.docstatus != 2 and student.status == "Active",
		"Use a submitted structure and active student.",
	)
	_require(
		(student.academic_year, student.school_class) == (plan.academic_year, plan.school_class),
		"Class or academic year does not match.",
	)
	doc.currency = plan.currency
	_require(1 <= cint(doc.instalment_no) <= plan.instalments, "Invalid instalment number.")
	return plan, student, split_amount(plan.amount, plan.instalments, doc.instalment_no)


class Concession(Document):
	"""One authorized discount for a selected instalment."""

	def validate(self) -> None:
		"""Calculate the approved value from the original schedule."""
		base = _schedule(self)[2]
		try:
			self.amount = float(discount(base, self.mode, self.value))
		except ValueError as exc:
			frappe.throw(_(str(exc)))
		self.approved_by = frappe.session.user if self.docstatus == 1 else None


class FeeAdjustment(Document):
	"""Signed adjustment approved before billing."""

	def validate(self) -> None:
		"""Reject empty or excessive reductions."""
		base = _schedule(self)[2]
		_require(money(self.amount) != 0 and base + money(self.amount) >= 0, "Invalid adjustment.")
		self.approved_by = frappe.session.user if self.docstatus == 1 else None


def _approved(doc: Document, dt: str, name: str | None) -> Decimal:
	if not name:
		return money(0)
	auth = _read(dt, name)
	_require(
		auth.docstatus == 1
		and all(auth.get(k) == doc.get(k) for k in ("student", "fee_structure", "instalment_no")),
		"Approval must match this student, schedule and instalment.",
	)
	return money(auth.amount)


class StudentFee(Document):
	"""Bill a single instalment, or a one-time late charge."""

	def validate(self) -> None:
		"""Derive all monetary fields server-side, including on submission."""
		plan, student, amount = _schedule(self)
		if plan.get("custom_school_service"):
			service = plan.custom_school_service
			_require(service in ("Transport","Hostel"),"Unknown school service.")
			frappe.db.get_value("Fee Structure", self.fee_structure,"name",for_update=True)
			_require(frappe.db.get_value(service+" Allocation",{"student":self.student,"fee_structure":self.fee_structure,"docstatus":1},"name",for_update=True),"A submitted service allocation is required.")
		head = _read("Fee Head", plan.fee_head)
		_require(
			student.customer and head.is_active and head.company == plan.company,
			"Check the student Customer link and fee head.",
		)
		self.customer = student.customer
		customer = _read("Customer", self.customer)
		_require(
			not customer.disabled and customer.get("student") == self.student,
			"Check both sides of the Student and Customer link.",
		)
		for field in ("company", "school_class", "academic_year", "term", "fee_head"):
			self.set(field, plan.get(field))
		self.billing_key = _key(
			self.student, self.fee_structure, cint(self.instalment_no), bool(self.late_fee_for)
		)
		self.due_date = add_months(plan.due_date, (self.instalment_no - 1) * plan.interval_months)
		if self.late_fee_for:
			original = _read("Student Fee", self.late_fee_for)
			_require(
				original.docstatus == 1
				and not original.late_fee_for
				and original.sales_invoice
				and (original.student, original.fee_structure, original.instalment_no)
				== (self.student, self.fee_structure, self.instalment_no),
				"Invalid original fee.",
			)
			_require(
				frappe.db.get_single_value("School Settings", "late_fee_enabled")
				and getdate(original.due_date) < getdate()
				and money(frappe.db.get_value("Sales Invoice", original.sales_invoice, "outstanding_amount"))
				> 0
				and not self.concession
				and not self.fee_adjustment,
				"Late charge requires an overdue balance.",
			)
			amount = money(head.late_fee_amount)
			_require(amount > 0, "No late charge configured.")
			self.due_date = nowdate()
		reduction = _approved(self, "Concession", self.concession)
		adjustment = _approved(self, "Fee Adjustment", self.fee_adjustment)
		net = amount - reduction + adjustment
		_require(net >= 0, "Net fee cannot be negative.")
		self.amount, self.concession_amount, self.adjustment_amount, self.net_amount = map(
			float, (amount, reduction, adjustment, net)
		)
		self.sales_invoice = None

	def before_submit(self) -> None:
		"""Post exactly one invoice in the fee transaction unless fully waived."""
		if not self.net_amount:
			return
		head = _read("Fee Head", self.fee_head)
		posting = getdate(self.posting_date)
		_require(
			posting <= getdate() and posting <= getdate(self.due_date),
			"Posting date must be on or before today and the due date.",
		)
		invoice = frappe.get_doc(
			dict(
				doctype="Sales Invoice",
				company=self.company,
				customer=self.customer,
				currency=self.currency,
				conversion_rate=1,
				posting_date=posting,
				set_posting_time=1,
				due_date=self.due_date,
				disable_rounded_total=1,
				ignore_pricing_rule=1,
				remarks=_("School fee {0}").format(self.name),
				items=[
					dict(
						item_code=head.item,
						qty=1,
						rate=self.net_amount,
						income_account=head.income_account,
						cost_center=head.cost_center,
					)
				],
			)
		)
		invoice.insert()
		_require(
			money(invoice.grand_total) == money(self.net_amount)
			and getdate(invoice.due_date) == getdate(self.due_date)
			and invoice.currency == self.currency,
			"Invoice total, currency or due date differs. Review taxes and payment terms.",
		)
		invoice.submit()
		_require(
			money(invoice.grand_total) == money(self.net_amount)
			and invoice.customer == self.customer
			and invoice.company == self.company
			and invoice.currency == self.currency,
			"Posted invoice does not match the school fee.",
		)
		self.sales_invoice = invoice.name

	def before_cancel(self) -> None:
		"""Allow reissue after ERPNext validates cancellation."""
		self.billing_key = _key("cancelled", self.name)

	def on_cancel(self) -> None:
		"""Reverse only an untouched invoice. ERPNext checks downstream links."""
		if self.sales_invoice:
			invoice = _read("Sales Invoice", self.sales_invoice)
			if invoice.docstatus == 1:
				_require(
					money(invoice.outstanding_amount) == money(invoice.grand_total),
					"Reverse payments and credits first.",
				)
				invoice.cancel()


class Refund(Document):
	"""Verify a native credit note and outgoing Payment Entry without posting twice."""

	def validate(self) -> None:
		"""Reject unrelated customers, invoices and unsubmitted transactions."""
		fee = _read("Student Fee", self.student_fee)
		credit = _read("Sales Invoice", self.credit_note)
		payment = _read("Payment Entry", self.payment_entry)
		_require(
			fee.docstatus == 1
			and fee.sales_invoice
			and credit.docstatus == 1
			and credit.is_return
			and credit.return_against == fee.sales_invoice
			and credit.customer == fee.customer
			and credit.company == fee.company,
			"Choose a submitted credit note for this fee invoice.",
		)
		_require(
			payment.docstatus == 1
			and payment.payment_type == "Pay"
			and payment.party_type == "Customer"
			and payment.party == fee.customer
			and payment.company == fee.company,
			"Choose a submitted refund payment for this customer.",
		)
		amount = sum(
			(
				abs(money(r.allocated_amount))
				for r in payment.references
				if r.reference_doctype == "Sales Invoice" and r.reference_name == credit.name
			),
			money(0),
		)
		_require(
			0 < amount <= abs(money(credit.grand_total)), "Payment must be allocated to this credit note."
		)
		self.refund_key = _key(credit.name, payment.name)
		self.refund_amount = float(amount)
		self.currency = fee.currency
		self.verified_by = frappe.session.user if self.docstatus == 1 else None

	def before_cancel(self) -> None:
		"""Release verification only. Reverse postings separately in Accounts."""
		self.refund_key = _key("cancelled", self.name)


class DayClosing(Document):
	"""Daily reconciliation snapshot, not a general ledger lock."""

	def validate(self) -> None:
		"""Compare the receipt register with the amount counted."""
		from school.fee_ledger import company_totals

		self.currency = _currency(self.company)
		_require(getdate(self.closing_date) <= getdate(), "Choose today or an earlier date.")
		self.closing_key = _key(self.company, str(getdate(self.closing_date)))
		received, returned, _outstanding = company_totals(self.company, self.closing_date)
		self.collections = float(received)
		self.refunds = float(returned)
		self.difference = float(money(self.counted_amount) - received + returned)
		self.closed_by = frappe.session.user if self.docstatus == 1 else None
		if self.docstatus == 1:
			_require(not self.difference or (self.notes or "").strip(), "Explain the closing difference.")

	def before_cancel(self) -> None:
		"""Permit a corrected snapshot."""
		self.closing_key = _key("cancelled", self.name)
