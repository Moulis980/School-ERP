"""Online admission intake for signed-in applicants."""

import frappe

no_cache = 1


def get_context(context: dict) -> None:
	"""Redirect to login before displaying the intake form."""
	if frappe.session.user == "Guest":
		frappe.local.flags.redirect_location = "/login?redirect-to=/admissions"
		raise frappe.Redirect
	frappe.has_permission("School Application", ptype="create", throw=True)
	context["no_cache"] = 1
