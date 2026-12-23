"""Frappe Script Report entry point for Student Attendance Summary."""

from school.reports.student_attendance_summary.student_attendance_summary import get_data


def execute(filters: dict | None = None) -> tuple:
	"""Render Student Attendance Summary in Frappe Desk."""
	result = get_data(filters)
	return (
		result["columns"],
		result["data"],
		result.get("message"),
		result.get("chart"),
		result.get("summary"),
	)
