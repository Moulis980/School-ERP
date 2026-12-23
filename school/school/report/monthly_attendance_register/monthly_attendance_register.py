"""Frappe Script Report entry point."""

from school.reports.monthly_attendance_register.monthly_attendance_register import get_data


def execute(filters: dict | None = None) -> tuple:
	"""Render Monthly Attendance Register in Desk."""
	result = get_data(filters)
	return result["columns"], result["data"], result.get("message"), result["chart"], result["summary"]
