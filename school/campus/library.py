"""One accession per copy. A loan is closed by returning or reporting loss."""

import frappe
from frappe.model.document import Document
from frappe.utils import add_days, getdate, nowdate

from school.campus.common import active_student, locked
from school.campus.rules import overdue
from school.fees import _require


def member(name: str) -> None:
	"""Use the Student record for membership. Returns remain possible after expiry."""
	student = active_student(name)
	until = student.get("custom_library_until")
	_require(
		not student.get("custom_library_suspended") and (not until or getdate(until) >= getdate()),
		"Library membership is suspended or expired.",
	)


class LibraryBook(Document):
	"""Bibliographic record shared across physical copies."""


class LibraryCopy(Document):
	def validate(self) -> None:
		"""Only circulation can change availability on a borrowed copy."""
		self.copy_barcode = self.accession_number
		if self.is_new():
			self.status = "Available"
		else:
			old = self.get_doc_before_save()
			_require(
				old.status == self.status and (old.status == "Available" or old.book == self.book),
				"Cannot edit the circulation state or reassign an issued copy.",
			)


class LibraryLoan(Document):
	def validate(self) -> None:
		"""Issue to active students within the configured borrowing limit."""
		settings = frappe.get_single("School Settings")
		_require(
			settings.max_books_per_student > 0
			and settings.loan_period_days > 0
			and (settings.library_fine_per_day or 0) >= 0,
			"Configure loan limits, period and daily rate in School Settings.",
		)
		_require(getdate(self.issue_date) <= getdate(), "Issue date cannot be in the future.")
		self.status = "Issued"
		self.due_date = add_days(self.issue_date, settings.loan_period_days)
		self.daily_rate = settings.library_fine_per_day or 0
		self.fine_amount = 0.0
		self.replacement_due = self.renew = self.renewals = 0
		self.returned_on = None
		locked("Student", self.student)
		member(self.student)
		copy = locked("Library Copy", self.library_copy)
		copy.check_permission("read")
		_require(copy.status == "Available", "Copy is unavailable.")
		issued = frappe.db.get_values(
			"Library Loan",
			{"student": self.student, "status": "Issued", "docstatus": 1},
			"name",
			for_update=True,
		)
		_require(len(issued) < settings.max_books_per_student, "Student has reached the borrowing limit.")
		previous = frappe.db.get_value(
			"Library Loan",
			{"library_copy": self.library_copy, "docstatus": 1, "status": "Returned"},
			"returned_on",
			order_by="returned_on desc",
		)
		_require(
			not previous or getdate(previous) <= getdate(self.issue_date),
			"A previous loan overlaps this issue.",
		)

	def on_submit(self) -> None:
		"""Mark stock unavailable in the same transaction."""
		frappe.db.set_value("Library Copy", self.library_copy, "status", "Issued")

	def before_update_after_submit(self) -> None:
		"""Recalculate all editable projections, including on API updates."""
		old = self.get_doc_before_save()
		copy = locked("Library Copy", self.library_copy)
		_require(old.status == "Issued" and copy.status == "Issued", "This loan has already been closed.")
		self.due_date = old.due_date
		self.renewals = old.renewals
		self.returned_on = None
		self.replacement_due = 0
		self.fine_amount = overdue(getdate(old.due_date), getdate(), self.daily_rate)
		if self.renew:
			member(self.student)
			days = frappe.db.get_single_value("School Settings", "loan_period_days")
			_require(
				days and int(days) > 0 and self.status == "Issued" and getdate() <= getdate(old.due_date),
				"Renew before the due date, with a valid loan period.",
			)
			self.due_date = add_days(old.due_date, int(days))
			self.renewals += 1
			self.renew = 0
		else:
			_require(self.status in ("Returned", "Lost"), "Select Returned, Lost or Renew.")
			self.returned_on = nowdate()
			if self.status == "Lost":
				self.replacement_due = copy.replacement_cost or 0
			frappe.db.set_value(
				"Library Copy",
				self.library_copy,
				"status",
				"Available" if self.status == "Returned" else "Lost",
			)

	def before_cancel(self) -> None:
		"""Reject cancellation of a closed loan to protect subsequent issues."""
		_require(
			self.status == "Issued" and locked("Library Copy", self.library_copy).status == "Issued",
			"Closed loans are final.",
		)
		frappe.db.set_value("Library Copy", self.library_copy, "status", "Available")
