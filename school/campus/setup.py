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
		"Purchase Invoice": [
			("school_vehicle", "School vehicle", "Link", "bill_date", "Vehicle"),
			(
				"school_vehicle_cost",
				"Vehicle expense",
				"Select",
				"custom_school_vehicle",
				"\nFuel\nMaintenance\nRepair\nInsurance\nOther",
			),
			("school_odometer", "Odometer at purchase", "Int", "custom_school_vehicle_cost", None),
		],
		"Sales Order": [
			("uniform_request", "Uniform request", "Link", "customer", "Uniform Request"),
			("uniform_key", "School order key", "Data", "custom_uniform_request", None),
		],
		"Asset": [("school_warranty_expiry", "Warranty expiry", "Date", "available_for_use_date", None)],
		"Student": [
			("school_application", "Admission application", "Link", "admission_date", "School Application"),
			("library_suspended", "Library borrowing suspended", "Check", "custom_school_application", None),
			("library_until", "Library membership valid through", "Date", "custom_library_suspended", None),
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
	if "hrms" not in frappe.get_installed_apps():
		fields["Employee"] = [
			("school_leave_days", "School leave days per calendar year", "Int", "department", None)
		]
	custom: dict[str, list[dict]] = {}
	for dt, rows in fields.items():
		custom[dt] = []
		for key, label, kind, after, options in rows:
			item: dict = dict(
				fieldname="custom_" + key, label=label, fieldtype=kind, insert_after=after, options=options
			)
			if key in ("school_vehicle", "school_vehicle_cost", "school_odometer"):
				item.update(print_hide=1)
			if key == "school_vehicle":
				item.update(
					in_standard_filter=1, description="Optional. Use only for a bill covering one vehicle."
				)
			if key in ("school_vehicle_cost", "school_odometer"):
				item.update(depends_on="eval:doc.custom_school_vehicle")
			if key == "school_vehicle_cost":
				item.update(mandatory_depends_on="eval:doc.custom_school_vehicle")
			if key == "school_odometer":
				item.update(non_negative=1, no_copy=1)
			if key == "school_leave_days":
				item.update(
					non_negative=1,
					no_copy=1,
					description="Full days for the school register only. Frappe HR uses Leave Allocation.",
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
	# Old sites stored a numeric amount in the currency code field.
	currency = frappe.db.get_single_value("School Settings", "default_currency")
	if currency and not frappe.db.exists("Currency", currency) and str(currency).replace(".", "").isdigit():
		frappe.db.set_single_value(
			"School Settings", "default_currency", frappe.defaults.get_global_default("currency") or None
		)
