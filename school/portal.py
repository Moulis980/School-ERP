"""Role-scoped, read-only School website pages. No public RPC endpoints."""

from collections import Counter, defaultdict
from datetime import date, timedelta

import frappe
from frappe import _
from frappe.utils import cint, getdate, nowdate

PAGES = {
	"parent": ("Family", {"Parent"}),
	"teacher": ("My classes", {"Teacher"}),
	"school_overview": ("School overview", {"Principal", "School Administrator"}),
}


def get_portal_context(context: dict, page: str) -> None:
	"""Resolve access before reading any school records, including on direct visits."""
	context.no_cache = 1
	context.show_sidebar = True
	user = frappe.session.user
	if user == "Guest":
		frappe.local.flags.redirect_location = "/login?redirect-to=/" + page
		raise frappe.Redirect
	roles = set(frappe.get_roles(user))
	pages = {key: _(label) for key, (label, required) in PAGES.items() if roles & required}
	if "parent" in pages and not cint(frappe.db.get_single_value("School Settings", "enable_parent_portal")):
		del pages["parent"]
	if not pages or (page != "school_portal" and page not in pages):
		frappe.throw(_("You do not have access to this school page."), frappe.PermissionError)
	if page == "school_portal" and len(pages) == 1:
		page = next(iter(pages))
	today = getdate(nowdate())
	context.update(
		portal_pages=pages,
		portal_page=page,
		can_request_supplies=(
			page == "teacher"
			and frappe.db.get_value("User", user, "user_type") == "System User"
			and frappe.has_permission("Stationery Request", "read")
		),
		title=pages.get(page, _("School portal")),
		portal_date=today.strftime("%d %b %Y"),
	)
	if page == "school_portal":
		return
	if page == "parent":
		context.children_data = family(user, today)
	else:
		context.sections_data = sections(user if page == "teacher" else None, today)
		context.total_students = sum(len(s["students"]) for s in context.sections_data)
		context.total_pending = sum(s["pending"] for s in context.sections_data)


def _family_fees(child_ids: list) -> dict:
	from school.fee_ledger import family_summary

	return family_summary(child_ids)


def family(user: str, today: date) -> list:
	"""Match the existing guardian notification rule and also apply Student permissions."""
	guardian = frappe.db.get_value("Guardian", {"user": user}, "name")
	if not guardian:
		return []
	linked = frappe.get_all(
		"Student Guardian",
		filters={
			"parenttype": "Student",
			"parentfield": "guardians",
			"guardian": guardian,
			"receives_notifications": 1,
		},
		pluck="parent",
	)
	if not linked:
		return []
	children = frappe.get_list(
		"Student",
		filters={"name": ["in", linked], "docstatus": ["!=", 2]},
		fields=["name", "student_name", "admission_no", "roll_no", "status", "section", "school_class"],
		order_by="student_name asc",
		limit=0,
	)
	if not children:
		return []
	# Only resolve display names for links on children already visible to this user.
	classes = labels("School Class", "class_name", children, "school_class")
	groups = labels("Section", "section_name", children, "section")
	history = defaultdict(list)
	for mark in frappe.get_list(
		"Student Attendance",
		filters={
			"student": ["in", [c["name"] for c in children]],
			"docstatus": 1,
			"date": ["between", [today - timedelta(days=29), today]],
		},
		fields=["student", "date", "status"],
		order_by="date desc",
		limit=0,
	):
		history[mark["student"]].append(mark)
	accounts = _family_fees([c["name"] for c in children])
	for child in children:
		records = history[child["name"]]
		counts = Counter(r["status"] for r in records)
		credit = counts["Present"] + counts["Late"] + counts["Half Day"] / 2
		child.update(
			fees=accounts.get(child["name"], []),
			class_label=classes.get(child["school_class"]),
			section_label=groups.get(child["section"]),
			recent=records,
			absent=counts["Absent"],
			rate=f"{credit / len(records):.1%}" if records else None,
		)
	return children


def labels(doctype: str, field: str, records: list, key: str) -> dict:
	"""Project just the label for previously authorized link IDs."""
	ids = {r[key] for r in records if r[key]}
	if not ids:
		return {}
	return {
		r["name"]: r[field]
		for r in frappe.get_all(
			doctype, filters={"name": ["in", list(ids)]}, fields=["name", field], order_by="name asc"
		)
	}


def sections(teacher: str | None, today: date) -> list:
	"""Show only the current roster and today's submitted attendance in accessible sections."""
	filters = {"is_active": 1}
	if teacher:
		filters["class_teacher"] = teacher
	groups = frappe.get_list(
		"Section",
		filters=filters,
		fields=["name", "school_class", "section_name"],
		order_by="school_class asc, section_name asc",
		limit=0,
	)
	if not groups:
		return []
	names = [g["name"] for g in groups]
	classes = labels("School Class", "class_name", groups, "school_class")
	roster = defaultdict(list)
	for student in frappe.get_list(
		"Student",
		filters={"section": ["in", names], "status": "Active", "docstatus": ["!=", 2]},
		fields=["name", "student_name", "section", "roll_no", "admission_date"],
		order_by="student_name asc",
		limit=0,
	):
		if not student["admission_date"] or getdate(student["admission_date"]) <= today:
			roster[student["section"]].append(student)
	marks = {
		(m["section"], m["student"]): m["status"]
		for m in frappe.get_list(
			"Student Attendance",
			filters={"date": today, "section": ["in", names], "docstatus": 1},
			fields=["student", "section", "status"],
			limit=0,
		)
	}
	for group in groups:
		students = roster[group["name"]]
		for student in students:
			student["mark"] = marks.get((group["name"], student["name"]))
		counts = Counter(s["mark"] for s in students)
		group.update(
			class_label=classes.get(group["school_class"]),
			students=students,
			pending=counts[None],
			present=counts["Present"],
			other_marks={k: counts[k] for k in ("Half Day", "Late", "Leave") if counts[k]},
			absent=counts["Absent"],
		)
	return groups
