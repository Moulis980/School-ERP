import frappe
from frappe import _
from frappe.utils import nowdate, getdate, add_days, get_first_day, get_last_day
from typing import Dict, Any, List, Optional
from school.permissions import get_permission_query_condition


def _permitted_names(doctype: str, user: str = None) -> Optional[List[str]]:
	"""Return list of permitted document names for the user, or None if unrestricted."""
	if not user:
		user = frappe.session.user
	condition = get_permission_query_condition(doctype, user)
	if not condition:
		return None
	rows = frappe.db.sql(
		f"SELECT name FROM `tab{doctype}` WHERE {condition}", as_dict=True
	)
	return [r.name for r in rows]


def _apply_permission(filters: dict, doctype: str, user: str = None) -> dict:
	"""Add a name IN (permitted) filter when the doctype has a permission restriction."""
	if not user:
		user = frappe.session.user
	names = _permitted_names(doctype, user)
	if names is None:
		return filters
	filters = dict(filters)
	if names:
		filters["name"] = ["in", names]
	else:
		filters["name"] = ["in", []]
	return filters


def _permission_name_filter(doctype: str, alias: str, user: str = None):
	"""Return (sql_fragment, values) to restrict by permitted names, or ("", [])."""
	if not user:
		user = frappe.session.user
	names = _permitted_names(doctype, user)
	if names is None:
		return "", []
	if not names:
		return " AND 1=0", []
	placeholders = ", ".join(["%s"] * len(names))
	return f" AND `{alias}`.`name` IN ({placeholders})", list(names)


@frappe.whitelist()
def get_dashboard_data() -> Dict[str, Any]:
	"""Get dashboard KPIs"""
	if not (frappe.has_permission("Student", "read") and {"School Administrator","Principal"} & set(frappe.get_roles())):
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

	from school.fee_ledger import company_totals, staff_can_read

	today = nowdate()
	company = frappe.defaults.get_user_default("Company")
	collected_today = pending_dues = 0
	if company and staff_can_read():
		received, returned, pending_dues = company_totals(company, today)
		collected_today = received - returned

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
	low_attendance_rows = frappe.db.sql("""
		SELECT COUNT(DISTINCT st.name) as count
		FROM `tabStudent` st
		JOIN `tabStudent Attendance` sa ON sa.student = st.name
		WHERE st.status = 'Active'
		AND sa.docstatus = 1
		AND sa.date >= DATE_SUB(%s, INTERVAL 30 DAY)
		GROUP BY st.name
		HAVING (SUM(CASE WHEN sa.status IN ('Present', 'Late', 'Half Day') THEN 1 ELSE 0 END) / COUNT(sa.name)) * 100 < 75
	""", today)
	low_attendance_count = len(low_attendance_rows)

	transport_allocations = bus_capacity = 0
	if frappe.has_permission("Transport Allocation","read"):
		transport_allocations = len(frappe.get_list("Transport Allocation",filters={"docstatus":1,"start_date":["<=",today],"end_date":[">=",today]},pluck="name",limit=0))
		buses = frappe.get_list("School Bus Route",pluck="vehicle",limit=0)
		if buses:
			bus_capacity = sum(c or 0 for c in frappe.get_all("Vehicle", filters={"name": ["in", buses]}, pluck="custom_school_seats"))
	from school.campus.dashboard import summary
	campus = summary(today)

	from school.stationery.overview import low_stock_count, stock_visible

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
		} if company and staff_can_read() else None,
		"transport": {
			"seats_filled": transport_allocations,
			"seats_total": bus_capacity
		},
		"campus": campus,
		"staff": {"total":campus["active_staff"]} if "active_staff" in campus else None,
		"stationery": {
			"low_stock_count": low_stock_count()
		} if stock_visible() else None
	}


