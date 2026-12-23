"""School accounts report."""

from school.fee_reports import report


def execute(filters: dict | None = None) -> tuple:
	"""Run Class-wise Fee Collection."""
	return report("classes", filters)
