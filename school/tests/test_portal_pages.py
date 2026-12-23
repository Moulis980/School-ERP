"""Exercise website controllers with synthetic data and no site writes."""

from datetime import date
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from school import portal


class Redirect(Exception):
	"""Fake HTTP redirect."""


class TestPortalPages(TestCase):
	"""Test server gates and record scoping separately from link visibility."""

	def setUp(self) -> None:
		"""Set up two families and two independent classrooms."""
		self.roles = ["Parent"]
		self.enabled = 1
		self.guardian = "G"
		self.data = {
			"Student Guardian": [
				dict(
					parenttype="Student",
					parentfield="guardians",
					guardian="G",
					parent="A",
					receives_notifications=1,
				),
				dict(
					parenttype="Student",
					parentfield="guardians",
					guardian="G",
					parent="B",
					receives_notifications=0,
				),
			],
			"Student": [
				dict(
					name=n,
					student_name=label,
					school_class="C",
					section=n,
					status="Active",
					docstatus=1,
					admission_date=None,
					roll_no="1",
					admission_no=n,
				)
				for n, label in [("A", "Asha"), ("B", "Bala")]
			],
			"School Class": [dict(name="C", class_name="Class 5")],
			"Section": [
				dict(name=n, section_name=n, class_teacher=t, school_class="C", is_active=1)
				for n, t in [("A", "viewer"), ("B", "other")]
			],
			"Student Attendance": [
				dict(student=n, section=n, status=s, docstatus=d, date=date(2026, 12, 23))
				for n, s, d in [("A", "Half Day", 1), ("A", "Absent", 2), ("B", "Present", 0)]
			],
		}
		fake = SimpleNamespace(
			session=SimpleNamespace(user="viewer"),
			local=SimpleNamespace(flags=SimpleNamespace()),
			db=SimpleNamespace(
				get_single_value=lambda *args: self.enabled, get_value=lambda *args: self.guardian
			),
			PermissionError=PermissionError,
			Redirect=Redirect,
			throw=self.deny,
			get_roles=lambda user: self.roles,
			get_list=self.select,
			get_all=self.select,
		)
		self.enterContext(patch.object(portal, "frappe", fake))
		self.accounts = self.enterContext(patch.object(portal, "_family_fees", return_value={}))
		self.enterContext(patch.object(portal, "nowdate", lambda: "2026-12-23"))
		self.enterContext(patch.object(portal, "_", lambda s: s))

	@staticmethod
	def deny(message: str, error: type[Exception]) -> None:
		"""Simulate Frappe's permission exception."""
		raise error(message)

	def select(
		self, dt: str, filters: dict, fields: list | None = None, pluck: str | None = None, **kwargs: object
	) -> list:
		"""Apply only explicit query filters, without relying on implicit permissions."""

		def matches(value: object, rule: object) -> bool:
			if not isinstance(rule, list):
				return value == rule
			op, target = rule
			if op == "between":
				return target[0] <= value <= target[1]
			return value in target if op == "in" else value != target

		return [
			row[pluck] if pluck else {k: row[k] for k in fields}
			for row in self.data[dt]
			if all(matches(row[k], v) for k, v in filters.items())
		]

	def page(self, key: str) -> dict:
		"""Resolve a fresh request context."""

		class Context(dict):
			__setattr__ = dict.__setitem__
			__getattr__ = dict.__getitem__

		context = Context()
		portal.get_portal_context(context, key)
		self.assertEqual(context.no_cache, 1)
		return context

	def test_guest(self) -> None:
		portal.frappe.session.user = "Guest"
		with self.assertRaises(Redirect):
			self.page("parent")
		self.assertEqual(portal.frappe.local.flags.redirect_location, "/login?redirect-to=/parent")

	def test_direct_paths(self) -> None:
		for key in ["teacher", "school_overview", "unknown"]:
			with self.assertRaises(PermissionError):
				self.page(key)
		self.roles = ["Accountant"]
		with self.assertRaises(PermissionError):
			self.page("school_portal")

	def test_family(self) -> None:
		children = self.page("school_portal").children_data
		self.assertEqual([c["name"] for c in children], ["A"])
		self.assertEqual(children[0]["rate"], "50.0%")
		self.accounts.assert_called_once_with(["A"])
		self.guardian = None
		self.assertEqual(self.page("parent").children_data, [])
		self.enabled = 0
		with self.assertRaises(PermissionError):
			self.page("parent")

	def test_teacher(self) -> None:
		self.roles = ["Teacher"]
		context = self.page("teacher")
		self.assertEqual(context.total_students, 1)
		self.assertEqual(context.sections_data[0]["students"][0]["student_name"], "Asha")
		with self.assertRaises(PermissionError):
			self.page("school_overview")

	def test_management(self) -> None:
		for role in ["School Administrator", "Principal"]:
			self.roles = [role]
			context = self.page("school_overview")
			self.assertEqual((context.total_students, context.total_pending), (2, 1))

	def test_multi_role(self) -> None:
		self.roles = ["Parent", "Teacher"]
		context = self.page("school_portal")
		self.assertEqual(set(context.portal_pages), {"parent", "teacher"})
		self.assertNotIn("children_data", context)
		self.assertNotIn("sections_data", context)
