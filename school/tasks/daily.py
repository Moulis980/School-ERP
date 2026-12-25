import frappe
from frappe.utils import getdate, nowdate

from school.campus.alerts import overdue_books as send_library_overdue_notices
from school.campus.alerts import transport_expiry as check_transport_documents
from school.campus.alerts import warranty as check_asset_warranty


def send_fee_reminders() -> None:
	"""Queue reminders for eligible families once per billing date."""
	from school.fee_jobs import reminders

	reminders()


def process_late_fees() -> None:
	"""Prepare late fee drafts for human review."""
	from school.fee_jobs import late_drafts

	late_drafts()


def send_unmarked_attendance_reminders() -> None:
	"""Send reminders for unmarked attendance"""

	today = getdate(nowdate())

	sections_without_attendance = frappe.db.sql(
		"""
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
	""",
		today,
		as_dict=True,
	)

	for sec in sections_without_attendance:
		if sec.class_teacher:
			frappe.enqueue(
				"school.api.notifications.send_unmarked_attendance_reminder",
				queue="short",
				teacher_user=sec.class_teacher,
				section=sec.name,
				section_name=sec.section_name,
				class_name=sec.class_name,
				date=today,
			)
