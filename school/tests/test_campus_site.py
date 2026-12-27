"""Integration checks to run on a disposable migrated Frappe test site."""

from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import nowdate

from school.campus.check import verify


class TestCampusSite(IntegrationTestCase):
	"""Exercise installed controllers and database constraints in a test transaction."""

	def test_bindings(self) -> None:
		"""Check schema and hook imports after migration."""
		self.assertGreaterEqual(verify()["controllers"], 26)

	def test_copy_and_barcode(self) -> None:
		"""Save a real accession. Do not allow client-provided circulation state."""
		book = frappe.get_doc(
			dict(doctype="Library Book", book_title="Test Book", author="Test Author")
		).insert()
		code = uuid4().hex[:12]
		copy = frappe.get_doc(
			dict(doctype="Library Copy", book=book.name, accession_number=code, status="Issued")
		).insert()
		copy.reload()
		self.assertEqual((copy.name, copy.status, copy.copy_barcode), (code, "Available", code))
		template = frappe.get_doc("Print Format", "Library Accession Label")
		label = frappe.render_template(template.html, {"doc": copy})
		self.assertIn("data:image/svg+xml", label)
		self.assertIn(code, label)
		copy.status = "Lost"
		with self.assertRaises(frappe.ValidationError):
			copy.save()

	def test_actual_room_limits(self) -> None:
		"""Reject zero-capacity rooms before storage."""
		hostel = frappe.get_doc(
			dict(doctype="Hostel", hostel_name=uuid4().hex, accommodation="Mixed")
		).insert()
		room = frappe.get_doc(
			dict(doctype="Hostel Room", hostel=hostel.name, room_number="101", capacity=2)
		).insert()
		room.capacity = 0
		with self.assertRaises(frappe.ValidationError):
			room.save()

	def test_circular_audience(self) -> None:
		"""Staff messages cannot be broadcast to families."""
		circular = frappe.get_doc(
			dict(
				doctype="School Circular",
				subject="Meeting",
				message="Internal",
				audience="Staff",
				publish_on=nowdate(),
				expires_on=nowdate(),
				email_guardians=1,
			)
		)
		with self.assertRaises(frappe.ValidationError):
			circular.insert()
