import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

def before_install():
	"""Setup before app installation"""
	pass

def after_install():
	"""Setup after app installation"""
	# DocTypes are created during migration, not here
	# This is intentionally left empty
	pass

def create_school_settings():
	"""Create School Settings DocType"""
	from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
	
	# This will be created via migration
	pass

def create_default_warehouses():
	"""Create default warehouses for school"""
	company_name = frappe.defaults.get_global_default("company") or frappe.get_all("Company", limit=1)[0].name
	company = frappe.get_doc("Company", company_name)
	company_abbr = company.abbr
	
	# Create Main Store as group warehouse first
	if not frappe.db.exists("Warehouse", {"warehouse_name": "Main Store", "company": company_name}):
		frappe.get_doc({
			"doctype": "Warehouse",
			"warehouse_name": "Main Store",
			"company": company_name,
			"is_group": 1
		}).insert(ignore_permissions=True)
	
	warehouses = [
		{
			"warehouse_name": "Stationery Store",
			"company": company_name,
			"is_group": 0,
			"parent_warehouse": "Main Store - " + company_abbr
		},
		{
			"warehouse_name": "Uniform Store",
			"company": company_name,
			"is_group": 0,
			"parent_warehouse": "Main Store - " + company_abbr
		},
		{
			"warehouse_name": "Library Store",
			"company": company_name,
			"is_group": 0,
			"parent_warehouse": "Main Store - " + company_abbr
		}
	]
	
	for wh_data in warehouses:
		if not frappe.db.exists("Warehouse", {"warehouse_name": wh_data["warehouse_name"], "company": company_name}):
			frappe.get_doc({"doctype": "Warehouse", **wh_data}).insert(ignore_permissions=True)

def create_default_fee_heads():
	"""Create default fee heads"""
	company_name = frappe.defaults.get_global_default("company") or frappe.get_all("Company", limit=1)[0].name
	company_abbr = frappe.get_cached_value("Company", company_name, "abbr")
	
	fee_heads = [
		{
			"fee_head_name": "Tuition Fee",
			"fee_type": "Tuition",
			"income_account": "Income - " + company_abbr,
			"late_fee_applicable": 1,
			"late_fee_type": "Percentage",
			"late_fee_value": 2,
			"late_fee_frequency": "Monthly"
		},
		{
			"fee_head_name": "Transport Fee",
			"fee_type": "Transport",
			"income_account": "Income - " + company_abbr,
			"late_fee_applicable": 1,
			"late_fee_type": "Fixed",
			"late_fee_value": 100,
			"late_fee_frequency": "Monthly"
		},
		{
			"fee_head_name": "Hostel Fee",
			"fee_type": "Hostel",
			"income_account": "Income - " + company_abbr,
			"late_fee_applicable": 1,
			"late_fee_type": "Fixed",
			"late_fee_value": 200,
			"late_fee_frequency": "Monthly"
		},
		{
			"fee_head_name": "Library Fine",
			"fee_type": "Library",
			"income_account": "Income - " + company_abbr,
			"late_fee_applicable": 0
		},
		{
			"fee_head_name": "Uniform Fee",
			"fee_type": "Uniform",
			"income_account": "Income - " + company_abbr,
			"late_fee_applicable": 0
		},
		{
			"fee_head_name": "Stationery Fee",
			"fee_type": "Stationery",
			"income_account": "Income - " + company_abbr,
			"late_fee_applicable": 0
		},
		{
			"fee_head_name": "Admission Fee",
			"fee_type": "Other",
			"income_account": "Income - " + company_abbr,
			"late_fee_applicable": 0
		},
		{
			"fee_head_name": "Examination Fee",
			"fee_type": "Other",
			"income_account": "Income - " + company_abbr,
			"late_fee_applicable": 1,
			"late_fee_type": "Fixed",
			"late_fee_value": 50,
			"late_fee_frequency": "One-time"
		}
	]
	
	for fh_data in fee_heads:
		if not frappe.db.exists("Fee Head", {"fee_head_name": fh_data["fee_head_name"]}):
			frappe.get_doc({"doctype": "Fee Head", **fh_data}).insert(ignore_permissions=True)

