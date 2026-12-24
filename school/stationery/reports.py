"""Script reports restricted to visible parents, supplies and warehouses."""

from collections import defaultdict

import frappe
from frappe import _
from frappe.utils import getdate

from school.stationery.overview import catalogue_rows, visible_rules
from school.stationery.rules import STAFF, authorize, money, number, require


def columns(spec: str) -> list[dict]:
	result = []
	for part in spec.split("|"):
		name, label, kind = part.split(":")
		link = kind.startswith("@")
		column = {
			"fieldname": name,
			"label": _(label),
			"fieldtype": "Link" if link else kind,
			"width": 160 if link else 130,
		}
		if link:
			column["options"] = kind[1:]
		result.append(column)
	return result


REQUEST = "name:Request:@Stationery Request|requested_by:Requested by:@User|"
SCOPE = "company:Company:@Company|school_class:Class:@School Class|department:Department:@Department|"
STOCK = "warehouse:Warehouse:@Warehouse|item:Item:@Item|uom:Stock UOM:@UOM|"


def select(filters: dict, *keys: str) -> dict:
	"""Only scalar link filters are accepted from report viewers."""
	result = {}
	for key in keys:
		if value := filters.get(key):
			require(isinstance(value, str), "Choose a single filter value.")
			result[key] = value
	return result


def period(filters: dict, field: str) -> dict:
	require(filters.get("from_date") and filters.get("to_date"), "Choose a date range.")
	start, end = getdate(filters["from_date"]), getdate(filters["to_date"])
	require(start <= end, "Check the report date range.")
	return {field: ["between", [start, end]]}


def summary(rows: list, title: str = "Records") -> list:
	return [{"label": _(title), "value": len(rows), "datatype": "Int", "indicator": "Blue"}]


def pending(filters: dict) -> tuple:
	authorize(STAFF | {"Teacher"}, "Stationery Request")
	rows = frappe.get_list(
		"Stationery Request",
		filters={
			"docstatus": 1,
			"status": "Pending",
			**select(filters, "academic_year", "company", "warehouse"),
		},
		fields=[
			"name",
			"requested_by",
			"company",
			"school_class",
			"department",
			"expected_date",
			"warehouse",
		],
		order_by="expected_date asc",
		limit_page_length=0,
	)
	return (
		columns(REQUEST + "expected_date:Required by:Date|warehouse:Warehouse:@Warehouse|" + SCOPE[:-1]),
		rows,
		None,
		None,
		summary(rows, "Awaiting review"),
	)


def budgets(filters: dict) -> tuple:
	authorize(STAFF, "Stationery Budget")
	rows = frappe.get_list(
		"Stationery Budget",
		filters={"docstatus": 1, **select(filters, "company", "academic_year")},
		fields=[
			"name",
			"academic_year",
			"company",
			"school_class",
			"department",
			"budget_amount",
			"spent_amount",
			"reserved_amount",
			"balance",
		],
		limit_page_length=0,
	)
	fields = (
		"name:Budget:@Stationery Budget|academic_year:Year:@Academic Year|"
		+ SCOPE
		+ "budget_amount:Limit:Currency|reserved_amount:Reserved:Currency|spent_amount:Net spend:Currency|balance:Available:Currency"
	)
	return (
		columns(fields),
		rows,
		_("Amounts use the budget rates saved on each request."),
		None,
		summary(rows, "Budgets"),
	)


def low_stock(filters: dict) -> tuple:
	authorize(STAFF, "Item")
	rows = [r for r in catalogue_rows(select(filters, "company", "warehouse"), stock=True) if r.low]
	fields = (
		STOCK
		+ "on_hand:On hand:Float|available:Available:Float|projected_qty:Projected:Float|material_request_type:Request type:Data|reorder_level:Reorder level:Float|reorder_qty:Order quantity:Float"
	)
	return (
		columns(fields),
		rows,
		_("Local reorder rules use ERPNext projected quantity. Check group rules in ERPNext."),
		None,
		summary(rows, "Low stock lines"),
	)


