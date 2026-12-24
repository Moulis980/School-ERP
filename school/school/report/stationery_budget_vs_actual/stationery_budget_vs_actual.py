from school.stationery.reports import budgets


def execute(filters: dict | None = None) -> tuple:
	"""Run the Stationery Budget vs Actual report."""
	return budgets(filters or {})
