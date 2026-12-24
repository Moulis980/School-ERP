from school.stationery.reports import purchases


def execute(filters: dict | None = None) -> tuple:
	"""Run the Monthly Stationery Purchase Summary report."""
	return purchases(filters or {})
