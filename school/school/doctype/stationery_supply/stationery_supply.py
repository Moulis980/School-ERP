import frappe
from frappe.model.document import Document

from school.stationery.rules import money, quantity, require, scope_key, stock_item, store_company


class StationerySupply(Document):
	"""One ERPNext item in one school store."""

	scan_code: str | None
	rate: float
	reorder_level: float
	reorder_qty: float

	def validate(self) -> None:
		old = self.get_doc_before_save()
		if old:
			require(
				(old.item, old.warehouse) == (self.item, self.warehouse),
				"Deactivate this supply and create a new one to change item or warehouse.",
			)
		self.last_material_request = old.last_material_request if old else None
		item = stock_item(self.item)
		item.check_permission("read")
		frappe.get_doc("Warehouse", self.warehouse).check_permission("read")
		self.company = store_company(self.warehouse)
		self.uom = item.stock_uom
		self.reorder_level = self.reorder_level or 0
		self.reorder_qty = self.reorder_qty or 0
		self.supply_label = f"{item.item_name} · {self.item} · {self.warehouse}"[:140]
		self.scope_key = scope_key(self.item, self.warehouse)
		self.scan_code = (self.scan_code or "").strip() or None
		require(money(self.rate) > 0, "Enter a positive budget rate.")
		self.rate = float(money(self.rate))
		quantity(self.reorder_level or 0, self.uom, zero=True)
		quantity(self.reorder_qty or 0, self.uom, zero=True)
