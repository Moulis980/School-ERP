"""School website page."""

from school.portal import get_portal_context

no_cache = 1


def get_context(context: dict) -> None:
	"""Build this page using the authenticated session."""
	get_portal_context(context, "school_overview")
