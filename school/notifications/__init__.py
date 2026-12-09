import frappe

def get_notification_config():
	return {
		"for_doctype": {
			"Student": {
				"contacts": "school.notifications.get_student_contacts"
			},
			"Student Fee": {
				"contacts": "school.notifications.get_fee_contacts"
			},
			"Student Attendance": {
				"contacts": "school.notifications.get_attendance_contacts"
			},
			"Transport Allocation": {
				"contacts": "school.notifications.get_transport_contacts"
			},
			"Hostel Allocation": {
				"contacts": "school.notifications.get_hostel_contacts"
			},
			"Library Loan": {
				"contacts": "school.notifications.get_library_contacts"
			},
			"Leave Request": {
				"contacts": "school.notifications.get_leave_contacts"
			},
			"Hostel Outpass": {
				"contacts": "school.notifications.get_outpass_contacts"
			}
		}
	}

def get_student_contacts(doc):
	"""Return guardians who should receive notifications for this student"""
	contacts = []
	for guardian_link in doc.guardians:
		if guardian_link.receives_notifications:
			guardian = frappe.get_doc("Guardian", guardian_link.guardian)
			if guardian.email:
				contacts.append(guardian.email)
			if guardian.user:
				user = frappe.get_doc("User", guardian.user)
				if user.email:
					contacts.append(user.email)
	return contacts

def get_fee_contacts(doc):
	"""Return contacts for fee notifications"""
	return get_student_contacts(frappe.get_doc("Student", doc.student))

def get_attendance_contacts(doc):
	"""Return contacts for attendance notifications"""
	return get_student_contacts(frappe.get_doc("Student", doc.student))

def get_transport_contacts(doc):
	"""Return contacts for transport notifications"""
	return get_student_contacts(frappe.get_doc("Student", doc.student))

def get_hostel_contacts(doc):
	"""Return contacts for hostel notifications"""
	return get_student_contacts(frappe.get_doc("Student", doc.student))

def get_library_contacts(doc):
	"""Return contacts for library notifications"""
	if doc.student:
		return get_student_contacts(frappe.get_doc("Student", doc.student))
	return []

def get_leave_contacts(doc):
	"""Return contacts for leave notifications"""
	if doc.user:
		user = frappe.get_doc("User", doc.user)
		return [user.email] if user.email else []
	return []

def get_outpass_contacts(doc):
	"""Return contacts for outpass notifications"""
	return get_student_contacts(frappe.get_doc("Student", doc.student))