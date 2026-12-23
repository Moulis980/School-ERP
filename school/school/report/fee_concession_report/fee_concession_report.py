"""School accounts report."""

from school.fee_reports import report


def execute(filters: dict | None = None) -> tuple:
	"""Run Fee Concession Report."""
	return report("concessions", filters)
