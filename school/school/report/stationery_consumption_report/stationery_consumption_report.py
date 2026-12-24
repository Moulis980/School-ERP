from school.stationery.reports import consumption


def execute(filters: dict | None = None) -> tuple:
	"""Run the Stationery Consumption Report report."""
	return consumption(filters or {})
