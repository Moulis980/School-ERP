"""School report."""

from school.campus import reports


def execute(filters: dict | None = None) -> tuple:
	"""Run School Exam Rankings."""
	return reports.exams(filters or {})
