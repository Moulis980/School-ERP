"""Offline business-rule and metadata tests. No account or site writes."""

import ast
import json
from datetime import date, timedelta
from pathlib import Path
from unittest import TestCase

from school.campus.rules import grade, overdue, peak_occupancy, valid_transition

base = Path(__file__).resolve().parents[1]


class TestCampusRules(TestCase):
	"""Check boundaries, authorization surfaces and installable metadata."""

	def test_same_day_capacity(self) -> None:
		day = date(2026, 12, 20)
		self.assertEqual(peak_occupancy([(day, day), (day, day)]), 2)
		self.assertEqual(peak_occupancy([]), 0)

	def test_disjoint_capacity(self) -> None:
		day = date(2026, 12, 20)
		intervals = [(day, day + timedelta(days=4))] + [
			(day + timedelta(days=i), day + timedelta(days=i)) for i in range(5)
		]
		self.assertEqual(peak_occupancy(intervals), 2)
		with self.assertRaises(ValueError):
			peak_occupancy([(day, day - timedelta(days=1))])

	def test_fine(self) -> None:
		due = date(2026, 12, 30)
		self.assertEqual(overdue(due, due, 3), 0)
		self.assertEqual(overdue(due, date(2027, 1, 2), 2.75), 8.25)
		self.assertEqual(overdue(due, date(2027, 1, 2), 0), 0)
		with self.assertRaises(ValueError):
			overdue(due, due, -1)

	def test_grade_boundaries(self) -> None:
		scale = [(0, "D"), (75, "B"), (90, "A")]
		self.assertEqual(grade(45, 50, 25, scale), (90, "A", "Pass"))
		self.assertEqual(grade(15, 20, 15, scale), (75, "B", "Pass"))
		self.assertEqual(grade(0, 20, 10, scale), (0, "D", "Fail"))
		for args in ((-1, 100, 20), (101, 100, 20), (0, 0, 0), (1, 2, 3)):
			with self.assertRaises(ValueError):
				grade(*args, scale)

	def test_boarding(self) -> None:
		self.assertFalse(valid_transition("Pending", "Dropped"))
		self.assertFalse(valid_transition("Boarded", "Absent"))
		self.assertFalse(valid_transition("Dropped", "Pending"))
		self.assertTrue(valid_transition("Pending", "Absent"))
		self.assertTrue(valid_transition("Pending", "Boarded"))
		self.assertTrue(valid_transition("Boarded", "Dropped"))

	def test_metadata_contract(self) -> None:
		found = set()
		for path in (base / "school/doctype").glob("*/*.json"):
			doc = json.loads(path.read_text())
			controller = path.with_suffix(".py").read_text()
			if "from school.campus." not in controller:
				continue
			found.add(doc["name"])
			self.assertEqual(path.stem, doc["name"].lower().replace(" ", "_"))
			names = [d["fieldname"] for d in doc["fields"]]
			self.assertEqual(len(names), len(set(names)))
			self.assertEqual(names, doc["field_order"])
			self.assertNotIn("Guest", {r["role"] for r in doc["permissions"]})
			line = next(s for s in controller.splitlines() if "from school.campus." in s)
			module = line.split()[1].split(".")[-1]
			code = ast.parse((base / "campus" / (module + ".py")).read_text())
			self.assertIn(
				doc["name"].replace(" ", ""), {c.name for c in code.body if isinstance(c, ast.ClassDef)}
			)
		self.assertTrue(
			{"Library Loan", "Bus Trip", "School Result", "Uniform Request", "Hostel Allocation"}.issubset(
				found
			)
		)
		self.assertFalse(
			{"Sales Order", "Vehicle", "Driver", "Asset", "Employee", "Leave Application"} & found
		)

	def test_report_registration(self) -> None:
		folder = base / "school/report"
		dashboard = json.loads((base / "school/workspace/school_campus/school_campus.json").read_text())
		for link in dashboard["shortcuts"]:
			if link["type"] == "Report":
				slug = link["link_to"].lower().replace(" ", "_")
				report = folder / slug / (slug + ".json")
				self.assertEqual(json.loads(report.read_text())["report_name"], link["link_to"])
				self.assertIn("def execute(", report.with_suffix(".py").read_text())

	def test_portal_hooks(self) -> None:
		source = (base / "hooks.py").read_text()
		self.assertNotIn("school.doctype.", source)
		self.assertIn("school.campus.trips.trip_permission", source)
		self.assertIn("school.campus.setup.ensure_fields", source)
		self.assertNotIn(
			"ignore_permissions=True", "".join(p.read_text() for p in (base / "campus").glob("*.py"))
		)
