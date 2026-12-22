import frappe
from frappe import _
from frappe.utils import getdate
from school.permissions import get_permission_query_condition


def get_data(filters=None):
	"""Student Enrolment Report - lists enrolled students with class/section details"""
	if not frappe.has_permission("Student", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	filters = filters or {}
	user = frappe.session.user
	conds = ["st.status = 'Active'", "st.docstatus = 1"]
	values = []

	# Permission-aware: School Administrator sees all, Teacher sees assigned sections,
	# Parent sees only their own children.
	student_cond = get_permission_query_condition("Student", user)
	if student_cond:
		conds.append(student_cond)

	if filters.get("academic_year"):
		conds.append("st.academic_year = %s")
		values.append(filters["academic_year"])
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
			st.admission_no,
			st.student_name,
			st.gender,
			st.roll_no,
			st.academic_year,
			st.school_class,
			st.section,
			st.admission_date,
			st.status
		FROM `tabStudent` st
		WHERE {0}
		ORDER BY st.school_class, st.section, st.roll_no
	""".format(where_clause), tuple(values), as_dict=True)

	columns = [
		{"label": _("Student"), "fieldname": "student", "fieldtype": "Link", "options": "Student", "width": 150},
		{"label": _("Admission No"), "fieldname": "admission_no", "fieldtype": "Data", "width": 120},
		{"label": _("Student Name"), "fieldname": "student_name", "fieldtype": "Data", "width": 180},
		{"label": _("Gender"), "fieldname": "gender", "fieldtype": "Data", "width": 90},
		{"label": _("Roll No"), "fieldname": "roll_no", "fieldtype": "Data", "width": 90},
		{"label": _("Academic Year"), "fieldname": "academic_year", "fieldtype": "Link", "options": "Academic Year", "width": 130},
		{"label": _("School Class"), "fieldname": "school_class", "fieldtype": "Link", "options": "School Class", "width": 130},
		{"label": _("Section"), "fieldname": "section", "fieldtype": "Link", "options": "Section", "width": 100},
		{"label": _("Admission Date"), "fieldname": "admission_date", "fieldtype": "Date", "width": 120},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 100},
	]

	summary = [
		{"label": _("Total Enrolled"), "value": len(data), "indicator": "blue"},
	]

	return {
		"columns": columns,
		"data": data,
		"summary": summary,
		"message": _("Showing active student enrolments"),
	}