def create_default_leave_types():
	"""Create default leave types for staff"""
	leave_types = [
		{
			"leave_type_name": "Casual Leave",
			"code": "CL",
			"days_per_year": 12,
			"is_paid": 1,
			"allow_half_day": 1,
			"carry_forward_max": 0
		},
		{
			"leave_type_name": "Sick Leave",
			"code": "SL",
			"days_per_year": 10,
			"is_paid": 1,
			"allow_half_day": 1,
			"carry_forward_max": 0
		},
		{
			"leave_type_name": "Earned Leave",
			"code": "EL",
			"days_per_year": 15,
			"is_paid": 1,
			"allow_half_day": 1,
			"carry_forward_max": 30
		},
		{
			"leave_type_name": "Maternity Leave",
			"code": "ML",
			"days_per_year": 180,
			"is_paid": 1,
			"allow_half_day": 0,
			"carry_forward_max": 0
		},
		{
			"leave_type_name": "Study Leave",
			"code": "STL",
			"days_per_year": 30,
			"is_paid": 0,
			"allow_half_day": 1,
			"carry_forward_max": 0
		}
	]
	
	for lt_data in leave_types:
		if not frappe.db.exists("Leave Type", {"leave_type_name": lt_data["leave_type_name"]}):
			frappe.get_doc({"doctype": "Leave Type", **lt_data}).insert(ignore_permissions=True)

def setup_number_series():
	"""Setup numbering series for school doctypes"""
	series_list = [
		{"name": "STU-.YYYY.-", "prefix": "STU-"},
		{"name": "SRQ-.YYYY.-", "prefix": "SRQ-"},
		{"name": "SAU-.YYYY.-", "prefix": "SAU-"},
		{"name": "UOR-.YYYY.-", "prefix": "UOR-"},
		{"name": "FEE-.YYYY.-", "prefix": "FEE-"},
		{"name": "CON-.YYYY.-", "prefix": "CON-"},
		{"name": "REF-.YYYY.-", "prefix": "REF-"},
		{"name": "DCL-.YYYY.-", "prefix": "DCL-"},
		{"name": "RTE-.YYYY.-", "prefix": "RTE-"},
		{"name": "TAL-.YYYY.-", "prefix": "TAL-"},
		{"name": "TDC-.YYYY.-", "prefix": "TDC-"},
		{"name": "MNT-.YYYY.-", "prefix": "MNT-"},
		{"name": "FUL-.YYYY.-", "prefix": "FUL-"},
		{"name": "TRP-.YYYY.-", "prefix": "TRP-"},
		{"name": "BRD-.YYYY.-", "prefix": "BRD-"},
		{"name": "LIB-.YYYY.-", "prefix": "LIB-"},
		{"name": "LCP-.YYYY.-", "prefix": "LCP-"},
		{"name": "LLN-.YYYY.-", "prefix": "LLN-"},
		{"name": "HST-.YYYY.-", "prefix": "HST-"},
		{"name": "HRM-.YYYY.-", "prefix": "HRM-"},
		{"name": "HOP-.YYYY.-", "prefix": "HOP-"},
		{"name": "HRC-.YYYY.-", "prefix": "HRC-"},
		{"name": "CIR-.YYYY.-", "prefix": "CIR-"},
		{"name": "EVT-.YYYY.-", "prefix": "EVT-"},
		{"name": "AST-.YYYY.-", "prefix": "AST-"},
		{"name": "AVF-.YYYY.-", "prefix": "AVF-"}
	]
	
	for series in series_list:
		if not frappe.db.exists("Numbering Series", series["name"]):
			frappe.get_doc({
				"doctype": "Numbering Series",
				"name": series["name"],
				"prefix": series["prefix"]
			}).insert(ignore_permissions=True)

def before_tests():
	"""Setup for running tests"""
	frappe.flags.ignore_permissions = True