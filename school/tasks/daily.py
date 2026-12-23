import frappe
from frappe import _
from frappe.utils import nowdate, add_days, getdate, get_datetime


def send_fee_reminders() -> None:
	"""Queue reminders for eligible families once per billing date."""
	from school.fee_jobs import reminders

	reminders()


def process_late_fees() -> None:
	"""Prepare late fee drafts for human review."""
	from school.fee_jobs import late_drafts

	late_drafts()


def check_transport_documents():
	"""Check transport document expiry"""
	expiry_threshold = add_days(nowdate(), 30)
	
	expiring_docs = frappe.get_all("Transport Document",
		filters={
			"expiry_date": ["<=", expiry_threshold],
			"status": "Active"
		},
		fields=["name", "vehicle", "document_type", "expiry_date"]
	)
	
	for doc in expiring_docs:
		vehicle = frappe.get_doc("Vehicle", doc.vehicle)
		if vehicle.driver:
			driver = frappe.get_doc("Driver", vehicle.driver)
			if driver.user:
				frappe.enqueue(
					"school.api.notifications.send_document_expiry_alert",
					queue="short",
					driver_user=driver.user,
					vehicle=vehicle.name,
					document_type=doc.document_type,
					expiry_date=doc.expiry_date
				)


def send_library_overdue_notices():
	"""Send library overdue notices"""
	settings = frappe.get_single("School Settings")
	fine_per_day = settings.library_fine_per_day or 5
	
	overdue_loans = frappe.get_all("Library Loan",
		filters={
			"return_date": ["<", nowdate()],
			"status": "Issued",
			"docstatus": 1
		},
		fields=["name", "student", "book", "return_date"]
	)
	
	for loan in overdue_loans:
		loan_doc = frappe.get_doc("Library Loan", loan.name)
		days_overdue = (getdate(nowdate()) - getdate(loan_doc.return_date)).days
		fine = days_overdue * fine_per_day
		
		if fine > 0:
			loan_doc.db_set("fine_amount", fine)
		
		# Send notification to student/guardian
		guardians = frappe.get_all("Student Guardian",
			filters={"parent": loan.student, "receives_notifications": 1},
			fields=["guardian"]
		)
		
		for g in guardians:
			guardian = frappe.get_doc("Guardian", g.guardian)
			if guardian.user:
				frappe.enqueue(
					"school.api.notifications.send_library_overdue_notice",
					queue="short",
					student=loan.student,
					guardian_user=guardian.user,
					book=loan.book,
					days_overdue=days_overdue,
					fine_amount=fine
				)


def send_low_stock_alerts():
	"""Send low stock alerts for stationery/uniforms"""
	# Stationery
	low_stock_items = frappe.get_all("Bin",
		filters={
			"actual_qty": ["<=", 0],
			"item_code": ["like", "STN-%"]
		},
		fields=["item_code", "actual_qty", "warehouse"]
	)
	
	for item in low_stock_items:
		managers = frappe.get_all("User", filters={"role": "Store Manager"}, pluck="name")
		for manager in managers:
			frappe.enqueue(
				"school.api.notifications.send_low_stock_alert",
				queue="short",
				user=manager,
				item_code=item.item_code,
				qty=item.actual_qty,
				warehouse=item.warehouse
			)


def check_asset_warranty():
	"""Check assets with warranty expiring in 30 days"""
	expiry_threshold = add_days(nowdate(), 30)
	
	expiring_assets = frappe.get_all("Asset",
		filters={
			"warranty_expiry_date": ["<=", expiry_threshold],
			"status": ["in", ["Submitted", "In Use"]]
		},
		fields=["name", "asset_name", "warranty_expiry_date", "location"]
	)
	
	for asset in expiring_assets:
		managers = frappe.get_all("User", filters={"role": "Asset Manager"}, pluck="name")
		for manager in managers:
			frappe.enqueue(
				"school.api.notifications.send_warranty_expiry_alert",
				queue="short",
				user=manager,
				asset=asset.name,
				asset_name=asset.asset_name,
				expiry_date=asset.warranty_expiry_date
			)


def send_unmarked_attendance_reminders():
	"""Send reminders for unmarked attendance"""
	from frappe.utils import getdate
	
	today = getdate(nowdate())
	
	sections_without_attendance = frappe.db.sql("""
		SELECT s.name, s.section_name, c.class_name, s.class_teacher
		FROM `tabSection` s
		JOIN `tabSchool Class` c ON c.name = s.school_class
		WHERE s.is_active = 1
		AND s.class_teacher IS NOT NULL
		AND NOT EXISTS (
			SELECT 1 FROM `tabStudent Attendance` sa
			WHERE sa.section = s.name AND sa.date = %s AND sa.docstatus = 1
		)
		AND EXISTS (
			SELECT 1 FROM `tabStudent` st
			WHERE st.section = s.name AND st.status = 'Active'
		)
	""", today, as_dict=True)
	
	for sec in sections_without_attendance:
		if sec.class_teacher:
			frappe.enqueue(
				"school.api.notifications.send_unmarked_attendance_reminder",
				queue="short",
				teacher_user=sec.class_teacher,
				section=sec.name,
				section_name=sec.section_name,
				class_name=sec.class_name,
				date=today
			)