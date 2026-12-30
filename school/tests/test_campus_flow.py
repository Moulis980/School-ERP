"""Run on a disposable ERPNext site after the setup wizard."""

from datetime import timedelta
from uuid import uuid4

import frappe
from frappe.model.document import Document
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, now_datetime, nowdate

from school.api import campus, library, staff_portal
from school.campus import reports
from school.www import driver as driver_page
from school.www import parent


def make(dt: str, **values: object) -> Document:
	"""Insert through normal validation and permission checks."""
	return frappe.get_doc(dict(doctype=dt, **values)).insert()


def account(role: str) -> str:
	"""Create an isolated login with no outbound email."""
	return make(
		"User",
		email=f"campus-{uuid4().hex[:12]}@example.org",
		first_name=role,
		send_welcome_email=0,
		roles=[dict(role=role)],
	).name


class TestCampusFlow(IntegrationTestCase):
	"""Exercise role switching and submitted documents against the database."""

	def setUp(self) -> None:
		"""Create a school class, teacher and family with standard selling masters."""
		super().setUp()
		frappe.set_user("Administrator")
		self.addCleanup(frappe.set_user, "Administrator")
		self.addCleanup(frappe.db.rollback)
		self.company = frappe.db.get_value("Company", {}, "name")
		if not self.company:
			self.skipTest("Complete ERPNext setup on a disposable test site first.")
		self.today = nowdate()
		self.now = now_datetime().replace(microsecond=0)
		self.code = uuid4().hex[:10]
		settings = frappe.get_single("School Settings")
		settings.update(
			dict(
				school_name="Test School",
				enable_parent_portal=1,
				enable_driver_portal=1,
				default_customer_group=frappe.db.get_value("Customer Group", {"is_group": 0}, "name"),
				default_territory=frappe.db.get_value("Territory", {"is_group": 0}, "name"),
				max_books_per_student=2,
				loan_period_days=10,
				library_fine_per_day=5,
			)
		)
		settings.save()
		self.teacher = account("Teacher")
		self.parent = account("Parent")
		self.year = make(
			"Academic Year",
			year_name=self.code,
			year_start_date=add_days(self.today, -5),
			year_end_date=add_days(self.today, 360),
			preorder_open=1,
		)
		self.school_class = make("School Class", class_name=self.code, grade_level=5)
		self.section = make(
			"Section", school_class=self.school_class.name, section_name="A", class_teacher=self.teacher
		)
		guardian = make("Guardian", first_name="Test Family", phone="+91-9876543210", user=self.parent)
		frappe.set_user(self.parent)
		application = campus.apply(
			"Test Child",
			add_days(self.today, -3650),
			self.school_class.class_name,
			"Test Family",
			"+91-9876543210",
			self.parent,
		)
		frappe.set_user("Administrator")
		review = frappe.get_doc("School Application", application)
		review.decision = "Accepted"
		review.save()
		self.student = make(
			"Student",
			first_name="Child " + self.code,
			gender="Male",
			academic_year=self.year.name,
			school_class=self.school_class.name,
			section=self.section.name,
			admission_date=self.today,
			custom_school_application=application,
			guardians=[
				dict(guardian=guardian.name, relation="Father", is_primary=1, receives_notifications=1)
			],
		)
		self.student.reload()
		self.assertEqual(frappe.db.get_value("Customer", self.student.customer, "student"), self.student.name)
		self.assertEqual(review.reload().student, self.student.name)
		self.assertTrue(frappe.db.exists("Enrolment", {"student": self.student.name}))

	def test_classroom(self) -> None:
		"""Publish to one family, accept homework and reject unrelated accounts."""
		exam = make(
			"School Session",
			section=self.section.name,
			teacher=self.teacher,
			subject="Science",
			room="Rm 1",
			session_type="Exam",
			starts_at=self.now - timedelta(hours=2),
			ends_at=self.now - timedelta(hours=1),
			maximum_marks=50,
			pass_marks=20,
		)
		exam.submit()
		stranger = account("Parent")
		other_teacher = account("Teacher")
		frappe.set_user(self.teacher)
		result = make("School Result", exam=exam.name, student=self.student.name, marks=45)
		result.submit()
		self.assertEqual(result.percentage, 90)
		self.assertEqual(reports.exams({"exam": exam.name})[1][0].rank, 1)
		self.assertEqual(
			reports.report_card(
				dict(student=self.student.name, from_date=add_days(self.today, -1), to_date=self.today)
			)[1][0].subject,
			"Science",
		)
		task = make(
			"School Homework",
			section=self.section.name,
			subject="Science",
			assignment="Plants",
			instructions="Name a plant",
			due_date=self.today,
		)
		task.submit()
		frappe.set_user(self.parent)
		response = campus.answer(self.student.name, task.name, "Rose")
		context = frappe._dict()
		parent.get_context(context)
		self.assertEqual(context.children_data[0]["results"][0].marks, 45)
		self.assertIn(response, frappe.get_list("Homework Submission", pluck="name"))
		frappe.set_user(stranger)
		self.assertFalse(frappe.get_doc("Student", self.student.name).has_permission("read"))
		self.assertFalse(frappe.get_list("Homework Submission", pluck="name"))
		with self.assertRaises(frappe.PermissionError):
			campus.answer(self.student.name, task.name, "Tree")
		frappe.set_user(other_teacher)
		self.assertFalse(frappe.get_list("School Result", pluck="name"))
		self.assertFalse(frappe.get_doc("School Result", result.name).has_permission("read"))

	def test_library_workspace(self) -> None:
		"""Check search, calendar boundaries, permissions and repeat clicks on real loans."""
		librarian = account("Librarian")
		principal = account("Principal")
		frappe.set_user(librarian)
		book = make("Library Book", book_title="Botany " + self.code, author="Reader")
		copies = [
			make("Library Copy", book=book.name, accession_number=f"{self.code}-{i:02d}") for i in range(12)
		]
		due, late, draft = [
			make(
				"Library Loan",
				student=self.student.name,
				library_copy=copy.name,
				issue_date=add_days(self.today, -age),
			)
			for copy, age in zip(copies[:3], [10, 12, 0], strict=True)
		]
		due.submit()
		late.submit()
		data = library.workspace(term="Botany " + self.code)
		self.assertEqual(data["total"], 3)
		self.assertEqual(data["counts"], dict(today=1, overdue=1, active=2, available=10))
		self.assertTrue(data["overdue_report"])
		self.assertIn("Library Loan", data["creatable"])
		row = library.workspace(status="today", term=self.student.student_name)["rows"][0]
		self.assertEqual(row.name, due.name)
		self.assertEqual(row.student_name, self.student.student_name)
		self.assertEqual(row.book_title, book.book_title)
		self.assertEqual(library.workspace(status="draft")["rows"][0].name, draft.name)
		self.assertEqual(library.workspace("Library Copy", page=2, term=book.book_title)["total"], 12)
		self.assertEqual(len(library.workspace("Library Copy", page=2)["rows"]), 2)
		self.assertEqual(library.workspace("Library Book", term=book.author)["total"], 1)
		self.assertEqual(library.workspace(term="no-match-" + self.code)["total"], 0)
		for user in (self.parent, "Guest"):
			frappe.set_user(user)
			with self.assertRaises(frappe.PermissionError):
				library.workspace()
		frappe.set_user(principal)
		self.assertFalse(library.workspace()["can_manage"])
		with self.assertRaises(frappe.PermissionError):
			library.circulate(row.name, "return", row.modified)
		frappe.set_user(librarian)
		with self.assertRaises(frappe.ValidationError):
			library.workspace(record="Student")
		with self.assertRaises(frappe.ValidationError):
			library.circulate(row.name, "issue", row.modified)
		library.circulate(row.name, "renew", row.modified)
		self.assertEqual(due.reload().renewals, 1)
		with self.assertRaises(frappe.ValidationError):
			library.circulate(row.name, "renew", row.modified)
		late_row = library.workspace(status="overdue", term=copies[1].name)["rows"][0]
		self.assertEqual(late_row.fine_amount, 10)
		with self.assertRaises(frappe.ValidationError):
			library.circulate(late_row.name, "renew", late_row.modified)
		library.circulate(late_row.name, "return", late_row.modified)
		self.assertEqual(copies[1].reload().status, "Available")
		self.assertEqual(late.reload().fine_amount, 10)
		self.assertEqual(library.workspace()["counts"]["overdue"], 0)

	def test_circulation_and_residence(self) -> None:
		"""Issue, renew and return a copy, then record a campus stay and pass."""
		librarian = account("Librarian")
		warden = account("Hostel Warden")
		frappe.set_user(librarian)
		book = make("Library Book", book_title="Plant Life", author="Test Author")
		copy = make("Library Copy", book=book.name, accession_number=self.code)
		loan = make("Library Loan", library_copy=copy.name, student=self.student.name, issue_date=self.today)
		loan.submit()
		self.assertEqual(copy.reload().status, "Issued")
		with self.assertRaises(frappe.ValidationError):
			make("Library Loan", library_copy=copy.name, student=self.student.name, issue_date=self.today)
		frappe.set_user(self.parent)
		context = frappe._dict()
		parent.get_context(context)
		self.assertEqual(context.children_data[0]["library"][0].book_title, book.book_title)
		frappe.set_user(librarian)
		loan.renew = 1
		loan.save()
		self.assertEqual(str(loan.reload().due_date), str(add_days(self.today, 20)))
		frappe.set_user("Administrator")
		self.student.custom_library_until = add_days(self.today, -1)
		self.student.save()
		frappe.set_user(librarian)
		loan.renew = 1
		with self.assertRaises(frappe.ValidationError):
			loan.save()
		loan.reload()
		loan.status = "Returned"
		loan.save()
		self.assertEqual(copy.reload().status, "Available")
		with self.assertRaises(frappe.ValidationError):
			make("Library Loan", library_copy=copy.name, student=self.student.name, issue_date=self.today)
		frappe.set_user(warden)
		hostel = make("Hostel", hostel_name=self.code, accommodation="Mixed")
		room = make("Hostel Room", hostel=hostel.name, room_number="101", capacity=1)
		stay = make(
			"Hostel Allocation",
			student=self.student.name,
			room=room.name,
			start_date=add_days(self.today, -1),
			end_date=add_days(self.today, 5),
		)
		stay.submit()
		view = staff_portal.register("hostel", status="active", term=self.code)
		self.assertEqual(view["rows"][0]["room_number"], "101")
		self.assertEqual(view["total"], 1)
		with self.assertRaises(frappe.PermissionError):
			staff_portal.register("uniforms")
		with self.assertRaises(frappe.ValidationError):
			staff_portal.register("hostel", record="Uniform Request")
		self.assertEqual(reports.occupancy({"on_date": self.today}, False)[1][0]["available"], 0)
		make(
			"Hostel Roll Call", allocation=stay.name, roll_date=self.today, period="Morning", status="Present"
		)
		make(
			"Mess Menu",
			hostel=hostel.name,
			menu_date=self.today,
			breakfast="Fruit",
			lunch="Rice",
			dinner="Soup",
		)
		permit = make(
			"Hostel Outpass",
			allocation=stay.name,
			departure=self.now - timedelta(minutes=10),
			expected_return=self.now + timedelta(minutes=10),
			purpose="Visit",
		)
		permit.submit()
		self.assertEqual(permit.status, "Approved")
		permit.returned_at = self.now
		permit.save()
		self.assertEqual(permit.reload().status, "Returned")
		frappe.set_user(self.parent)
		context = frappe._dict()
		parent.get_context(context)
		self.assertEqual(context.children_data[0]["meals"][0].lunch, "Rice")
		self.assertFalse(context.children_data[0]["passes"])

	def test_trip(self) -> None:
		"""Deny a second driver and enforce boarding transitions on a real manifest."""
		driver_user = account("Driver")
		other = account("Driver")
		driver = make("Driver", full_name="Campus Driver", status="Active", user=driver_user)
		vehicle = make(
			"Vehicle",
			license_plate=self.code,
			make="Test",
			model="Bus",
			last_odometer=10,
			fuel_type="Diesel",
			uom="Litre",
			company=self.company,
			custom_school_seats=2,
		)
		route = make(
			"School Bus Route",
			route_name=self.code,
			vehicle=vehicle.name,
			driver=driver.name,
			stops=[dict(stop_name="Park", latitude=11, longitude=77)],
		)
		seat = make(
			"Transport Allocation",
			bus_route=route.name,
			student=self.student.name,
			start_date=self.today,
			end_date=self.today,
			stop_name="Park",
		)
		seat.submit()
		self.assertEqual(reports.occupancy({"on_date": self.today}, True)[1][0]["available"], 1)
		trip = make("Bus Trip", bus_route=route.name, trip_date=self.today, direction="Pickup")
		frappe.set_user(other)
		self.assertFalse(frappe.get_list("Bus Trip", pluck="name"))
		with self.assertRaises(frappe.PermissionError):
			campus.trip_action(trip.name, "start")
		frappe.set_user(driver_user)
		self.assertEqual(campus.trip_action(trip.name, "start"), "Running")
		passenger = trip.reload().passengers[0].name
		driver_context = frappe._dict()
		driver_page.get_context(driver_context)
		self.assertEqual(driver_context.trips[0].name, trip.name)
		campus.trip_action(trip.name, "Boarded", passenger)
		with self.assertRaises(frappe.ValidationError):
			campus.trip_action(trip.name, "locate", latitude=11.5)
		with self.assertRaises(frappe.ValidationError):
			campus.trip_action(trip.name, "locate", latitude=95.0, longitude=77.25)
		campus.trip_action(trip.name, "locate", latitude=11.5, longitude=77.25)
		frappe.set_user(self.parent)
		context = frappe._dict()
		parent.get_context(context)
		self.assertEqual(context.children_data[0]["trips"][0].latitude, 11.5)
		frappe.set_user(driver_user)
		campus.trip_action(trip.name, "stop_location")
		frappe.set_user(self.parent)
		self.assertIsNone(campus.family_trip(self.student.name)["latitude"])
		frappe.set_user(driver_user)
		campus.trip_action(trip.name, "locate", latitude=11.5, longitude=77.25)
		campus.trip_action(trip.name, "Dropped", passenger)
		frappe.set_user(self.parent)
		self.assertIsNone(campus.family_trip(self.student.name)["latitude"])
		frappe.set_user(driver_user)
		self.assertEqual(campus.trip_action(trip.name, "finish"), "Completed")
		self.assertFalse(frappe.get_list("Bus Trip", pluck="name"))
		from school.campus.trips import position

		self.assertFalse(position(trip.name))
		frappe.set_user(self.parent)
		self.assertFalse(campus.family_trip(self.student.name))

	def test_uniform_sales_order(self) -> None:
		"""Confirm an eligible request and submit one native Sales Order."""
		item = make(
			"Item",
			item_code=self.code,
			item_name="Campus shirt",
			item_group=frappe.db.get_value("Item Group", {"is_group": 0}, "name"),
			stock_uom="Nos",
			is_stock_item=1,
			custom_school_uniform=1,
			custom_uniform_class=self.school_class.name,
		)
		frappe.set_user(self.parent)
		request = campus.preorder(self.student.name, item.name, 2)
		self.assertIn(request, frappe.get_list("Uniform Request", pluck="name"))
		frappe.set_user("Administrator")
		clerk = account("Store Manager")
		seller = account("Store Manager")
		frappe.get_doc("User", seller).add_roles("Sales User")
		frappe.set_user(self.parent)
		with self.assertRaises(frappe.PermissionError):
			staff_portal.prepare_order(request)
		with self.assertRaises(frappe.PermissionError):
			staff_portal.register("uniforms")
		frappe.set_user(clerk)
		self.assertEqual(staff_portal.register("uniforms", status="pending", term=self.code)["total"], 1)
		with self.assertRaises(frappe.ValidationError):
			staff_portal.prepare_order(request)
		order_request = frappe.get_doc("Uniform Request", request)
		order_request.decision = "Accepted"
		order_request.save()
		self.assertEqual(staff_portal.prepare_order(request), {"needs_access": True})
		frappe.set_user(seller)
		prepared = staff_portal.prepare_order(request)["draft"]
		self.assertEqual(prepared.customer, self.student.customer)
		self.assertEqual(prepared.custom_uniform_request, request)
		self.assertEqual(len(prepared["items"]), 1)
		row = prepared["items"][0]
		self.assertEqual((row.item_code, row.qty, row.uom), (item.name, 2, "Nos"))
		order = frappe.get_doc(prepared)
		order.delivery_date = add_days(self.today, 2)
		order.items[0].rate = 80
		order.items[0].warehouse = frappe.db.get_value(
			"Warehouse", {"company": self.company, "is_group": 0}, "name"
		)
		order.insert()
		self.assertEqual(staff_portal.prepare_order(request), {"existing": order.name})
		frappe.set_user(clerk)
		self.assertEqual(staff_portal.prepare_order(request), {"restricted": True})
		frappe.set_user("Administrator")
		order.reload().submit()
		self.assertEqual(order.reload().custom_uniform_key, request)
		self.assertEqual(order.total, 160)
		from erpnext.selling.doctype.sales_order.sales_order import make_delivery_note
		from erpnext.stock.utils import get_stock_balance

		warehouse = order.items[0].warehouse
		make(
			"Stock Entry",
			company=self.company,
			stock_entry_type="Material Receipt",
			items=[dict(item_code=item.name, t_warehouse=warehouse, qty=2, basic_rate=50)],
		).submit()
		delivery = make_delivery_note(order.name)
		delivery.insert()
		delivery.submit()
		self.assertEqual(get_stock_balance(item.name, warehouse), 0)
		self.assertEqual(order.reload().per_delivered, 100)

	def test_staff_register(self) -> None:
		"""Verify HR roles, leave allowance and corrections without bypassing permissions."""
		from school.campus.staff import attendance, has_hrms

		if has_hrms():
			self.skipTest("The site uses native Frappe HR documents.")
		clerk = account("HR User")
		manager = account("HR Manager")
		employee = make(
			"Employee",
			first_name="Test",
			last_name=self.code,
			company=self.company,
			date_of_joining=add_days(self.today, -365),
			date_of_birth=add_days(self.today, -12000),
			gender="Male",
			status="Active",
			custom_school_leave_days=1,
		)
		frappe.set_user(clerk)
		leave = make(
			"School Staff Day",
			employee=employee.name,
			work_date=self.today,
			status="On Leave",
			remarks="Personal",
		)
		self.assertFalse(leave.has_permission("submit"))
		frappe.set_user(manager)
		leave.reload().submit()
		filters = dict(employee=employee.name, from_date=self.today, to_date=self.today)
		row = attendance(filters)[1][0]
		self.assertEqual((row["on_leave"], row["remaining"]), (1, 0))
		next_day = add_days(self.today, -1 if self.now.month == 12 and self.now.day == 31 else 1)
		with self.assertRaises(frappe.ValidationError):
			make(
				"School Staff Day",
				employee=employee.name,
				work_date=next_day,
				status="On Leave",
				remarks="Personal",
			)
		leave.cancel()
		self.assertEqual(attendance(filters)[1][0]["remaining"], 1)
		make("School Staff Day", employee=employee.name, work_date=self.today, status="Present").submit()
		self.assertEqual(attendance(filters)[1][0]["present"], 1)

	def test_service_billing(self) -> None:
		"""Book a bed, charge once and show an actual ERPNext receipt to the guardian."""
		from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry

		from school.api.fees import generate_fees

		company = frappe.get_doc("Company", self.company)
		service = make(
			"Item",
			item_code="BOARD-" + self.code,
			item_name="Boarding",
			item_group=frappe.db.get_value("Item Group", {"is_group": 0}, "name"),
			stock_uom="Nos",
			is_stock_item=0,
		)
		head = make(
			"Fee Head",
			fee_head_name=self.code,
			fee_type="Hostel",
			company=self.company,
			item=service.name,
			income_account=company.default_income_account,
			cost_center=company.cost_center,
			is_active=1,
		)
		plan = make(
			"Fee Structure",
			academic_year=self.year.name,
			school_class=self.school_class.name,
			term="First",
			fee_head=head.name,
			amount=100,
			due_date=add_days(self.today, 3),
			instalments=1,
			interval_months=1,
			custom_school_service="Hostel",
		)
		plan.submit()
		with self.assertRaises(frappe.ValidationError):
			generate_fees(plan.name)
		hostel = make("Hostel", hostel_name=self.code, accommodation="Mixed")
		room = make("Hostel Room", hostel=hostel.name, room_number="101", capacity=1)
		make(
			"Hostel Allocation",
			student=self.student.name,
			room=room.name,
			start_date=self.today,
			end_date=add_days(self.today, 30),
			fee_structure=plan.name,
		).submit()
		self.assertEqual(generate_fees(plan.name)["created"], 1)
		self.assertEqual(generate_fees(plan.name)["skipped"], 1)
		fee = frappe.get_doc("Student Fee", {"student": self.student.name, "fee_structure": plan.name})
		fee.submit()
		payment = get_payment_entry(
			"Sales Invoice", fee.sales_invoice, bank_account=company.default_cash_account
		)
		payment.reference_no = self.code
		payment.reference_date = self.today
		payment.insert()
		payment.submit()
		frappe.set_user(self.parent)
		context = frappe._dict()
		parent.get_context(context)
		charge = context.children_data[0]["fees"][0]
		self.assertEqual(charge["balance"], "0.00")
		self.assertEqual(charge["receipts"][0]["receipt"], payment.name)

	def test_principal_attendance_reports(self) -> None:
		"""Only submitted marks are displayed, using the same key in JSON and the register."""
		from frappe.utils import getdate

		from school.api import attendance

		principal = account("Principal")
		today = getdate(self.today)
		args = (self.school_class.name, self.section.name)
		mark = make(
			"Student Attendance",
			student=self.student.name,
			section=self.section.name,
			date=self.today,
			status="Present",
		)
		key = f"{self.student.name}-{self.today}"
		register = attendance.get_monthly_register(*args, today.month, today.year)
		self.assertNotIn(key, register["attendance"])
		sheet = attendance.get_attendance_sheet(*args, self.today)
		self.assertTrue(next(row for row in sheet if row.name == self.student.name).attendance_draft)
		mark.submit()
		frappe.set_user(principal)
		register = attendance.get_monthly_register(*args, today.month, today.year)
		self.assertEqual(register["attendance"][key], "Present")
		report = attendance.get_class_attendance_report(*args, self.today, self.today)
		self.assertEqual(report["attendance"][key], "Present")
		student = attendance.get_student_attendance_report(self.student.name, self.today, self.today)
		self.assertEqual(student["stats"]["Present"], 1)
		outside = add_days(self.today, -40)
		stats = attendance.get_attendance_stats(student=self.student.name, from_date=outside, to_date=outside)
		self.assertEqual(stats["Total"], 0)

	def test_attendance_and_charts(self) -> None:
		"""Count a finalized register and allow ordinary ERPNext chart previews."""
		from school.api import dashboard
		from school.api.navigation import session

		frappe.set_user(self.teacher)
		self.assertIn("teaching.view", session()["permissions"])
		attendance = make(
			"Student Attendance",
			student=self.student.name,
			section=self.section.name,
			date=self.today,
			status="Present",
			marked_by="Administrator",
		)
		self.assertEqual(attendance.marked_by, self.teacher)
		self.assertEqual(dashboard.get_students_present_today(), 0)
		attendance.submit()
		self.assertEqual(dashboard.get_students_present_today(), 1)
		frappe.set_user("Administrator")
		self.assertEqual(dashboard.get_dashboard_data()["attendance"]["present_today"], 1)
		self.assertEqual(dashboard.get_chart_data("Daily Attendance Trend")["datasets"][0]["values"], [1])
		preview = dict(
			chart_type="Group By",
			document_type="Customer",
			group_by_based_on="customer_type",
			group_by_type="Count",
			type="Bar",
			number_of_groups=5,
			filters_json="[]",
		)
		self.assertTrue(dashboard.get_chart_data(chart=preview, no_cache=1)["labels"])

	def test_office_and_publication(self) -> None:
		"""Issue a certificate and visitor pass. Limit staff notices to staff."""
		make(
			"School Certificate",
			student=self.student.name,
			issued_on=self.today,
			certificate_type="Bonafide",
			statement="Enrolled",
		).submit()
		visit = make(
			"School Visitor",
			visitor_name="Test Visitor",
			phone="+91-9876543210",
			visiting=self.teacher,
			purpose="Meeting",
			check_in=self.now - timedelta(hours=1),
		)
		visit.check_out = self.now
		visit.save()
		for audience in ["Families", "Staff"]:
			make(
				"School Circular",
				subject=audience,
				message="Meeting",
				publish_on=self.today,
				expires_on=self.today,
				audience=audience,
			).submit()
		frappe.set_user(self.parent)
		context = frappe._dict()
		parent.get_context(context)
		self.assertEqual([row.subject for row in context.circulars], ["Families"])

	def test_asset_check(self) -> None:
		"""Flag an incorrect location without moving or depreciating the actual ERPNext asset."""
		ledger = frappe.db.get_value(
			"Account", {"company": self.company, "account_type": "Fixed Asset", "is_group": 0}, "name"
		)
		category = make(
			"Asset Category",
			asset_category_name=self.code,
			non_depreciable_category=1,
			enable_cwip_accounting=0,
			accounts=[dict(company_name=self.company, fixed_asset_account=ledger)],
		)
		item = make(
			"Item",
			item_code=self.code,
			item_name="School desk",
			is_stock_item=0,
			is_fixed_asset=1,
			item_group=frappe.db.get_value("Item Group", {"is_group": 0}, "name"),
			stock_uom="Nos",
			asset_category=category.name,
		)
		home = make("Location", location_name="Office " + self.code)
		observed = make("Location", location_name="Lab " + self.code)
		asset = make(
			"Asset",
			asset_name=self.code,
			asset_category=category.name,
			item_code=item.name,
			company=self.company,
			purchase_date=self.today,
			available_for_use_date=self.today,
			net_purchase_amount=500,
			purchase_amount=500,
			location=home.name,
			asset_type="Existing Asset",
			asset_quantity=1,
			calculate_depreciation=0,
		)
		asset.submit()
		make(
			"Campus Asset Check",
			asset=asset.name,
			checked_on=self.today,
			observed_location=observed.name,
			condition="Good",
		).submit()
		self.assertEqual(reports.asset_exceptions({})[1][0].expected_location, home.name)
		self.assertEqual(asset.reload().location, home.name)

	def test_vehicle_expense(self) -> None:
		"""Post a real service bill and exercise the permission-filtered fleet register."""
		from school.api.navigation import area

		vehicle = make(
			"Vehicle",
			license_plate=self.code,
			make="Test",
			model="Bus",
			last_odometer=10,
			fuel_type="Diesel",
			uom="Litre",
			company=self.company,
			custom_school_seats=2,
		)
		service = make(
			"Item",
			item_code=self.code,
			item_name="Bus maintenance",
			item_group=frappe.db.get_value("Item Group", {"is_group": 0}, "name"),
			stock_uom="Nos",
			is_stock_item=0,
		)
		supplier = make(
			"Supplier",
			supplier_name="Service " + self.code,
			supplier_type="Company",
			supplier_group=frappe.db.get_value("Supplier Group", {"is_group": 0}, "name"),
		)
		bill = make(
			"Purchase Invoice",
			company=self.company,
			supplier=supplier.name,
			bill_no=self.code,
			bill_date=self.today,
			due_date=self.today,
			custom_school_vehicle=vehicle.name,
			custom_school_vehicle_cost="Maintenance",
			custom_school_odometer=50,
			items=[dict(item_code=service.name, qty=1, rate=500)],
		)
		bill.submit()
		self.assertEqual(bill.grand_total, 500)
		self.assertEqual(area("transport", "Purchase Invoice")["rows"][0].name, bill.name)
		frappe.set_user(self.parent)
		with self.assertRaises(frappe.PermissionError):
			area("transport", "Purchase Invoice")

	def test_overdue_alert(self) -> None:
		"""Run the daily job twice, accrue fines and notify just the linked parent once."""
		from school.campus.alerts import overdue_books

		account("Parent")
		book = make("Library Book", book_title=self.code, author="Test Author")
		copy = make("Library Copy", book=book.name, accession_number=self.code)
		loan = make(
			"Library Loan",
			library_copy=copy.name,
			student=self.student.name,
			issue_date=add_days(self.today, -12),
		)
		loan.submit()
		overdue_books()
		overdue_books()
		self.assertEqual(loan.reload().fine_amount, 10)
		recipients = frappe.get_all(
			"Notification Log",
			filters={"document_type": "Library Loan", "document_name": loan.name},
			pluck="for_user",
		)
		self.assertEqual(recipients, [self.parent])
