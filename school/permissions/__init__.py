import frappe
from frappe import _


def get_permission_query_condition(doctype: str, user: str = None) -> str:
	"""Resolve the SQL permission query condition for a doctype (from hooks).

	Returns the condition string (e.g. `tabStudent`.`section` IN (...)).
	``1=0`` when the user may see no records, or ``""`` when all records are
	accessible (e.g. School Administrator). Callers should append the returned
	condition to their WHERE clause only when it is non-empty.
	"""
	if not user:
		user = frappe.session.user

	hooks = frappe.get_hooks("permission_query_conditions", {})
	for method in hooks.get(doctype, []):
		try:
			condition = frappe.call(frappe.get_attr(method), user)
		except TypeError:
			# Some hook signatures accept (user, doctype=...)
			try:
				condition = frappe.call(frappe.get_attr(method), user, doctype=doctype)
			except Exception:
				condition = ""
		except Exception:
			condition = ""
		if condition:
			return condition
	return ""


def get_permission_query_conditions(user):
	"""Get permission query conditions for Student doctype"""
	if not user:
		user = frappe.session.user
	
	if "School Administrator" in frappe.get_roles(user):
		return ""
	
	if "Parent" in frappe.get_roles(user):
		# Parents can only see their own children
		guardian = frappe.db.get_value("Guardian", {"user": user}, "name")
		if guardian:
			student_names = frappe.get_all("Student Guardian",
				filters={"guardian": guardian, "receives_notifications": 1},
				pluck="parent")
			if student_names:
				escaped = ", ".join(frappe.db.escape(s) for s in student_names)
				return "`tabStudent`.`name` in ({0})".format(escaped)
		return "1=0"
	
	if "Teacher" in frappe.get_roles(user):
		# Teachers can see students in their class/section
		sections = frappe.get_all("Section", filters={"class_teacher": user}, pluck="name")
		if sections:
			escaped = ", ".join(frappe.db.escape(s) for s in sections)
			return "`tabStudent`.`section` in ({0})".format(escaped)
		return "1=0"
	
	return ""


def has_permission(doc, user=None, ptype=None, debug=False):
	"""Check if user has permission on specific Student document"""
	if not user:
		user = frappe.session.user
	
	if "School Administrator" in frappe.get_roles(user):
		return True
	
	if "Parent" in frappe.get_roles(user):
		guardian = frappe.db.get_value("Guardian", {"user": user}, "name")
		if guardian:
			return frappe.db.exists("Student Guardian", {
				"parent": doc.name,
				"guardian": guardian,
				"receives_notifications": 1
			})
		return False
	
	if "Teacher" in frappe.get_roles(user):
		sections = frappe.get_all("Section", filters={"class_teacher": user}, pluck="name")
		return doc.section in sections if doc.section else False
	
	return True


def get_permission_query_conditions_attendance(user):
	"""Get permission query conditions for Student Attendance doctype"""
	if not user:
		user = frappe.session.user
	
	if "School Administrator" in frappe.get_roles(user):
		return ""
	
	if "Teacher" in frappe.get_roles(user):
		sections = frappe.get_all("Section", filters={"class_teacher": user}, pluck="name")
		if sections:
			escaped = ", ".join(frappe.db.escape(s) for s in sections)
			return "`tabStudent Attendance`.`section` in ({0})".format(escaped)
		return "1=0"
	
	if "Parent" in frappe.get_roles(user):
		guardian = frappe.db.get_value("Guardian", {"user": user}, "name")
		if guardian:
			student_names = frappe.get_all("Student Guardian",
				filters={"guardian": guardian, "receives_notifications": 1},
				pluck="parent")
			if student_names:
				escaped = ", ".join(frappe.db.escape(s) for s in student_names)
				return "`tabStudent Attendance`.`student` in ({0})".format(escaped)
		return "1=0"
	
	return ""


def has_permission_attendance(doc, user, ptype):
	"""Check if user has permission on specific Student Attendance document"""
	if not user:
		user = frappe.session.user
	
	if "School Administrator" in frappe.get_roles(user):
		return True
	
	if "Teacher" in frappe.get_roles(user):
		sections = frappe.get_all("Section", filters={"class_teacher": user}, pluck="name")
		return doc.section in sections
	
	if "Parent" in frappe.get_roles(user):
		guardian = frappe.db.get_value("Guardian", {"user": user}, "name")
		if guardian:
			return frappe.db.exists("Student Guardian", {
				"parent": doc.student,
				"guardian": guardian,
				"receives_notifications": 1
			})
		return False
	
	return True


