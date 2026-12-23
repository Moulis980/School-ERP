"""Frappe Script Report entry point."""

from school.reports.low_attendance_report.low_attendance_report import get_data


def execute(filters: dict | None = None) -> tuple:
	"""Render Low Attendance Report in Desk."""
	result = get_data(filters)
	return result["columns"], result["data"], result.get("message"), result["chart"], result["summary"]
