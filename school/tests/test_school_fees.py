"""Billing rules and API contract tests using isolated accounting records."""

import json
from decimal import Decimal
from pathlib import Path
from unittest import TestCase
from unittest.mock import Mock, patch

import frappe

from school import fee_jobs, fee_ledger, fee_reports, fees
from school.api import fees as api
from school.fee_math import discount, money, split_amount, state


class TestBilling(TestCase):
	"""Check amounts, duplicate prevention and financial projections."""

	def test_split(self) -> None:
		for count in range(1, 37):
			parts = [split_amount("1000.01", count, n + 1) for n in range(count)]
			self.assertEqual(sum(parts), Decimal("1000.01"))
			self.assertLessEqual(max(parts) - min(parts), Decimal(".01"))
		for args in ((100, 2, 0), (100, 2, 3), ("0.01", 2, 1)):
			with self.assertRaises(ValueError):
				split_amount(*args)

	def test_discount(self) -> None:
		self.assertEqual(discount(money("10.05"), "Percentage", 10), money("1.01"))
		self.assertEqual(discount(money(50), "Fixed", 50), money(50))
		for value in (-1, 101, "NaN"):
			with self.assertRaises(ValueError):
				discount(money(100), "Percentage", value)

	def test_status(self) -> None:
		for balance, total, due, label in [
			(0, 0, False, "Waived"),
			(0, 20, True, "Settled"),
			(5, 20, True, "Overdue"),
			(5, 20, False, "Partial"),
			(20, 20, False, "Pending"),
		]:
			self.assertEqual(state(balance, total, due), label)

	def test_drafts(self) -> None:
		fake = Mock()
		fake.db.get_value.return_value = 1
		fake.get_list.return_value = [frappe._dict(name="A", customer="C")]
		fake.get_all.return_value = [fees._key("A", "S", 1, False)]
		plan = frappe._dict(instalments=2, school_class="V", academic_year="Y")
		with patch.object(api, "frappe", fake), patch.object(api, "_read", return_value=plan):
			self.assertEqual(api._generate_drafts("S", None, 0), {"created": 1, "skipped": 1})
			fake.get_doc.return_value.insert.assert_called_once()
			self.assertEqual(fake.get_doc.call_args.args[0]["instalment_no"], 2)
			fake.get_doc.return_value.submit.assert_not_called()

	def test_invoice(self) -> None:
		doc = frappe._dict(
			net_amount=0,
			fee_head="Tuition",
			posting_date="2026-01-01",
			due_date="2026-02-01",
			company="Co",
			customer="Family",
			currency="INR",
			name="SF",
		)
		fake = Mock()
		fake._ = str
		invoice = fake.get_doc.return_value
		invoice.name = "INV"
		invoice.grand_total = 125
		invoice.currency = "INR"
		invoice.customer = doc.customer
		invoice.company = doc.company
		invoice.due_date = doc.due_date
		with (
			patch.object(fees, "frappe", fake),
			patch.object(fees, "_read", return_value=Mock()),
			patch.object(fees, "_", str),
		):
			fees.StudentFee.before_submit(doc)
			fake.get_doc.assert_not_called()
			doc.net_amount = 125
			fees.StudentFee.before_submit(doc)
			invoice.submit.assert_called_once()
			self.assertEqual(doc.sales_invoice, "INV")
			invoice.grand_total = 150
			fake.throw.side_effect = ValueError
			with self.assertRaises(ValueError):
				fees.StudentFee.before_submit(doc)
			invoice.submit.assert_called_once()

	def test_receipts(self) -> None:
		fake = Mock()
		fake._dict = frappe._dict
		fee = frappe._dict(
			name="SF",
			student="A",
			sales_invoice="INV",
			customer="C",
			company="Co",
			currency="INR",
			fee_head="Tuition",
		)
		fake.get_list.side_effect = [
			[frappe._dict(name="CR", return_against="INV")],
			[
				frappe._dict(name=n, company="Co", party="C", posting_date="2026-02-02", payment_type=t)
				for n, t in [("PE", "Receive"), ("REF", "Pay")]
			],
		]
		fake.get_all.return_value = [
			frappe._dict(parent=p, reference_name=i, allocated_amount=a)
			for p, i, a in [("PE", "INV", 80), ("REF", "CR", -10), ("cancelled", "INV", 50)]
		]
		with patch.object(fee_ledger, "frappe", fake):
			result = fee_ledger.transactions([fee])
			self.assertEqual(sum(r.allocated_amount for r in result), 70)
			self.assertEqual(fake.get_list.call_args.kwargs["filters"]["docstatus"], 1)

	def test_family_scope(self) -> None:
		fake = Mock()
		fake.get_all.return_value = []
		with patch.object(fee_ledger, "frappe", fake):
			self.assertEqual(fee_ledger.family_summary([]), {})
			fake.get_all.assert_not_called()
			fee_ledger.family_summary(["A"])
			self.assertEqual(
				fake.get_all.call_args.kwargs["filters"], {"docstatus": 1, "student": ["in", ["A"]]}
			)

	def test_reports(self) -> None:
		fake = Mock()
		fake._dict = frappe._dict
		fake.db.get_value.return_value = "INR"
		row = frappe._dict(
			student="A",
			name="SF",
			days_overdue=14,
			school_class="V",
			net_amount=120,
			balance_amount=20,
			concession_amount=5,
			currency="INR",
		)
		payment = frappe._dict(student_fee="SF", allocated_amount=100, posting_date="2026-01-01")
		with (
			patch.object(fee_reports, "frappe", fake),
			patch.object(fee_reports, "_", str),
			patch.object(fee_reports, "staff_can_read", return_value=True),
			patch.object(fee_reports, "ledger", return_value=[row]),
			patch.object(fee_reports, "transactions", return_value=[payment]),
		):
			for kind, value in [
				("classes", 100),
				("daily", 100),
				("concessions", 5),
				("outstanding", 20),
				("defaulters", 20),
				("ageing", 20),
			]:
				cols, rows, _, chart, summary = fee_reports.report(kind, {"company": "Co"})
				self.assertTrue(cols and chart and rows)
				self.assertEqual(summary[-1]["value"], value)

	def test_metadata(self) -> None:
		root = Path(__file__).resolve().parents[1] / "school"
		for name in [
			"student_fee",
			"fee_head",
			"fee_structure",
			"refund",
			"concession",
			"fee_adjustment",
			"day_closing",
		]:
			doc = json.loads((root / "doctype" / name / (name + ".json")).read_text())
			self.assertCountEqual(doc["field_order"], [f["fieldname"] for f in doc["fields"]])
			self.assertNotIn("Parent", [r["role"] for r in doc["permissions"]])

	def test_repeated_late_run(self) -> None:
		fake = Mock()
		fake.get_all.return_value = ["Tuition"]
		fake.db.exists.side_effect = [False, True]
		fee = frappe._dict(name="SF", student="A", fee_structure="PLAN", instalment_no=1, status="Overdue")
		with patch.object(fee_jobs, "frappe", fake), patch.object(fee_jobs, "ledger", return_value=[fee]):
			fee_jobs.late_drafts()
			fee_jobs.late_drafts()
		fake.get_doc.return_value.insert.assert_called_once()
		fake.get_doc.return_value.submit.assert_not_called()

	def test_approval_scope(self) -> None:
		bill = frappe._dict(student="A", fee_structure="S", instalment_no=2)
		approved = frappe._dict(**bill, amount=75, docstatus=1)
		fake = Mock()
		fake.throw.side_effect = ValueError
		with (
			patch.object(fees, "_read", return_value=approved),
			patch.object(fees, "frappe", fake),
			patch.object(fees, "_", str),
		):
			self.assertEqual(fees._approved(bill, "Concession", "C"), money(75))
			approved.student = "B"
			with self.assertRaises(ValueError):
				fees._approved(bill, "Concession", "C")

	def test_cancel_paid(self) -> None:
		invoice = Mock(docstatus=1, outstanding_amount=500, grand_total=600)
		fake = Mock()
		fake.throw.side_effect = ValueError
		with (
			patch.object(fees, "_read", return_value=invoice),
			patch.object(fees, "frappe", fake),
			patch.object(fees, "_", str),
		):
			with self.assertRaises(ValueError):
				fees.StudentFee.on_cancel(frappe._dict(sales_invoice="INV"))
			invoice.cancel.assert_not_called()
			invoice.outstanding_amount = 600
			fees.StudentFee.on_cancel(frappe._dict(sales_invoice="INV"))
			invoice.cancel.assert_called_once()

	def test_refund_verification(self) -> None:
		source = frappe._dict(docstatus=1, sales_invoice="INV", customer="C", company="Co", currency="INR")
		credit = frappe._dict(
			name="CN",
			docstatus=1,
			return_against="INV",
			is_return=1,
			customer="C",
			company="Co",
			grand_total=-300,
		)
		payment = frappe._dict(
			docstatus=1,
			name="PAY",
			party_type="Customer",
			party="C",
			company="Co",
			payment_type="Pay",
			references=[
				frappe._dict(reference_doctype="Sales Invoice", reference_name="CN", allocated_amount=-200)
			],
		)
		doc = frappe._dict(student_fee="SF", payment_entry="PAY", credit_note="CN")
		fake = Mock()
		fake.throw.side_effect = ValueError
		with (
			patch.object(fees, "_read", side_effect=[source, credit, payment] * 2),
			patch.object(fees, "frappe", fake),
			patch.object(fees, "_", str),
		):
			fees.Refund.validate(doc)
			self.assertEqual(doc.refund_amount, 200)
			credit.return_against = "OTHER"
			with self.assertRaises(ValueError):
				fees.Refund.validate(doc)
