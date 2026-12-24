"""ERPNext owns the stock ledger. Keep posting and school updates in one transaction."""

import frappe
from frappe.model.document import Document
from frappe.utils import getdate, nowdate

from school.stationery.rules import STORES, authorize, catalogue, number, require


def bin_values(item: str, warehouse: str) -> dict:
	"""Read current physical and reserved stock under a row lock."""
	authorize(STORES, "Bin")
	frappe.get_doc("Warehouse", warehouse).check_permission("read")
	frappe.get_doc("Item", item).check_permission("read")
	return (
		frappe.db.get_value(
			"Bin",
			{"item_code": item, "warehouse": warehouse},
			["actual_qty", "reserved_stock", "valuation_rate"],
			as_dict=True,
			for_update=True,
		)
		or {}
	)


def available(values: dict) -> float:
	return max(0, round((values.get("actual_qty") or 0) - (values.get("reserved_stock") or 0), 6))


def shortages(request: Document) -> list[dict]:
	"""Lock in a consistent order, including when different requests share items."""
	result = []
	for row in sorted(request.items, key=lambda line: line.item):
		if not row.qty_approved:
			continue
		supply = catalogue(row.supply)
		require(
			(row.item, row.uom, request.warehouse) == (supply.item, supply.uom, supply.warehouse),
			"Supply changed after approval. Review this request.",
		)
		free = available(bin_values(row.item, request.warehouse))
		missing = number(row.qty_approved) - number(free)
		if missing > 0:
			result.append({"item_code": row.item, "uom": row.uom, "qty": float(missing)})
	return result


def post_stock(request: Document, rows: list[dict], *, receipt: bool = False) -> str:
	"""Issue consumables or receive unused units back into the original store."""
	require(rows, "No items to post.")
	purpose = "Material Receipt" if receipt else "Material Issue"
	entry = frappe.new_doc("Stock Entry")
	entry.update(
		{
			"stock_entry_type": purpose,
			"purpose": purpose,
			"company": request.company,
			"remarks": f"Stationery Request {request.name}",
		}
	)
	entry.set("to_warehouse" if receipt else "from_warehouse", request.warehouse)
	for data in rows:
		row = entry.append("items", data)
		row.stock_uom = row.uom
		row.conversion_factor = 1
		row.set("t_warehouse" if receipt else "s_warehouse", request.warehouse)
	entry.insert()
	entry.submit()
	return entry.name


def draft_purchase(source: Document, rows: list[dict], due: str | None = None) -> str:
	"""Route procurement through ERPNext's purchase approvals and supplier selection."""
	require(rows, "No shortage to purchase.")
	date = max(getdate(due or nowdate()), getdate(nowdate()))
	draft = frappe.new_doc("Material Request")
	draft.update(
		{
			"company": source.company,
			"material_request_type": "Purchase",
			"schedule_date": date,
			"set_warehouse": source.warehouse,
			"title": f"{source.doctype} {source.name}",
		}
	)
	for row in rows:
		draft.append(
			"items",
			{
				**row,
				"stock_uom": row["uom"],
				"conversion_factor": 1,
				"schedule_date": date,
				"warehouse": source.warehouse,
			},
		)
	draft.insert()
	return draft.name


def pending_purchase(name: str | None) -> bool:
	if not name:
		return False
	state = frappe.db.get_value("Material Request", name, ["docstatus", "status"], as_dict=True)
	return bool(state and state.docstatus != 2 and state.status not in ("Stopped", "Received", "Completed"))
