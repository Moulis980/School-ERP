from frappe.model.document import Document

from school.stationery.rules import lines, open_year


class StationeryKit(Document):
	"""Per-student quantities shared by one class and year."""

	def validate(self) -> None:
		if self.is_active:
			open_year(self.academic_year)
			lines(self, "qty")
