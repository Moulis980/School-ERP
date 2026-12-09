import frappe
from frappe import _
from frappe.utils import now_datetime, getdate


def monitor_hostel_outpasses():
	"""Monitor overdue hostel outpasses"""
	now = now_datetime()
	
	overdue_outpasses = frappe.get_all("Hostel Outpass",
		filters={
			"expected_return": ["<", now],
			"status": "Approved",
			"docstatus": 1
		},
		fields=["name", "student", "expected_return", "approved_by"]
	)
	
	for outpass in overdue_outpasses:
		# Update outpass status
		frappe.db.set_value("Hostel Outpass", outpass.name, "status", "Overdue")
		
		# Notify warden
		wardens = frappe.get_all("User", filters={"role": "Hostel Warden"}, pluck="name")
		for warden in wardens:
			frappe.enqueue(
				"school.api.notifications.send_overdue_outpass_alert",
				queue="short",
				user=warden,
				outpass=outpass.name,
				student=outpass.student,
				expected_return=outpass.expected_return
			)
		
		# Notify guardians
		guardians = frappe.get_all("Student Guardian",
			filters={"parent": outpass.student, "receives_notifications": 1},
			fields=["guardian"]
		)
		for g in guardians:
			guardian = frappe.get_doc("Guardian", g.guardian)
			if guardian.user:
				frappe.enqueue(
					"school.api.notifications.send_overdue_outpass_alert",
					queue="short",
					user=guardian.user,
					outpass=outpass.name,
					student=outpass.student,
					expected_return=outpass.expected_return
				)