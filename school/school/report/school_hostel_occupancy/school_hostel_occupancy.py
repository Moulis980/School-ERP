"""School report."""

from school.campus import reports


def execute(filters: dict | None = None) -> tuple:
	"""Run School Hostel Occupancy."""
	return reports.occupancy(filters or {}, False)
