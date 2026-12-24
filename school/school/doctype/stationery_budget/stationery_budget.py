import frappe
from frappe.model.document import Document

from school.stationery.rules import budget_key, money, open_year, require


class StationeryBudget(Document):
	"""Annual spending limit for one class or department."""

	budget_amount: float
	scope_key: str | None

	def validate(self) -> None:
		open_year(self.academic_year)
		self.scope_key = budget_key(self)
		if self.department:
			department = frappe.get_doc("Department", self.department)
			department.check_permission("read")
			require(department.company == self.company, "Department must belong to the budget company.")
		require(money(self.budget_amount) > 0, "Enter a positive budget amount.")
		self.spent_amount = self.reserved_amount = 0
		self.balance = self.budget_amount = float(money(self.budget_amount))

	def before_cancel(self) -> None:
		current = frappe.get_doc(self.doctype, self.name, for_update=True)
		require(not current.spent_amount and not current.reserved_amount, "The budget is in use.")
		self.scope_key = None
