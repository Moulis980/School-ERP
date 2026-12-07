import frappe
from frappe.website.utils import get_home_page

def extend_controller(controller):
	"""Extend website page controller for SPA routing"""
	original_get_context = controller.get_context
	
	def get_context(context):
		# Call original get_context
		if original_get_context:
			original_get_context(context)
		
		# Add school-specific context for SPA
		context.school_app = True
		context.app_name = "school"
	
	controller.get_context = get_context
	return controller