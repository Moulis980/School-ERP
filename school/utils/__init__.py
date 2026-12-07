import frappe
from frappe import _
from frappe.utils import flt, getdate, nowdate, add_days, add_months, get_first_day, get_last_day

def get_current_academic_year():
	"""Get the current academic year"""
	return frappe.get_single("School Settings").current_academic_year

def get_academic_year_terms(academic_year=None):
	"""Get terms for an academic year"""
	if not academic_year:
		academic_year = get_current_academic_year()
	return frappe.get_all("Academic Year Term",
		filters={"parent": academic_year},
		fields=["name", "term_name", "sequence", "start_date", "end_date", "fee_due_date"],
		order_by="sequence"
	)

def is_student_active(student):
	"""Check if student is active"""
	student_doc = frappe.get_doc("Student", student)
	return student_doc.status == "Active"

def get_student_guardians(student):
	"""Get guardians for a student"""
	return frappe.get_all("Student Guardian",
		filters={"parent": student, "parenttype": "Student"},
		fields=["guardian", "relation", "is_primary", "is_emergency_contact", "receives_notifications"]
	)

def get_primary_guardian(student):
	"""Get primary guardian for a student"""
	guardians = get_student_guardians(student)
	for g in guardians:
		if g.is_primary:
			return frappe.get_doc("Guardian", g.guardian)
	return None

def calculate_fee_late_fee(fee_head, overdue_days, amount):
	"""Calculate late fee based on fee head settings"""
	fee_head_doc = frappe.get_doc("Fee Head", fee_head)
	if not fee_head_doc.late_fee_applicable:
		return 0
	
	if fee_head_doc.late_fee_type == "Percentage":
		# Percentage per period (monthly/weekly)
		if fee_head_doc.late_fee_frequency == "Monthly":
			periods = max(1, (overdue_days // 30))
		elif fee_head_doc.late_fee_frequency == "Weekly":
			periods = max(1, (overdue_days // 7))
		else:
			periods = 1
		return flt(amount) * flt(fee_head_doc.late_fee_value) / 100 * periods
	else:
		# Fixed amount per period
		if fee_head_doc.late_fee_frequency == "Monthly":
			periods = max(1, (overdue_days // 30))
		elif fee_head_doc.late_fee_frequency == "Weekly":
			periods = max(1, (overdue_days // 7))
		else:
			periods = 1
		return flt(fee_head_doc.late_fee_value) * periods

def get_student_current_class(student):
	"""Get student's current class and section"""
	student_doc = frappe.get_doc("Student", student)
	return {
		"school_class": student_doc.school_class,
		"section": student_doc.section,
		"academic_year": student_doc.academic_year
	}

def get_class_teacher(section):
	"""Get class teacher for a section"""
	return frappe.db.get_value("Section", section, "class_teacher")

def validate_bus_capacity(bus, academic_year, exclude_allocation=None):
	"""Validate bus capacity for new allocation"""
	bus_doc = frappe.get_doc("Vehicle", bus)
	capacity = bus_doc.seating_capacity or 0
	
	allocations = frappe.get_all("Transport Allocation",
		filters={
			"bus": bus,
			"academic_year": academic_year,
			"status": "Active"
		},
		fields=["name"]
	)
	
	current_count = len(allocations)
	if exclude_allocation:
		current_count = len([a for a in allocations if a.name != exclude_allocation])
	
	return {
		"capacity": capacity,
		"current": current_count,
		"available": capacity - current_count,
		"can_allocate": current_count < capacity
	}

def validate_hostel_room_capacity(room, academic_year, exclude_allocation=None):
	"""Validate hostel room capacity for new allocation"""
	room_doc = frappe.get_doc("Hostel Room", room)
	capacity = room_doc.capacity or 0
	
	allocations = frappe.get_all("Hostel Allocation",
		filters={
			"room": room,
			"academic_year": academic_year,
			"status": "Active"
		},
		fields=["name"]
	)
	
	current_count = len(allocations)
	if exclude_allocation:
		current_count = len([a for a in allocations if a.name != exclude_allocation])
	
	return {
		"capacity": capacity,
		"current": current_count,
		"available": capacity - current_count,
		"can_allocate": current_count < capacity
	}

def get_library_copy_availability(copy):
	"""Check if library copy is available for issue"""
	copy_doc = frappe.get_doc("Library Copy", copy)
	return copy_doc.status == "Available"

def calculate_library_fine(loan, return_date=None):
	"""Calculate fine for overdue library loan"""
	if not return_date:
		return_date = nowdate()
	
	loan_doc = frappe.get_doc("Library Loan", loan)
	if loan_doc.returned_on or loan_doc.status in ["Returned", "Lost"]:
		return 0
	
	due_date = getdate(loan_doc.due_date)
	if getdate(return_date) <= due_date:
		return 0
	
	settings = frappe.get_single("Library Settings")
	overdue_days = (getdate(return_date) - due_date).days
	fine = overdue_days * settings.fine_per_day
	
	return min(fine, settings.max_fine_per_book)

def send_notification(recipients, subject, message, channel="Email", reference_doctype=None, reference_name=None):
	"""Send notification via specified channel"""
	if channel == "Email":
		frappe.sendmail(
			recipients=recipients,
			subject=subject,
			message=message,
			reference_doctype=reference_doctype,
			reference_name=reference_name
		)
	elif channel == "SMS":
		# Integrate with SMS provider
		pass
	elif channel == "WhatsApp":
		# Integrate with WhatsApp provider
		pass
	elif channel == "Push":
		# Send push notification
		pass

def log_audit(action, doctype, docname, before=None, after=None, user=None):
	"""Log audit trail"""
	frappe.get_doc({
		"doctype": "School Audit Log",
		"action": action,
		"doctype": doctype,
		"docname": docname,
		"before_data": frappe.as_json(before) if before else None,
		"after_data": frappe.as_json(after) if after else None,
		"user": user or frappe.session.user,
		"ip_address": frappe.local.request_ip if hasattr(frappe.local, 'request_ip') else None,
		"user_agent": frappe.get_request_header("User-Agent") if hasattr(frappe, 'get_request_header') else None,
		"timestamp": frappe.utils.now()
	}).insert(ignore_permissions=True)