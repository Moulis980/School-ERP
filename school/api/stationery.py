"""Staff actions on submitted stationery requests. Frappe handles commit and rollback."""

import json
from decimal import Decimal

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import now_datetime

from school.stationery.rules import (
	APPROVED,
	REVIEWERS,
	STORES,
	authorize,
	budget_key,
	check_snapshot,
	locked_budget,
	locked_request,
	money,
	open_year,
	quantity,
	require,
	update_budget,
)
from school.stationery.stock import (
	post_stock,
	shortages,
)


def _review(request_no: str):
	authorize(REVIEWERS, "Stationery Request", "write")
	request = locked_request(request_no, ("Pending",), write=True)
	if request.requested_by == frappe.session.user:
		frappe.throw(_("A different user must review this request."), frappe.PermissionError)
	return request


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=30, seconds=60, user_based=True)
def approve_request(request_no: str, approved_items: str) -> str:
	"""Reserve the approved catalogue cost, without posting stock."""
	request = _review(request_no)
	open_year(request.academic_year, request.expected_date)
	try:
		values = json.loads(approved_items)
	except (ValueError, TypeError):
		frappe.throw(_("Invalid approval quantities."))
	require(
		isinstance(values, dict) and set(values) == {row.name for row in request.items},
		"Review every item in the current request.",
	)
	total = Decimal(0)
	partial = False
	for row in request.items:
		check_snapshot(row, request.warehouse)
		qty = quantity(values[row.name], row.uom, zero=True)
		requested = quantity(row.qty_requested, row.uom)
		require(qty <= requested, "Approved quantity cannot exceed requested quantity.")
		partial |= qty < requested
		row.qty_approved = float(qty)
		total += money(qty * money(row.rate))
	require(total > 0, "Approve at least one item of positive value or reject the request.")
	name = frappe.db.get_value(
		"Stationery Budget", {"scope_key": budget_key(request), "docstatus": 1}, for_update=True
	)
	require(name, "Submit a budget for this company, year and class or department first.")
	update_budget(locked_budget(name), reserved=total)
	for row in request.items:
		row.db_set("qty_approved", row.qty_approved)
	request.db_set(
		{
			"status": "Partially Approved" if partial else "Approved",
			"approved_by": frappe.session.user,
			"approved_on": now_datetime(),
			"budget": name,
			"approved_amount": float(total),
		},
		notify=True,
	)
	return request.status


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=30, seconds=60, user_based=True)
def reject_request(request_no: str, reason: str) -> str:
	"""Reject a pending request with a visible reason."""
	request = _review(request_no)
	require(0 < len(reason.strip()) <= 500, "Enter a rejection reason of up to 500 characters.")
	request.db_set(
		{
			"status": "Rejected",
			"approved_by": frappe.session.user,
			"approved_on": now_datetime(),
			"rejection_reason": reason.strip(),
		},
		notify=True,
	)
	return request.status


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=20, seconds=60, user_based=True)
def issue_stock(request_no: str) -> str:
	"""Post the complete approved quantities once, with native Stock Entry permissions."""
	authorize(STORES, "Stationery Request")
	authorize(STORES, "Stock Entry", "create")
	request = locked_request(request_no, APPROVED)
	require(not request.stock_entry, "Stock was already issued.")
	budget = locked_budget(request.budget)
	missing = shortages(request)
	if missing:
		frappe.throw(
			_(
				"Insufficient stock for {0} item(s). Check Stock Projected Qty and open Material Requests before buying."
			).format(len(missing))
		)
	rows = [
		{"item_code": row.item, "uom": row.uom, "qty": row.qty_approved}
		for row in request.items
		if row.qty_approved
	]
	voucher = post_stock(request, rows)
	amount = money(request.approved_amount)
	update_budget(budget, reserved=-amount, spent=amount)
	for row in request.items:
		row.db_set("qty_issued", row.qty_approved)
	request.db_set(
		{
			"status": "Issued",
			"issued_by": frappe.session.user,
			"issued_on": now_datetime(),
			"stock_entry": voucher,
			"net_amount": float(amount),
		},
		notify=True,
	)
	return voucher


