"""Shared catalogue, quantity, budget and access rules for school supplies."""

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from hashlib import sha256
from json import dumps

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate

MANAGERS = frozenset({"School Administrator", "Store Manager"})
REVIEWERS = MANAGERS | {"Principal"}
STORES = MANAGERS | {"Store Keeper"}
STAFF = REVIEWERS | STORES
APPROVED = ("Approved", "Partially Approved")


def require(condition: object, message: str) -> None:
	if not condition:
		frappe.throw(_(message))


def has_role(roles: frozenset[str] | set[str], user: str | None = None) -> bool:
	user = user or frappe.session.user
	return user == "Administrator" or bool(roles.intersection(frappe.get_roles(user)))


def authorize(roles: frozenset[str] | set[str], doctype: str, action: str = "read") -> None:
	if not has_role(roles) or not frappe.has_permission(doctype, action):
		frappe.throw(_("Not permitted to perform this stationery action."), frappe.PermissionError)


def request_query(user: str | None = None) -> str:
	"""Keep teacher lists, searches and reports within the same ownership boundary."""
	user = user or frappe.session.user
	if has_role(STAFF, user):
		return ""
	if not has_role({"Teacher"}, user):
		return "1=0"
	return "`tabStationery Request`.`owner` = " + frappe.db.escape(user)


def request_permission(doc: Document, user: str | None = None, **kwargs: object) -> bool:
	user = user or frappe.session.user
	if has_role(STAFF, user):
		return True
	if has_role({"Teacher"}, user) and (doc.is_new() or doc.owner == user):
		return True
	return False


def number(value: object) -> Decimal:
	try:
		result = Decimal(str(value))
	except (InvalidOperation, ValueError):
		frappe.throw(_("Enter a valid number."))
	require(result.is_finite() and abs(result) < 10**14, "Number outside the supported range.")
	return result


def money(value: object) -> Decimal:
	return number(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def quantity(value: object, uom: str, *, zero: bool = False) -> Decimal:
	q = number(value)
	require(q >= 0 if zero else q > 0, "Check quantities. Negative or empty lines are not allowed.")
	require(q == q.quantize(Decimal("0.001")), "Quantities support up to three decimal places.")
	if frappe.get_cached_value("UOM", uom, "must_be_whole_number"):
		require(q == int(q), "This stock unit requires a whole number.")
	return q


def scope_key(*values: str) -> str:
	"""A single unique database column protects each composite key on concurrent inserts."""
	return sha256(dumps(values).encode()).hexdigest()


def budget_key(doc: Document) -> str:
	require(bool(doc.school_class) != bool(doc.department), "Choose either one class or one department.")
	return scope_key(doc.company, doc.academic_year, doc.school_class or "", doc.department or "")


def open_year(name: str, date: str | None = None) -> None:
	year = frappe.get_doc("Academic Year", name)
	year.check_permission("read")
	require(not year.closed_on, "Choose an open academic year.")
	if date:
		require(
			getdate(year.year_start_date) <= getdate(date) <= getdate(year.year_end_date),
			"The required date must be inside the academic year.",
		)


def store_company(warehouse: str) -> str:
	store = frappe.get_doc("Warehouse", warehouse)
	store.check_permission("select")
	require(
		not store.disabled and not store.is_group and store.company, "Choose an active, non-group warehouse."
	)
	return store.company


def stock_item(name: str) -> Document:
	item = frappe.get_doc("Item", name)
	require(
		item.is_stock_item and not item.disabled and not item.has_variants,
		"Choose an active stock item, not a variant template.",
	)
	require(not item.has_serial_no and not item.has_batch_no, "Serialized and batch items are unsupported.")
	return item


def catalogue(item_code: str, warehouse: str) -> tuple[Document, Decimal]:
	"""Use the rate on the native Item Reorder row for this store."""
	item = stock_item(item_code)
	item.check_permission("select")
	require(item.get("custom_is_stationery"), "Choose an Item marked School Stationery.")
	rates = [
		money(row.get("custom_stationery_budget_rate") or 0)
		for row in item.reorder_levels
		if row.warehouse == warehouse and row.get("custom_stationery_budget_rate")
	]
	require(
		len(rates) == 1 and rates[0] > 0,
		"Set one positive Stationery Budget Rate for this Item and Warehouse.",
	)
	return item, rates[0]


def prepare_lines(doc: Document) -> None:
	"""Resolve UOM, company and rates from ERPNext, including for API submissions."""
	require(doc.warehouse, "Choose a warehouse.")
	doc.company = store_company(doc.warehouse)
	require(0 < len(doc.items) <= 200, "Choose between 1 and 200 items.")
	seen = set()
	for row in doc.items:
		item, rate = catalogue(row.item, doc.warehouse)
		require(item.name not in seen, "Combine duplicate items into one row.")
		seen.add(item.name)
		row.item = item.name
		row.uom = item.stock_uom
		row.rate = float(rate)
		quantity(row.qty_requested, row.uom)
		row.qty_approved = row.qty_issued = row.qty_returned = 0


def check_snapshot(row: Document, warehouse: str) -> None:
	"""Keep submitted prices even if the catalogue changes later."""
	item, _ = catalogue(row.item, warehouse)
	require(item.stock_uom == row.uom, "Stock UOM changed. Review this request.")


def locked_request(name: str, statuses: tuple, *, write: bool = False) -> Document:
	require(isinstance(name, str) and name, "Choose a request.")
	request = frappe.get_doc("Stationery Request", name, for_update=True)
	request.check_permission("write" if write else "read")
	require(
		request.docstatus == 1 and request.status in statuses, "Request has changed. Reload and try again."
	)
	return request


def update_budget(budget: Document, reserved: Decimal = Decimal(0), spent: Decimal = Decimal(0)) -> None:
	"""Caller holds the budget row lock until the complete transaction finishes."""
	require(budget.docstatus == 1, "Submit the stationery budget first.")
	held = money(budget.reserved_amount) + reserved
	used = money(budget.spent_amount) + spent
	balance = money(budget.budget_amount) - held - used
	require(min(held, used) >= 0, "Budget totals are inconsistent. Review linked requests.")
	require(balance >= 0, "The approval exceeds the available stationery budget.")
	budget.db_set({"reserved_amount": float(held), "spent_amount": float(used), "balance": float(balance)})


def locked_budget(name: str) -> Document:
	budget = frappe.get_doc("Stationery Budget", name, for_update=True)
	budget.check_permission("read")
	return budget