@frappe.whitelist()
def get_needs_attention() -> List[Dict[str, Any]]:
	"""Get items needing attention"""
	if not (frappe.has_permission("Student", "read") and {"School Administrator","Principal"} & set(frappe.get_roles())):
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
			"href": "/school/attendance/mark"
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
			"href": f"/school/students/{stu.name}"
		})

	from school.fee_ledger import ledger, staff_can_read

	company = frappe.defaults.get_user_default("Company")
	if company and staff_can_read():
		overdue = [f for f in ledger({"company": company}) if f.status == "Overdue"]
		for fee in overdue[:10]:
			items.append({
				"level": "amber", "label": _("Fee Overdue"), "detail": fee.student,
				"value": f"{fee.currency} {fee.balance_amount:,.2f}",
				"href": f"/desk/student-fee/{fee.name}",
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
		chart_key = (chart.chart_name or chart.name).lower()
		if "admission" in chart_key:
			return _get_admissions_chart_data(from_date, to_date)
		elif "fee" in chart_key:
			return _get_fee_collection_chart_data(from_date, to_date)
		elif "attendance trend" in chart_key:
			return _get_attendance_trend_chart_data(from_date, to_date)
		elif chart_key == "class-wise student distribution":
			return get_class_wise_student_distribution()
		elif chart_key == "gender-wise student distribution":
			return get_gender_wise_student_distribution()
		elif chart_key == "daily attendance trend":
			return get_daily_attendance_trend()
		elif chart_key == "today's attendance status distribution":
			return get_todays_attendance_status_distribution()
		elif chart_key == "monthly admission trend":
			return get_monthly_admission_trend()
	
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
	
	from collections import Counter
	from school.fee_ledger import ledger, staff_can_read, transactions

	company = frappe.defaults.get_user_default("Company")
	totals = Counter()
	if company and staff_can_read():
		for row in transactions(ledger({"company": company}), from_date, to_date):
			totals[str(row.posting_date)[:7]] += row.allocated_amount
	labels = sorted(totals)
	values = [round(totals[key], 2) for key in labels]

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


@frappe.whitelist()
def get_total_active_students() -> int:
	"""Number card: total active students"""
	if not frappe.has_permission("Student", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return frappe.db.count("Student", _apply_permission({"status": "Active"}, "Student"))


@frappe.whitelist()
def get_total_active_classes() -> int:
	"""Number card: total active classes"""
	if not frappe.has_permission("School Class", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return frappe.db.count("School Class", _apply_permission({"is_active": 1}, "School Class"))


@frappe.whitelist()
def get_total_active_sections() -> int:
	"""Number card: total active sections"""
	if not frappe.has_permission("Section", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return frappe.db.count("Section", _apply_permission({"is_active": 1}, "Section"))


@frappe.whitelist()
def get_new_admissions_this_month() -> int:
	"""Number card: new admissions this month"""
	if not frappe.has_permission("Student", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	first_day = get_first_day(nowdate())
	return frappe.db.count(
		"Student", _apply_permission({"status": "Active", "admission_date": [">=", first_day]}, "Student")
	)


@frappe.whitelist()
def get_students_present_today() -> int:
	"""Number card: students present today"""
	if not frappe.has_permission("Student Attendance", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	today = nowdate()
	return frappe.db.count(
		"Student Attendance",
		_apply_permission({"date": today, "status": "Present", "docstatus": 1}, "Student Attendance"),
	)


@frappe.whitelist()
def get_students_absent_today() -> int:
	"""Number card: students absent today"""
	if not frappe.has_permission("Student Attendance", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	today = nowdate()
	return frappe.db.count(
		"Student Attendance",
		_apply_permission({"date": today, "status": "Absent", "docstatus": 1}, "Student Attendance"),
	)


@frappe.whitelist()
def get_students_on_leave_today() -> int:
	"""Number card: students on leave today"""
	if not frappe.has_permission("Student Attendance", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	today = nowdate()
	return frappe.db.count(
		"Student Attendance",
		_apply_permission({"date": today, "status": "Leave", "docstatus": 1}, "Student Attendance"),
	)


@frappe.whitelist()
def get_todays_attendance_percentage() -> float:
	"""Number card: today's attendance percentage"""
	if not frappe.has_permission("Student Attendance", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	today = nowdate()
	base = _apply_permission({"date": today, "docstatus": 1}, "Student Attendance")
	total = frappe.db.count("Student Attendance", base)
	if total == 0:
		return 0
	present = frappe.db.count(
		"Student Attendance",
		_apply_permission(
			{"date": today, "status": ["in", ["Present", "Late", "Half Day"]], "docstatus": 1},
			"Student Attendance",
		),
	)
	return round(present / total * 100, 2)


@frappe.whitelist()
def get_class_wise_student_distribution() -> Dict[str, Any]:
	"""Dashboard chart: class-wise student distribution"""
	if not frappe.has_permission("Student", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	perm_sql, perm_values = _permission_name_filter("Student","st")
	data = frappe.db.sql(f"""
		SELECT CONCAT(sc.class_name, ' - ', COALESCE(s.section_name, 'N/A')) as label,
			COUNT(*) as value
		FROM `tabStudent` st
		JOIN `tabSchool Class` sc ON sc.name = st.school_class
		LEFT JOIN `tabSection` s ON s.name = st.section
		WHERE st.status = 'Active' {perm_sql}
		GROUP BY sc.class_name, s.section_name
		ORDER BY sc.grade_level, s.section_name
	""", tuple(perm_values), as_dict=True)
	labels = [d.label for d in data]
	values = [d.value for d in data]
	return {
		"labels": labels,
		"datasets": [{
			"name": "Students",
			"values": values
		}]
	}


@frappe.whitelist()
def get_gender_wise_student_distribution() -> Dict[str, Any]:
	"""Dashboard chart: gender-wise student distribution"""
	if not frappe.has_permission("Student", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	perm_sql, perm_values = _permission_name_filter("Student", "st")
	data = frappe.db.sql(f"""
		SELECT gender as label, COUNT(*) as value
		FROM `tabStudent` st
		WHERE st.status = 'Active' {perm_sql}
		GROUP BY gender
		ORDER BY value DESC
	""", tuple(perm_values), as_dict=True)
	labels = [d.label for d in data]
	values = [d.value for d in data]
	return {
		"labels": labels,
		"datasets": [{
			"name": "Students",
			"values": values
		}]
	}


@frappe.whitelist()
def get_daily_attendance_trend() -> Dict[str, Any]:
	"""Dashboard chart: daily attendance trend (last 7 days)"""
	if not frappe.has_permission("Student Attendance", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	from frappe.utils import add_days
	today = nowdate()
	from_date = add_days(today, -6)
	perm_sql, perm_values = _permission_name_filter("Student Attendance", "sa")
	data = frappe.db.sql(f"""
		SELECT date as label,
			SUM(CASE WHEN status IN ('Present', 'Late', 'Half Day') THEN 1 ELSE 0 END) as present,
			SUM(CASE WHEN status = 'Absent' THEN 1 ELSE 0 END) as absent
		FROM `tabStudent Attendance` sa
		WHERE date BETWEEN %s AND %s AND docstatus = 1 {perm_sql}
		GROUP BY date
		ORDER BY date
	""", (from_date, today, *perm_values), as_dict=True)
	labels = [str(d.label) for d in data]
	present = [d.present for d in data]
	absent = [d.absent for d in data]
	return {
		"labels": labels,
		"datasets": [
			{"name": "Present", "values": present},
			{"name": "Absent", "values": absent}
		]
	}


@frappe.whitelist()
def get_todays_attendance_status_distribution() -> Dict[str, Any]:
	"""Dashboard chart: today's attendance status distribution"""
	if not frappe.has_permission("Student Attendance", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	today = nowdate()
	perm_sql, perm_values = _permission_name_filter("Student Attendance", "sa")
	data = frappe.db.sql(f"""
		SELECT sa.status as label, COUNT(*) as value
		FROM `tabStudent Attendance` sa
		WHERE sa.date = %s And sa.docstatus = 1 {perm_sql}
		GROUP BY sa.status
		ORDER BY value DESC
	""", (today, *perm_values), as_dict=True)
	labels = [d.label for d in data]
	values = [d.value for d in data]
	return {
		"labels": labels,
		"datasets": [{
			"name": "Students",
			"values": values
		}]
	}


@frappe.whitelist()
def get_monthly_admission_trend() -> Dict[str, Any]:
	"""Dashboard chart: monthly admission trend (last 6 months)"""
	if not frappe.has_permission("Student", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	from frappe.utils import add_months
	today = nowdate()
	from_date = add_months(today, -5)
	from_first = get_first_day(from_date)
	perm_sql, perm_values = _permission_name_filter("Student", "st")
	data = frappe.db.sql(f"""
		SELECT DATE_FORMAT(admission_date, '%%Y-%%m') as label, COUNT(*) as value
		FROM `tabStudent` st
		WHERE admission_date BETWEEN %s AND %s AND status = 'Active' {perm_sql}
		GROUP BY DATE_FORMAT(admission_date, '%%Y-%%m')
		ORDER BY label
	""", (from_first, today, *perm_values), as_dict=True)
	labels = [d.label for d in data]
	values = [d.value for d in data]
	return {
		"labels": labels,
		"datasets": [{
			"name": "Admissions",
			"values": values
		}]
	}