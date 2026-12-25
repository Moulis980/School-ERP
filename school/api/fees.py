"""Explicit Desk actions for school billing."""

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import cint

from school.fee_ledger import ledger, transactions
from school.fees import _key, _read, _require


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=10, seconds=60)
def generate_fees(structure: str, student: str | None = None, instalment_no: int = 0) -> dict:
	"""Generate missing drafts only. Lock the structure to serialize batch runs."""
	return _generate_drafts(structure, student, instalment_no)


def _generate_drafts(structure: str, student: str | None, instalment_no: int) -> dict:
	frappe.has_permission("Student Fee", ptype="create", throw=True)
	plan = _read("Fee Structure", structure)
	status = frappe.db.get_value("Fee Structure", structure, "docstatus", for_update=True)
	_require(status == 1, "Submit the fee structure first.")
	filters = {
		"school_class": plan.school_class,
		"academic_year": plan.academic_year,
		"status": "Active",
		"docstatus": ["!=", 2],
	}
	if plan.get("custom_school_service"):
		service = plan.custom_school_service
		_require(service in ("Transport", "Hostel"), "Unknown service.")
		allocated = frappe.get_list(service + " Allocation", filters={"fee_structure":structure,"docstatus":1}, pluck="student",limit=0)
		_require(allocated and (not student or student in allocated),"No submitted allocation for this service.")
		filters["name"] = ["in", allocated]
	if student:
		filters["name"] = student
	roster = frappe.get_list("Student", filters=filters, fields=["name", "customer"], limit=0)
	_require(roster, "No accessible students match this structure.")
	_require(all(row.customer for row in roster), "Link a Customer to every selected student before billing.")
	number = cint(instalment_no)
	_require(0 <= number <= plan.instalments, "Unknown instalment.")
	numbers = [number] if number else range(1, plan.instalments + 1)
	existing = set(
		frappe.get_all(
			"Student Fee", filters={"fee_structure": structure, "docstatus": ["!=", 2]}, pluck="billing_key"
		)
	)
	created = 0
	for row in roster:
		for index in numbers:
			if _key(row.name, structure, index, False) not in existing:
				frappe.get_doc(
					dict(
						doctype="Student Fee", student=row.name, fee_structure=structure, instalment_no=index
					)
				).insert()
				created += 1
	return {"created": created, "skipped": len(roster) * len(numbers) - created}


@frappe.whitelist()
def get_student_account(student: str) -> dict:
	"""Return a permission-filtered account for Desk users."""
	_read("Student", student)
	frappe.has_permission("Student Fee", ptype="read", throw=True)
	fees = ledger({"student": student})
	return {"student": student, "fees": fees, "payments": transactions(fees)}
