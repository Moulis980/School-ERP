"""Run with bench execute after migration. Only inspects metadata and controller bindings."""

import json
from pathlib import Path

import frappe
from frappe.model.base_document import get_controller

from school import hooks


def verify() -> dict:
	"""Fail if the site cannot load a workflow, custom field, report, print format or handler."""
	base = Path(frappe.get_app_path("school"))
	errors = []
	checked = []
	for path in (base / "school" / "doctype").glob("*/*.json"):
		if "from school.campus." not in path.with_suffix(".py").read_text():
			continue
		definition = json.loads(path.read_text())
		name = definition["name"]
		if not frappe.db.exists("DocType", name):
			errors.append(name)
			continue
		meta = frappe.get_meta(name)
		for field in definition["field_order"]:
			if not meta.has_field(field):
				errors.append(name + "." + field)
		if get_controller(name).__name__ != name.replace(" ", ""):
			errors.append(name + " controller")
		checked.append(name)
	for dt, field in [
		("Student", "custom_school_application"),
		("Student", "custom_library_until"),
		("Student", "custom_library_suspended"),
		("Customer", "student"),
		("Item", "custom_school_uniform"),
		("Vehicle", "custom_school_seats"),
		("Purchase Invoice", "custom_school_vehicle"),
		("Purchase Invoice", "custom_school_vehicle_cost"),
		("Sales Order", "custom_uniform_request"),
		("Asset", "custom_school_warranty_expiry"),
		("School Settings", "custom_school_grade_scale"),
		("Fee Structure", "custom_school_service"),
		("Driver", "user"),
	]:
		if not frappe.get_meta(dt).has_field(field):
			errors.append(dt + "." + field)
	if "hrms" not in frappe.get_installed_apps() and not frappe.get_meta("Employee").has_field(
		"custom_school_leave_days"
	):
		errors.append("Employee.custom_school_leave_days")
	for group in (hooks.permission_query_conditions, hooks.has_permission, *hooks.doc_events.values()):
		for target in group.values():
			if not callable(frappe.get_attr(target)):
				errors.append(target)
	for targets in hooks.scheduler_events.values():
		for target in targets:
			if not callable(frappe.get_attr(target)):
				errors.append(target)
	for path in (base / "school" / "report").glob("school_*/*.json"):
		report = json.loads(path.read_text())["name"]
		target = f"school.school.report.{path.stem}.{path.stem}.execute"
		if not frappe.db.exists("Report", report) or not callable(frappe.get_attr(target)):
			errors.append(report)
	for dt, name in [
		("Workspace", "School Campus"),
		("Print Format", "Student Certificate"),
		("Print Format", "Library Accession Label"),
		("Print Format", "School Gate Pass"),
	]:
		if not frappe.db.exists(dt, name):
			errors.append(name)
	if errors:
		frappe.throw(frappe._("Missing or mismatched campus metadata") + " — " + ", ".join(errors))
	return dict(
		controllers=len(checked),
		frontend_built=(base / "public/campus/.vite/manifest.json").is_file(),
		hrms_installed="hrms" in frappe.get_installed_apps(),
	)
