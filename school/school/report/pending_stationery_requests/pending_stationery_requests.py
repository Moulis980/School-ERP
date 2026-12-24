from school.stationery.reports import pending


def execute(filters: dict | None = None) -> tuple:
	"""Run the Pending Stationery Requests report."""
	return pending(filters or {})
