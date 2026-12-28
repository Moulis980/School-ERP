"""Library desk. Use the same role checks, site dates and loan controller as Desk."""

from typing import Any

import frappe
from frappe.rate_limiter import rate_limit
from frappe.utils import getdate, nowdate

from school.api.navigation import allowed
from school.campus.common import locked
from school.campus.rules import overdue
from school.fees import _require

LOAN = "Library Loan"
COPY = "Library Copy"
BOOK = "Library Book"
PAGE_SIZE = 10
FIELDS = {
	LOAN: [
		"name",
		"student",
		"library_copy",
		"issue_date",
		"due_date",
		"status",
		"docstatus",
		"renewals",
		"daily_rate",
		"fine_amount",
		"modified",
	],
	COPY: ["name", "book", "shelf", "status", "accession_number"],
	BOOK: ["name", "book_title", "author", "isbn", "category", "publisher", "edition"],
}


def _access() -> None:
	if frappe.session.user == "Guest" or not allowed("library"):
		frappe.throw(frappe._("Library access required."), frappe.PermissionError)


def _filters(today: str) -> dict:
	active = dict(docstatus=1, status="Issued")
	return {
		LOAN: {
			"all": {},
			"active": active,
			"today": dict(active, due_date=today),
			"overdue": dict(active, due_date=["<", today]),
			"returned": dict(docstatus=1, status="Returned"),
			"lost": dict(docstatus=1, status="Lost"),
			"draft": dict(docstatus=0),
			"cancelled": dict(docstatus=2),
		},
		COPY: {
			"all": {},
			"available": {"status": "Available"},
			"issued": {"status": "Issued"},
			"lost": {"status": "Lost"},
		},
		BOOK: {"all": {}},
	}


def _search(dt: str, term: str) -> Any:
	"""Match links through permission-filtered subqueries, before pagination."""
	pattern = "%" + term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
	table = frappe.qb.DocType(dt)
	if dt == BOOK:
		return (
			table.name.like(pattern)
			| table.book_title.like(pattern)
			| table.author.like(pattern)
			| table.isbn.like(pattern)
		)
	match = table.name.like(pattern)
	if dt == COPY:
		match |= table.shelf.like(pattern) | table.accession_number.like(pattern)
		if frappe.has_permission(BOOK, "read"):
			titles = frappe.qb.get_query(BOOK, fields=["name"], ignore_permissions=False)
			match |= table.book.isin(titles.where(_search(BOOK, term)))
	else:
		match |= table.library_copy.like(pattern) | table.student.like(pattern)
		if frappe.has_permission("Student", "read"):
			students = frappe.qb.get_query(
				"Student",
				fields=["name"],
				filters={"student_name": ["like", pattern]},
				ignore_permissions=False,
			)
			match |= table.student.isin(students)
		if frappe.has_permission(COPY, "read"):
			copies = frappe.qb.get_query(COPY, fields=["name"], ignore_permissions=False)
			match |= table.library_copy.isin(copies.where(_search(COPY, term)))
	return match


def _count(dt: str, filters: dict, match: Any = None) -> int:
	query = frappe.qb.get_query(
		dt, fields=[{"COUNT": "name", "as": "total"}], filters=filters, ignore_permissions=False
	)
	if match is not None:
		query = query.where(match)
	return int(query.run()[0][0])


def _lookup(dt: str, names: set, *fields: str) -> dict:
	if not names or not frappe.has_permission(dt, "read"):
		return {}
	rows = frappe.get_list(
		dt, fields=["name", *fields], filters={"name": ["in", list(names)]}, limit=PAGE_SIZE
	)
	return {row.name: row for row in rows}


def _enrich(dt: str, rows: list, today: str) -> None:
	"""Resolve the page's labels in batches without broadening access to linked documents."""
	if dt == BOOK:
		return
	if dt == LOAN:
		students = _lookup("Student", {r.student for r in rows}, "student_name")
		copies = _lookup(COPY, {r.library_copy for r in rows}, "book")
		for row in rows:
			row.modified = str(row.modified)
			row.student_name = students.get(row.student, {}).get("student_name")
			row.book = copies.get(row.library_copy, {}).get("book")
			if row.docstatus == 1 and row.status == "Issued":
				row.fine_amount = overdue(getdate(row.due_date), getdate(today), row.daily_rate or 0)
	books = _lookup(BOOK, {r.book for r in rows if r.book}, "book_title", "author")
	for row in rows:
		row.update({k: books.get(row.book, {}).get(k) for k in ("book_title", "author")})


@frappe.whitelist(methods=["GET"])
@rate_limit(limit=100, seconds=60, user_based=True)
def workspace(record: str = LOAN, status: str = "all", term: str = "", page: int = 1) -> dict:
	"""Return global counts and a single page within the user's visible library records."""
	_access()
	today = nowdate()
	choices = _filters(today)
	readable = [dt for dt in FIELDS if frappe.has_permission(dt, "read")]
	_require(record in readable and status in choices[record], "Choose a valid library view.")
	_require(1 <= page <= 100000 and len(term) <= 140, "Check page and search text.")
	filters = choices[record][status]
	match = _search(record, term.strip()) if term.strip() else None
	total = _count(record, filters, match)
	page = min(page, max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE))
	query = frappe.qb.get_query(
		record,
		fields=FIELDS[record],
		filters=filters,
		ignore_permissions=False,
		order_by="modified desc, name desc",
		limit=PAGE_SIZE,
		offset=(page - 1) * PAGE_SIZE,
	)
	if match is not None:
		query = query.where(match)
	rows = query.run(as_dict=True)
	_enrich(record, rows, today)
	counts = {key: _count(LOAN, choices[LOAN][key]) for key in ("active", "today", "overdue")}
	if COPY in readable:
		counts["available"] = _count(COPY, choices[COPY]["available"])
	report_name = "School Overdue Books"
	report = frappe.get_cached_doc("Report", report_name) if frappe.db.exists("Report", report_name) else None
	return {
		"rows": rows,
		"total": total,
		"page": page,
		"size": PAGE_SIZE,
		"today": today,
		"counts": counts,
		"readable": readable,
		"creatable": [dt for dt in readable if frappe.has_permission(dt, "create")],
		"can_manage": bool(frappe.has_permission(LOAN, "write")),
		"settings": bool(frappe.has_permission("School Settings", "read")),
		"overdue_report": bool(
			report and not report.disabled and frappe.has_permission(LOAN, "report") and report.is_permitted()
		),
		"currency": frappe.db.get_single_value("School Settings", "default_currency")
		or frappe.defaults.get_global_default("currency"),
	}


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=30, seconds=60, user_based=True)
def circulate(loan: str, action: str, modified: str) -> dict:
	"""Apply one confirmed action to the version the librarian reviewed."""
	_access()
	frappe.has_permission(LOAN, "write", throw=True)
	_require(
		loan.strip() and len(loan) <= 140 and action in ("renew", "return"), "Check the loan and action."
	)
	doc = locked(LOAN, loan)
	doc.check_permission("read")
	doc.check_permission("write")
	_require(doc.docstatus == 1 and doc.status == "Issued", "Select an open loan.")
	_require(str(doc.modified) == modified, "This loan changed. Refresh and review it again.")
	if action == "renew":
		doc.renew = 1
	else:
		doc.status = "Returned"
	doc.save()
	return {"status": doc.status, "due_date": doc.due_date}
