"""Frappe Script Report entry point for Monthly Attendance Register."""

from school.reports.monthly_attendance_register.monthly_attendance_register import get_data


def execute(filters: dict | None = None) -> tuple:
	"""Render Monthly Attendance Register in Frappe Desk."""
	result = get_data(filters)
	return (
		result["columns"],
		result["data"],
		result.get("message"),
		result.get("chart"),
		result.get("summary"),
	)
