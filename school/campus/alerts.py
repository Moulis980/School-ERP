"""Role and relationship scoped notifications, deduplicated per document and day."""

from html import escape

import frappe
from frappe.utils import add_days, getdate, nowdate

from school.campus.rules import overdue


def users(role: str) -> set[str]:
	"""Resolve enabled users via Has Role, excluding profiles."""
	ids = frappe.get_all("Has Role", filters={"role": role, "parenttype": "User"}, pluck="parent")
	return (
		set(frappe.get_all("User", filters={"name": ["in", ids], "enabled": 1}, pluck="name"))
		if ids
		else set()
	)


def guardians(student: str | None = None) -> set[str]:
	"""Resolve only opted-in families on an enabled portal."""
	if not frappe.db.get_single_value("School Settings", "enable_parent_portal"):
		return set()
	filters = dict(parenttype="Student", parentfield="guardians", receives_notifications=1)
	if student:
		filters["parent"] = student
	ids = frappe.get_all("Student Guardian", filters=filters, pluck="guardian")
	if not ids:
		return set()
	return users("Parent").intersection(
		frappe.get_all("Guardian", filters={"name": ["in", ids]}, pluck="user")
	)


def notify(dt: str, name: str, recipients: set[str], subject: str) -> None:
	"""Record one alert per recipient without sending private information by email."""
	if not recipients:
		return
	frappe.db.get_value(dt, name, "name", for_update=True)
	for user in recipients:
		key = dict(document_type=dt, document_name=name, for_user=user, subject=subject)
		if not frappe.db.exists("Notification Log", {**key, "creation": [">=", nowdate()]}):
			frappe.get_doc(dict(doctype="Notification Log", type="Alert", **key)).insert()


def send_circular(name: str) -> None:
	"""Queue opt-in email separately for each recipient, without exposing addresses."""
	doc = frappe.get_doc("School Circular", name)
	if (
		doc.docstatus == 1
		and doc.email_guardians
		and doc.audience in ("Families", "Everyone")
		and getdate(doc.publish_on) <= getdate() <= getdate(doc.expires_on)
	):
		for user in guardians():
			email = frappe.db.get_value("User", user, "email")
			if email:
				frappe.sendmail(
					recipients=[email],
					subject=doc.subject,
					message=escape(doc.message).replace("\n", "<br>"),
					reference_doctype=doc.doctype,
					reference_name=name,
				)


def transport_expiry() -> None:
	"""Check school vehicle permits and native driver licences."""
	recipients = users("Transport Manager")
	window = ["between", [nowdate(), add_days(nowdate(), 30)]]
	for dt, filters in (
		("Transport Document", {"status": "Active", "expiry_date": window}),
		("Driver", {"status": "Active", "expiry_date": window}),
	):
		for name in frappe.get_all(dt, filters=filters, pluck="name"):
			notify(dt, name, recipients, frappe._("Transport document expires within 30 days"))


def warranty() -> None:
	"""Surface upcoming warranties on ERPNext assets."""
	recipients = users("Asset Manager")
	for name in frappe.get_all(
		"Asset",
		filters={
			"docstatus": 1,
			"custom_school_warranty_expiry": ["between", [nowdate(), add_days(nowdate(), 30)]],
		},
		pluck="name",
	):
		notify("Asset", name, recipients, frappe._("Asset warranty expires within 30 days"))


def overdue_books() -> None:
	"""Accrue the agreed rate while the loan remains open."""
	for name in frappe.get_all(
		"Library Loan",
		filters={"due_date": ["<", nowdate()], "docstatus": 1, "status": "Issued"},
		pluck="name",
	):
		loan = frappe.db.get_value(
			"Library Loan",
			name,
			["due_date", "daily_rate", "student", "status", "docstatus"],
			as_dict=True,
			for_update=True,
		)
		if loan.status == "Issued" and loan.docstatus == 1 and getdate(loan.due_date) < getdate():
			frappe.db.set_value(
				"Library Loan",
				name,
				"fine_amount",
				overdue(getdate(loan.due_date), getdate(), loan.daily_rate),
			)
			notify(
				"Library Loan",
				name,
				guardians(loan.student),
				frappe._("A library loan is overdue. Check your school portal."),
			)
