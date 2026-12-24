"""School-specific metadata on ERPNext masters. Safe to run on install and migrate."""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
from frappe.model.document import Document

from school.stationery.rules import money, quantity, require, stock_item


def ensure_fields() -> None:
	"""Create standard Custom Field records without changing ERPNext source or stock settings."""
	flag = "eval:doc.custom_is_stationery_kit"
	create_custom_fields(
		{
			"Item": [
				{
					"fieldname": "custom_is_stationery",
					"label": "School Stationery",
					"fieldtype": "Check",
					"insert_after": "is_stock_item",
					"default": "0",
					"description": "Allow school requests from warehouses with a stationery budget rate in Auto re-order.",
				},
			],
			"Item Reorder": [
				{
					"fieldname": "custom_stationery_budget_rate",
					"label": "Stationery Budget Rate",
					"fieldtype": "Currency",
					"insert_after": "material_request_type",
					"precision": "2",
					"non_negative": 1,
					"description": "Company currency per stock unit. A positive amount makes this warehouse available for school requests.",
				},
			],
			"Product Bundle": [
				{
					"fieldname": "custom_is_stationery_kit",
					"label": "Stationery Kit",
					"fieldtype": "Check",
					"insert_after": "description",
					"default": "0",
				},
				{
					"fieldname": "custom_school_class",
					"label": "School Class",
					"fieldtype": "Link",
					"options": "School Class",
					"insert_after": "custom_is_stationery_kit",
					"depends_on": flag,
					"mandatory_depends_on": flag,
				},
				{
					"fieldname": "custom_academic_year",
					"label": "Academic Year",
					"fieldtype": "Link",
					"options": "Academic Year",
					"insert_after": "custom_school_class",
					"depends_on": flag,
					"mandatory_depends_on": flag,
				},
			],
		},
		update=False,
	)


def validate_item(doc: Document, method: str | None = None) -> None:
	"""A warehouse can have several reorder types, but only one school price."""
	if not doc.get("custom_is_stationery") or doc.disabled:
		return
	require(
		doc.is_stock_item and not doc.has_variants and not doc.has_serial_no and not doc.has_batch_no,
		"School stationery requires a stock item without variants, batches or serial numbers.",
	)
	priced = set()
	for row in doc.reorder_levels:
		if money(row.get("custom_stationery_budget_rate") or 0) > 0:
			require(
				row.warehouse not in priced, "Set the stationery budget rate on only one row per warehouse."
			)
			priced.add(row.warehouse)
	require(priced, "Enter a Stationery Budget Rate on at least one Auto re-order row.")


def validate_bundle(doc: Document, method: str | None = None) -> None:
	"""Apply only the extra constraints for distributing bundles as class supplies."""
	if not doc.get("custom_is_stationery_kit") or doc.disabled:
		return
	require(
		doc.custom_school_class and doc.custom_academic_year, "Select a class and academic year for this kit."
	)
	require(doc.items, "Add components to this Product Bundle.")
	for row in doc.items:
		item = stock_item(row.item_code)
		require(item.get("custom_is_stationery"), "Every kit component must be a school stationery item.")
		require(not row.uom or row.uom == item.stock_uom, "Use the component stock UOM in school kits.")
		quantity(row.qty, item.stock_uom)
