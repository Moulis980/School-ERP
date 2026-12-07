import frappe
from frappe import _
from frappe.utils import nowdate, add_days, getdate


def send_fee_reminders():
	"""Send fee reminders 3 days before due, on due date, 7 days overdue"""
	# Idempotent: Check if reminder already sent today for this student/fee
	# Use frappe.db.exists with date filter
	pass


def process_late_fees():
	"""Process late fees for overdue student fees"""
	pass


def check_transport_documents():
	"""Check transport document expiry"""
	pass


def send_library_overdue_notices():
	"""Send library overdue notices"""
	pass


def send_low_stock_alerts():
	"""Send low stock alerts for stationery/uniforms"""
	pass


def check_asset_warranty():
	"""Check assets with warranty expiring in 30 days"""
	pass


def send_unmarked_attendance_reminders():
	"""Send reminders for unmarked attendance"""
	pass