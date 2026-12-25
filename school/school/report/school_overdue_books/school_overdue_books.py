"""School report."""

from school.campus import reports


def execute(filters: dict | None = None) -> tuple:
	"""Run School Overdue Books."""
	return reports.overdue_loans(filters or {})
