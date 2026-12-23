"""Frappe Script Report entry point."""

from school.reports.unmarked_attendance_report.unmarked_attendance_report import get_data


def execute(filters: dict | None = None) -> tuple:
	"""Render Unmarked Attendance Report in Desk."""
	result = get_data(filters)
	return result["columns"], result["data"], result.get("message"), result["chart"], result["summary"]
