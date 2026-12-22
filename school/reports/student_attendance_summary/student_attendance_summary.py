import frappe
from frappe import _
from frappe.utils import getdate, nowdate
from school.permissions import get_permission_query_condition


def get_data(filters=None):
	"""Student Attendance Summary - per-student attendance statistics"""
	if not frappe.has_permission("Student Attendance", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	filters = filters or {}
	user = frappe.session.user
	conds = ["sa.docstatus = 1", "st.status = 'Active'", "st.docstatus = 1"]
	values = []

	# Permission-aware: Teacher sees assigned sections, Parent sees own children.
	student_cond = get_permission_query_condition("Student", user)
	if student_cond:
		conds.append(student_cond)

	if filters.get("student"):
		conds.append("st.name = %s")
		values.append(filters["student"])
	if filters.get("academic_year"):
		conds.append("st.academic_year = %s")
		values.append(filters["academic_year"])
	if filters.get("school_class"):
		conds.append("st.school_class = %s")
		values.append(filters["school_class"])
	if filters.get("section"):
		conds.append("st.section = %s")
		values.append(filters["section"])
	if filters.get("from_date"):
		conds.append("sa.date >= %s")
		values.append(filters["from_date"])
	if filters.get("to_date"):
		conds.append("sa.date <= %s")
		values.append(filters["to_date"])

	where_clause = " AND ".join(conds)

	data = frappe.db.sql("""
		SELECT st.name as student,
			st.student_name,
			st.admission_no,
			st.school_class,
			st.section,
			COUNT(sa.name) as total_marked,
			SUM(CASE WHEN sa.status = 'Present' THEN 1 ELSE 0 END) as present,
			SUM(CASE WHEN sa.status = 'Absent' THEN 1 ELSE 0 END) as absent,
			SUM(CASE WHEN sa.status = 'Leave' THEN 1 ELSE 0 END) as leave,
			SUM(CASE WHEN sa.status = 'Late' THEN 1 ELSE 0 END) as late,
			SUM(CASE WHEN sa.status = 'Half Day' THEN 1 ELSE 0 END) as half_day,
			MIN(sa.date) as first_date,
			MAX(sa.date) as last_date
		FROM `tabStudent` st
		LEFT JOIN `tabStudent Attendance` sa ON sa.student = st.name AND sa.docstatus = 1
		WHERE {0}
		GROUP BY st.name
		ORDER BY st.school_class, st.section, st.roll_no
	""".format(where_clause), tuple(values), as_dict=True)

	for row in data:
		total = row.total_marked or 0
		if total > 0:
			row.attendance_pct = round((row.present + row.late + row.half_day * 0.5) / total * 100, 2)
		else:
			row.attendance_pct = 0
			row.present = 0
			row.absent = 0
			row.leave = 0
			row.late = 0
			row.half_day = 0

	columns = [
		{"label": _("Student"), "fieldname": "student", "fieldtype": "Link", "options": "Student", "width": 140},
		{"label": _("Student Name"), "fieldname": "student_name", "fieldtype": "Data", "width": 160},
		{"label": _("Admission No"), "fieldname": "admission_no", "fieldtype": "Data", "width": 110},
		{"label": _("School Class"), "fieldname": "school_class", "fieldtype": "Link", "options": "School Class", "width": 120},
		{"label": _("Section"), "fieldname": "section", "fieldtype": "Link", "options": "Section", "width": 100},
		{"label": _("Total Marked"), "fieldname": "total_marked", "fieldtype": "Int", "width": 90},
		{"label": _("Present"), "fieldname": "present", "fieldtype": "Int", "width": 80},
		{"label": _("Absent"), "fieldname": "absent", "fieldtype": "Int", "width": 80},
		{"label": _("Leave"), "fieldname": "leave", "fieldtype": "Int", "width": 80},
		{"label": _("Late"), "fieldname": "late", "fieldtype": "Int", "width": 70},
		{"label": _("Half Day"), "fieldname": "half_day", "fieldtype": "Int", "width": 80},
		{"label": _("Attendance %"), "fieldname": "attendance_pct", "fieldtype": "Percent", "width": 110},
		{"label": _("First Date"), "fieldname": "first_date", "fieldtype": "Date", "width": 100},
		{"label": _("Last Date"), "fieldname": "last_date", "fieldtype": "Date", "width": 100},
	]

	summary = []
	total_students = len(data)
	total_present = sum(r.present or 0 for r in data)
	total_absent = sum(r.absent or 0 for r in data)
	total_leave = sum(r.leave or 0 for r in data)
	total_marked = sum(r.total_marked or 0 for r in data)
	summary.append({"label": _("Total Students"), "value": total_students, "indicator": "blue"})
	summary.append({"label": _("Total Attendance Records"), "value": total_marked, "indicator": "blue"})
	summary.append({"label": _("Total Present"), "value": total_present, "indicator": "green"})
	summary.append({"label": _("Total Absent"), "value": total_absent, "indicator": "red"})
	if total_marked > 0:
		overall_pct = round(total_present / total_marked * 100, 2)
		summary.append({"label": _("Overall Attendance %"), "value": overall_pct, "indicator": "green"})

	chart = None
	if data:
		chart = {
			"data": {
				"labels": ["Present", "Absent", "Leave", "Late", "Half Day"],
				"datasets": [{"name": _("Records"), "values": [total_present, total_absent, total_leave, sum(r.late or 0 for r in data), sum(r.half_day or 0 for r in data)]}]
			},
			"type": "bar",
			"colors": ["#10b981", "#ef4444", "#3b82f6", "#f59e0b", "#eab308"]
		}

	return {
		"columns": columns,
		"data": data,
		"summary": summary,
		"chart": chart,
	}
