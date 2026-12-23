"""Daily billing work. Never submit financial records in a scheduled job."""

import frappe
from frappe.utils import add_days, cint, getdate

from school.fee_ledger import ledger
from school.fees import _key


def reminders() -> None:
	"""Queue generic in-app notices for authorized guardians, without amounts in email."""
	settings = frappe.get_single("School Settings")
	if not settings.enable_parent_portal or not settings.get("enable_fee_reminders"):
		return
	today = getdate()
	dates = {
		add_days(today, cint(settings.fee_reminder_days)): "Upcoming",
		add_days(today, -7): "Overdue",
		today: "Due Today",
	}
	for fee in ledger({"due_date": ["in", list(dates)]}):
		if fee.balance_amount <= 0:
			continue
		frappe.db.get_value("Student Fee", fee.name, "name", for_update=True)
		if frappe.db.exists("Fee Reminder Log", {"student_fee": fee.name, "date": today}):
			continue
		guardians = frappe.get_all(
			"Student Guardian",
			filters={
				"parenttype": "Student",
				"parentfield": "guardians",
				"parent": fee.student,
				"receives_notifications": 1,
			},
			pluck="guardian",
		)
		if not guardians:
			continue
		users = frappe.get_all("Guardian", filters={"name": ["in", guardians]}, pluck="user")
		sent = False
		for user in set(users):
			if user and "Parent" in frappe.get_roles(user) and frappe.db.get_value("User", user, "enabled"):
				frappe.get_doc(
					dict(
						doctype="Notification Log",
						for_user=user,
						type="Alert" if frappe.db.exists("Notification Type", "Alert") else None,
						subject=frappe._("Please review outstanding school fees in your family portal."),
						link="/parent",
					)
				).insert()
				sent = True
		if sent:
			frappe.get_doc(
				dict(
					doctype="Fee Reminder Log",
					student_fee=fee.name,
					date=today,
					reminder_type=dates[getdate(fee.due_date)],
				)
			).insert()


def late_drafts() -> None:
	"""Only one draft per overdue original. An active fee head must opt in."""
	if not frappe.db.get_single_value("School Settings", "late_fee_enabled"):
		return
	heads = frappe.get_all("Fee Head", filters={"is_active": 1, "late_fee_amount": [">", 0]}, pluck="name")
	if not heads:
		return
	for fee in ledger({"fee_head": ["in", heads], "due_date": ["<", getdate()]}):
		if fee.late_fee_for or fee.status != "Overdue":
			continue
		key = _key(fee.student, fee.fee_structure, fee.instalment_no, True)
		if frappe.db.exists("Student Fee", {"billing_key": key}):
			continue
		frappe.db.savepoint("school_late")
		try:
			frappe.get_doc(
				dict(
					doctype="Student Fee",
					student=fee.student,
					fee_structure=fee.fee_structure,
					instalment_no=fee.instalment_no,
					late_fee_for=fee.name,
					posting_date=getdate(),
				)
			).insert()
		except (frappe.ValidationError, frappe.DuplicateEntryError, frappe.UniqueValidationError):
			frappe.db.rollback(save_point="school_late")
			frappe.log_error(title=f"Review late fee for {fee.name}", message=frappe.get_traceback())
