from school.stationery.reports import low_stock


def execute(filters: dict | None = None) -> tuple:
	"""Run the Stationery Low Stock Report report."""
	return low_stock(filters or {})
