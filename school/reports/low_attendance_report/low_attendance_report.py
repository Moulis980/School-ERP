import frappe
from frappe import _
from frappe.utils import getdate, nowdate, flt
from school.permissions import get_permission_query_condition


def get_data(filters=None):
	"""Low Attendance Report - students below attendance percentage threshold"""
	if not frappe.has_permission("Student Attendance", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	filters = filters or {}
	user = frappe.session.user
	threshold = flt(filters.get("attendance_percentage_threshold") or 75)
	conds = ["sa.docstatus = 1", "st.status = 'Active'", "st.docstatus = 1"]
	values = []

	# Permission-aware: Teacher sees assigned sections, Parent sees own children.
	student_cond = get_permission_query_condition("Student", user)
	if student_cond:
		conds.append(student_cond)

	if filters.get("from_date"):
		conds.append("sa.date >= %s")
		values.append(filters["from_date"])
	if filters.get("to_date"):
		conds.append("sa.date <= %s")
		values.append(filters["to_date"])
	if filters.get("school_class"):
		conds.append("st.school_class = %s")
		values.append(filters["school_class"])
	if filters.get("section"):
		conds.append("st.section = %s")
		values.append(filters["section"])
	if filters.get("student"):
		conds.append("st.name = %s")
		values.append(filters["student"])

	where_clause = " AND ".join(conds)

	data = frappe.db.sql("""
		SELECT st.name as student,
			st.student_name,
			st.admission_no,
			st.school_class,
			st.section,
			COUNT(sa.name) as total_marked,
			SUM(CASE WHEN sa.status IN ('Present', 'Late', 'Half Day') THEN 1 ELSE 0 END) as present_count,
			SUM(CASE WHEN sa.status = 'Absent' THEN 1 ELSE 0 END) as absent_count,
			SUM(CASE WHEN sa.status = 'Leave' THEN 1 ELSE 0 END) as leave_count
		FROM `tabStudent` st
		LEFT JOIN `tabStudent Attendance` sa ON sa.student = st.name AND sa.docstatus = 1
		WHERE {0}
		GROUP BY st.name
		HAVING total_marked > 0
	""".format(where_clause), tuple(values), as_dict=True)

	low_students = []
	for row in data:
		total = row.total_marked or 0
		present = row.present_count or 0
		absent = row.absent_count or 0
		leave = row.leave_count or 0
		pct = round(present / total * 100, 2) if total > 0 else 0
		if pct < threshold:
			low_students.append({
				"student": row.student,
				"student_name": row.student_name,
				"admission_no": row.admission_no,
				"school_class": row.school_class,
				"section": row.section,
				"total_marked": total,
				"present": present,
				"absent": absent,
				"leave": leave,
				"attendance_pct": pct,
				"shortfall": round(threshold - pct, 2),
			})

	low_students.sort(key=lambda x: x["attendance_pct"])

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
		{"label": _("Attendance %"), "fieldname": "attendance_pct", "fieldtype": "Percent", "width": 110},
		{"label": _("Threshold %"), "fieldname": "threshold", "fieldtype": "Percent", "width": 100, "default": threshold},
		{"label": _("Shortfall %"), "fieldname": "shortfall", "fieldtype": "Percent", "width": 100},
	]

	for row in low_students:
		row["threshold"] = threshold

	summary = []
	summary.append({"label": _("Threshold %"), "value": threshold, "indicator": "blue"})
	summary.append({"label": _("Students Below Threshold"), "value": len(low_students), "indicator": "red"})

	chart = None
	if low_students:
		chart = {
			"data": {
				"labels": [s["student_name"] for s in low_students[:10]],
				"datasets": [{"name": _("Attendance %"), "values": [s["attendance_pct"] for s in low_students[:10]]}]
			},
			"type": "bar",
			"colors": ["#ef4444"] * min(len(low_students), 10)
		}

	return {
		"columns": columns,
		"data": low_students,
		"summary": summary,
		"chart": chart,
		"message": _("Students with attendance below {0}%").format(threshold),
	}
