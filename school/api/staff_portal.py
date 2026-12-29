"""Staff registers, restricted to the same records as the corresponding Desk lists."""

from typing import Any

import frappe
from frappe.rate_limiter import rate_limit
from frappe.utils import nowdate

from school.api.navigation import AREAS, allowed
from school.campus.common import staff
from school.fees import _read, _require

STAY = "Hostel Allocation"
PASS = "Hostel Outpass"
ROLL = "Hostel Roll Call"
REQUEST = "Uniform Request"
SIZE = "Student Uniform Size"
PAGE_SIZE = 8
FIELDS = {
	STAY: ["room", "start_date", "end_date", "docstatus"],
	PASS: ["departure", "expected_return", "status", "docstatus"],
	ROLL: ["period", "roll_date", "status"],
	REQUEST: ["item_code", "quantity", "requested_on", "decision"],
	SIZE: ["measured_on", "shirt_size", "trouser_size", "shoe_size"],
}


def _views(today: str) -> dict:
	return {
		STAY: {
			"active": {"docstatus": 1, "start_date": ["<=", today], "end_date": [">=", today]},
			"draft": {"docstatus": 0},
			"upcoming": {"docstatus": 1, "start_date": [">", today]},
			"ending": {"docstatus": 1, "end_date": today},
		},
		PASS: {
			"open": {"docstatus": 1, "status": ["in", ["Approved", "Overdue"]]},
			"overdue": {"docstatus": 1, "status": "Overdue"},
			"pending": {"docstatus": 0},
		},
		ROLL: {
			"today": {"roll_date": today},
			"morning": {"roll_date": today, "period": "Morning"},
			"evening": {"roll_date": today, "period": "Evening"},
		},
		REQUEST: {s.lower(): {"decision": s} for s in ("Pending", "Accepted", "Declined")},
		SIZE: {"today": {"measured_on": today}},
	}


def _search(dt: str, term: str) -> Any:
	pattern = "%" + term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
	table = frappe.qb.DocType(dt)
	match = table.name.like(pattern) | table.student.like(pattern)
	if frappe.has_permission("Student", "read"):
		names = frappe.qb.get_query("Student", fields=["name"], ignore_permissions=False)
		match |= table.student.isin(names.where(frappe.qb.DocType("Student").student_name.like(pattern)))
	if dt == REQUEST:
		match |= table.item_code.like(pattern)
	if dt == STAY:
		match |= table.room.like(pattern)
		if frappe.has_permission("Hostel Room", "read"):
			rooms = frappe.qb.get_query("Hostel Room", fields=["name"], ignore_permissions=False)
			match |= table.room.isin(rooms.where(frappe.qb.DocType("Hostel Room").room_number.like(pattern)))
	return match


def _count(dt: str, filters: dict, match: Any = None) -> int:
	query = frappe.qb.get_query(
		dt, fields=[{"COUNT": "name", "as": "total"}], filters=filters, ignore_permissions=False
	)
	if match is not None:
		query = query.where(match)
	return int(query.run()[0][0])


def _labels(rows: list, key: str, dt: str, field: str) -> None:
	if not rows or not frappe.has_permission(dt, "read"):
		return
	links = frappe.get_list(
		dt, fields=["name", field], filters={"name": ["in", [r[key] for r in rows]]}, limit=PAGE_SIZE
	)
	labels = {link.name: link[field] for link in links}
	for row in rows:
		row[field] = labels.get(row[key])


