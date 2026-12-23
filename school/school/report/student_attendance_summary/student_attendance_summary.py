"""Frappe Script Report entry point."""

from school.reports.student_attendance_summary.student_attendance_summary import get_data


def execute(filters: dict | None = None) -> tuple:
	"""Render Student Attendance Summary in Desk."""
	result = get_data(filters)
	return result["columns"], result["data"], result.get("message"), result["chart"], result["summary"]
