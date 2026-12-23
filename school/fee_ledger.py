"""Read current invoice balances and only school-linked Payment Entry allocations."""

import frappe
from frappe import _
from frappe.utils import getdate

from school.fee_math import money, state


def ledger(filters: dict | None = None, *, children: list | None = None) -> list:
	"""Limit standard requests by Frappe permissions, family requests by server-resolved IDs."""
	if children is not None and not children:
		return []
	query = {"docstatus": 1, **(filters or {})}
	fetch = frappe.get_list
	if children is not None:
		query = {"docstatus": 1, "student": ["in", children]}
		fetch = frappe.get_all
	fees = fetch(
		"Student Fee",
		filters=query,
		fields=[
			"name",
			"student",
			"school_class",
			"academic_year",
			"term",
			"fee_head",
			"company",
			"currency",
			"instalment_no",
			"due_date",
			"sales_invoice",
			"amount",
			"net_amount",
			"concession_amount",
			"adjustment_amount",
			"late_fee_for",
			"fee_structure",
			"customer",
		],
		order_by="due_date asc, name asc",
		limit=0,
	)
	ids = [f.sales_invoice for f in fees if f.sales_invoice]
	invoices = {}
	if ids:
		invoices = {
			i.name: i
			for i in fetch(
				"Sales Invoice",
				filters={"name": ["in", ids], "docstatus": 1},
				fields=["name", "outstanding_amount", "customer", "company", "currency"],
				limit=0,
			)
		}
	result = []
	for fee in fees:
		invoice = invoices.get(fee.sales_invoice)
		if fee.net_amount and (
			not invoice
			or (invoice.customer, invoice.company, invoice.currency)
			!= (fee.customer, fee.company, fee.currency)
		):
			continue
		fee.balance_amount = float(money(invoice.outstanding_amount if invoice else 0))
		fee.status = state(fee.balance_amount, fee.net_amount, getdate(fee.due_date) < getdate())
		fee.days_overdue = max(0, (getdate() - getdate(fee.due_date)).days) if fee.balance_amount > 0 else 0
		result.append(fee)
	return result


def transactions(
	fees: list, start: str | None = None, end: str | None = None, *, family: bool = False
) -> list:
	"""Read submitted receipts and credit-note payouts allocated to these invoices."""
	lookup = {f.sales_invoice: f for f in fees if f.sales_invoice}
	if not lookup:
		return []
	fetch = frappe.get_all if family else frappe.get_list
	credits = fetch(
		"Sales Invoice",
		filters={"docstatus": 1, "is_return": 1, "return_against": ["in", list(lookup)]},
		fields=["name", "return_against"],
		limit=0,
	)
	for credit in credits:
		lookup[credit.name] = lookup[credit.return_against]
	refs = frappe.get_all(
		"Payment Entry Reference",
		filters={
			"parenttype": "Payment Entry",
			"parentfield": "references",
			"reference_doctype": "Sales Invoice",
			"reference_name": ["in", list(lookup)],
			"docstatus": 1,
		},
		fields=["parent", "reference_name", "allocated_amount"],
		limit=0,
	)
	if not refs:
		return []
	query = {"name": ["in", list({r.parent for r in refs})], "docstatus": 1, "party_type": "Customer"}
	if start and end:
		query["posting_date"] = ["between", [start, end]]
	entries = {
		p.name: p
		for p in fetch(
			"Payment Entry",
			filters=query,
			fields=["name", "posting_date", "mode_of_payment", "payment_type", "company", "party"],
			limit=0,
		)
	}
	output = []
	for ref in refs:
		p = entries.get(ref.parent)
		f = lookup[ref.reference_name]
		if not p or p.party != f.customer or p.company != f.company:
			continue
		value = money(ref.allocated_amount)
		# Payment Entry stores credit-note allocations as negative values.
		if p.payment_type == "Pay":
			value = -abs(value)
		output.append(
			frappe._dict(
				student=f.student,
				student_fee=f.name,
				fee_head=f.fee_head,
				company=f.company,
				currency=f.currency,
				posting_date=p.posting_date,
				mode_of_payment=p.mode_of_payment,
				payment_entry=p.name,
				allocated_amount=float(value),
			)
		)
	return sorted(output, key=lambda r: (str(r.posting_date), r.payment_entry), reverse=True)


def staff_can_read() -> bool:
	"""Require both school and accounting read access."""
	return all(frappe.has_permission(dt, "read") for dt in ("Student Fee", "Sales Invoice", "Payment Entry"))


def company_totals(company: str, day: str) -> tuple:
	"""Calculate school-only totals for a single company and posting date."""
	if not staff_can_read():
		frappe.throw(_("Accounting read permissions required."), frappe.PermissionError)
	fees = ledger({"company": company})
	entries = transactions(fees, day, day)
	incoming = sum((money(r.allocated_amount) for r in entries if r.allocated_amount > 0), money(0))
	outgoing = sum((-money(r.allocated_amount) for r in entries if r.allocated_amount < 0), money(0))
	return incoming, outgoing, sum((money(f.balance_amount) for f in fees), money(0))


def family_summary(child_ids: list) -> dict:
	"""Return a limited projection for the portal controller's authorized child IDs."""
	from collections import defaultdict

	result = defaultdict(list)
	fees = ledger(children=child_ids)
	payments = defaultdict(list)
	for r in transactions(fees, family=True):
		payments[r.student_fee].append(
			{"date": r.posting_date, "receipt": r.payment_entry, "amount": f"{r.allocated_amount:,.2f}"}
		)
	for fee in fees:
		result[fee.student].append(
			dict(
				head=fee.fee_head,
				term=fee.term,
				number=fee.instalment_no,
				late=bool(fee.late_fee_for),
				due=fee.due_date,
				currency=fee.currency,
				billed=f"{fee.net_amount:,.2f}",
				balance=f"{fee.balance_amount:,.2f}",
				status=fee.status,
				receipts=payments[fee.name],
			)
		)
	return result
