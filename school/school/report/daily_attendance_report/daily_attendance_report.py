"""Frappe Script Report entry point for Daily Attendance Report."""

from school.reports.daily_attendance_report.daily_attendance_report import get_data


def execute(filters: dict | None = None) -> tuple:
	"""Render Daily Attendance Report in Frappe Desk."""
	result = get_data(filters)
	return (
		result["columns"],
		result["data"],
		result.get("message"),
		result.get("chart"),
		result.get("summary"),
	)
