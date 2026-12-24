"""Read-only projections of ERPNext's Item, Item Reorder and Bin records."""

from collections import Counter

import frappe
from frappe.utils import nowdate

from school.stationery.rules import APPROVED, STAFF, STORES, authorize, has_role
from school.stationery.stock import available


def stock_visible() -> bool:
	return has_role(STAFF) and all(frappe.has_permission(dt, "read") for dt in ("Item", "Warehouse", "Bin"))


def visible_rules(filters: dict | None = None, *, historical: bool = False) -> list:
	"""Intersect native user permissions before selecting any child rows."""
	filters = filters or {}
	stores = {
		k: v for k, v in {"company": filters.get("company"), "name": filters.get("warehouse")}.items() if v
	}
	items = {"custom_is_stationery": 1, "is_stock_item": 1}
	if not historical:
		items.update(disabled=0, has_variants=0, has_batch_no=0, has_serial_no=0)
		stores.update(disabled=0, is_group=0)
	names = frappe.get_list("Item", filters=items, pluck="name", limit_page_length=0)
	warehouses = frappe.get_list("Warehouse", filters=stores, pluck="name", limit_page_length=0)
	if not names or not warehouses:
		return []
	return frappe.get_all(
		"Item Reorder",
		filters={
			"parenttype": "Item",
			"parentfield": "reorder_levels",
			"parent": ["in", names],
			"warehouse": ["in", warehouses],
			"custom_stationery_budget_rate": [">", 0],
		},
		fields=[
			"parent",
			"warehouse",
			"warehouse_group",
			"warehouse_reorder_level",
			"warehouse_reorder_qty",
			"material_request_type",
		],
		order_by="warehouse, parent",
	)


def catalogue_rows(filters: dict | None = None, *, stock: bool = False) -> list:
	"""Keep stock fields out of the teacher catalogue, including projected balances."""
	rules = visible_rules(filters)
	if not rules:
		return []
	names = list({r.parent for r in rules})
	stores = list({r.warehouse for r in rules})
	items = {
		i.name: i
		for i in frappe.get_all(
			"Item", filters={"name": ["in", names]}, fields=["name", "stock_uom", "item_name"]
		)
	}
	result = []
	for row in rules:
		item = items[row.parent]
		result.append(
			frappe._dict(
				name=item.name,
				item=item.name,
				uom=item.stock_uom,
				warehouse=row.warehouse,
				supply_label=f"{item.item_name} · {item.name} · {row.warehouse}",
			)
		)
	if not stock:
		return result
	authorize(STAFF, "Bin")
	authorize(STAFF, "Item")
	authorize(STAFF, "Warehouse")
	companies = {
		s.name: s.company
		for s in frappe.get_list(
			"Warehouse", filters={"name": ["in", stores]}, fields=["name", "company"], limit_page_length=0
		)
	}
	bins = frappe.get_list(
		"Bin",
		fields=["item_code", "warehouse", "actual_qty", "reserved_stock", "stock_value", "projected_qty"],
		filters={"item_code": ["in", names], "warehouse": ["in", stores]},
		limit_page_length=0,
	)
	index = {(b.item_code, b.warehouse): b for b in bins}
	for supply, rule in zip(result, rules, strict=True):
		values = index.get((supply.item, supply.warehouse), {})
		supply.company = companies[supply.warehouse]
		supply.on_hand = values.get("actual_qty") or 0
		supply.stock_value = values.get("stock_value") or 0
		supply.available = available(values)
		supply.projected_qty = values.get("projected_qty") or 0
		supply.reorder_level = rule.warehouse_reorder_level or 0
		supply.reorder_qty = rule.warehouse_reorder_qty or 0
		supply.check_warehouse = rule.warehouse_group or supply.warehouse
		supply.material_request_type = rule.material_request_type
		# Group-level availability belongs to ERPNext. Never treat a single leaf as its group.
		supply.low = (
			bool(supply.reorder_level or supply.reorder_qty)
			and supply.check_warehouse == supply.warehouse
			and supply.projected_qty <= supply.reorder_level
		)
	return result


def low_stock_count() -> int:
	if not stock_visible():
		return 0
	return sum(row.low for row in catalogue_rows(stock=True))


def overview() -> dict:
	"""Expose only visible requests and inventory that this session may read."""
	stock = stock_visible()
	can_select = all(frappe.has_permission(dt, "select") for dt in ("Item", "Warehouse"))
	supplies = catalogue_rows(stock=stock) if can_select else []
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
		"read_item": frappe.has_permission("Item", "read"),
		"read_bundle": frappe.has_permission("Product Bundle", "read"),
		"pending": counts["Pending"],
		"approved": sum(counts[k] for k in APPROVED),
		"low_stock": sum(row.low for row in supplies) if stock else None,
	}