def get_permission_query_conditions_fees(user):
	"""Get permission query conditions for Student Fee doctype"""
	if not user:
		user = frappe.session.user
	
	if "School Administrator" in frappe.get_roles(user):
		return ""
	
	if "Accountant" in frappe.get_roles(user):
		return ""
	
	if "Parent" in frappe.get_roles(user):
		guardian = frappe.db.get_value("Guardian", {"user": user}, "name")
		if guardian:
			student_names = frappe.get_all("Student Guardian",
				filters={"guardian": guardian, "receives_notifications": 1},
				pluck="parent")
			if student_names:
				return "`tabStudent Fee`.`student` in ({0})".format(",".join(["%s"] * len(student_names))) % tuple(student_names)
		return "1=0"
	
	return ""


def has_permission_fees(doc, user, ptype):
	"""Check if user has permission on specific Student Fee document"""
	if not user:
		user = frappe.session.user
	
	if "School Administrator" in frappe.get_roles(user):
		return True
	
	if "Accountant" in frappe.get_roles(user):
		return True
	
	if "Parent" in frappe.get_roles(user):
		guardian = frappe.db.get_value("Guardian", {"user": user}, "name")
		if guardian:
			return frappe.db.exists("Student Guardian", {
				"parent": doc.student,
				"guardian": guardian,
				"receives_notifications": 1
			})
		return False
	
	return True


def get_permission_query_conditions_transport(user):
	"""Get permission query conditions for Transport Allocation doctype"""
	if not user:
		user = frappe.session.user
	
	if "School Administrator" in frappe.get_roles(user):
		return ""
	
	if "Transport Manager" in frappe.get_roles(user):
		return ""
	
	if "Driver" in frappe.get_roles(user):
		driver = frappe.db.get_value("Driver", {"user": user}, "name")
		if driver:
			buses = frappe.get_all("Vehicle", filters={"driver": driver}, pluck="name")
			if buses:
				return "`tabTransport Allocation`.`bus` in ({0})".format(",".join(["%s"] * len(buses))) % tuple(buses)
		return "1=0"
	
	if "Parent" in frappe.get_roles(user):
		guardian = frappe.db.get_value("Guardian", {"user": user}, "name")
		if guardian:
			student_names = frappe.get_all("Student Guardian",
				filters={"guardian": guardian, "receives_notifications": 1},
				pluck="parent")
			if student_names:
				return "`tabTransport Allocation`.`student` in ({0})".format(",".join(["%s"] * len(student_names))) % tuple(student_names)
		return "1=0"
	
	return ""


def has_permission_transport(doc, user, ptype):
	"""Check if user has permission on specific Transport Allocation document"""
	if not user:
		user = frappe.session.user
	
	if "School Administrator" in frappe.get_roles(user):
		return True
	
	if "Transport Manager" in frappe.get_roles(user):
		return True
	
	if "Driver" in frappe.get_roles(user):
		driver = frappe.db.get_value("Driver", {"user": user}, "name")
		if driver:
			buses = frappe.get_all("Vehicle", filters={"driver": driver}, pluck="name")
			return doc.bus in buses
		return False
	
	if "Parent" in frappe.get_roles(user):
		guardian = frappe.db.get_value("Guardian", {"user": user}, "name")
		if guardian:
			return frappe.db.exists("Student Guardian", {
				"parent": doc.student,
				"guardian": guardian,
				"receives_notifications": 1
			})
		return False
	
	return True


def get_permission_query_conditions_hostel(user):
	"""Get permission query conditions for Hostel Allocation doctype"""
	if not user:
		user = frappe.session.user
	
	if "School Administrator" in frappe.get_roles(user):
		return ""
	
	if "Hostel Warden" in frappe.get_roles(user):
		return ""
	
	if "Parent" in frappe.get_roles(user):
		guardian = frappe.db.get_value("Guardian", {"user": user}, "name")
		if guardian:
			student_names = frappe.get_all("Student Guardian",
				filters={"guardian": guardian, "receives_notifications": 1},
				pluck="parent")
			if student_names:
				return "`tabHostel Allocation`.`student` in ({0})".format(",".join(["%s"] * len(student_names))) % tuple(student_names)
		return "1=0"
	
	return ""


