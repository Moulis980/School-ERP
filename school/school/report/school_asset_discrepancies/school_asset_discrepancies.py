"""School report."""

from school.campus import reports


def execute(filters: dict | None = None) -> tuple:
	"""Run School Asset Discrepancies."""
	return reports.asset_exceptions(filters or {})
