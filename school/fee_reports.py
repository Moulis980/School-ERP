"""Frappe Script Reports for school billing."""

from collections import Counter

import frappe
from frappe import _
from frappe.utils import get_first_day, getdate, nowdate

from school.fee_ledger import ledger, staff_can_read, transactions
from school.fee_math import money

LINKS = {
	"student": "Student",
	"student_fee": "Student Fee",
	"school_class": "School Class",
	"fee_head": "Fee Head",
	"sales_invoice": "Sales Invoice",
	"payment_entry": "Payment Entry",
	"mode_of_payment": "Mode of Payment",
}
AMOUNTS = {
	"net_amount",
	"balance_amount",
	"allocated_amount",
	"concession_amount",
	"amount",
	"adjustment_amount",
}


def _column(key: str) -> dict:
	col = dict(label=_(key.replace("_", " ").title()), fieldname=key, fieldtype="Data", width=135)
	if key in LINKS:
		col.update(fieldtype="Link", options=LINKS[key], width=175)
	elif key in AMOUNTS:
		col.update(fieldtype="Currency", options="currency")
	elif key.endswith("_date"):
		col.update(fieldtype="Date")
	elif key in ("days_overdue", "instalment_no", "bills"):
		col.update(fieldtype="Int")
	return col


def report(kind: str, filters: dict | None = None) -> tuple:
	"""Use payment posting dates for collections and current balances for receivables."""
	if not staff_can_read():
		frappe.throw(_("Fee reports require accounting access."), frappe.PermissionError)
	f = frappe._dict(filters or {})
	if not f.company or any(isinstance(v, (list, dict, tuple)) for v in f.values()):
		frappe.throw(_("Select one company and use individual filter values."))
	frappe.get_doc("Company", f.company).check_permission("read")
	currency = frappe.db.get_value("Company", f.company, "default_currency")
	fees = ledger(
		{k: f[k] for k in ("company", "academic_year", "school_class", "student", "fee_head") if f.get(k)}
	)
	for row in fees:
		row.student_fee = row.name
		row.age_band = (
			_("Current")
			if not row.days_overdue
			else "1-30"
			if row.days_overdue <= 30
			else "31-60"
			if row.days_overdue <= 60
			else "61-90"
			if row.days_overdue <= 90
			else "91+"
		)
	keys = "student_fee student school_class term fee_head instalment_no due_date net_amount balance_amount status sales_invoice"
	value = "balance_amount"
	group = "school_class"
	if kind in ("daily", "classes"):
		start, end = getdate(f.from_date or get_first_day(nowdate())), getdate(f.to_date or nowdate())
		if start > end:
			frappe.throw(_("From date must precede or equal To date."))
		rows = transactions(fees, start, end)
		value = "allocated_amount"
		keys = "posting_date student student_fee fee_head payment_entry mode_of_payment allocated_amount"
		group = "posting_date"
		if kind == "classes":
			classes = {r.name: r.school_class for r in fees}
			totals = Counter()
			for r in rows:
				totals[classes[r.student_fee]] += money(r.allocated_amount)
			rows = [
				frappe._dict(school_class=k, allocated_amount=float(v), currency=currency)
				for k, v in sorted(totals.items())
			]
			keys = "school_class allocated_amount"
			group = "school_class"
	elif kind == "concessions":
		rows = [r for r in fees if r.concession_amount]
		value = "concession_amount"
		keys = "student_fee student school_class fee_head term amount concession_amount adjustment_amount net_amount"
	else:
		rows = [r for r in fees if r.balance_amount > 0]
		if kind == "defaulters":
			rows = [r for r in rows if r.days_overdue]
			keys += " days_overdue"
		elif kind == "ageing":
			keys += " days_overdue age_band"
			group = "age_band"
		elif f.view == "All":
			rows = fees
	totals = Counter()
	for row in rows:
		totals[str(row[group])] += money(row[value])
	title = _("Net collection") if value == "allocated_amount" else _column(value)["label"]
	summary = [
		dict(label=_("Rows"), value=len(rows), indicator="Blue", datatype="Int"),
		dict(
			label=title,
			value=float(sum(totals.values())),
			indicator="Blue",
			datatype="Currency",
			currency=currency,
		),
	]
	chart = None
	if totals:
		labels = sorted(totals)
		chart = dict(
			type="bar",
			data=dict(labels=labels, datasets=[dict(name=title, values=[float(totals[k]) for k in labels])]),
		)
	cols = [_column(k) for k in keys.split()]
	return cols, [{k: r.get(k) for k in [*keys.split(), "currency"]} for r in rows], None, chart, summary
