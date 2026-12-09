import frappe
from frappe import _
from frappe.utils import getdate, nowdate
from typing import Dict, Any, List


@frappe.whitelist()
def set_current_year(year: str) -> Dict[str, Any]:
	"""Set an academic year as current"""
	if not frappe.has_permission("Academic Year", "write"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	# Unset current flag from all years
	frappe.db.set_value("Academic Year", {"is_current": 1}, "is_current", 0)
	
	# Set new current year
	frappe.db.set_value("Academic Year", year, "is_current", 1)
	frappe.db.commit()
	
	frappe.msgprint(_("Academic Year {0} set as current").format(year))
	return {"success": True, "year": year}


@frappe.whitelist()
def close_year(year: str) -> Dict[str, Any]:
	"""Close the current academic year"""
	if not frappe.has_permission("Academic Year", "write"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	year_doc = frappe.get_doc("Academic Year", year)
	if not year_doc.is_current:
		frappe.throw(_("Only the current academic year can be closed"))

	year_doc.db_set("is_current", 0)
	year_doc.db_set("closed_on", frappe.utils.now())
	frappe.db.commit()
	
	frappe.msgprint(_("Academic Year {0} closed").format(year_doc.year_name))
	return {"success": True, "year": year}


@frappe.whitelist()
def update_terms(year: str, terms: List[Dict[str, Any]]) -> Dict[str, Any]:
	"""Update terms for an academic year"""
	if not frappe.has_permission("Academic Year", "write"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	# Delete existing terms
	frappe.db.delete("Academic Year Term", {"parent": year})
	
	# Create new terms
	for term_data in terms:
		term = frappe.get_doc({
			"doctype": "Academic Year Term",
			"parent": year,
			"parenttype": "Academic Year",
			"parentfield": "terms",
			"term_name": term_data.get("term_name"),
			"sequence": term_data.get("sequence"),
			"start_date": term_data.get("start_date"),
			"end_date": term_data.get("end_date"),
			"fee_due_date": term_data.get("fee_due_date") or None
		})
		term.insert(ignore_permissions=True)
	
	frappe.db.commit()
	return {"success": True, "terms_created": len(terms)}


@frappe.whitelist()
def get_academic_years_with_terms() -> List[Dict[str, Any]]:
	"""Get all academic years with their terms"""
	if not frappe.has_permission("Academic Year", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	years = frappe.get_all("Academic Year",
		fields=["name", "year_name", "year_start_date", "year_end_date", "is_current", "closed_on"],
		order_by="year_start_date desc"
	)
	
	for year in years:
		terms = frappe.get_all("Academic Year Term",
			filters={"parent": year.name},
			fields=["name", "term_name", "sequence", "start_date", "end_date", "fee_due_date", "dues_generated_on"],
			order_by="sequence asc"
		)
		year["terms"] = terms
	
	return years


@frappe.whitelist()
def validate_academic_year_overlap(year_name: str, start_date: str, end_date: str, exclude_name: str = None) -> Dict[str, Any]:
	"""Validate that academic year dates don't overlap with existing years"""
	filters = {
		"year_start_date": ["<=", end_date],
		"year_end_date": [">=", start_date]
	}
	if exclude_name:
		filters["name"] = ["!=", exclude_name]
	
	overlapping = frappe.get_all("Academic Year", filters=filters, fields=["name", "year_name"])
	
	return {
		"valid": len(overlapping) == 0,
		"overlapping": overlapping
	}


@frappe.whitelist()
def get_current_academic_year() -> Dict[str, Any]:
	"""Get the current academic year with terms"""
	year_name = frappe.db.get_value("Academic Year", {"is_current": 1}, "name")
	if not year_name:
		return {"year": None, "terms": []}
	
	year = frappe.get_doc("Academic Year", year_name)
	terms = frappe.get_all("Academic Year Term",
		filters={"parent": year_name},
		fields=["name", "term_name", "sequence", "start_date", "end_date", "fee_due_date", "dues_generated_on"],
		order_by="sequence asc"
	)
	
	return {
		"year": year.as_dict(),
		"terms": terms
	}