def has_permission_hostel(doc, user, ptype):
	"""Check if user has permission on specific Hostel Allocation document"""
	if not user:
		user = frappe.session.user
	
	if "School Administrator" in frappe.get_roles(user):
		return True
	
	if "Hostel Warden" in frappe.get_roles(user):
		return True
	
	if "Parent" in frappe.get_roles(user):
		guardian = frappe.db.get_value("Guardian", {"user": user}, "name")
		if guardian:
			return frappe.db.exists("Student Guardian", {
				"parent": doc.student,
				"guardian": guardian,
				"receives_notifications": 1
			})
		return False
	
	return True


def get_permission_query_conditions_library(user):
	"""Get permission query conditions for Library Loan doctype"""
	if not user:
		user = frappe.session.user
	
	if "School Administrator" in frappe.get_roles(user):
		return ""
	
	if "Librarian" in frappe.get_roles(user):
		return ""
	
	if "Parent" in frappe.get_roles(user):
		guardian = frappe.db.get_value("Guardian", {"user": user}, "name")
		if guardian:
			student_names = frappe.get_all("Student Guardian",
				filters={"guardian": guardian, "receives_notifications": 1},
				pluck="parent")
			if student_names:
				return "`tabLibrary Loan`.`student` in ({0})".format(",".join(["%s"] * len(student_names))) % tuple(student_names)
		return "1=0"
	
	if "Teacher" in frappe.get_roles(user):
		# Teachers can see loans for students in their class
		sections = frappe.get_all("Section", filters={"class_teacher": user}, pluck="name")
		if sections:
			students = frappe.get_all("Student", filters={"section": ["in", sections]}, pluck="name")
			if students:
				return "`tabLibrary Loan`.`student` in ({0})".format(",".join(["%s"] * len(students))) % tuple(students)
		return "1=0"
	
	return ""


def has_permission_library(doc, user, ptype):
	"""Check if user has permission on specific Library Loan document"""
	if not user:
		user = frappe.session.user
	
	if "School Administrator" in frappe.get_roles(user):
		return True
	
	if "Librarian" in frappe.get_roles(user):
		return True
	
	if "Parent" in frappe.get_roles(user):
		guardian = frappe.db.get_value("Guardian", {"user": user}, "name")
		if guardian:
			return frappe.db.exists("Student Guardian", {
				"parent": doc.student,
				"guardian": guardian,
				"receives_notifications": 1
			})
		return False
	
	return True


def get_permission_query_conditions_academic_year(user):
	"""Get permission query conditions for Academic Year doctype"""
	if not user:
		user = frappe.session.user
	
	if "School Administrator" in frappe.get_roles(user):
		return ""
	
	if "Principal" in frappe.get_roles(user):
		return ""
	
	return "1=0"


def has_permission_academic_year(doc, user, ptype):
	"""Check if user has permission on specific Academic Year document"""
	if not user:
		user = frappe.session.user
	
	if "School Administrator" in frappe.get_roles(user):
		return True
	
	if "Principal" in frappe.get_roles(user):
		return True
	
	return False


def get_permission_query_conditions_school_class(user):
	"""Get permission query conditions for School Class doctype"""
	if not user:
		user = frappe.session.user
	
	if "School Administrator" in frappe.get_roles(user):
		return ""
	
	if "Principal" in frappe.get_roles(user):
		return ""
	
	return "1=0"


def has_permission_school_class(doc, user, ptype):
	"""Check if user has permission on specific School Class document"""
	if not user:
		user = frappe.session.user
	
	if "School Administrator" in frappe.get_roles(user):
		return True
	
	if "Principal" in frappe.get_roles(user):
		return True
	
	return False


def get_permission_query_conditions_section(user):
	"""Get permission query conditions for Section doctype"""
	if not user:
		user = frappe.session.user
	
	if "School Administrator" in frappe.get_roles(user):
		return ""
	
	if "Principal" in frappe.get_roles(user):
		return ""
	
	if "Teacher" in frappe.get_roles(user):
		sections = frappe.get_all("Section", filters={"class_teacher": user}, pluck="name")
		if sections:
			escaped = ", ".join(frappe.db.escape(s) for s in sections)
			return "`tabSection`.`name` in ({0})".format(escaped)
		return "1=0"
	
	return "1=0"


def has_permission_section(doc, user, ptype):
	"""Check if user has permission on specific Section document"""
	if not user:
		user = frappe.session.user
	
	if "School Administrator" in frappe.get_roles(user):
		return True
	
	if "Principal" in frappe.get_roles(user):
		return True
	
	if "Teacher" in frappe.get_roles(user):
		return doc.class_teacher == user
	
	return False