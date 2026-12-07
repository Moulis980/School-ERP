import frappe
from frappe import _
from frappe.utils import getdate, nowdate
from typing import Dict, Any, List


@frappe.whitelist()
def create_student(data: Dict[str, Any]) -> Dict[str, Any]:
	"""
	Create student with guardians and enrolment.

	Args:
		data: {
			"first_name": str,
			"last_name": str,
			"gender": "Male" | "Female" | "Other",
			"date_of_birth": str (YYYY-MM-DD),
			"admission_date": str (YYYY-MM-DD),
			"school_class": str (School Class name),
			"section": str (Section name),
			"guardians": list[dict],
			"address": str,
			"medical_notes": str,
			"roll_no": str,
			"blood_group": str,
			"previous_school": str,
			"transfer_certificate_no": str,
			"transfer_certificate_date": str,
			"is_staff_child": bool,
			"staff_parent": str
		}

	Returns:
		{"student": str, "admission_no": str}
	"""
	# 1. Authentication (implicit via session)
	if frappe.session.user == "Guest":
		frappe.throw(_("Authentication required"), frappe.AuthenticationError)

	# 2. Authorization
	if not frappe.has_permission("Student", "create"):
		frappe.throw(_("Not permitted to create students"), frappe.PermissionError)

	# 3. Input validation
	required_fields = ["first_name", "gender", "admission_date", "school_class"]
	for field in required_fields:
		if not data.get(field):
			frappe.throw(_("{0} is required").format(field), frappe.ValidationError)

	# Validate class exists
	class_doc = frappe.get_doc("School Class", data["school_class"])
	if data.get("section"):
		section = frappe.get_doc("Section", data["section"])
		if section.school_class != class_doc.name:
			frappe.throw(_("Section does not belong to selected class"))

	# Get current academic year
	academic_year = data.get("academic_year") or frappe.get_single("School Settings").current_academic_year
	if not academic_year:
		frappe.throw(_("No current academic year set in School Settings"))

	# 4. Business logic in transaction
	try:
		student = frappe.get_doc({
			"doctype": "Student",
			"first_name": data["first_name"],
			"last_name": data.get("last_name", ""),
			"gender": data["gender"],
			"date_of_birth": data.get("date_of_birth"),
			"blood_group": data.get("blood_group"),
			"admission_date": data["admission_date"],
			"school_class": class_doc.name,
			"section": data.get("section"),
			"roll_no": data.get("roll_no"),
			"address": data.get("address"),
			"medical_notes": data.get("medical_notes"),
			"academic_year": academic_year,
			"status": "Active",
			"previous_school": data.get("previous_school"),
			"transfer_certificate_no": data.get("transfer_certificate_no"),
			"transfer_certificate_date": data.get("transfer_certificate_date"),
			"is_staff_child": data.get("is_staff_child", 0),
			"staff_parent": data.get("staff_parent")
		})

		# Add guardians
		for g in data.get("guardians", []):
			guardian = get_or_create_guardian(g)
			student.append("guardians", {
				"guardian": guardian.name,
				"relation": g.get("relation", "Guardian"),
				"is_primary": g.get("is_primary", 0),
				"is_emergency_contact": g.get("is_emergency_contact", 0),
				"receives_notifications": g.get("receives_notifications", 1)
			})

		student.insert(ignore_permissions=False)  # Permissions checked

		# Audit log
		log_audit("CREATE", "Student", student.name, after=student.as_dict())

		return {"student": student.name, "admission_no": student.admission_no}

	except frappe.ValidationError:
		raise
	except Exception as e:
		frappe.log_error(frappe.get_traceback(), "Student Creation Failed")
		frappe.throw(_("Failed to create student: {0}").format(str(e)))


