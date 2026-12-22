import frappe
from frappe import _
from frappe.utils import getdate, nowdate
from school.permissions import get_permission_query_condition


def get_data(filters=None):
	"""Daily Attendance Report - lists attendance records for a date range"""
	if not frappe.has_permission("Student Attendance", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	filters = filters or {}
	user = frappe.session.user
	conds = ["sa.docstatus = 1"]
	values = []

	# Permission-aware: Teacher sees assigned sections, Parent sees own children.
	attendance_cond = get_permission_query_condition("Student Attendance", user)
	if attendance_cond:
		conds.append(attendance_cond)

	if filters.get("from_date"):
		conds.append("sa.date >= %s")
		values.append(filters["from_date"])
	if filters.get("to_date"):
		conds.append("sa.date <= %s")
		values.append(filters["to_date"])
	if filters.get("section"):
		conds.append("sa.section = %s")
		values.append(filters["section"])
	if filters.get("school_class"):
		conds.append("st.school_class = %s")
		values.append(filters["school_class"])
	if filters.get("student"):
		conds.append("sa.student = %s")
		values.append(filters["student"])
	if filters.get("status"):
		conds.append("sa.status = %s")
		values.append(filters["status"])

	where_clause = " AND ".join(conds)

	data = frappe.db.sql("""
		SELECT sa.name as attendance_id,
			sa.date,
			sa.student,
			st.student_name,
			st.admission_no,
			st.school_class,
			sa.section,
			sa.status,
			sa.marked_by,
			sa.marked_on,
			sa.note
		FROM `tabStudent Attendance` sa
		JOIN `tabStudent` st ON st.name = sa.student
		WHERE {0}
		ORDER BY sa.date DESC, st.school_class, sa.section, st.roll_no
	""".format(where_clause), tuple(values), as_dict=True)

	columns = [
		{"label": _("Date"), "fieldname": "date", "fieldtype": "Date", "width": 100},
		{"label": _("Student"), "fieldname": "student", "fieldtype": "Link", "options": "Student", "width": 150},
		{"label": _("Student Name"), "fieldname": "student_name", "fieldtype": "Data", "width": 180},
		{"label": _("Admission No"), "fieldname": "admission_no", "fieldtype": "Data", "width": 120},
		{"label": _("School Class"), "fieldname": "school_class", "fieldtype": "Link", "options": "School Class", "width": 120},
		{"label": _("Section"), "fieldname": "section", "fieldtype": "Link", "options": "Section", "width": 100},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 100},
		{"label": _("Marked By"), "fieldname": "marked_by", "fieldtype": "Link", "options": "User", "width": 130},
		{"label": _("Marked On"), "fieldname": "marked_on", "fieldtype": "Datetime", "width": 150},
		{"label": _("Note"), "fieldname": "note", "fieldtype": "Data", "width": 200},
	]

	# Summary counts
	summary = []
	status_counts = {}
	for row in data:
		status_counts[row.status] = status_counts.get(row.status, 0) + 1

	if status_counts.get("Present"):
		summary.append({"label": _("Present"), "value": status_counts["Present"], "indicator": "green"})
	if status_counts.get("Absent"):
		summary.append({"label": _("Absent"), "value": status_counts["Absent"], "indicator": "red"})
	if status_counts.get("Leave"):
		summary.append({"label": _("Leave"), "value": status_counts["Leave"], "indicator": "blue"})
	if status_counts.get("Late"):
		summary.append({"label": _("Late"), "value": status_counts["Late"], "indicator": "orange"})
	if status_counts.get("Half Day"):
		summary.append({"label": _("Half Day"), "value": status_counts["Half Day"], "indicator": "yellow"})
	summary.append({"label": _("Total Records"), "value": len(data), "indicator": "blue"})

	# Chart data
	chart = None
	if status_counts:
		chart = {
			"data": {
				"labels": list(status_counts.keys()),
				"datasets": [{"name": _("Attendance"), "values": list(status_counts.values())}]
			},
			"type": "pie",
			"colors": ["#10b981", "#ef4444", "#3b82f6", "#f59e0b", "#eab308"]
		}

	return {
		"columns": columns,
		"data": data,
		"summary": summary,
		"chart": chart,
	}
