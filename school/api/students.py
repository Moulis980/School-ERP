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
	if not student_doc.has_permission("read"):
		frappe.throw(_("Not permitted to read this student"), frappe.PermissionError)
	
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

	_add_academic_titles([data, *data["enrolments"]])
	return data


def _add_academic_titles(rows: List[Dict[str, Any]]) -> None:
	"""Resolve visible titles once per DocType without replacing the Link IDs."""
	for link, doctype, title in (
		("academic_year", "Academic Year", "year_name"),
		("school_class", "School Class", "class_name"),
		("section", "Section", "section_name"),
	):
		names = {row[link] for row in rows if row.get(link)}
		if not names or not frappe.has_permission(doctype, "read"):
			continue

		records = frappe.get_list(
			doctype,
			filters={"name": ["in", sorted(names)]},
			fields=["name", title],
			page_length=len(names),
		)
		titles = {record["name"]: record.get(title) for record in records}
		for row in rows:
			row[title] = titles.get(row.get(link))


@frappe.whitelist()
def promote_students(promotions: List[Dict[str, Any]]) -> Dict[str, Any]:
	"""Promote multiple students atomically"""
	if not frappe.has_permission("Student", "write"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	try:
		promoted_count = 0
		for promo in promotions:
			student = frappe.get_doc("Student", promo["student"])
			if not student.has_permission("write"):
				frappe.throw(_("Not permitted to promote student {0}").format(student.student_name))
			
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
			
			promoted_count += 1

		frappe.db.commit()
		return {"promoted": promoted_count}

	except Exception as e:
		frappe.db.rollback()
		frappe.log_error(frappe.get_traceback(), "Bulk Promotion Failed")
		raise


@frappe.whitelist()
def get_promotion_preview(current_academic_year: str, target_academic_year: str, source_class: str, source_section: str, target_class: str, target_section: str = None) -> Dict[str, Any]:
	"""Get preview of students eligible for promotion"""
	if not frappe.has_permission("Student", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	
	# Validate academic years
	current_year = frappe.get_doc("Academic Year", current_academic_year)
	target_year = frappe.get_doc("Academic Year", target_academic_year)
	
	if getdate(current_year.year_end_date) >= getdate(target_year.year_start_date):
		frappe.throw(_("Target academic year must start after current academic year ends"))
	
	# Validate classes
	source_class_doc = frappe.get_doc("School Class", source_class)
	target_class_doc = frappe.get_doc("School Class", target_class)
	
	if source_class_doc.grade_level >= target_class_doc.grade_level:
		frappe.throw(_("Target class must be a higher grade level than source class"))
	
	if target_section:
		target_section_doc = frappe.get_doc("Section", target_section)
		if target_section_doc.school_class != target_class:
			frappe.throw(_("Target section does not belong to target class"))
	
	# Get students in source class/section
	students = frappe.get_all(
		"Student",
		filters={
			"academic_year": current_academic_year,
			"school_class": source_class,
			"section": source_section,
			"status": "Active"
		},
		fields=["name", "admission_no", "student_name", "roll_no", "gender"],
		order_by="roll_no asc"
	)
	
	# Check for existing enrolment in target year
	existing_enrolments = frappe.get_all(
		"Enrolment",
		filters={
			"student": ["in", [s.name for s in students]] if students else [],
			"academic_year": target_academic_year
		},
		fields=["student"]
	)
	existing_students = set(e.student for e in existing_enrolments)
	
	for student in students:
		student["already_enrolled"] = student.name in existing_students
		student["to_class"] = target_class
		student["to_section"] = target_section
		student["outcome"] = "Promoted"
	
	return {
		"students": students,
		"eligible_count": len([s for s in students if not s.get("already_enrolled")]),
		"already_enrolled_count": len([s for s in students if s.get("already_enrolled")]),
		"total_count": len(students)
	}


@frappe.whitelist()
def validate_promotion(current_academic_year: str, target_academic_year: str, source_class: str, source_section: str, target_class: str, target_section: str = None) -> Dict[str, Any]:
	"""Validate promotion configuration"""
	if not frappe.has_permission("Student", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	
	errors = []
	warnings = []
	
	# Validate academic years
	current_year = frappe.get_doc("Academic Year", current_academic_year)
	target_year = frappe.get_doc("Academic Year", target_academic_year)
	
	if getdate(current_year.year_end_date) >= getdate(target_year.year_start_date):
		errors.append("Target academic year must start after current academic year ends")
	
	# Validate classes
	source_class_doc = frappe.get_doc("School Class", source_class)
	target_class_doc = frappe.get_doc("School Class", target_class)
	
	if source_class_doc.grade_level >= target_class_doc.grade_level:
		errors.append("Target class must be a higher grade level than source class")
	
	if target_section:
		target_section_doc = frappe.get_doc("Section", target_section)
		if target_section_doc.school_class != target_class:
			errors.append("Target section does not belong to target class")
	
	# Check for students
	students = frappe.get_all(
		"Student",
		filters={
			"academic_year": current_academic_year,
			"school_class": source_class,
			"section": source_section,
			"status": "Active"
		},
		fields=["name"]
	)
	
	if not students:
		warnings.append("No active students found in source class/section")
	
	# Check for existing enrolments
	existing_enrolments = frappe.get_all(
		"Enrolment",
		filters={
			"student": ["in", [s.name for s in students]] if students else [],
			"academic_year": target_academic_year
		},
		fields=["student"]
	)
	
	if existing_enrolments:
		warnings.append(f"{len(existing_enrolments)} students already have enrolment in target academic year")
	
	return {
		"valid": len(errors) == 0,
		"errors": errors,
		"warnings": warnings,
		"student_count": len(students)
	}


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
def get_student_import_template() -> Dict[str, Any]:
	"""Get CSV template for student import"""
	headers = [
		"first_name", "last_name", "gender", "date_of_birth", "blood_group",
		"admission_date", "academic_year", "school_class", "section", "roll_no",
		"address", "emergency_phone", "medical_notes", "is_staff_child",
		"staff_parent", "previous_school", "transfer_certificate_no", "transfer_certificate_date",
		"guardian_1_first_name", "guardian_1_last_name", "guardian_1_phone", "guardian_1_email",
		"guardian_1_relation", "guardian_1_is_primary", "guardian_1_is_emergency", "guardian_1_receives_notifications"
	]
	
	import csv
	import io
	output = io.StringIO()
	writer = csv.writer(output)
	writer.writerow(headers)
	writer.writerow([
		"John", "Doe", "Male", "2015-03-15", "A+",
		"2026-04-01", "2026-27", "Class 1", "A", "1",
		"123 Main St", "9876543210", "None", "0",
		"", "Previous School", "TC123", "2026-03-01",
		"Robert", "Doe", "9876543210", "robert@example.com",
		"Father", "1", "1", "1"
	])

	file_doc = frappe.get_doc({
		"doctype": "File",
		"file_name": "student_import_template.csv",
		"content": output.getvalue(),
		"is_private": 1
	}).insert(ignore_permissions=True)

	return {"file_url": file_doc.file_url}


@frappe.whitelist()
def preview_import_students(file_content: str, file_type: str = "csv") -> Dict[str, Any]:
	"""Preview student import data"""
	if not frappe.has_permission("Student", "import"):
		frappe.throw(_("Not permitted to import students"), frappe.PermissionError)

	import base64
	import csv
	import io
	
	# Decode base64 file content
	if file_content.startswith('data:'):
		file_content = file_content.split(',')[1]
	file_data = base64.b64decode(file_content)
	
	preview_rows = []
	
	if file_type == "csv":
		text_content = file_data.decode('utf-8')
		reader = csv.DictReader(io.StringIO(text_content))
		for i, row in enumerate(reader, start=1):
			# Validate required fields
			errors = []
			if not row.get('first_name'):
				errors.append('First name is required')
			if not row.get('gender'):
				errors.append('Gender is required')
			if not row.get('admission_date'):
				errors.append('Admission date is required')
			if not row.get('school_class'):
				errors.append('Class is required')
			if not row.get('guardian_1_first_name') or not row.get('guardian_1_phone'):
				errors.append('At least one guardian with name and phone is required')
			
			# Validate class
			if row.get('school_class'):
				if not frappe.db.exists("School Class", row["school_class"]):
					errors.append(f"Class {row['school_class']} does not exist")
			
			# Validate section
			if row.get('section') and row.get('school_class'):
				section = frappe.db.get_value("Section", {"name": row["section"], "school_class": row["school_class"]})
				if not section:
					errors.append(f"Section {row['section']} does not belong to class {row['school_class']}")
			
			# Check for duplicate admission number (if provided)
			if row.get('admission_no'):
				if frappe.db.exists("Student", {"admission_no": row["admission_no"]}):
					errors.append(f"Admission number {row['admission_no']} already exists")
			
			preview_rows.append({
				"row": i,
				"data": dict(row),
				"valid": len(errors) == 0,
				"error": '; '.join(errors) if errors else None
			})
	else:
		preview_rows.append({
			"row": 1,
			"data": {},
			"valid": False,
			"error": "Excel preview not fully implemented, use CSV"
		})
	
	return {"preview": preview_rows}


@frappe.whitelist()
def import_students(file_content: str, file_type: str = "csv", background: bool = False) -> Dict[str, Any]:
	"""Import students from CSV/Excel with background job support"""
	if not frappe.has_permission("Student", "import"):
		frappe.throw(_("Not permitted to import students"), frappe.PermissionError)

	import base64
	import csv
	import io
	import json
	
	# Decode base64 file content
	if file_content.startswith('data:'):
		file_content = file_content.split(',')[1]
	file_data = base64.b64decode(file_content)
	
	if background:
		# Create import job record
		file_doc = frappe.get_doc({
			"doctype": "File",
			"file_name": f"student_import_{frappe.utils.now().replace(':', '-')}.{file_type}",
			"content": file_data,
			"is_private": 1
		}).insert(ignore_permissions=True)
		
		job = frappe.get_doc({
			"doctype": "Student Import Job",
			"file": file_doc.name,
			"file_type": file_type,
			"status": "Queued",
			"created_by": frappe.session.user
		}).insert(ignore_permissions=True)
		
		# Enqueue background job
		frappe.enqueue(
			"school.api.students._process_student_import",
			queue="long",
			job_name=job.name,
			file_content=file_content,
			file_type=file_type
		)
		
		return {
			"success": True,
			"job_id": job.name,
			"message": "Import queued for background processing"
		}
	
	# Synchronous import (for small files)
	return _process_student_import_sync(file_content, file_type)


def _process_student_import_sync(file_content: str, file_type: str = "csv") -> Dict[str, Any]:
	"""Process student import synchronously"""
	import base64
	import csv
	import io
	import json
	
	# Decode base64 file content
	if file_content.startswith('data:'):
		file_content = file_content.split(',')[1]
	file_data = base64.b64decode(file_content)
	
	imported = 0
	errors = []
	
	if file_type == "csv":
		text_content = file_data.decode('utf-8')
		reader = csv.DictReader(io.StringIO(text_content))
		for i, row in enumerate(reader, start=1):
			try:
				# Validate required fields
				required = ['first_name', 'gender', 'admission_date', 'school_class']
				for field in required:
					if not row.get(field):
						raise frappe.ValidationError(f"Row {i}: {field} is required")
				
				# Validate class
				class_doc = frappe.get_doc("School Class", row["school_class"])
				section = None
				if row.get("section"):
					section = frappe.get_doc("Section", row["section"])
					if section.school_class != class_doc.name:
						raise frappe.ValidationError(f"Row {i}: Section does not belong to selected class")
				
				# Get academic year
				academic_year = row.get("academic_year") or frappe.get_single("School Settings").current_academic_year
				if not academic_year:
					raise frappe.ValidationError(f"Row {i}: No current academic year set")
				
				# Check for duplicate guardian
				guardian = None
				if row.get("guardian_1_first_name") and row.get("guardian_1_phone"):
					guardian = get_or_create_guardian({
						"first_name": row["guardian_1_first_name"],
						"last_name": row.get("guardian_1_last_name", ""),
						"phone": row["guardian_1_phone"],
						"email": row.get("guardian_1_email"),
						"relation": row.get("guardian_1_relation", "Guardian"),
						"is_primary": row.get("guardian_1_is_primary", "1") in ["1", "true", "True"],
						"is_emergency_contact": row.get("guardian_1_is_emergency", "0") in ["1", "true", "True"],
						"receives_notifications": row.get("guardian_1_receives_notifications", "1") in ["1", "true", "True"]
					})
				
				# Create student data
				student_data = {
					"doctype": "Student",
					"first_name": row["first_name"],
					"last_name": row.get("last_name", ""),
					"gender": row["gender"],
					"date_of_birth": row.get("date_of_birth") or None,
					"blood_group": row.get("blood_group") or None,
					"admission_date": row["admission_date"],
					"academic_year": academic_year,
					"school_class": class_doc.name,
					"section": section.name if section else None,
					"roll_no": row.get("roll_no") or None,
					"address": row.get("address") or None,
					"medical_notes": row.get("medical_notes") or None,
					"is_staff_child": row.get("is_staff_child", "0") in ["1", "true", "True"],
					"staff_parent": row.get("staff_parent") or None,
					"previous_school": row.get("previous_school") or None,
					"transfer_certificate_no": row.get("transfer_certificate_no") or None,
					"transfer_certificate_date": row.get("transfer_certificate_date") or None,
					"status": "Active",
					"guardians": []
				}
				
				# Add guardian
				if guardian:
					student_data["guardians"].append({
						"guardian": guardian.name,
						"relation": row.get("guardian_1_relation", "Guardian"),
						"is_primary": row.get("guardian_1_is_primary", "1") in ["1", "true", "True"],
						"is_emergency_contact": row.get("guardian_1_is_emergency", "0") in ["1", "true", "True"],
						"receives_notifications": row.get("guardian_1_receives_notifications", "1") in ["1", "true", "True"]
					})
				
				# Create student
				student = frappe.get_doc(student_data)
				student.insert(ignore_permissions=False)
				imported += 1
				
			except Exception as e:
				errors.append({
					"row": i,
					"message": str(e),
					"data": dict(row)
				})
	else:
		errors.append({
			"row": 0,
			"message": "Excel import not fully implemented, use CSV",
			"data": {}
		})
	
	# Create error report file if there are errors
	file_url = None
	if errors:
		error_content = json.dumps(errors, indent=2)
		file_doc = frappe.get_doc({
			"doctype": "File",
			"file_name": f"student_import_errors_{frappe.utils.now().replace(':', '-')}.json",
			"content": error_content,
			"is_private": 1
		}).insert(ignore_permissions=True)
		file_url = file_doc.file_url
	
	return {
		"success": len(errors) == 0,
		"imported": imported,
		"errors": errors,
		"file_url": file_url
	}


@frappe.whitelist()
def _process_student_import(job_name: str, file_content: str, file_type: str = "csv") -> Dict[str, Any]:
	"""Background job to process student import"""
	job = frappe.get_doc("Student Import Job", job_name)
	job.status = "Processing"
	job.save()
	
	try:
		result = _process_student_import_sync(file_content, file_type)
		
		job.status = "Completed" if result["success"] else "Completed with Errors"
		job.imported = result["imported"]
		job.errors = len(result["errors"])
		if result.get("file_url"):
			job.error_file = result["file_url"]
		job.save()
		
		return result
	except Exception as e:
		job.status = "Failed"
		job.error_message = str(e)
		job.save()
		frappe.log_error(frappe.get_traceback(), f"Student Import Job {job_name} Failed")
		raise


@frappe.whitelist()
def transfer_student(student: str, to_class: str, to_section: str = None, academic_year: str = None, reason: str = "") -> Dict[str, Any]:
	"""Transfer student to another class/section"""
	if not frappe.has_permission("Student", "write"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	student_doc = frappe.get_doc("Student", student)
	if not student_doc.has_permission("write"):
		frappe.throw(_("Not permitted to transfer this student"))
	
	old_class = student_doc.school_class
	old_section = student_doc.section

	if not academic_year:
		academic_year = student_doc.academic_year

	# Validate target class/section
	class_doc = frappe.get_doc("School Class", to_class)
	if to_section:
		section_doc = frappe.get_doc("Section", to_section)
		if section_doc.school_class != class_doc.name:
			frappe.throw(_("Section does not belong to selected class"))

	# Update student
	student_doc.school_class = to_class
	student_doc.section = to_section
	student_doc.academic_year = academic_year
	student_doc.save()

	# Create enrolment record for transfer
	frappe.get_doc({
		"doctype": "Enrolment",
		"student": student,
		"academic_year": academic_year,
		"school_class": to_class,
		"section": to_section,
		"enrolment_date": nowdate(),
		"outcome": "Transferred",
		"promoted_to_class": to_class,
		"promoted_to_section": to_section,
		"remarks": reason
	}).insert()

	log_audit("TRANSFER", "Student", student,
		before={"class": old_class, "section": old_section},
		after={"class": to_class, "section": to_section, "reason": reason})

	return {"student": student, "message": "Student transferred successfully"}


@frappe.whitelist()
def leave_student(student: str, left_on: str, left_reason: str) -> Dict[str, Any]:
	"""Mark student as left"""
	if not frappe.has_permission("Student", "write"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	student_doc = frappe.get_doc("Student", student)
	if not student_doc.has_permission("write"):
		frappe.throw(_("Not permitted to update this student"))
	
	student_doc.status = "Left"
	student_doc.left_on = left_on
	student_doc.left_reason = left_reason
	student_doc.save()

	log_audit("LEAVE", "Student", student,
		before={"status": "Active"},
		after={"status": "Left", "left_on": left_on, "left_reason": left_reason})

	return {"student": student, "message": "Student marked as left"}


@frappe.whitelist()
def reactivate_student(student: str) -> Dict[str, Any]:
	"""Reactivate a left student"""
	if not frappe.has_permission("Student", "write"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	student_doc = frappe.get_doc("Student", student)
	if not student_doc.has_permission("write"):
		frappe.throw(_("Not permitted to update this student"))
	
	if student_doc.status != "Left":
		frappe.throw(_("Only left students can be reactivated"))

	student_doc.status = "Active"
	student_doc.left_on = None
	student_doc.left_reason = ""
	student_doc.save()

	log_audit("REACTIVATE", "Student", student,
		before={"status": "Left"},
		after={"status": "Active"})

	return {"student": student, "message": "Student reactivated"}


@frappe.whitelist()
def export_students(filters: Dict = None, fields: List[str] = None) -> Dict[str, Any]:
	"""Export students to CSV"""
	if not frappe.has_permission("Student", "export"):
		frappe.throw(_("Not permitted to export students"), frappe.PermissionError)

	if not fields:
		fields = ["name", "admission_no", "student_name", "first_name", "last_name", "gender",
			"date_of_birth", "blood_group", "admission_date", "academic_year", "school_class",
			"section", "roll_no", "status", "left_on", "left_reason", "address",
			"emergency_phone", "medical_notes", "is_staff_child", "staff_parent",
			"previous_school", "transfer_certificate_no", "transfer_certificate_date"]

	students = frappe.get_all("Student", filters=filters or {}, fields=fields, order_by="admission_no asc")

	# Generate CSV
	import csv
	import io
	output = io.StringIO()
	writer = csv.DictWriter(output, fieldnames=fields)
	writer.writeheader()
	for s in students:
		writer.writerow(s)

	# Create file
	file_doc = frappe.get_doc({
		"doctype": "File",
		"file_name": f"students_export_{frappe.utils.now().replace(':', '-')}.csv",
		"content": output.getvalue(),
		"is_private": 1
	}).insert(ignore_permissions=True)

	return {"file_url": file_doc.file_url, "count": len(students)}


@frappe.whitelist()
def update_student(data: Dict[str, Any]) -> Dict[str, Any]:
	"""Update student with guardians"""
	if frappe.session.user == "Guest":
		frappe.throw(_("Authentication required"), frappe.AuthenticationError)

	if not frappe.has_permission("Student", "write"):
		frappe.throw(_("Not permitted to update students"), frappe.PermissionError)

	student_name = data.get("student")
	if not student_name:
		frappe.throw(_("Student is required"), frappe.ValidationError)

	student = frappe.get_doc("Student", student_name)
	if not student.has_permission("write"):
		frappe.throw(_("Not permitted to update this student"), frappe.PermissionError)

	# Store old values for audit
	old_values = student.as_dict()

	try:
		# Update basic fields
		student.first_name = data.get("first_name", student.first_name)
		student.last_name = data.get("last_name", student.last_name)
		student.gender = data.get("gender", student.gender)
		student.date_of_birth = data.get("date_of_birth", student.date_of_birth)
		student.blood_group = data.get("blood_group", student.blood_group)
		student.admission_date = data.get("admission_date", student.admission_date)
		student.academic_year = data.get("academic_year", student.academic_year)
		student.school_class = data.get("school_class", student.school_class)
		student.section = data.get("section", student.section)
		student.roll_no = data.get("roll_no", student.roll_no)
		student.status = data.get("status", student.status)
		student.left_on = data.get("left_on", student.left_on)
		student.left_reason = data.get("left_reason", student.left_reason)
		student.address = data.get("address", student.address)
		student.emergency_phone = data.get("emergency_phone", student.emergency_phone)
		student.medical_notes = data.get("medical_notes", student.medical_notes)
		student.is_staff_child = data.get("is_staff_child", student.is_staff_child)
		student.staff_parent = data.get("staff_parent", student.staff_parent)
		student.previous_school = data.get("previous_school", student.previous_school)
		student.transfer_certificate_no = data.get("transfer_certificate_no", student.transfer_certificate_no)
		student.transfer_certificate_date = data.get("transfer_certificate_date", student.transfer_certificate_date)

		# Update guardians if provided
		if "guardians" in data:
			# Clear existing guardians
			student.guardians = []
			for g in data.get("guardians", []):
				guardian = get_or_create_guardian(g)
				student.append("guardians", {
					"guardian": guardian.name,
					"relation": g.get("relation", "Guardian"),
					"is_primary": g.get("is_primary", 0),
					"is_emergency_contact": g.get("is_emergency_contact", 0),
					"receives_notifications": g.get("receives_notifications", 1)
				})

		student.save(ignore_permissions=False)

		# Audit log
		log_audit("UPDATE", "Student", student.name, before=old_values, after=student.as_dict())

		return {"student": student.name, "admission_no": student.admission_no}

	except frappe.ValidationError:
		raise
	except Exception as e:
		frappe.log_error(frappe.get_traceback(), "Student Update Failed")
		frappe.throw(_("Failed to update student: {0}").format(str(e)))


def log_audit(action: str, doctype: str, docname: str, before: Dict = None, after: Dict = None):
	"""Log audit trail"""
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