@frappe.whitelist(methods=["GET"])
@rate_limit(limit=100, seconds=60, user_based=True)
def register(module: str, record: str = "", status: str = "all", term: str = "", page: int = 1) -> dict:
	"""Get one permission-filtered page, action availability and unfiltered register counts."""
	if module not in ("hostel", "uniforms") or not allowed(module):
		frappe.throw(frappe._("Staff access required."), frappe.PermissionError)
	today = nowdate()
	views = _views(today)
	readable = [dt for dt in AREAS[module] if frappe.has_permission(dt, "read")]
	record = record or AREAS[module][0]
	_require(record in readable and record in FIELDS, "Choose an available register.")
	_require(status == "all" or status in views[record], "Choose a valid filter.")
	_require(1 <= page <= 100000 and len(term) <= 140, "Check page and search text.")
	filters = views[record].get(status, {})
	match = _search(record, term.strip()) if term.strip() else None
	metrics = (
		[(STAY, "active"), (ROLL, "today"), (PASS, "open"), (PASS, "overdue")]
		if module == "hostel"
		else [(REQUEST, "all"), (REQUEST, "pending"), (REQUEST, "accepted"), (REQUEST, "declined")]
	)
	counts = {k: _count(dt, views[dt].get(k, {})) for dt, k in metrics if dt in readable}
	total = (
		counts[status] if (record, status) in metrics and match is None else _count(record, filters, match)
	)
	page = min(page, max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE))
	query = frappe.qb.get_query(
		record,
		fields=["name", "student", *FIELDS[record]],
		filters=filters,
		ignore_permissions=False,
		order_by="modified desc, name desc",
		limit=PAGE_SIZE,
		offset=(page - 1) * PAGE_SIZE,
	)
	if match is not None:
		query = query.where(match)
	rows = query.run(as_dict=True)
	_labels(rows, "student", "Student", "student_name")
	if record == STAY:
		_labels(rows, "room", "Hostel Room", "room_number")
	report_name = "School Hostel Occupancy" if module == "hostel" else "School Uniform Demand"
	report = frappe.get_cached_doc("Report", report_name) if frappe.db.exists("Report", report_name) else None
	return dict(
		rows=rows,
		total=total,
		page=page,
		size=PAGE_SIZE,
		counts=counts,
		today=today,
		readable=readable,
		creatable=[dt for dt in readable if frappe.has_permission(dt, "create")],
		student_names=bool(frappe.has_permission("Student", "read")),
		can_review=bool(
			record == REQUEST and staff("Store Manager") and frappe.has_permission(REQUEST, "write")
		),
		report=report_name
		if report
		and not report.disabled
		and report.is_permitted()
		and frappe.has_permission(report.ref_doctype, "report")
		else None,
	)


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=30, seconds=60, user_based=True)
def prepare_order(request: str) -> dict:
	"""Resolve an accepted request, keeping Customer and Sales Order data behind native permissions."""
	from school.api.campus import order_customer

	if not staff("Store Manager"):
		frappe.throw(frappe._("Store access required."), frappe.PermissionError)
	_require(0 < len(request.strip()) <= 140, "Choose a uniform request.")
	doc = _read(REQUEST, request)
	doc.check_permission("write")
	_require(doc.decision == "Accepted", "Accept the request before ordering.")
	existing = frappe.db.get_value("Sales Order", {"custom_uniform_request": request, "docstatus": ["!=", 2]})
	if existing:
		order = frappe.get_doc("Sales Order", existing)
		return {"existing": existing} if order.has_permission("read") else {"restricted": True}
	if not frappe.has_permission("Sales Order", "create") or not frappe.has_permission("Customer", "read"):
		return {"needs_access": True}
	# Prepare an unsaved native order. The ERPNext controller fills in UOM, prices and tax defaults.
	customer = order_customer(request)
	item = _read("Item", doc.item_code)
	draft = frappe.new_doc("Sales Order")
	draft.update(dict(customer=customer, custom_uniform_request=request, transaction_date=nowdate()))
	_require(draft.company, "Choose a default Company before preparing a sales order.")
	draft.append("items", dict(item_code=item.name, qty=doc.quantity, uom=item.stock_uom))
	draft.check_permission("create")
	draft.run_method("set_missing_values")
	draft.run_method("calculate_taxes_and_totals")
	draft.check_permission("create")
	return {"draft": draft.as_dict()}
