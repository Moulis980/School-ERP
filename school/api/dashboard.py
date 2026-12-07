import frappe
from frappe import _
from frappe.utils import nowdate, getdate, add_days, get_first_day, get_last_day
from typing import Dict, Any, List


@frappe.whitelist()
def get_dashboard_data() -> Dict[str, Any]:
	"""Get dashboard KPIs"""
	if not frappe.has_permission("Student", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	# Total active students
	total_students = frappe.db.count("Student", {"status": "Active"})

	# New admissions this month
	from frappe.utils import nowdate
	first_day = get_first_day(nowdate())
	new_admissions = frappe.db.count("Student", {
		"status": "Active",
		"admission_date": [">=", first_day]
	})

	# Fee collection today
	from frappe.utils import nowdate
	today = nowdate()
	collected_today = frappe.db.sql("""
		SELECT COALESCE(SUM(paid_amount), 0)
		FROM `tabPayment Entry`
		WHERE posting_date = %s AND docstatus = 1
	""", today)[0][0] or 0

	# Pending dues
	pending_dues = frappe.db.sql("""
		SELECT COALESCE(SUM(balance_amount), 0)
		FROM `tabStudent Fee`
		WHERE status IN ('Pending', 'Partial', 'Overdue') AND docstatus = 1
	""")[0][0] or 0

	# Transport stats
	transport_allocations = frappe.db.count("Transport Allocation", {"status": "Active"})
	bus_capacity = frappe.db.sql("""
		SELECT COALESCE(SUM(seating_capacity), 0)
		FROM `tabVehicle`
		WHERE is_bus = 1
	""")[0][0] or 0

	# Staff count
	total_staff = frappe.db.count("Employee", {"status": "Active"})

	# Stationery stats
	low_stock_count = frappe.db.sql("""
		SELECT COUNT(*)
		FROM `tabBin`
		WHERE actual_qty <= ordered_qty AND actual_qty > 0
	""")[0][0] or 0

	return {
		"students": {
			"total_active": total_students,
			"new_admissions_this_month": new_admissions
		},
		"fees": {
			"collected_today": collected_today,
			"pending_dues": pending_dues
		},
		"transport": {
			"seats_filled": transport_allocations,
			"seats_total": bus_capacity
		},
		"staff": {
			"total": total_staff
		},
		"stationery": {
			"low_stock_count": low_stock_count
		}
	}


@frappe.whitelist()
def get_needs_attention() -> List[Dict[str, Any]]:
	"""Get items needing attention"""
	if not frappe.has_permission("Student", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	items = []

	# Unmarked attendance sections for today
	from frappe.utils import nowdate
	today = nowdate()

	sections_without_attendance = frappe.db.sql("""
		SELECT s.name, s.section_name, c.class_name
		FROM `tabSection` s
		JOIN `tabSchool Class` c ON c.name = s.school_class
		WHERE s.is_active = 1
		AND NOT EXISTS (
			SELECT 1 FROM `tabStudent Attendance` sa
			WHERE sa.section = s.name AND sa.date = %s AND sa.docstatus = 1
		)
		AND EXISTS (
			SELECT 1 FROM `tabStudent` st
			WHERE st.section = s.name AND st.status = 'Active'
		)
		LIMIT 10
	""", today, as_dict=True)

	for sec in sections_without_attendance:
		items.append({
			"level": "red",
			"label": "Unmarked Attendance",
			"detail": f"{sec.class_name} - {sec.section_name}",
			"value": "Today",
			"href": f"/attendance/mark?class={sec.class_name}&section={sec.section_name}"
		})

	# Low attendance students (below 75%)
	low_attendance = frappe.db.sql("""
		SELECT st.name, st.student_name, st.admission_no,
			ROUND(
				(SUM(CASE WHEN sa.status IN ('Present', 'Late', 'Half Day') THEN 1 ELSE 0 END) /
				COUNT(sa.name)) * 100, 2
			) as pct
		FROM `tabStudent` st
		JOIN `tabStudent Attendance` sa ON sa.student = st.name
		WHERE st.status = 'Active'
		AND sa.docstatus = 1
		AND sa.date >= DATE_SUB(%s, INTERVAL 30 DAY)
		GROUP BY st.name
		HAVING pct < 75
		ORDER BY pct ASC
		LIMIT 10
	""", today, as_dict=True)

	for stu in low_attendance:
		items.append({
			"level": "amber",
			"label": "Low Attendance",
			"detail": f"{stu.student_name} ({stu.admission_no})",
			"value": f"{stu.pct}%",
			"href": f"/students/{stu.name}"
		})

	# Fee overdue students
	overdue_students = frappe.get_all(
		"Student Fee",
		filters={"status": "Overdue", "docstatus": 1},
		fields=["student", "student_name", "balance_amount", "due_date"],
		limit=10
	)

	for fee in overdue_students:
		items.append({
			"level": "amber",
			"label": "Fee Overdue",
			"detail": f"{fee.student_name}",
			"value": f"₹{fee.balance_amount:,.2f}",
			"href": f"/fees/accounts?student={fee.student}"
		})

	return items