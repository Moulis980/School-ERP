"""Frappe Script Report entry point for Student Enrolment Report."""

from school.reports.student_enrolment_report.student_enrolment_report import get_data


def execute(filters: dict | None = None) -> tuple:
	"""Render Student Enrolment Report in Frappe Desk."""
	result = get_data(filters)
	return (
		result["columns"],
		result["data"],
		result.get("message"),
		result.get("chart"),
		result.get("summary"),
	)
