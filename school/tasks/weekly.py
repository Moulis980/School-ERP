import frappe
from frappe import _
from frappe.utils import nowdate, add_days, get_first_day, get_last_day


def generate_weekly_reports():
	"""Generate weekly reports"""
	week_start = add_days(nowdate(), -7)
	week_end = nowdate()
	
	# Fee collection report
	fee_report = frappe.db.sql("""
		SELECT 
			pe.posting_date,
			SUM(pe.paid_amount) as total_collected
		FROM `tabPayment Entry` pe
		WHERE pe.posting_date BETWEEN %s AND %s
		AND pe.docstatus = 1
		GROUP BY pe.posting_date
		ORDER BY pe.posting_date
	""", (week_start, week_end), as_dict=True)
	
	# Attendance report
	attendance_report = frappe.db.sql("""
		SELECT 
			sa.date,
			sa.section,
			SUM(CASE WHEN sa.status = 'Present' THEN 1 ELSE 0 END) as present,
			SUM(CASE WHEN sa.status = 'Absent' THEN 1 ELSE 0 END) as absent,
			SUM(CASE WHEN sa.status = 'Leave' THEN 1 ELSE 0 END) as leave,
			COUNT(*) as total
		FROM `tabStudent Attendance` sa
		WHERE sa.date BETWEEN %s AND %s
		AND sa.docstatus = 1
		GROUP BY sa.date, sa.section
		ORDER BY sa.date, sa.section
	""", (week_start, week_end), as_dict=True)
	
	# New admissions
	new_admissions = frappe.get_all("Student",
		filters={
			"admission_date": ["between", [week_start, week_end]],
			"status": "Active"
		},
		fields=["name", "student_name", "admission_no", "school_class", "section", "admission_date"]
	)
	
	# Send report to administrators
	admins = frappe.get_all("User", filters={"role": "School Administrator"}, pluck="email")
	if admins:
		frappe.enqueue(
			"school.api.notifications.send_weekly_report",
			queue="long",
			recipients=admins,
			week_start=week_start,
			week_end=week_end,
			fee_report=fee_report,
			attendance_report=attendance_report,
			new_admissions=new_admissions
		)