def get_or_create_guardian(g_data: Dict[str, Any]) -> "frappe.Document":
	"""Helper to find or create guardian"""
	# Try to find by user
	if g_data.get("user"):
		guardian = frappe.db.get_value("Guardian", {"user": g_data["user"]}, "name")
		if guardian:
			return frappe.get_doc("Guardian", guardian)

	# Try to find by phone
	if g_data.get("phone"):
		guardian = frappe.db.get_value("Guardian", {"phone": g_data["phone"]}, "name")
		if guardian:
			return frappe.get_doc("Guardian", guardian)

	# Try to find by email
	if g_data.get("email"):
		guardian = frappe.db.get_value("Guardian", {"email": g_data["email"]}, "name")
		if guardian:
			return frappe.get_doc("Guardian", guardian)

	# Create new
	guardian = frappe.get_doc({
		"doctype": "Guardian",
		"first_name": g_data["first_name"],
		"last_name": g_data.get("last_name", ""),
		"phone": g_data["phone"],
		"email": g_data.get("email"),
		"occupation": g_data.get("occupation"),
		"address": g_data.get("address"),
		"relation": g_data.get("relation"),
		"user": g_data.get("user"),
		"id_proof_type": g_data.get("id_proof_type"),
		"id_proof_number": g_data.get("id_proof_number")
	}).insert(ignore_permissions=True)
	return guardian


@frappe.whitelist()
def get_student_profile(student: str) -> Dict[str, Any]:
	"""Get student profile with all related data"""
	if not frappe.has_permission("Student", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	student_doc = frappe.get_doc("Student", student)
	data = student_doc.as_dict()

	# Add guardians
	data["guardians"] = frappe.get_all(
		"Student Guardian",
		filters={"parent": student},
		fields=["guardian", "relation", "is_primary", "is_emergency_contact", "receives_notifications"]
	)

	# Add enrolment history
	data["enrolments"] = frappe.get_all(
		"Enrolment",
		filters={"student": student},
		fields=["name", "academic_year", "school_class", "section", "enrolment_date", "outcome", "promoted_to_class", "promoted_to_section"],
		order_by="enrolment_date desc"
	)

	return data


@frappe.whitelist()
def promote_students(promotions: List[Dict[str, Any]]) -> Dict[str, Any]:
	"""Promote multiple students atomically"""
	if not frappe.has_permission("Student", "write"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	try:
		for promo in promotions:
			student = frappe.get_doc("Student", promo["student"])
			old_class = student.school_class
			old_section = student.section

			# Update student
			student.school_class = promo["to_class"]
			student.section = promo.get("to_section")
			student.academic_year = promo["academic_year"]
			student.save()

			# Create enrolment record
			frappe.get_doc({
				"doctype": "Enrolment",
				"student": student.name,
				"academic_year": promo["academic_year"],
				"school_class": promo["to_class"],
				"section": promo.get("to_section"),
				"enrolment_date": promo.get("enrolment_date", nowdate()),
				"outcome": promo.get("outcome", "Promoted"),
				"promoted_to_class": promo.get("to_class"),
				"promoted_to_section": promo.get("to_section")
			}).insert()

			log_audit("PROMOTE", "Student", student.name,
				before={"class": old_class, "section": old_section},
				after={"class": promo["to_class"], "section": promo.get("to_section")})

		frappe.db.commit()
		return {"promoted": len(promotions)}

	except Exception as e:
		frappe.db.rollback()
		frappe.log_error(frappe.get_traceback(), "Bulk Promotion Failed")
		raise


@frappe.whitelist()
def generate_id_cards(student_names: List[str]) -> Dict[str, Any]:
	"""Generate ID cards for students"""
	if not frappe.has_permission("Student", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	# This would typically generate a PDF using a print format
	# For now, return the print format URL
	print_format = "Student ID Card"
	return {
		"print_format": print_format,
		"students": student_names
	}


@frappe.whitelist()
def import_students(file_content: str, file_type: str = "csv") -> Dict[str, Any]:
	"""Import students from CSV/Excel"""
	if not frappe.has_permission("Student", "import"):
		frappe.throw(_("Not permitted to import students"), frappe.PermissionError)

	# This would parse the file and create students
	# For now, return a placeholder
	return {
		"success": True,
		"imported": 0,
		"errors": []
	}


def log_audit(action: str, doctype: str, docname: str, before: Dict = None, after: Dict = None):
	"""Log audit trail"""
	# Use ignore_link_validation to allow logging before reference doc is committed
	frappe.get_doc({
		"doctype": "School Audit Log",
		"action": action,
		"reference_doctype": doctype,
		"reference_name": docname,
		"user": frappe.session.user,
		"timestamp": frappe.utils.now_datetime(),
		"before_data": frappe.as_json(before) if before else None,
		"after_data": frappe.as_json(after) if after else None
	}).insert(ignore_permissions=True, ignore_links=True)