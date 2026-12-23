"""School accounts report."""

from school.fee_reports import report


def execute(filters: dict | None = None) -> tuple:
	"""Run Outstanding Fee Report."""
	return report("outstanding", filters)
