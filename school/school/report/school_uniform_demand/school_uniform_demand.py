"""School report."""

from school.campus import reports


def execute(filters: dict | None = None) -> tuple:
	"""Run School Uniform Demand."""
	return reports.uniform_demand(filters or {})
