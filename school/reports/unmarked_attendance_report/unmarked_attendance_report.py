import frappe
from frappe import _
from frappe.utils import getdate, nowdate
from school.permissions import get_permission_query_condition


def get_data(filters=None):
	"""Unmarked Attendance Report - sections where attendance is not marked for given dates"""
	if not frappe.has_permission("Student Attendance", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	filters = filters or {}
	user = frappe.session.user
	conds = ["s.is_active = 1"]
	values = []

	# Permission-aware: Teacher sees assigned sections, Parent sees own children.
	section_cond = get_permission_query_condition("Section", user)
	if section_cond:
		conds.append(section_cond)

	if filters.get("section"):
		conds.append("s.name = %s")
		values.append(filters["section"])
	if filters.get("school_class"):
		conds.append("s.school_class = %s")
		values.append(filters["school_class"])
	if filters.get("from_date"):
		conds.append("d.date >= %s")
		values.append(filters["from_date"])
	if filters.get("to_date"):
		conds.append("d.date <= %s")
		values.append(filters["to_date"])

	# Default to today if no dates provided
	if not filters.get("from_date") and not filters.get("to_date"):
		conds.append("d.date = %s")
		values.append(nowdate())

	where_clause = " AND ".join(conds)

	# Get all active sections with students
	sections = frappe.db.sql("""
		SELECT s.name as section_name,
			s.section_name as section_title,
			c.class_name,
			c.name as school_class
		FROM `tabSection` s
		JOIN `tabSchool Class` c ON c.name = s.school_class
		WHERE s.is_active = 1
	""", as_dict=True)

	# Get dates that have attendance marked for each section
	if filters.get("from_date") or filters.get("to_date"):
		date_conds = ["sa.docstatus = 1"]
		date_values = []
		if filters.get("from_date"):
			date_conds.append("sa.date >= %s")
			date_values.append(filters["from_date"])
		if filters.get("to_date"):
			date_conds.append("sa.date <= %s")
			date_values.append(filters["to_date"])
		date_where = " AND ".join(date_conds)

		marked = frappe.db.sql("""
			SELECT DISTINCT sa.section, sa.date
			FROM `tabStudent Attendance` sa
			WHERE {0}
		""".format(date_where), tuple(date_values), as_dict=True)
	else:
		today = nowdate()
		marked = frappe.db.sql("""
			SELECT DISTINCT sa.section, sa.date
			FROM `tabStudent Attendance` sa
			WHERE sa.docstatus = 1 AND sa.date = %s
		""", today, as_dict=True)

	marked_set = set()
	for m in marked:
		marked_set.add((m.section, str(m.date)))

	# Determine which dates to check
	if filters.get("from_date") and filters.get("to_date"):
		from frappe.utils import getdate, add_days
		dates_to_check = []
		cur = getdate(filters["from_date"])
		end = getdate(filters["to_date"])
		while cur <= end:
			dates_to_check.append(cur.strftime("%Y-%m-%d"))
			cur = add_days(cur, 1)
	elif filters.get("from_date"):
		dates_to_check = [filters["from_date"]]
	elif filters.get("to_date"):
		dates_to_check = [filters["to_date"]]
	else:
		dates_to_check = [nowdate()]

	unmarked = []
	for sec in sections:
		# Check if section has any active students
		has_students = frappe.db.exists("Student", {
			"section": sec.name,
			"status": "Active"
		})
		if not has_students:
			continue
		for date_str in dates_to_check:
			if (sec.name, date_str) not in marked_set:
				unmarked.append({
					"section": sec.name,
					"section_title": sec.section_title,
					"school_class": sec.school_class,
					"class_name": sec.class_name,
					"date": date_str,
					"status": "Unmarked",
				})

	columns = [
		{"label": _("Section"), "fieldname": "section", "fieldtype": "Link", "options": "Section", "width": 140},
		{"label": _("Section Name"), "fieldname": "section_title", "fieldtype": "Data", "width": 140},
		{"label": _("School Class"), "fieldname": "school_class", "fieldtype": "Link", "options": "School Class", "width": 120},
		{"label": _("Class"), "fieldname": "class_name", "fieldtype": "Data", "width": 120},
		{"label": _("Date"), "fieldname": "date", "fieldtype": "Date", "width": 100},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 100},
	]

	summary = []
	summary.append({"label": _("Total Unmarked"), "value": len(unmarked), "indicator": "red"})

	return {
		"columns": columns,
		"data": unmarked,
		"summary": summary,
		"message": _("Sections where attendance has not been marked for selected dates"),
	}
