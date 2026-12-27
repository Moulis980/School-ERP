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
from school.patches import use_erpnext_stationery as migration
from school.school.doctype.stationery_request.stationery_request import StationeryRequest
from school.school.doctype.stationery_return.stationery_return import StationeryReturn
from school.stationery import overview, reports, rules, setup, stock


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
		self.enterContext(patch("frappe.utils.data.get_system_timezone", return_value="UTC"))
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
		self.rule = Record(
			parent="PEN",
			warehouse="Store",
			warehouse_group="Store",
			material_request_type="Purchase",
			warehouse_reorder_level=2,
			warehouse_reorder_qty=20,
			custom_stationery_budget_rate=10,
		)
		self.parent = Record(name="KIT", is_stock_item=0, disabled=0)
		self.docs = {
			"Stationery Request": self.request,
			"Stationery Budget": self.budget,
			"Warehouse": Record(disabled=0, is_group=0, company="School"),
			"Item": Record(
				name="PEN",
				item_name="Pen",
				is_stock_item=1,
				disabled=0,
				has_variants=0,
				has_batch_no=0,
				has_serial_no=0,
				stock_uom="Nos",
				custom_is_stationery=1,
				reorder_levels=[self.rule],
				barcodes=[],
				item_group="General",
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

		self.mock_get = Mock(
			side_effect=lambda dt, name, **kw: (
				self.parent if dt == "Item" and name == "KIT" else self.docs[dt]
			)
		)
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

	def test_shortage_leaves_procurement_to_erpnext(self):
		self.approve(10)
		with (
			patch.object(stock, "bin_values", return_value={"actual_qty": 7, "reserved_stock": 2}),
			self.assertRaises(frappe.ValidationError),
		):
			unwrap(api.issue_stock)("SRQ-1")
		self.assertFalse(self.entries)
		self.assertFalse(hasattr(api, "purchase_shortage"))
		self.assertFalse(hasattr(api, "reorder_supply"))
		self.assertEqual(self.budget.reserved_amount, 100)

	def test_multiple_returns_at_original_rate(self):
		self.approve()
		self.issue()
		self.docs["Stock Entry"] = Record(
			docstatus=1, purpose="Material Issue", items=[Record(item_code="PEN", basic_rate=7)]
		)
		doc = Record(flags=Record(), stationery_request="SRQ-1", items=[Record(item="PEN", qty=3)])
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

	def bundle(self):
		self.docs["Product Bundle"] = Record(
			disabled=0,
			new_item_code="KIT",
			custom_is_stationery_kit=1,
			custom_school_class="Class 5",
			custom_academic_year="2026",
			items=[Record(item_code="PEN", qty=2, uom="Nos")],
		)
		self.request.product_bundle = "KIT"
		self.request.student_count = 15
		return self.docs["Product Bundle"]

	def test_kit_multiplier_and_scope(self):
		bundle = self.bundle()
		StationeryRequest.expand_kit(self.request)
		self.assertEqual((self.request.items[0].item, self.request.items[0].qty_requested), ("PEN", 30))
		for field, value in [
			("custom_school_class", "Other"),
			("custom_academic_year", "2027"),
			("disabled", 1),
			("custom_is_stationery_kit", 0),
		]:
			with (
				self.subTest(field=field),
				patch.object(bundle, field, value),
				self.assertRaises(frappe.ValidationError),
			):
				StationeryRequest.expand_kit(self.request)

	def test_parent_and_component_constraints(self):
		bundle = self.bundle()
		self.parent.is_stock_item = 1
		with self.assertRaises(frappe.ValidationError):
			StationeryRequest.expand_kit(self.request)
		self.parent.is_stock_item = 0
		bundle.items[0].uom = "Box"
		with self.assertRaises(frappe.ValidationError):
			StationeryRequest.expand_kit(self.request)
		with self.assertRaises(frappe.ValidationError):
			setup.validate_bundle(bundle)

	def test_ordinary_erpnext_masters_unaffected(self):
		setup.validate_item(Record())
		setup.validate_bundle(Record())
		setup.validate_item(self.docs["Item"])
		self.docs["Item"].reorder_levels.append(self.rule)
		with self.assertRaises(frappe.ValidationError):
			setup.validate_item(self.docs["Item"])

	def stock_rows(self, bins):
		with (
			patch.object(overview, "visible_rules", return_value=[self.rule]),
			patch.object(frappe, "get_all", return_value=[self.docs["Item"]]),
			patch.object(frappe, "get_list", side_effect=[[Record(name="Store", company="School")], bins]),
		):
			return overview.catalogue_rows(stock=True)[0]

	def test_projected_stock_and_group_rules(self):
		self.assertTrue(self.stock_rows([]).low)
		row = frappe._dict(item_code="PEN", warehouse="Store", actual_qty=1, projected_qty=9)
		self.assertFalse(self.stock_rows([row]).low)
		row.projected_qty = 2
		self.assertTrue(self.stock_rows([row]).low)
		self.rule.warehouse_group = "All Stores"
		self.assertFalse(self.stock_rows([row]).low)
		self.rule.warehouse_group = "Store"
		self.rule.warehouse_reorder_level = self.rule.warehouse_reorder_qty = 0
		self.assertFalse(self.stock_rows([]).low)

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
		self.line.rate = 99
		self.line.uom = "Box"
		rules.prepare_lines(self.request)
		self.assertEqual((self.line.rate, self.line.uom), (10, "Nos"))
		self.request.items.append(Record(item="PEN", qty_requested=1))
		with self.assertRaises(frappe.ValidationError):
			rules.prepare_lines(self.request)
		self.docs["Item"].has_batch_no = 1
		with self.assertRaises(frappe.ValidationError):
			rules.catalogue("PEN", "Store")

	def test_unregistered_store_and_retired_item(self):
		with self.assertRaises(frappe.ValidationError):
			rules.catalogue("PEN", "Other")
		self.docs["Item"].custom_is_stationery = 0
		with self.assertRaises(frappe.ValidationError):
			self.approve()

	def test_rate_changes_do_not_reprice_submitted_requests(self):
		self.rule.custom_stationery_budget_rate = 20
		self.approve(5)
		self.assertEqual(self.budget.reserved_amount, 50)

	def test_scan_rejects_alternate_units_and_returns_stock_uom(self):
		code = Record(parent="PEN", uom="Box")
		with (
			patch.object(api, "_eligible", return_value=["PEN"]),
			patch.object(frappe, "get_all", return_value=[code]),
		):
			with self.assertRaises(frappe.ValidationError):
				unwrap(api.scan_item)("PN1", "Store")
			code.uom = "Nos"
			self.assertEqual(unwrap(api.scan_item)("PN1", "Store"), {"item": "PEN", "uom": "Nos"})

	def test_link_search_never_queries_item_outside_permission_scope(self):
		with patch.object(api, "_eligible", return_value=[]), patch.object(frappe, "get_all") as lookup:
			self.assertEqual(unwrap(api.item_query)("Item", "P", "name", 0, 10, {"warehouse": "Store"}), [])
			lookup.assert_not_called()

	def test_migration_preserves_native_reorders_and_barcode(self):
		item = self.docs["Item"]
		self.rule.custom_stationery_budget_rate = 0
		self.db.exists.return_value = False
		old = Record(name="SUP", warehouse="Store", rate=7, scan_code="ABC", reorder_level=11, reorder_qty=70)
		self.assertTrue(migration._configure_row(item, old, True, []))
		self.assertFalse(migration._configure_row(item, old, True, []))
		self.assertEqual(len(item.barcodes), 1)
		self.assertEqual(
			(
				len(item.reorder_levels),
				self.rule.warehouse_reorder_level,
				self.rule.warehouse_reorder_qty,
				self.rule.custom_stationery_budget_rate,
			),
			(1, 2, 20, 7),
		)

	def test_migration_never_activates_new_automatic_orders(self):
		item = self.docs["Item"]
		old = Record(name="SUP", warehouse="Second", rate=7, scan_code="", reorder_level=11, reorder_qty=70)
		review = []
		migration._configure_row(item, old, True, review)
		new = item.reorder_levels[-1]
		self.assertEqual((new.warehouse_reorder_level, new.warehouse_reorder_qty), (0, 0))
		self.assertTrue(review)
		old.warehouse = "Third"
		migration._configure_row(item, old, False, review)
		self.assertEqual(item.reorder_levels[-1].warehouse_reorder_qty, 70)

	def test_kit_import_does_not_post_stock(self):
		self.db.get_value.return_value = None
		self.db.exists.return_value = False
		kit = Record(name="KIT-1", kit_name="Test", is_active=1, academic_year="2026", school_class="Class 5")
		with patch.object(frappe, "get_all", return_value=[]):
			migration._move_kit(kit, [Record(item="PEN", qty=2, uom="Nos", idx=1)], [])
		self.assertEqual([d.doctype for d in self.entries], ["Item", "Product Bundle"])
		self.assertEqual(self.entries[0].is_stock_item, 0)
		self.assertEqual(self.entries[1].items[0]["item_code"], "PEN")
		self.db.set_value.assert_not_called()

	def test_purchase_summary_excludes_other_pairs_and_nets_returns(self):
		receipt = Record(name="PR-1", posting_date="2026-12-24", company="School", supplier="Dealer")
		items = [
			Record(parent=receipt.name, item_code="PEN", warehouse=warehouse, base_net_amount=value)
			for warehouse, value in (("Other", 500), ("Store", 100), ("Store", -10))
		]
		with (
			patch.object(reports, "visible_rules", return_value=[self.rule]),
			patch.object(frappe, "get_list", return_value=[receipt]),
			patch.object(frappe, "get_all", return_value=items),
		):
			rows = reports.purchases({"from_date": "2026-12-01", "to_date": "2026-12-31"})[1]
		self.assertEqual(len(rows), 1)
		self.assertEqual((rows[0]["month"], rows[0]["amount"]), ("2026-12", 90))

	def test_doctype_metadata_matches_controller_paths(self):
		base = Path(__file__).resolve().parents[1] / "school" / "doctype"
		items = [*base.glob("stationery*/*.json"), *base.glob("stock_audit*/*.json")]
		self.assertEqual(len(items), 5)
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

	def test_upgrade_archives_old_counts_once(self):
		from tempfile import TemporaryDirectory

		self.db.exists.side_effect = lambda doctype, filters: filters["name"] == "Stock Audit"
		self.db.table_exists.return_value = True
		rows = [{"name": "COUNT-1", "warehouse": "Store", "reconciliation": "REC-1"}]
		with (
			TemporaryDirectory() as directory,
			patch.object(frappe, "get_site_path", return_value=directory),
			patch.object(frappe, "get_all", return_value=rows),
		):
			records = migration._snapshot()
			self.assertEqual(records, {"Stock Audit": rows})
			migration._snapshot()
			files = list(Path(directory).glob("*.json"))
			self.assertEqual(len(files), 1)
			self.assertEqual(json.loads(files[0].read_text()), records)
			self.assertEqual(files[0].stat().st_mode & 0o077, 0)
		self.assertFalse(self.entries)

	def test_clean_install_creates_only_custom_fields(self):
		self.db.exists.return_value = False
		with patch.object(setup, "create_custom_fields") as create:
			migration.execute()
		fields = create.call_args.args[0]
		self.assertEqual(set(fields), {"Item", "Item Reorder", "Product Bundle"})
		self.assertTrue(
			all(row["fieldname"].startswith("custom_") for group in fields.values() for row in group)
		)
		self.assertFalse(self.entries)
		self.db.set_value.assert_not_called()

	def test_no_retired_links_in_workspace_or_reports(self):
		root = Path(__file__).resolve().parents[1] / "school"
		workspace = json.loads((root / "workspace/school_stationery/school_stationery.json").read_text())
		links = {row["link_to"] for row in workspace["shortcuts"]}
		self.assertTrue({"Item", "Product Bundle", "Stock Reconciliation", "Stock Settings"} <= links)
		self.assertFalse(set(migration.LEGACY) & links)
		for path in [*root.glob("report/*stationery*/*.json"), *root.glob("doctype/stationery*/*.json")]:
			meta = json.loads(path.read_text())
			self.assertNotIn(meta.get("ref_doctype"), migration.LEGACY)
			for field in meta.get("fields", []):
				self.assertNotIn(field.get("options"), migration.LEGACY)

	def test_repeated_upgrade_links_only_unmapped_drafts(self):
		kit = Record(name="KIT-1", kit_name="Test", is_active=1, academic_year="2026", school_class="Class 5")
		self.db.get_value.return_value = "BUNDLE-1"
		with patch.object(frappe, "get_all", return_value=["DRAFT-1"]) as fetch:
			migration._move_kit(kit, [], [])
		self.assertFalse(self.entries)
		self.assertEqual(
			fetch.call_args.kwargs["filters"],
			{"docstatus": 0, "kit": "KIT-1", "product_bundle": ["is", "not set"]},
		)
		self.db.set_value.assert_called_once_with(
			"Stationery Request", "DRAFT-1", "product_bundle", "BUNDLE-1", update_modified=False
		)
