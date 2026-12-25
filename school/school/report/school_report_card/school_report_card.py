"""Printable student report card."""

from school.campus.reports import report_card


def execute(filters: dict | None = None) -> tuple:
	"""Scope by student, date range and teacher permissions."""
	return report_card(filters or {})
