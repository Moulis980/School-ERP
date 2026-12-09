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
	first_day = get_first_day(nowdate())
	new_admissions = frappe.db.count("Student", {
		"status": "Active",
		"admission_date": [">=", first_day]
	})

	# Gender distribution
	gender_dist = frappe.db.sql("""
		SELECT gender, COUNT(*) as count
		FROM `tabStudent`
		WHERE status = 'Active'
		GROUP BY gender
	""", as_dict=True)

	# Class-wise student count
	class_dist = frappe.db.sql("""
		SELECT sc.class_name, s.section_name, COUNT(*) as count
		FROM `tabStudent` st
		JOIN `tabSchool Class` sc ON sc.name = st.school_class
		LEFT JOIN `tabSection` s ON s.name = st.section
		WHERE st.status = 'Active'
		GROUP BY sc.class_name, s.section_name
		ORDER BY sc.grade_level, s.section_name
	""", as_dict=True)

	# Fee collection today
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

	# Today's attendance stats
	present_today = frappe.db.count("Student Attendance", {
		"date": today,
		"status": "Present",
		"docstatus": 1
	})
	absent_today = frappe.db.count("Student Attendance", {
		"date": today,
		"status": "Absent",
		"docstatus": 1
	})
	leave_today = frappe.db.count("Student Attendance", {
		"date": today,
		"status": "Leave",
		"docstatus": 1
	})
	late_today = frappe.db.count("Student Attendance", {
		"date": today,
		"status": "Late",
		"docstatus": 1
	})
	half_day_today = frappe.db.count("Student Attendance", {
		"date": today,
		"status": "Half Day",
		"docstatus": 1
	})
	
	total_marked_today = present_today + absent_today + leave_today + late_today + half_day_today
	attendance_pct_today = 0
	if total_students > 0:
		attendance_pct_today = round((present_today + late_today + half_day_today * 0.5) / total_students * 100, 2)

	# Unmarked classes
	unmarked_sections = frappe.db.sql("""
		SELECT COUNT(*) as count
		FROM `tabSection` s
		WHERE s.is_active = 1
		AND NOT EXISTS (
			SELECT 1 FROM `tabStudent Attendance` sa
			WHERE sa.section = s.name AND sa.date = %s AND sa.docstatus = 1
		)
		AND EXISTS (
			SELECT 1 FROM `tabStudent` st
			WHERE st.section = s.name AND st.status = 'Active'
		)
	""", today)[0][0] or 0

	# Low attendance students (below 75% in last 30 days)
	low_attendance_count = frappe.db.sql("""
		SELECT COUNT(DISTINCT st.name) as count
		FROM `tabStudent` st
		JOIN `tabStudent Attendance` sa ON sa.student = st.name
		WHERE st.status = 'Active'
		AND sa.docstatus = 1
		AND sa.date >= DATE_SUB(%s, INTERVAL 30 DAY)
		GROUP BY st.name
		HAVING (SUM(CASE WHEN sa.status IN ('Present', 'Late', 'Half Day') THEN 1 ELSE 0 END) / COUNT(sa.name)) * 100 < 75
	""", today)[0][0] or 0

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
			"new_admissions_this_month": new_admissions,
			"gender_distribution": gender_dist,
			"class_distribution": class_dist
		},
		"attendance": {
			"present_today": present_today,
			"absent_today": absent_today,
			"leave_today": leave_today,
			"late_today": late_today,
			"half_day_today": half_day_today,
			"attendance_percentage_today": attendance_pct_today,
			"unmarked_sections": unmarked_sections,
			"low_attendance_students": low_attendance_count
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


@frappe.whitelist()
def get_chart_data(chart_name: str = None, filters: str = None, from_date: str = None, to_date: str = None, **kwargs) -> Dict[str, Any]:
	"""Override for dashboard chart data"""
	if not frappe.has_permission("Student", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	
	# Get the original chart
	if chart_name:
		chart = frappe.get_doc("Dashboard Chart", chart_name)
		# Apply custom logic for school-specific charts
		if chart.chart_name == "Student Admissions":
			return _get_admissions_chart_data(from_date, to_date)
		elif chart.chart_name == "Fee Collection":
			return _get_fee_collection_chart_data(from_date, to_date)
		elif chart.chart_name == "Attendance Trend":
			return _get_attendance_trend_chart_data(from_date, to_date)
	
	return {"labels": [], "datasets": []}


def _get_admissions_chart_data(from_date: str = None, to_date: str = None) -> Dict[str, Any]:
	"""Get admissions chart data"""
	if not from_date:
		from_date = get_first_day(add_days(nowdate(), -180))
	if not to_date:
		to_date = nowdate()
	
	data = frappe.db.sql("""
		SELECT DATE_FORMAT(admission_date, '%%Y-%%m') as month, COUNT(*) as count
		FROM `tabStudent`
		WHERE admission_date BETWEEN %s AND %s
		GROUP BY DATE_FORMAT(admission_date, '%%Y-%%m')
		ORDER BY month
	""", (from_date, to_date), as_dict=True)
	
	labels = [d.month for d in data]
	values = [d.count for d in data]
	
	return {
		"labels": labels,
		"datasets": [{
			"name": "Admissions",
			"values": values
		}]
	}


def _get_fee_collection_chart_data(from_date: str = None, to_date: str = None) -> Dict[str, Any]:
	"""Get fee collection chart data"""
	if not from_date:
		from_date = get_first_day(add_days(nowdate(), -180))
	if not to_date:
		to_date = nowdate()
	
	data = frappe.db.sql("""
		SELECT DATE_FORMAT(posting_date, '%%Y-%%m') as month, COALESCE(SUM(paid_amount), 0) as total
		FROM `tabPayment Entry`
		WHERE posting_date BETWEEN %s AND %s AND docstatus = 1
		GROUP BY DATE_FORMAT(posting_date, '%%Y-%%m')
		ORDER BY month
	""", (from_date, to_date), as_dict=True)
	
	labels = [d.month for d in data]
	values = [float(d.total) for d in data]
	
	return {
		"labels": labels,
		"datasets": [{
			"name": "Fee Collection",
			"values": values
		}]
	}


def _get_attendance_trend_chart_data(from_date: str = None, to_date: str = None) -> Dict[str, Any]:
	"""Get attendance trend chart data"""
	if not from_date:
		from_date = get_first_day(add_days(nowdate(), -90))
	if not to_date:
		to_date = nowdate()
	
	data = frappe.db.sql("""
		SELECT date,
			SUM(CASE WHEN status = 'Present' THEN 1 ELSE 0 END) as present,
			SUM(CASE WHEN status = 'Absent' THEN 1 ELSE 0 END) as absent,
			COUNT(*) as total
		FROM `tabStudent Attendance`
		WHERE date BETWEEN %s AND %s AND docstatus = 1
		GROUP BY date
		ORDER BY date
	""", (from_date, to_date), as_dict=True)
	
	labels = [str(d.date) for d in data]
	present = [d.present for d in data]
	absent = [d.absent for d in data]
	pct = [round((d.present + d.absent * 0) / d.total * 100, 2) if d.total > 0 else 0 for d in data]
	
	return {
		"labels": labels,
		"datasets": [
			{"name": "Present", "values": present},
			{"name": "Absent", "values": absent},
			{"name": "Percentage", "values": pct}
		]
	}