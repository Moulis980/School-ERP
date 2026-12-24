"""Permission-scoped data shared by Desk reports, the school dashboard and stock alerts."""

from collections import Counter

import frappe
from frappe import _
from frappe.desk.doctype.notification_log.notification_log import enqueue_create_notification
from frappe.utils import nowdate

from school.stationery.rules import APPROVED, STAFF, STORES, authorize, has_role
from school.stationery.stock import available


def stock_visible() -> bool:
	return has_role(STAFF) and all(frappe.has_permission(dt, "read") for dt in ("Stationery Supply", "Bin"))


def catalogue_rows(filters: dict | None = None, *, stock: bool = False) -> list:
	"""Include registered supplies without a Bin. Ignore all other inventory."""
	criteria = {"is_active": 1, **(filters or {})}
	supplies = frappe.get_list(
		"Stationery Supply",
		filters=criteria,
		fields=[
			"name",
			"item",
			"warehouse",
			"company",
			"uom",
			"supply_label",
			"reorder_level",
			"reorder_qty",
		],
		order_by="warehouse, item",
		limit_page_length=0,
	)
	if not stock or not supplies:
		return supplies
	authorize(STAFF, "Bin")
	bins = frappe.get_list(
		"Bin",
		fields=["item_code", "warehouse", "actual_qty", "reserved_stock", "stock_value"],
		filters={
			"item_code": ["in", list({s.item for s in supplies})],
			"warehouse": ["in", list({s.warehouse for s in supplies})],
		},
		limit_page_length=0,
	)
	index = {(b.item_code, b.warehouse): b for b in bins}
	for supply in supplies:
		values = index.get((supply.item, supply.warehouse), {})
		supply.on_hand = values.get("actual_qty") or 0
		supply.stock_value = values.get("stock_value") or 0
		supply.available = available(values)
		supply.low = supply.available <= supply.reorder_level
	return supplies


def low_stock_count() -> int:
	if not stock_visible():
		return 0
	return sum(row.low for row in catalogue_rows(stock=True))


def notify_low_stock() -> None:
	"""Daily scheduler entry. Never send inventory quantities to a mailing list."""
	if not low_stock_count():
		return
	users = frappe.get_all(
		"Has Role", filters={"role": "Store Manager", "parenttype": "User"}, pluck="parent"
	)
	if users:
		enqueue_create_notification(
			users,
			{
				"type": "Alert",
				"subject": _("Review the Low Stock Report for school stationery on {0}").format(nowdate()),
				"document_type": "Report",
				"document_name": "Stationery Low Stock Report",
				"from_user": frappe.session.user,
			},
			dedupe_on=["subject", "document_name"],
		)


def overview() -> dict:
	"""Expose only visible requests and inventory that this session may read."""
	stock = stock_visible()
	supplies = catalogue_rows(stock=stock)
	requests = frappe.get_list(
		"Stationery Request",
		fields=[
			"name",
			"requested_by",
			"status",
			"expected_date",
			"warehouse",
			"material_request",
			"stock_entry",
			"issued_on",
			"net_amount",
			"company",
		],
		filters={"docstatus": ["<", 2]},
		order_by="modified desc",
		limit_page_length=0,
	)
	counts = Counter(row.status for row in requests)
	month = nowdate()[:7]
	companies: dict[str, dict[str, float]] = {}
	for row in supplies:
		if stock:
			companies.setdefault(row.company, {"stock_value": 0, "consumption": 0})["stock_value"] += (
				row.stock_value
			)
	for row in requests:
		if stock and str(row.issued_on).startswith(month):
			companies.setdefault(row.company, {"stock_value": 0, "consumption": 0})["consumption"] += (
				row.net_amount
			)
	return {
		"supplies": supplies,
		"requests": requests,
		"company_totals": companies,
		"stock_visible": stock,
		"can_create": frappe.has_permission("Stationery Request", "create"),
		"store": has_role(STORES),
		"staff": has_role(STAFF),
		"pending": counts["Pending"],
		"approved": sum(counts[k] for k in APPROVED),
		"low_stock": sum(row.low for row in supplies) if stock else None,
	}
