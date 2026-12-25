"""Scope checks, server-side projections and transaction locks."""

import frappe
from frappe.model.document import Document

from school.fees import _read, _require


def locked(dt: str, name: str) -> Document:
	"""Take a row lock before checking dependent records."""
	_require(name and frappe.db.get_value(dt, name, "name", for_update=True), "Referenced record not found.")
	return frappe.get_doc(dt, name, for_update=True)


def active_student(name: str) -> Document:
	"""Check visibility independently of the Link field query."""
	doc = frappe.get_doc("Student", name)
	doc.check_permission("select" if staff("Store Manager") else "read")
	_require(doc.status == "Active" and doc.docstatus != 2, "Select an active student.")
	return doc


def staff(*roles: str, user: str | None = None) -> bool:
	"""Check explicit school responsibilities."""
	return bool({"School Administrator", *roles}.intersection(frappe.get_roles(user)))


def guardian_student(name: str) -> Document:
	"""Require both an authorized Guardian relationship and Student read permission."""
	user = frappe.session.user
	guardian = frappe.db.get_value("Guardian", {"user": user}, "name")
	if not (
		"Parent" in frappe.get_roles(user)
		and frappe.db.get_single_value("School Settings", "enable_parent_portal")
		and guardian
		and frappe.db.exists(
			"Student Guardian",
			dict(
				parenttype="Student",
				parentfield="guardians",
				guardian=guardian,
				parent=name,
				receives_notifications=1,
			),
		)
	):
		frappe.throw(frappe._("This student is not linked to your account."), frappe.PermissionError)
	return active_student(name)


def linked_children(user: str) -> list[str]:
	"""Resolve current notification links without trusting record ownership."""
	if "Parent" not in frappe.get_roles(user) or not frappe.db.get_single_value(
		"School Settings", "enable_parent_portal"
	):
		return []
	guardian = frappe.db.get_value("Guardian", {"user": user}, "name")
	if not guardian:
		return []
	return frappe.get_all(
		"Student Guardian",
		filters=dict(
			parenttype="Student", parentfield="guardians", guardian=guardian, receives_notifications=1
		),
		pluck="parent",
	)


def family_query(user: str | None = None, doctype: str | None = None, **kwargs: object) -> str:
	"""Restrict Desk and REST projections on records created through the family portal."""
	if doctype not in ("Uniform Request", "Homework Submission"):
		return "1=0"
	role = "Store Manager" if doctype == "Uniform Request" else "Teacher"
	if staff(role, "Principal", user=user):
		if role == "Teacher" and not staff("Principal", user=user):
			return assigned_query(user, doctype)
		return ""
	user = user or frappe.session.user
	values = ", ".join(map(frappe.db.escape, linked_children(user)))
	if not values:
		return "1=0"
	return f"`tab{doctype}`.`owner` = {frappe.db.escape(user)} and `tab{doctype}`.`student` in ({values})"


def assigned_query(user: str | None = None, doctype: str | None = None, **kwargs: object) -> str:
	"""Keep class records restricted to assigned teachers."""
	if staff("Principal", user=user):
		return ""
	user = user or frappe.session.user
	sections = frappe.get_all("Section", filters={"class_teacher": user}, pluck="name")
	if doctype == "School Session":
		return "`tabSchool Session`.`teacher` = " + frappe.db.escape(user)
	if doctype == "School Result":
		ids = frappe.get_all(
			"School Session", filters={"teacher": user, "session_type": "Exam"}, pluck="name"
		)
		field = "exam"
	elif doctype == "Homework Submission":
		ids = (
			frappe.get_all("School Homework", filters={"section": ["in", sections]}, pluck="name")
			if sections
			else []
		)
		field = "homework"
	elif doctype == "School Homework":
		ids = sections
		field = "section"
	else:
		return "1=0"
	values = ", ".join(map(frappe.db.escape, ids))
	return f"`tab{doctype}`.`{field}` in ({values})" if ids else "1=0"


def classroom_permission(
	doc: Document, user: str | None = None, ptype: str | None = None, **kwargs: object
) -> bool:
	"""Check direct visits even if a record ID was supplied outside a list."""
	user = user or frappe.session.user
	if staff("Principal", user=user):
		return True
	if doc.is_new() and ptype == "create":
		return True
	if doc.doctype == "Uniform Request":
		return staff("Store Manager", user=user) or (
			doc.owner == user and doc.student in linked_children(user)
		)
	if doc.doctype == "Homework Submission" and doc.owner == user and doc.student in linked_children(user):
		return True
	if doc.doctype == "School Session":
		return doc.teacher == user
	if doc.doctype == "School Result":
		return bool(doc.exam and frappe.db.get_value("School Session", doc.exam, "teacher") == user)
	section = (
		doc.section
		if doc.doctype == "School Homework"
		else frappe.db.get_value("School Homework", doc.homework, "section")
		if doc.homework
		else None
	)
	return bool(section and frappe.db.get_value("Section", section, "class_teacher") == user)
