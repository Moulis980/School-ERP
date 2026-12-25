"""School report."""

from school.campus import reports


def execute(filters: dict | None = None) -> tuple:
	"""Run School Transport Occupancy."""
	return reports.occupancy(filters or {}, True)
