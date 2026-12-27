import frappe
from frappe import _


def has_app_permission() -> bool:
	"""Check if user has permission to access School ERP app"""
	user = frappe.session.user
	if user == "Guest":
		return False

	# School roles that have app access
	school_roles = [
		"School Administrator",
		"Principal",
		"Accountant",
		"Teacher",
		"Store Manager",
		"Store Keeper",
		"Transport Manager",
		"Librarian",
		"Hostel Warden",
		"Asset Manager",
		"HR User",
		"HR Manager",
		"Parent",
		"Driver",
	]

	user_roles = frappe.get_roles(user)
	return any(role in user_roles for role in school_roles)
