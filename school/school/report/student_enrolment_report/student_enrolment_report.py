"""Frappe Script Report entry point."""

from school.reports.student_enrolment_report.student_enrolment_report import get_data


def execute(filters: dict | None = None) -> tuple:
	"""Render Student Enrolment Report in Desk."""
	result = get_data(filters)
	return result["columns"], result["data"], result.get("message"), result["chart"], result["summary"]
