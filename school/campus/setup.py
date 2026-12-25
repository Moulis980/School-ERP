"""Idempotent school fields on standard ERPNext records."""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields


def ensure_fields() -> None:
	"""Install fields without altering existing financial, HR or stock settings."""
	fields: dict[str, list[tuple[str, str, str, str, str | None]]] = {
		"Vehicle": [("school_seats", "School passenger seats", "Int", "license_plate", None)],
		"Item": [
			("school_uniform", "School uniform", "Check", "is_stock_item", None),
			("uniform_class", "Uniform class", "Link", "custom_school_uniform", "School Class"),
			("uniform_gender", "Uniform gender", "Select", "custom_uniform_class", "\nMale\nFemale\nOther"),
		],
		"Sales Order": [
			("uniform_request", "Uniform request", "Link", "customer", "Uniform Request"),
			("uniform_key", "School order key", "Data", "custom_uniform_request", None),
		],
		"Asset": [("school_warranty_expiry", "Warranty expiry", "Date", "available_for_use_date", None)],
		"Student": [
			("school_application", "Admission application", "Link", "admission_date", "School Application")
		],
		"Fee Structure": [
			("school_service", "Charge only allocated students", "Select", "fee_head", "\nTransport\nHostel")
		],
		"School Settings": [
			(
				"school_grade_scale",
				"Grade thresholds (one percentage and grade per line)",
				"Small Text",
				"loan_period_days",
				None,
			)
		],
	}
	custom: dict[str, list[dict]] = {}
	for dt, rows in fields.items():
		custom[dt] = []
		for key, label, kind, after, options in rows:
			item: dict = dict(
				fieldname="custom_" + key, label=label, fieldtype=kind, insert_after=after, options=options
			)
			if key == "uniform_key":
				item.update(unique=1, hidden=1, read_only=1, no_copy=1)
			if key == "school_application":
				item.update(unique=1, no_copy=1)
			if key == "uniform_request":
				item.update(no_copy=1)
			if key == "school_grade_scale":
				item.update(
					description="Optional. Example lines: 90 A, 75 B, 50 C, 0 D. Use one line per threshold."
				)
			custom[dt].append(item)
	if not frappe.get_meta("Customer").has_field("student"):
		custom["Customer"] = [
			dict(
				fieldname="student",
				label="Student",
				fieldtype="Link",
				options="Student",
				insert_after="customer_name",
				no_copy=1,
				read_only=1,
			)
		]
	create_custom_fields(custom, update=True)
