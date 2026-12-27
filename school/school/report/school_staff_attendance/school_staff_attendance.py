"""Staff attendance summary."""

from school.campus.staff import attendance


def execute(filters: dict | None = None) -> tuple:
	"""Summarize approved staff days using the site's HR provider."""
	return attendance(filters or {})
