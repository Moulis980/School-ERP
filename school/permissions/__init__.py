import frappe
from frappe import _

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
				return f"`tabStudent`.`name` in ({','.join(['%s'] * len(student_names))})" % tuple(student_names)
		return "1=0"
	
	if "Teacher" in frappe.get_roles(user):
		# Teachers can see students in their class/section
		sections = frappe.get_all("Section", filters={"class_teacher": user}, pluck="name")
		if sections:
			return f"`tabStudent`.`section` in ({','.join(['%s'] * len(sections))})" % tuple(sections)
		return "1=0"
	
	# For other roles, restrict by branch if applicable
	branch = frappe.db.get_value("User", user, "branch")
	if branch:
		return f"`tabStudent`.`branch` = '{branch}'"
	
	return ""

def has_permission(doc, user, permission_type):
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
	
	branch = frappe.db.get_value("User", user, "branch")
	if branch:
		return doc.branch == branch
	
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
			return f"`tabStudent Attendance`.`section` in ({','.join(['%s'] * len(sections))})" % tuple(sections)
		return "1=0"
	
	if "Parent" in frappe.get_roles(user):
		guardian = frappe.db.get_value("Guardian", {"user": user}, "name")
		if guardian:
			student_names = frappe.get_all("Student Guardian",
				filters={"guardian": guardian, "receives_notifications": 1},
				pluck="parent")
			if student_names:
				return f"`tabStudent Attendance`.`student` in ({','.join(['%s'] * len(student_names))})" % tuple(student_names)
		return "1=0"
	
	branch = frappe.db.get_value("User", user, "branch")
	if branch:
		return f"`tabStudent Attendance`.`branch` = '{branch}'"
	
	return ""

def has_permission_attendance(doc, user, permission_type):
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
	
	branch = frappe.db.get_value("User", user, "branch")
	if branch:
		return doc.branch == branch
	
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
				return f"`tabStudent Fee`.`student` in ({','.join(['%s'] * len(student_names))})" % tuple(student_names)
		return "1=0"
	
	branch = frappe.db.get_value("User", user, "branch")
	if branch:
		return f"`tabStudent Fee`.`branch` = '{branch}'"
	
	return ""

def has_permission_fees(doc, user, permission_type):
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
	
	branch = frappe.db.get_value("User", user, "branch")
	if branch:
		return doc.branch == branch
	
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
				return f"`tabTransport Allocation`.`bus` in ({','.join(['%s'] * len(buses))})" % tuple(buses)
		return "1=0"
	
	if "Parent" in frappe.get_roles(user):
		guardian = frappe.db.get_value("Guardian", {"user": user}, "name")
		if guardian:
			student_names = frappe.get_all("Student Guardian",
				filters={"guardian": guardian, "receives_notifications": 1},
				pluck="parent")
			if student_names:
				return f"`tabTransport Allocation`.`student` in ({','.join(['%s'] * len(student_names))})" % tuple(student_names)
		return "1=0"
	
	branch = frappe.db.get_value("User", user, "branch")
	if branch:
		return f"`tabTransport Allocation`.`branch` = '{branch}'"
	
	return ""

def has_permission_transport(doc, user, permission_type):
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
	
	branch = frappe.db.get_value("User", user, "branch")
	if branch:
		return doc.branch == branch
	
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
				return f"`tabHostel Allocation`.`student` in ({','.join(['%s'] * len(student_names))})" % tuple(student_names)
		return "1=0"
	
	branch = frappe.db.get_value("User", user, "branch")
	if branch:
		return f"`tabHostel Allocation`.`branch` = '{branch}'"
	
	return ""

def has_permission_hostel(doc, user, permission_type):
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
	
	branch = frappe.db.get_value("User", user, "branch")
	if branch:
		return doc.branch == branch
	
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
				return f"`tabLibrary Loan`.`student` in ({','.join(['%s'] * len(student_names))})" % tuple(student_names)
		return "1=0"
	
	if "Teacher" in frappe.get_roles(user):
		# Teachers can see loans for students in their class
		sections = frappe.get_all("Section", filters={"class_teacher": user}, pluck="name")
		if sections:
			students = frappe.get_all("Student", filters={"section": ["in", sections]}, pluck="name")
			if students:
				return f"`tabLibrary Loan`.`student` in ({','.join(['%s'] * len(students))})" % tuple(students)
		return "1=0"
	
	branch = frappe.db.get_value("User", user, "branch")
	if branch:
		return f"`tabLibrary Loan`.`branch` = '{branch}'"
	
	return ""

def has_permission_library(doc, user, permission_type):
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
	
	branch = frappe.db.get_value("User", user, "branch")
	if branch:
		return doc.branch == branch
	
	return True