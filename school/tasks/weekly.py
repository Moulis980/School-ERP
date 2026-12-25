import frappe
from frappe import _
from frappe.utils import add_days, nowdate


def generate_weekly_reports() -> None:
	"""Generate weekly reports"""
	week_start = add_days(nowdate(), -6)
	week_end = nowdate()

	from school.fee_ledger import ledger, transactions

	company = frappe.defaults.get_user_default("Company")
	fees = ledger({"company": company}) if company else []
	fee_report = [
		frappe._dict(total_collected=r.allocated_amount) for r in transactions(fees, week_start, week_end)
	]
	attendance_report = frappe.get_all(
		"Student Attendance",
		filters={"date": ["between", [week_start, week_end]], "docstatus": 1},
		fields=["section"],
		distinct=True,
	)

	# New admissions
	new_admissions = frappe.get_all(
		"Student",
		filters={"admission_date": ["between", [week_start, week_end]], "status": "Active"},
		fields=["name", "student_name", "admission_no", "school_class", "section", "admission_date"],
	)

	# Send report to administrators
	from school.campus.alerts import users

	admins = list(users("School Administrator"))
	if admins:
		frappe.enqueue(
			"school.api.notifications.send_weekly_report",
			queue="long",
			recipients=admins,
			week_start=week_start,
			week_end=week_end,
			fee_report=fee_report,
			attendance_report=attendance_report,
			new_admissions=new_admissions,
		)
