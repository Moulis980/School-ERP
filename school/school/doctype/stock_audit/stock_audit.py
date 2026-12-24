import frappe
from frappe.model.document import Document
from frappe.utils import nowdate

from school.stationery.rules import STORES, authorize, lines, require, store_company
from school.stationery.stock import bin_values


class StockAudit(Document):
	"""Compare verified physical counts with ERPNext's current on-hand quantities."""

	def validate(self) -> None:
		authorize(STORES, "Stock Audit")
		self.audit_date = nowdate()
		self.status = "In Progress"
		self.conducted_by = frappe.session.user
		self.reconciliation = None
		frappe.get_doc("Warehouse", self.warehouse).check_permission("read")
		self.company = store_company(self.warehouse)
		supplies = lines(self, "counted_qty")
		require(supplies[0].warehouse == self.warehouse, "All supplies must belong to the audited warehouse.")
		for row in sorted(self.items, key=lambda r: r.item):
			values = bin_values(row.item, self.warehouse)
			row.system_qty = values.get("actual_qty") or 0
			row.valuation_rate = values.get("valuation_rate") or 0
			row.difference = round(row.counted_qty - row.system_qty, 6)

	def before_submit(self) -> None:
		require(all(row.counted for row in self.items), "Verify every physical count, including zero counts.")
		self.status = "Completed"

	def on_submit(self) -> None:
		changes = [row for row in self.items if row.difference]
		if not changes:
			return
		authorize(STORES, "Stock Reconciliation", "create")
		draft = frappe.new_doc("Stock Reconciliation")
		draft.update(
			{"company": self.company, "purpose": "Stock Reconciliation", "posting_date": self.audit_date}
		)
		for row in changes:
			draft.append(
				"items",
				{
					"item_code": row.item,
					"warehouse": self.warehouse,
					"qty": row.counted_qty,
					"valuation_rate": row.valuation_rate,
				},
			)
		draft.insert()
		self.db_set("reconciliation", draft.name)

	def before_cancel(self) -> None:
		current = frappe.get_doc(self.doctype, self.name, for_update=True)
		require(
			not current.reconciliation
			or frappe.db.get_value("Stock Reconciliation", current.reconciliation, "docstatus") in (None, 2),
			"Resolve the linked reconciliation before cancelling the audit.",
		)
		self.status = "Cancelled"
