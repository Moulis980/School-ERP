"""Exact calculations for two-decimal company currencies."""

from decimal import ROUND_HALF_UP, Decimal


def money(value: object) -> Decimal:
	"""Round to minor units before applying any billing rules."""
	amount = Decimal(str(value or 0))
	if not amount.is_finite():
		raise ValueError("Invalid amount")
	return amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def split_amount(total: object, count: int, number: int) -> Decimal:
	"""Distribute residual cents to the first instalments."""
	if not 1 <= number <= count <= 36 or money(total) * 100 < count:
		raise ValueError("Invalid instalment or amount")
	base, extra = divmod(int(money(total) * 100), count)
	return Decimal(base + int(number <= extra)) / 100


def discount(base: Decimal, mode: str, value: object) -> Decimal:
	"""Apply an approved fixed or percentage reduction."""
	rate = money(value)
	if mode not in ("Fixed", "Percentage") or rate <= 0 or (mode == "Percentage" and rate > 100):
		raise ValueError("Invalid concession")
	amount = money(base * rate / 100) if mode == "Percentage" else rate
	if not 0 < amount <= base:
		raise ValueError("Concession exceeds instalment or rounds to zero")
	return amount


def state(balance: object, total: object, overdue: bool) -> str:
	"""Classify current ERPNext balances independently of workflow state."""
	if money(total) == 0:
		return "Waived"
	if money(balance) <= 0:
		return "Settled"
	if overdue:
		return "Overdue"
	return "Partial" if money(balance) < money(total) else "Pending"
