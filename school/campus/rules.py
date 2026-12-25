"""Shared campus invariants. Dates on allocations are inclusive."""

from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal


def peak_occupancy(periods: list[tuple[date, date]]) -> int:
	"""Count concurrent residents, including same-day arrivals and departures."""
	events: dict[date, int] = defaultdict(int)
	for start, end in periods:
		if end < start:
			raise ValueError("Invalid period")
		events[start] += 1
		events[end + timedelta(days=1)] -= 1
	active = peak = 0
	for day in sorted(events):
		active += events[day]
		peak = max(active, peak)
	return peak


def overdue(due: date, as_of: date, rate: float) -> float:
	"""Do not charge for the due date itself."""
	if rate < 0:
		raise ValueError("Negative daily rate")
	return float((Decimal(str(rate)) * max(0, (as_of - due).days)).quantize(Decimal("0.01")))


def grade(
	marks: float, maximum: float, passing: float, scale: list[tuple[float, str]]
) -> tuple[float, str, str]:
	"""Calculate grade and pass status using the school's lower percentage boundaries."""
	if not (0 <= marks <= maximum and 0 <= passing <= maximum and maximum > 0):
		raise ValueError("Check marks and pass threshold.")
	pct = round(100 * marks / maximum, 2)
	label = next((name for lower, name in sorted(scale, reverse=True) if pct >= lower), "")
	return pct, label, "Pass" if marks >= passing else "Fail"


def valid_transition(before: str, after: str) -> bool:
	"""Only record physical boarding and disembarkation in order."""
	return before == after or after in {"Pending": ("Boarded", "Absent"), "Boarded": ("Dropped",)}.get(
		before, ()
	)
