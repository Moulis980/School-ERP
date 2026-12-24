"""Staff actions on submitted stationery requests. Frappe handles commit and rollback."""

import json
from decimal import Decimal

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import now_datetime

from school.stationery.rules import (
	APPROVED,
	MANAGERS,
	REVIEWERS,
	STORES,
	authorize,
	budget_key,
	catalogue,
	locked_budget,
	locked_request,
	money,
	open_year,
	quantity,
	require,
	update_budget,
)
from school.stationery.stock import (
	available,
	bin_values,
	draft_purchase,
	pending_purchase,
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
		supply = catalogue(row.supply)
		require(
			(supply.item, supply.warehouse, supply.uom) == (row.item, request.warehouse, row.uom),
			"Item details have changed. Review this request.",
		)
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
			_("Insufficient stock for {0} item(s). Receive the shortage before issuing.").format(len(missing))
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


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=20, seconds=60, user_based=True)
def purchase_shortage(request_no: str) -> str:
	"""Create a single draft purchase requisition for missing approved units."""
	authorize(STORES, "Stationery Request")
	authorize(STORES, "Material Request", "create")
	request = locked_request(request_no, APPROVED)
	require(not pending_purchase(request.material_request), "A purchase request is already open.")
	name = draft_purchase(request, shortages(request), request.expected_date)
	request.db_set("material_request", name, notify=True)
	return name


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=20, seconds=60, user_based=True)
def reorder_supply(supply_name: str) -> str:
	"""Prepare a low-stock draft after an explicit store manager action."""
	authorize(MANAGERS, "Stationery Supply", "write")
	authorize(MANAGERS, "Material Request", "create")
	supply = frappe.get_doc("Stationery Supply", supply_name, for_update=True)
	supply.check_permission("write")
	catalogue(supply.name)
	require(not pending_purchase(supply.last_material_request), "A purchase request is already open.")
	free = available(bin_values(supply.item, supply.warehouse))
	require(
		free <= supply.reorder_level and supply.reorder_qty > 0, "Check available stock and reorder quantity."
	)
	name = draft_purchase(supply, [{"item_code": supply.item, "qty": supply.reorder_qty, "uom": supply.uom}])
	supply.db_set("last_material_request", name, notify=True)
	return name


@frappe.whitelist(methods=["GET"])
@rate_limit(limit=60, seconds=60, user_based=True)
def get_overview() -> dict:
	"""Read the school stationery workspace using the current user's list permissions."""
	from school.stationery.overview import overview
	from school.stationery.rules import STAFF

	authorize(STAFF | {"Teacher"}, "Stationery Request")
	authorize(STAFF | {"Teacher"}, "Stationery Supply")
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
