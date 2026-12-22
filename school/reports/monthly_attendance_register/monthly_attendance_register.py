import frappe
from frappe import _
from frappe.utils import getdate, get_first_day, get_last_day, nowdate
from datetime import timedelta
from school.permissions import get_permission_query_condition


def get_data(filters=None):
	"""Monthly Attendance Register - matrix view of attendance for a class/section/month"""
	if not frappe.has_permission("Student Attendance", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	filters = filters or {}
	user = frappe.session.user
	month = int(filters.get("month") or nowdate().split("-")[1])
	year = int(filters.get("year") or nowdate().split("-")[0])

	start_date = get_first_day(f"{year}-{month:02d}-01")
	end_date = get_last_day(start_date)

	attendance_cond = get_permission_query_condition("Student Attendance", user)

	conds = ["sa.docstatus = 1", "sa.date BETWEEN %s AND %s"]
	values = [start_date, end_date]

	if attendance_cond:
		conds.append(attendance_cond)

	if filters.get("school_class"):
		conds.append("st.school_class = %s")
		values.append(filters["school_class"])
	if filters.get("section"):
		conds.append("sa.section = %s")
		values.append(filters["section"])

	where_clause = " AND ".join(conds)

	students = frappe.db.sql("""
		SELECT st.name, st.student_name, st.admission_no, st.roll_no, sa.section
		FROM `tabStudent` st
		JOIN `tabStudent Attendance` sa ON sa.student = st.name
		WHERE st.status = 'Active'
		AND {0}
		GROUP BY st.name
		ORDER BY st.roll_no
	""".format(where_clause), tuple(values), as_dict=True)

	attendance = frappe.db.sql("""
		SELECT sa.student, sa.date, sa.status
		FROM `tabStudent Attendance` sa
		WHERE {0}
	""".format(where_clause), tuple(values), as_dict=True)

	att_map = {}
	for a in attendance:
		key = (a.student, str(a.date))
		att_map[key] = a.status

	days = []
	d = start_date
	while d <= end_date:
		days.append(d.strftime("%d"))
		d = d + timedelta(days=1)

	# Build data rows
	data = []
	for s in students:
		row = {
			"student": s.name,
			"student_name": s.student_name,
			"admission_no": s.admission_no,
			"roll_no": s.roll_no,
			"section": s.section,
			"present": 0,
			"absent": 0,
			"leave": 0,
			"late": 0,
			"half_day": 0,
			"total_days": 0,
			"attendance_pct": 0,
		}
		for day in days:
			key = (s.name, start_date.strftime("%Y-%m-") + day)
			status = att_map.get(key, "")
			row["day_" + day] = status
			if status == "Present":
				row["present"] += 1
				row["total_days"] += 1
			elif status == "Absent":
				row["absent"] += 1
				row["total_days"] += 1
			elif status == "Leave":
				row["leave"] += 1
				row["total_days"] += 1
			elif status == "Late":
				row["late"] += 1
				row["total_days"] += 1
			elif status == "Half Day":
				row["half_day"] += 1
				row["total_days"] += 1
		if row["total_days"] > 0:
			row["attendance_pct"] = round((row["present"] + row["late"] + row["half_day"] * 0.5) / row["total_days"] * 100, 2)
		data.append(row)

	columns = [
		{"label": _("Student"), "fieldname": "student", "fieldtype": "Link", "options": "Student", "width": 140},
		{"label": _("Name"), "fieldname": "student_name", "fieldtype": "Data", "width": 160},
		{"label": _("Admission No"), "fieldname": "admission_no", "fieldtype": "Data", "width": 110},
		{"label": _("Roll No"), "fieldname": "roll_no", "fieldtype": "Data", "width": 80},
		{"label": _("Section"), "fieldname": "section", "fieldtype": "Link", "options": "Section", "width": 100},
	] + [
		{"label": day, "fieldname": "day_" + day, "fieldtype": "Data", "width": 40, "align": "center"}
		for day in days
	] + [
		{"label": _("Present"), "fieldname": "present", "fieldtype": "Int", "width": 70},
		{"label": _("Absent"), "fieldname": "absent", "fieldtype": "Int", "width": 70},
		{"label": _("Leave"), "fieldname": "leave", "fieldtype": "Int", "width": 70},
		{"label": _("Late"), "fieldname": "late", "fieldtype": "Int", "width": 70},
		{"label": _("Half Day"), "fieldname": "half_day", "fieldtype": "Int", "width": 80},
		{"label": _("Total"), "fieldname": "total_days", "fieldtype": "Int", "width": 70},
		{"label": _("Attendance %"), "fieldname": "attendance_pct", "fieldtype": "Percent", "width": 100},
	]

	summary = []
	total_present = sum(r["present"] for r in data)
	total_absent = sum(r["absent"] for r in data)
	total_leave = sum(r["leave"] for r in data)
	total_days = sum(r["total_days"] for r in data)
	summary.append({"label": _("Total Students"), "value": len(data), "indicator": "blue"})
	summary.append({"label": _("Total Present"), "value": total_present, "indicator": "green"})
	summary.append({"label": _("Total Absent"), "value": total_absent, "indicator": "red"})
	summary.append({"label": _("Total Leave"), "value": total_leave, "indicator": "blue"})
	if total_days > 0:
		overall_pct = round(total_present / total_days * 100, 2)
		summary.append({"label": _("Overall Attendance %"), "value": overall_pct, "indicator": "green"})

	chart = None
	if data:
		chart = {
			"data": {
				"labels": ["Present", "Absent", "Leave", "Late", "Half Day"],
				"datasets": [{"name": _("Students"), "values": [total_present, total_absent, total_leave, sum(r['late'] for r in data), sum(r['half_day'] for r in data)]}]
			},
			"type": "bar",
			"colors": ["#10b981", "#ef4444", "#3b82f6", "#f59e0b", "#eab308"]
		}

	return {
		"columns": columns,
		"data": data,
		"summary": summary,
		"chart": chart,
		"message": _("Attendance register for {0} {1}").format(start_date.strftime("%B %Y"), ""),
	}