def _children(parents: dict, doctype: str, fields: list) -> list:
	"""Use only parent names already selected through the session's permissions."""
	if not parents:
		return []
	return frappe.get_all(
		doctype + " Item",
		filters={"parenttype": doctype, "parentfield": "items", "parent": ["in", list(parents)]},
		fields=["parent", *fields],
		order_by="parent, idx",
	)


def consumption(filters: dict, *, departmental: bool = False) -> tuple:
	authorize(STAFF, "Stationery Request")
	criteria = {
		"docstatus": 1,
		"status": ["in", ["Issued", "Partially Returned", "Returned"]],
		**period(filters, "issued_on"),
		**select(filters, "company", "academic_year", "warehouse"),
	}
	if departmental:
		criteria["department"] = ["is", "set"]
	parents = {
		r.name: r
		for r in frappe.get_list(
			"Stationery Request",
			filters=criteria,
			fields=[
				"name",
				"requested_by",
				"company",
				"warehouse",
				"school_class",
				"department",
				"issued_on",
			],
			limit_page_length=0,
		)
	}
	rows = []
	totals: defaultdict[tuple, float] = defaultdict(float)
	for line in _children(
		parents, "Stationery Request", ["item", "uom", "qty_issued", "qty_returned", "rate"]
	):
		if not line.qty_issued:
			continue
		request = parents[line.parent]
		net = number(line.qty_issued) - number(line.qty_returned)
		amount = float(money(net * money(line.rate)))
		rows.append({**request, **line, "net_qty": float(net), "amount": amount})
		totals[request.company, request.department] += amount
	fields = (
		REQUEST
		+ "issued_on:Issued:Datetime|"
		+ SCOPE
		+ STOCK
		+ "qty_issued:Issued:Float|qty_returned:Returned:Float|net_qty:Net units:Float|amount:Net spend:Currency"
	)
	if departmental:
		fields = "company:Company:@Company|department:Department:@Department|amount:Net spend:Currency"
		rows = [{"company": c, "department": d, "amount": round(v, 2)} for (c, d), v in totals.items()]
	return (
		columns(fields),
		rows,
		_("Issues during the period, less returns recorded to date, at budget rates."),
		None,
		summary(rows),
	)


def by_department(filters: dict) -> tuple:
	return consumption(filters, departmental=True)


def purchases(filters: dict) -> tuple:
	authorize(STAFF, "Item")
	authorize(STAFF, "Purchase Receipt")
	pairs = {
		(r.parent, r.warehouse)
		for r in visible_rules(select(filters, "company", "warehouse"), historical=True)
	}
	receipts = {
		r.name: r
		for r in frappe.get_list(
			"Purchase Receipt",
			filters={"docstatus": 1, **period(filters, "posting_date"), **select(filters, "company")},
			fields=["name", "company", "posting_date", "supplier"],
			limit_page_length=0,
		)
	}
	amounts: defaultdict[tuple, float] = defaultdict(float)
	for line in _children(receipts, "Purchase Receipt", ["item_code", "warehouse", "base_net_amount"]):
		if (line.item_code, line.warehouse) in pairs:
			doc = receipts[line.parent]
			amounts[str(doc.posting_date)[:7], doc.company, doc.supplier, line.warehouse] += (
				line.base_net_amount
			)
	rows = [
		{"month": m, "company": c, "supplier": s, "warehouse": w, "amount": round(a, 2)}
		for (m, c, s, w), a in sorted(amounts.items())
	]
	fields = "month:Month:Data|company:Company:@Company|supplier:Supplier:@Supplier|warehouse:Warehouse:@Warehouse|amount:Received value:Currency"
	return (
		columns(fields),
		rows,
		_("Submitted purchase receipts, net of returns, in each company's currency."),
		None,
		summary(rows),
	)
