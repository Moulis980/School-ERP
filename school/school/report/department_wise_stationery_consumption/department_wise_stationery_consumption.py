from school.stationery.reports import by_department


def execute(filters: dict | None = None) -> tuple:
	"""Run the Department-wise Stationery Consumption report."""
	return by_department(filters or {})
