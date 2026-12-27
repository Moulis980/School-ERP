"""Real controller methods with isolated database and permission doubles."""

from datetime import date, timedelta
from types import SimpleNamespace as Row
from unittest import TestCase
from unittest.mock import Mock, patch

import frappe

from school import fees
from school.api import fees as billing
from school.campus import academics, common, library, reports, residence, trips, uniforms


class TestCampusControllers(TestCase):
	"""Exercise lifecycle methods with explicit fixtures."""

	def setUp(self) -> None:
		self.enterContext(patch("frappe.utils.data.get_system_timezone", return_value="UTC"))
		self.today = date(2026, 12, 25)
		self.enterContext(patch.object(fees, "_", str))
		self.enterContext(patch.object(fees.frappe, "throw", side_effect=ValueError))
		self.db = Mock()
		self.enterContext(patch.object(frappe, "db", self.db))

	def test_book_renewal(self) -> None:
		old = Row(status="Issued", due_date=self.today, renewals=0)
		loan = Row(
			get_doc_before_save=lambda: old,
			student="STU",
			library_copy="A",
			daily_rate=2,
			status="Issued",
			renew=True,
		)
		self.db.get_single_value.return_value = 14
		with (
			patch.object(library, "member"),
			patch.object(library, "locked", return_value=Row(status="Issued")),
			patch.object(library, "getdate", side_effect=lambda d=None: d or self.today),
		):
			library.LibraryLoan.before_update_after_submit(loan)
		self.assertEqual(loan.renewals, 1)
		self.assertEqual(loan.due_date, self.today + timedelta(days=14))
		self.db.set_value.assert_not_called()

	def test_loss_return_and_replay(self) -> None:
		for state, stock, cost in (("Lost", "Lost", 60), ("Returned", "Available", 0)):
			old = Row(status="Issued", due_date=self.today - timedelta(days=2), renewals=1)
			loan = Row(
				get_doc_before_save=lambda: old, library_copy="A", daily_rate=2, status=state, renew=False
			)
			with (
				patch.object(library, "locked", return_value=Row(status="Issued", replacement_cost=60)),
				patch.object(library, "getdate", side_effect=lambda d=None: d or self.today),
			):
				library.LibraryLoan.before_update_after_submit(loan)
				self.assertEqual((loan.fine_amount, loan.replacement_due), (4, cost))
				self.db.set_value.assert_called_with("Library Copy", "A", "status", stock)
				old.status = state
				with self.assertRaises(ValueError):
					library.LibraryLoan.before_update_after_submit(loan)

	def test_reservation_lock_and_overflow(self) -> None:
		self.db.get_values.return_value = [Row(start_date=self.today, end_date=self.today)]
		with self.assertRaises(ValueError):
			residence.capacity("Hostel Allocation", {"room": "R"}, 1, [(self.today, self.today)])
		self.assertTrue(self.db.get_values.call_args.kwargs["for_update"])
		residence.capacity("Hostel Allocation", {"room": "R"}, 2, [(self.today, self.today)])

	def test_scope_fees(self) -> None:
		plan = frappe._dict(
			custom_school_service="Transport", instalments=2, school_class="C", academic_year="Y"
		)
		fake = Mock()
		fake.db.get_value.return_value = 1
		fake.get_list.return_value = ["A"]
		with (
			patch.object(billing, "frappe", fake),
			patch.object(billing, "_read", return_value=plan),
			self.assertRaises(ValueError),
		):
			billing._generate_drafts("T", "B", 0)
		fake.get_doc.assert_not_called()

	def test_service_instalments(self) -> None:
		plan = frappe._dict(
			custom_school_service="Hostel", instalments=2, school_class="C", academic_year="Y"
		)
		fake = Mock()
		fake.db.get_value.return_value = 1
		fake.get_list.side_effect = [["A"], [Row(name="A", customer="C")]]
		fake.get_all.return_value = [fees._key("A", "S", 1, False)]
		with patch.object(billing, "frappe", fake), patch.object(billing, "_read", return_value=plan):
			self.assertEqual(billing._generate_drafts("S", None, 0), dict(created=1, skipped=1))
		self.assertEqual(fake.get_list.call_args.kwargs["filters"]["name"], ["in", ["A"]])
		fake.get_doc.return_value.submit.assert_not_called()

	def test_wrong_driver(self) -> None:
		with (
			patch.object(trips, "staff", return_value=False),
			patch.object(trips, "drivers", return_value=["D2"]),
		):
			self.assertFalse(
				trips.trip_permission(Row(driver="D1", status="Running", trip_date=trips.getdate()))
			)
			self.assertTrue(
				trips.trip_permission(Row(driver="D2", status="Running", trip_date=trips.getdate()))
			)
		with (
			patch.object(trips, "staff", return_value=False),
			patch.object(trips, "drivers", return_value=[]),
		):
			self.assertEqual(trips.trip_query(), "1=0")

	def test_guardian_access_revoked(self) -> None:
		doc = Row(doctype="Uniform Request", student="A", owner="P", is_new=lambda: False)
		with (
			patch.object(common, "staff", return_value=False),
			patch.object(common, "linked_children", return_value=[]),
		):
			self.assertFalse(common.classroom_permission(doc, user="P", ptype="read"))
			self.assertEqual(common.family_query("P", "Uniform Request"), "1=0")

	def test_uniform_eligibility(self) -> None:
		student = Row(school_class="A", gender="Female")
		item = Row(
			custom_school_uniform=1,
			disabled=0,
			is_sales_item=1,
			has_variants=0,
			custom_uniform_class="B",
			custom_uniform_gender="",
		)
		self.assertFalse(uniforms.eligible(item, student))
		item.custom_uniform_class = "A"
		self.assertTrue(uniforms.eligible(item, student))
		item.has_variants = 1
		self.assertFalse(uniforms.eligible(item, student))

	def test_no_uniform_changes_to_normal_order(self) -> None:
		order = Row(get=lambda k: None, is_new=lambda: True)
		uniforms.validate_order(order)
		self.db.get_value.assert_not_called()

	def test_grade_settings(self) -> None:
		self.assertEqual(academics.thresholds("90 A\n60 B"), [(90, "A"), (60, "B")])
		with self.assertRaises(ValueError):
			academics.thresholds("60 A\n60 F")

	def test_rank_ties(self) -> None:
		rows = [Row(exam=e, marks=m) for e, m in [("A", 8), ("A", 8), ("A", 4), ("B", 4)]]
		with (
			patch.object(reports.frappe, "get_list", return_value=rows),
			patch.object(reports.frappe, "_", str),
		):
			_, result = reports.exams({})
		self.assertEqual([r.rank for r in result], [1, 1, 3, 1])
