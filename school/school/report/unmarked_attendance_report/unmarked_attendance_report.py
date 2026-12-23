"""Frappe Script Report entry point for Unmarked Attendance Report."""

from school.reports.unmarked_attendance_report.unmarked_attendance_report import get_data


def execute(filters: dict | None = None) -> tuple:
	"""Render Unmarked Attendance Report in Frappe Desk."""
	result = get_data(filters)
	return (
		result["columns"],
		result["data"],
		result.get("message"),
		result.get("chart"),
		result.get("summary"),
	)
