"""Isolated workflow tests. The native Stock Entry posting checklist is in docs/STATIONERY.md."""

import json
from decimal import Decimal
from inspect import unwrap
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

import frappe

from school.api import stationery as api
from school.school.doctype.stationery_request.stationery_request import StationeryRequest
from school.school.doctype.stationery_return.stationery_return import StationeryReturn
from school.school.doctype.stock_audit.stock_audit import StockAudit
from school.stationery import overview, reports, rules, stock


class Record(SimpleNamespace):
	"""Small transaction double. Controller validation and stock payload construction stay real."""

	def check_permission(self, action):
		pass

	def db_set(self, field, value=None, **kwargs):
		self.update(field if isinstance(field, dict) else {field: value})

	def update(self, data):
		self.__dict__.update(data)

	def set(self, field, value):
		setattr(self, field, value)

	def get(self, field):
		return getattr(self, field, None)

	def append(self, field, data):
		row = Record(**data)
		getattr(self, field).append(row)
		return row

	def is_new(self):
		return False


class TestStationery(TestCase):
	def setUp(self):
		self.user = Record(user="store@example.org")
		self.roles = ["Store Manager"]
		self.db = Mock()
		self.db.get_value.return_value = "budget"
		self.db.escape.side_effect = lambda s: repr(s)
		self.budget = Record(
			name="budget", docstatus=1, budget_amount=100, reserved_amount=0, spent_amount=0, balance=100
		)
		self.line = Record(
			name="line",
			supply="SUP-1",
			item="PEN",
			uom="Nos",
			rate=10,
			qty_requested=10,
			qty_issued=0,
			qty_returned=0,
		)
		self.request = Record(
			doctype="Stationery Request",
			name="SRQ-1",
			docstatus=1,
			owner="teacher@example.org",
			requested_by="teacher@example.org",
			status="Pending",
			items=[self.line],
			expected_date="2026-12-24",
			warehouse="Store",
			company="School",
			school_class="Class 5",
			department=None,
			academic_year="2026",
			material_request=None,
			stock_entry=None,
		)
		self.supply = Record(
			doctype="Stationery Supply",
			name="SUP-1",
			is_active=1,
			item="PEN",
			warehouse="Store",
			uom="Nos",
			company="School",
			rate=10,
			reorder_level=2,
		)
		self.docs = {
			"Stationery Request": self.request,
			"Stationery Budget": self.budget,
			"Stationery Supply": self.supply,
			"Warehouse": Record(disabled=0, is_group=0, company="School"),
			"Item": Record(
				is_stock_item=1, disabled=0, has_variants=0, has_batch_no=0, has_serial_no=0, stock_uom="Nos"
			),
			"Academic Year": Record(closed_on=None, year_start_date="2026-06-01", year_end_date="2027-03-31"),
		}
		self.entries = []

		def new_doc(dt):
			entry = Record(
				doctype=dt, name=dt + str(len(self.entries)), items=[], submit=Mock(), insert=Mock()
			)
			self.entries.append(entry)
			return entry

		self.mock_get = Mock(side_effect=lambda dt, name, **kw: self.docs[dt])
		context = patch.multiple(
			frappe,
			session=self.user,
			db=self.db,
			get_roles=lambda user: self.roles,
			has_permission=lambda dt, action: True,
			get_cached_value=lambda *a: True,
			get_doc=self.mock_get,
			new_doc=new_doc,
		)
		context.start()
		self.addCleanup(context.stop)

	def approve(self, qty=8):
		return unwrap(api.approve_request)(self.request.name, json.dumps({"line": qty}))

	def issue(self):
		with patch.object(stock, "bin_values", return_value={"actual_qty": 10, "reserved_stock": 2}):
			return unwrap(api.issue_stock)(self.request.name)

	def test_reservation_and_issue_once(self):
		self.assertEqual(self.approve(), "Partially Approved")
		self.assertEqual(
			(self.budget.balance, self.budget.reserved_amount, self.budget.spent_amount), (20, 80, 0)
		)
		self.assertFalse(self.entries)
		self.mock_get.assert_any_call("Stationery Request", "SRQ-1", for_update=True)
		self.mock_get.assert_any_call("Stationery Budget", "budget", for_update=True)
		self.assertEqual(self.issue(), "Stock Entry0")
		self.assertEqual(
			(self.line.qty_issued, self.budget.reserved_amount, self.budget.spent_amount), (8, 0, 80)
		)
		entry = self.entries[0]
		self.assertEqual(
			(entry.purpose, entry.items[0].s_warehouse, entry.items[0].qty), ("Material Issue", "Store", 8)
		)
		entry.submit.assert_called_once()
		with self.assertRaises(frappe.ValidationError):
			self.issue()
		self.assertEqual(len(self.entries), 1)

	def test_separate_reviewer_and_no_unauthorized_stock(self):
		self.user.user = self.request.owner
		with self.assertRaises(frappe.PermissionError):
			self.approve()
		self.roles = ["Teacher"]
		with self.assertRaises(frappe.PermissionError):
			self.issue()
		self.assertTrue(rules.request_permission(self.request))
		self.user.user = "somebody@example.org"
		self.assertFalse(rules.request_permission(self.request))
		self.assertIn(self.user.user, rules.request_query())
		self.roles = ["Parent"]
		self.assertEqual(rules.request_query(), "1=0")

	def test_another_role_cannot_bypass_native_permissions(self):
		self.approve()
		with (
			patch.object(frappe, "has_permission", side_effect=lambda dt, action: dt != "Stock Entry"),
			self.assertRaises(frappe.PermissionError),
		):
			self.issue()
		self.assertFalse(self.entries)

	def test_reject_requires_reason(self):
		with self.assertRaises(frappe.ValidationError):
			unwrap(api.reject_request)("SRQ-1", " ")
		self.assertEqual(unwrap(api.reject_request)("SRQ-1", "Duplicate"), "Rejected")
		with self.assertRaises(frappe.ValidationError):
			self.approve()
		self.assertEqual(self.budget.balance, 100)

	def test_invalid_quantities_and_unknown_lines(self):
		for qty in [-1, 0, 0.5, 11, "NaN", "Infinity", None]:
			with self.subTest(qty=qty), self.assertRaises(frappe.ValidationError):
				self.approve(qty)
		with self.assertRaises(frappe.ValidationError):
			unwrap(api.approve_request)("SRQ-1", '{"other": 2}')
		self.assertEqual(self.budget.reserved_amount, 0)

	def test_over_budget_and_cancel_release(self):
		self.budget.spent_amount = 30
		with self.assertRaises(frappe.ValidationError):
			self.approve(8)
		self.approve(7)
		self.assertEqual(self.budget.balance, 0)
		StationeryRequest.before_cancel(self.request)
		self.assertEqual((self.request.status, self.budget.balance), ("Cancelled", 70))

	def test_budget_scope_and_precision(self):
		key = rules.budget_key(self.request)
		self.request.department = "Arts"
		with self.assertRaises(frappe.ValidationError):
			rules.budget_key(self.request)
		self.request.school_class = None
		self.assertNotEqual(key, rules.budget_key(self.request))
		self.assertEqual(rules.money("1.005"), Decimal("1.01"))

	def test_shortage_creates_only_draft_for_missing_units(self):
		self.approve(10)
		with patch.object(stock, "bin_values", return_value={"actual_qty": 7, "reserved_stock": 2}):
			with self.assertRaises(frappe.ValidationError):
				unwrap(api.issue_stock)("SRQ-1")
			self.assertFalse(self.entries)
			unwrap(api.purchase_shortage)("SRQ-1")
			self.db.get_value.return_value = Record(docstatus=0, status="Draft")
			with self.assertRaises(frappe.ValidationError):
				unwrap(api.purchase_shortage)("SRQ-1")
		entry = self.entries[0]
		self.assertEqual((entry.material_request_type, entry.items[0].qty), ("Purchase", 5))
		entry.submit.assert_not_called()
		self.assertEqual(self.budget.reserved_amount, 100)

	def test_multiple_returns_at_original_rate(self):
		self.approve()
		self.issue()
		self.docs["Stock Entry"] = Record(
			docstatus=1, purpose="Material Issue", items=[Record(item_code="PEN", basic_rate=7)]
		)
		doc = Record(flags=Record(), stationery_request="SRQ-1", items=[Record(supply="SUP-1", qty=3)])
		StationeryReturn.validate(doc)
		StationeryReturn.before_submit(doc)
		self.assertEqual(self.request.status, "Partially Returned")
		self.assertEqual(self.budget.spent_amount, 50)
		receipt = self.entries[-1]
		self.assertEqual(
			(receipt.purpose, receipt.items[0].basic_rate, receipt.items[0].t_warehouse),
			("Material Receipt", 7, "Store"),
		)
		doc.items[0].qty = 6
		with self.assertRaises(frappe.ValidationError):
			StationeryReturn.validate(doc)
		doc.items[0].qty = 5
		StationeryReturn.validate(doc)
		StationeryReturn.before_submit(doc)
		self.assertEqual(
			(self.request.status, self.budget.balance, self.line.qty_returned), ("Returned", 100, 8)
		)

	def test_kit_multiplier_and_scope(self):
		self.docs["Stationery Kit"] = Record(
			is_active=1, school_class="Class 5", academic_year="2026", items=[Record(supply="SUP-1", qty=2)]
		)
		self.request.kit = "KIT"
		self.request.student_count = 15
		StationeryRequest.expand_kit(self.request)
		self.assertEqual(self.request.items[0].qty_requested, 30)
		self.request.school_class = "Other"
		with self.assertRaises(frappe.ValidationError):
			StationeryRequest.expand_kit(self.request)

	def test_audit_zero_must_be_verified(self):
		doc = Record(
			items=[Record(item="PEN", counted_qty=0, counted=0, difference=-3, valuation_rate=2)],
			company="School",
			warehouse="Store",
			audit_date="2026-12-24",
		)
		with self.assertRaises(frappe.ValidationError):
			StockAudit.before_submit(doc)
		doc.items[0].counted = 1
		StockAudit.before_submit(doc)
		StockAudit.on_submit(doc)
		self.assertEqual(self.entries[0].items[0].qty, 0)
		self.entries[0].submit.assert_not_called()
		doc.items[0].difference = 0
		StockAudit.on_submit(doc)
		self.assertEqual(len(self.entries), 1)

	def test_missing_bin_is_low_and_unrelated_inventory_excluded(self):
		other = Record(item_code="PEN", warehouse="Other", actual_qty=100)
		with patch.object(frappe, "get_list", side_effect=[[self.supply], [other]]):
			self.assertEqual(overview.low_stock_count(), 1)
		self.assertEqual(self.supply.available, 0)

	def test_consumption_counts_net_only(self):
		self.line.qty_issued = 8
		self.line.qty_returned = 3
		with (
			patch.object(frappe, "get_list", return_value=[frappe._dict(vars(self.request))]),
			patch.object(
				frappe, "get_all", return_value=[frappe._dict(vars(self.line), parent=self.request.name)]
			),
		):
			result = reports.consumption({"from_date": "2026-12-01", "to_date": "2026-12-31"})
		self.assertEqual(result[1][0]["amount"], 50)

	def test_workspace_links_and_report_scripts(self):
		base = Path(__file__).resolve().parents[1] / "school"
		workspace = json.loads((base / "workspace/school_stationery/school_stationery.json").read_text())
		links = {row["link_to"] for row in workspace["shortcuts"] if row["type"] == "Report"}
		self.assertEqual(len(links), 6)
		for name in links:
			stub = name.lower().replace("-", "_").replace(" ", "_")
			folder = base / "report" / stub
			self.assertEqual(json.loads((folder / (stub + ".json")).read_text())["report_name"], name)
			self.assertIn(name, (folder / (stub + ".js")).read_text())
			self.assertIn("def execute(", (folder / (stub + ".py")).read_text())

	def test_catalogue_is_authoritative_and_rejects_duplicates(self):
		self.line.item = "OTHER"
		self.line.uom = "Box"
		rules.lines(self.request, "qty_requested")
		self.assertEqual((self.line.item, self.line.uom), ("PEN", "Nos"))
		self.request.items.append(Record(supply="SUP-1", qty_requested=1))
		with self.assertRaises(frappe.ValidationError):
			rules.lines(self.request, "qty_requested")
		self.docs["Item"].has_batch_no = 1
		with self.assertRaises(frappe.ValidationError):
			rules.catalogue("SUP-1")

	def test_warehouse_reorder_threshold(self):
		self.supply.reorder_qty = 12
		self.supply.last_material_request = None
		with (
			patch.object(api, "bin_values", return_value={"actual_qty": 3}),
			self.assertRaises(frappe.ValidationError),
		):
			unwrap(api.reorder_supply)("SUP-1")
		with patch.object(api, "bin_values", return_value={"actual_qty": 2}):
			unwrap(api.reorder_supply)("SUP-1")
		self.assertEqual(self.entries[0].items[0].qty, 12)
		self.assertEqual(self.entries[0].items[0].warehouse, "Store")
		self.entries[0].submit.assert_not_called()

	def test_purchase_summary_excludes_other_pairs_and_nets_returns(self):
		receipt = Record(name="PR-1", posting_date="2026-12-24", company="School", supplier="Dealer")
		items = [
			Record(parent=receipt.name, item_code="PEN", warehouse=warehouse, base_net_amount=value)
			for warehouse, value in (("Other", 500), ("Store", 100), ("Store", -10))
		]
		with (
			patch.object(frappe, "get_list", side_effect=[[self.supply], [receipt]]),
			patch.object(frappe, "get_all", return_value=items),
		):
			rows = reports.purchases({"from_date": "2026-12-01", "to_date": "2026-12-31"})[1]
		self.assertEqual(len(rows), 1)
		self.assertEqual((rows[0]["month"], rows[0]["amount"]), ("2026-12", 90))

	def test_doctype_metadata_matches_controller_paths(self):
		base = Path(__file__).resolve().parents[1] / "school" / "doctype"
		items = [*base.glob("stationery*/*.json"), *base.glob("stock_audit*/*.json")]
		self.assertGreaterEqual(len(items), 10)
		for path in items:
			meta = json.loads(path.read_text())
			self.assertEqual(meta["module"], "School")
			self.assertEqual(meta["field_order"], [f["fieldname"] for f in meta["fields"]])
			self.assertEqual(len(meta["field_order"]), len(set(meta["field_order"])))
			self.assertIn("class " + meta["name"].replace(" ", "") + "(", path.with_suffix(".py").read_text())
			if meta.get("istable"):
				self.assertFalse(meta["permissions"])
			for field in meta["fields"]:
				if field["fieldtype"] == "Table":
					slug = field["options"].lower().replace(" ", "_")
					self.assertTrue(json.loads((base / slug / (slug + ".json")).read_text())["istable"])
