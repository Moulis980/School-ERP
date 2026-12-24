from decimal import Decimal

import frappe
from frappe.model.document import Document

from school.stationery.rules import (
	STORES,
	authorize,
	locked_budget,
	locked_request,
	money,
	number,
	quantity,
	require,
	update_budget,
)
from school.stationery.stock import post_stock


class StationeryReturn(Document):
	"""Each submission returns some or all outstanding units, at the original issue rate."""

	stock_entry: str | None

	def validate(self) -> None:
		authorize(STORES, "Stationery Return")
		self.received_by = frappe.session.user
		self.stock_entry = None
		request = locked_request(self.stationery_request, ("Issued", "Partially Returned"))
		issued = {row.supply: row for row in request.items}
		require(self.items, "Enter quantities to return.")
		for row in self.items:
			original = issued.pop(row.supply, None)
			require(original, "Each supply must occur once and belong to the original request.")
			row.item, row.uom = original.item, original.uom
			qty = quantity(row.qty, row.uom)
			require(
				qty <= number(original.qty_issued) - number(original.qty_returned),
				"Return exceeds the remaining issued quantity.",
			)
		self.flags.request_doc = request

	def before_submit(self) -> None:
		authorize(STORES, "Stock Entry", "create")
		request = self.flags.request_doc
		budget = locked_budget(request.budget)
		entry = frappe.get_doc("Stock Entry", request.stock_entry)
		entry.check_permission("read")
		require(entry.docstatus == 1 and entry.purpose == "Material Issue", "Check the original stock entry.")
		rates = {line.item_code: line.basic_rate for line in entry.items}
		rows = []
		amounts = {line.supply: number(line.qty) for line in self.items}
		net = Decimal(0)
		remaining = False
		for row in request.items:
			qty = amounts.get(row.supply, Decimal(0))
			if qty:
				rows.append(
					{
						"item_code": row.item,
						"uom": row.uom,
						"qty": float(qty),
						"basic_rate": rates[row.item],
						"set_basic_rate_manually": 1,
					}
				)
				row.db_set("qty_returned", float(number(row.qty_returned) + qty))
			left = number(row.qty_issued) - number(row.qty_returned)
			remaining |= left > 0
			net += money(left * money(row.rate))
		self.stock_entry = post_stock(request, rows, receipt=True)
		update_budget(budget, spent=net - money(request.net_amount))
		request.db_set(
			{"status": "Partially Returned" if remaining else "Returned", "net_amount": float(net)},
			notify=True,
		)

	def before_cancel(self) -> None:
		frappe.throw(frappe._("Posted returns are final. Issue a new request for additional supplies."))