@frappe.whitelist(methods=["GET"])
@rate_limit(limit=60, seconds=60, user_based=True)
def get_overview() -> dict:
	"""Read the school stationery workspace using the current user's list permissions."""
	from school.stationery.overview import overview
	from school.stationery.rules import STAFF

	authorize(STAFF | {"Teacher"}, "Stationery Request")
	return overview()


@frappe.whitelist(methods=["GET"])
@rate_limit(limit=60, seconds=60, user_based=True)
def navigation_permissions() -> list[str]:
	"""Return the signed-in user's stationery navigation flags only."""
	from school.stationery.rules import STAFF, has_role

	if not has_role(STAFF | {"Teacher"}) or not frappe.has_permission("Stationery Request", "read"):
		return []
	permissions = ["stationery.view"]
	if frappe.has_permission("Stationery Request", "create"):
		permissions.append("stationery.request")
	if has_role(STORES):
		permissions.append("stationery.manage")
	if has_role(STAFF):
		permissions.append("stationery.staff")
	return permissions


def _eligible(warehouse: str, request: str) -> list[str]:
	"""Restrict returns to outstanding lines, including items retired after issue."""
	from school.stationery.overview import visible_rules
	from school.stationery.rules import STAFF, store_company

	authorize(STAFF | {"Teacher"}, "Stationery Request")
	authorize(STAFF | {"Teacher"}, "Item", "select")
	if request:
		authorize(STORES, "Stationery Return", "create")
		issued = frappe.get_doc("Stationery Request", request)
		issued.check_permission("read")
		require(
			issued.docstatus == 1 and issued.status in ("Issued", "Partially Returned"),
			"Choose an issued request.",
		)
		remaining = [r.item for r in issued.items if r.qty_issued > r.qty_returned]
		return (
			frappe.get_list("Item", filters={"name": ["in", remaining]}, pluck="name", limit_page_length=0)
			if remaining
			else []
		)
	if not warehouse:
		return []
	store_company(warehouse)
	return [r.parent for r in visible_rules({"warehouse": warehouse})]


@frappe.whitelist()
@rate_limit(limit=120, seconds=60, user_based=True)
@frappe.validate_and_sanitize_search_inputs
def item_query(
	doctype: str, txt: str, searchfield: str, start: int, page_len: int, filters: dict | str | None = None
) -> list:
	"""Desk Link search with a fixed Item target and permission-scoped store."""
	require(doctype == "Item", "Choose an Item.")
	args = frappe.parse_json(filters) or {}
	require(
		isinstance(args, dict) and all(isinstance(args.get(k, ""), str) for k in ("warehouse", "request")),
		"Invalid store filters.",
	)
	names = _eligible(args.get("warehouse", ""), args.get("request", ""))
	if not names:
		return []
	items = frappe.get_all(
		"Item", filters={"name": ["in", names]}, fields=["name", "item_name"], order_by="name"
	)
	needle = (txt or "").casefold()
	matches = [
		(i.name, i.item_name)
		for i in items
		if needle in i.name.casefold() or needle in i.item_name.casefold()
	]
	matches.sort(key=lambda pair: pair[0].casefold() != needle)
	start = max(start, 0)
	return matches[start : start + min(max(page_len, 1), 100)]


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=120, seconds=60, user_based=True)
def scan_item(code: str, warehouse: str = "", request: str = "") -> dict:
	"""Resolve only a stock-unit barcode on an eligible native Item."""
	require(0 < len(code.strip()) <= 140, "Enter a barcode.")
	allowed = _eligible(warehouse, request)
	matches = (
		frappe.get_all(
			"Item Barcode",
			filters={
				"parenttype": "Item",
				"parentfield": "barcodes",
				"barcode": code.strip(),
				"parent": ["in", allowed],
			},
			fields=["parent", "uom"],
		)
		if allowed
		else []
	)
	require(len(matches) == 1, "No matching stock barcode for this warehouse or return.")
	barcode = matches[0]
	item = frappe.get_doc("Item", barcode.parent)
	item.check_permission("select")
	require(not barcode.uom or barcode.uom == item.stock_uom, "Scan a barcode for a single stock unit.")
	return {"item": item.name, "uom": item.stock_uom}
