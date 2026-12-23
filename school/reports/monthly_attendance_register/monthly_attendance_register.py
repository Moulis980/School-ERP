"""Data provider for Monthly Attendance Register."""

from school.reports.core import build


def get_data(filters: dict | None = None) -> dict:
	"""Return report rows, columns, chart and indicators."""
	return build("monthly", filters)
