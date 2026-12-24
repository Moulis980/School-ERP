"""Move the first stationery release to native ERPNext masters before orphan cleanup."""

from collections import defaultdict
from hashlib import sha256
from pathlib import Path

import frappe
from frappe.model.document import Document

from school.stationery.rules import money
from school.stationery.setup import ensure_fields

LEGACY = ("Stationery Supply", "Stationery Kit", "Stationery Kit Item", "Stock Audit", "Stock Audit Item")


def _snapshot() -> dict:
	"""Preserve complete old counts and source mappings outside the served files directory."""
	records = {}
	for dt in LEGACY:
		if frappe.db.exists(
			"DocType", {"name": dt, "module": "School", "custom": 0}
		) and frappe.db.table_exists(dt):
			rows = frappe.get_all(dt, fields=["*"], order_by="name asc")
			if rows:
				records[dt] = rows
	if records:
		content = frappe.as_json(records)
		directory = Path(frappe.get_site_path("private", "school-migrations"))
		directory.mkdir(mode=0o700, parents=True, exist_ok=True)
		path = directory / ("stationery-" + sha256(content.encode()).hexdigest()[:16] + ".json")
		if not path.exists():
			tmp = path.with_suffix(".tmp")
			tmp.write_text(content, encoding="utf-8")
			tmp.chmod(0o600)
			tmp.replace(path)
		if path.read_text(encoding="utf-8") != content:
			frappe.throw("The stationery archive could not be verified.")
		print(f"Previous school stationery records archived in {path}.")
	return records


def _configure_row(item: Document, supply: Document, auto_indent: bool, review: list[str]) -> bool:
	"""Reuse native settings. Do not silently enable purchases on an automatic site."""
	rows = [row for row in item.reorder_levels if row.warehouse == supply.warehouse]
	priced = next((row for row in rows if row.get("custom_stationery_budget_rate")), None)
	row = priced or next((row for row in rows if row.material_request_type == "Purchase"), None)
	if not row and rows:
		row = rows[0]
	changed = False
	if not row:
		qty = supply.reorder_qty or 0
		level = supply.reorder_level or 0
		if auto_indent or not qty:
			if qty or level:
				review.append(
					f"{supply.name}: confirm reorder levels on Item {item.name} for {supply.warehouse}"
				)
			level = qty = 0
		row = item.append(
			"reorder_levels",
			{
				"warehouse": supply.warehouse,
				"warehouse_group": supply.warehouse,
				"warehouse_reorder_level": level,
				"warehouse_reorder_qty": qty,
				"material_request_type": "Purchase",
			},
		)
	if not priced:
		row.custom_stationery_budget_rate = supply.rate
		changed = True
	elif money(priced.custom_stationery_budget_rate) != money(supply.rate):
		review.append(f"{supply.name}: retained existing school rate on Item {item.name}")
	code = (supply.scan_code or "").strip()
	if code and not any(b.barcode == code for b in item.barcodes):
		if frappe.db.exists("Item Barcode", {"barcode": code}):
			review.append(f"{supply.name}: barcode already assigned, please review")
		else:
			item.append("barcodes", {"barcode": code, "uom": item.stock_uom})
			changed = True
	return changed


def _move_supplies(records: dict, review: list[str]) -> None:
	enabled = bool(frappe.utils.cint(frappe.db.get_single_value("Stock Settings", "auto_indent")))
	by_item = defaultdict(list)
	for supply in records.get("Stationery Supply", []):
		if supply.is_active:
			by_item[supply.item].append(supply)
	for code, rows in by_item.items():
		item = frappe.get_doc("Item", code)
		if (
			item.disabled
			or not item.is_stock_item
			or item.has_variants
			or item.has_batch_no
			or item.has_serial_no
		):
			review.append(f"{code}: inactive or unsupported Item, kept in archive")
			continue
		changed = False
		for row in rows:
			if row.uom != item.stock_uom or money(row.rate) <= 0:
				review.append(f"{row.name}: review UOM or rate for {code}")
				continue
			changed |= _configure_row(item, row, enabled, review)
		if changed or not item.custom_is_stationery:
			if any(r.get("custom_stationery_budget_rate") for r in item.reorder_levels):
				item.custom_is_stationery = 1
				item.save()


def _move_kit(kit: Document, rows: list, review: list[str]) -> None:
	"""Create a non-stock parent, respecting the site's naming series and existing Items."""
	if not kit.is_active:
		return
	description = f"School kit {kit.name} · {kit.kit_name}"[:140]
	match = frappe.db.get_value(
		"Product Bundle",
		{
			"custom_is_stationery_kit": 1,
			"custom_school_class": kit.school_class,
			"custom_academic_year": kit.academic_year,
			"description": description,
		},
	)
	if not match:
		if not rows or frappe.db.exists("Item", kit.name):
			review.append(f"{kit.name}: no components or Item code in use, create the bundle manually")
			return
		components = []
		for row in sorted(rows, key=lambda r: r.idx):
			item = frappe.get_doc("Item", row.item)
			if not item.custom_is_stationery or item.disabled or item.stock_uom != row.uom or row.qty <= 0:
				review.append(f"{kit.name}: check component {row.item} and recreate the bundle")
				return
			components.append({"item_code": item.name, "qty": row.qty, "uom": row.uom})
		first = frappe.get_doc("Item", components[0]["item_code"])
		parent = frappe.new_doc("Item")
		parent.update(
			{
				"item_code": kit.name,
				"item_name": kit.kit_name,
				"item_group": first.item_group,
				"stock_uom": "Nos" if frappe.db.exists("UOM", "Nos") else first.stock_uom,
				"is_stock_item": 0,
				"is_purchase_item": 0,
				"is_sales_item": 0,
			}
		)
		parent.insert()
		bundle = frappe.new_doc("Product Bundle")
		bundle.update(
			{
				"new_item_code": parent.name,
				"description": description,
				"custom_is_stationery_kit": 1,
				"custom_school_class": kit.school_class,
				"custom_academic_year": kit.academic_year,
				"items": components,
			}
		)
		bundle.insert()
		match = bundle.name
	# Only draft requests can be recalculated. Submitted snapshots retain the old ID.
	for name in frappe.get_all(
		"Stationery Request",
		filters={"docstatus": 0, "kit": kit.name, "product_bundle": ["is", "not set"]},
		pluck="name",
	):
		frappe.db.set_value("Stationery Request", name, "product_bundle", match, update_modified=False)


def execute() -> None:
	"""No stock transactions, purchase requests or changes to global Stock Settings."""
	ensure_fields()
	records = _snapshot()
	if not records:
		return
	review: list[str] = []
	_move_supplies(records, review)
	children = defaultdict(list)
	for row in records.get("Stationery Kit Item", []):
		children[row.parent].append(row)
	for kit in records.get("Stationery Kit", []):
		_move_kit(kit, children[kit.name], review)
	if review:
		message = "\n".join(review)
		print(message)
		frappe.log_error(title="Review school stationery migration", message=message)
