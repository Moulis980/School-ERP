import frappe
import pytest
from frappe.tests.utils import FrappeTestCase
from frappe.utils import nowdate, add_days, getdate, get_first_day


class TestDashboardComponents(FrappeTestCase):
	"""Validate Workspace, Dashboard, Number Cards, Charts and Reports with demo data."""

	def setUp(self):
		frappe.set_user("Administrator")

		# Academic Year
		self.academic_year = frappe.get_doc({
			"doctype": "Academic Year",
			"year_name": "2026-27 Demo",
			"year_start_date": "2026-04-01",
			"year_end_date": "2027-03-31",
			"is_current": 1,
		}).insert()
		settings = frappe.get_single("School Settings")
		settings.current_academic_year = self.academic_year.name
		settings.save()

		# Classes
		self.class_5 = frappe.get_doc({
			"doctype": "School Class",
			"class_name": "Class 5 Demo",
			"grade_level": 5,
			"is_active": 1,
		}).insert()
		self.class_6 = frappe.get_doc({
			"doctype": "School Class",
			"class_name": "Class 6 Demo",
			"grade_level": 6,
			"is_active": 1,
		}).insert()

		# Sections
		self.section_a = frappe.get_doc({
			"doctype": "Section",
			"section_name": "A Demo",
			"school_class": self.class_5.name,
			"is_active": 1,
			"max_students": 40,
		}).insert()
		self.section_b = frappe.get_doc({
			"doctype": "Section",
			"section_name": "B Demo",
			"school_class": self.class_5.name,
			"is_active": 1,
			"max_students": 40,
			"class_teacher": None,
		}).insert()

		# Guardians
		self.guardian_1 = frappe.get_doc({
			"doctype": "Guardian",
			"first_name": "Robert",
			"last_name": "Doe",
			"phone": "9876543210",
			"email": "robert.doe@demo.com",
			"relation": "Father",
		}).insert()
		self.guardian_2 = frappe.get_doc({
			"doctype": "Guardian",
			"first_name": "Mary",
			"last_name": "Smith",
			"phone": "9876543211",
			"email": "mary.smith@demo.com",
			"relation": "Mother",
		}).insert()

		# Students (mix of genders, classes, sections)
		today = nowdate()
		self.students = []
		student_specs = [
			("Alice", "Doe", "Female", self.section_a, "1"),
			("Bob", "Doe", "Male", self.section_a, "2"),
			("Carol", "Smith", "Female", self.section_b, "1"),
			("Dan", "Smith", "Male", self.section_b, "2"),
			("Eve", "Brown", "Female", self.section_b, "3"),
		]
		for first, last, gender, section, roll in student_specs:
			guardian = self.guardian_1 if first in ("Alice", "Bob", "Carol") else self.guardian_2
			student = frappe.get_doc({
				"doctype": "Student",
				"first_name": first,
				"last_name": last,
				"gender": gender,
				"admission_date": today,
				"academic_year": self.academic_year.name,
				"school_class": self.class_5.name,
				"section": section.name,
				"roll_no": roll,
				"status": "Active",
				"guardians": [{
					"guardian": guardian.name,
					"relation": "Father" if guardian == self.guardian_1 else "Mother",
					"is_primary": 1,
					"receives_notifications": 1,
				}],
			}).insert()
			self.students.append(student)

		# Attendance: today all present except Dan absent, Eve leave
		today = nowdate()
		yesterday = add_days(today, -1)
		self._mark(self.students[0], self.section_a, today, "Present")
		self._mark(self.students[1], self.section_a, today, "Present")
		self._mark(self.students[2], self.section_b, today, "Absent")
		self._mark(self.students[3], self.section_b, today, "Leave")
		self._mark(self.students[4], self.section_b, today, "Present")

		# Yesterday: all present (for trend / monthly)
		for s in self.students:
			self._mark(s, s.section, yesterday, "Present")

		# A cancelled attendance record (must be excluded)
		cancelled = frappe.get_doc({
			"doctype": "Student Attendance",
			"student": self.students[0].name,
			"section": self.section_a.name,
			"date": add_days(today, -2),
			"status": "Present",
		}).insert()
		cancelled.submit()
		cancelled.cancel()

	def tearDown(self):
		for doctype in ["Student Attendance", "Enrolment", "Student"]:
			for doc in frappe.get_all(doctype, filters={"docstatus": ["<", 2]}, fields=["name"]):
				try:
					d = frappe.get_doc(doctype, doc.name)
					if d.docstatus == 1:
						d.cancel()
					frappe.delete_doc(doctype, doc.name, force=True, ignore_permissions=True)
				except Exception:
					pass
		for doctype in ["Guardian", "Section", "School Class", "Academic Year"]:
			for doc in frappe.get_all(doctype, filters={"name": ["like", "%Demo%"]}, fields=["name"]):
				try:
					frappe.delete_doc(doctype, doc.name, force=True, ignore_permissions=True)
				except Exception:
					pass
		frappe.set_user("Administrator")

	def _mark(self, student, section, date, status):
		if frappe.db.exists("Student Attendance", {"student": student.name, "date": date, "docstatus": ["<", 2]}):
			return
		doc = frappe.get_doc({
			"doctype": "Student Attendance",
			"student": student.name,
			"section": section.name,
			"date": date,
			"status": status,
		}).insert()
		doc.submit()

	def test_number_cards(self):
		from school.api.dashboard import (
			get_total_active_students,
			get_total_active_classes,
			get_total_active_sections,
			get_new_admissions_this_month,
			get_students_present_today,
			get_students_absent_today,
			get_students_on_leave_today,
			get_todays_attendance_percentage,
		)
		today = nowdate()
		self.assertEqual(get_total_active_students(), 5)
		self.assertEqual(get_total_active_classes(), 2)
		self.assertEqual(get_total_active_sections(), 2)
		self.assertEqual(get_new_admissions_this_month(), 5)
		self.assertEqual(get_students_present_today(), 3)
		self.assertEqual(get_students_absent_today(), 1)
		self.assertEqual(get_students_on_leave_today(), 1)
		# (3 present + 1 late? none) => 3/5 = 60%
		self.assertEqual(get_todays_attendance_percentage(), 60.0)

	def test_dashboard_charts(self):
		from school.api.dashboard import (
			get_class_wise_student_distribution,
			get_gender_wise_student_distribution,
			get_daily_attendance_trend,
			get_todays_attendance_status_distribution,
			get_monthly_admission_trend,
		)
		ch = get_class_wise_student_distribution()
		self.assertTrue(ch["labels"] and ch["datasets"])
		ch = get_gender_wise_student_distribution()
		self.assertTrue(ch["labels"] and ch["datasets"])
		ch = get_daily_attendance_trend()
		self.assertTrue(ch["labels"] and ch["datasets"])
		ch = get_todays_attendance_status_distribution()
		self.assertTrue(ch["labels"] and ch["datasets"])
		ch = get_monthly_admission_trend()
		self.assertTrue(ch["labels"] and ch["datasets"])

	def test_reports(self):
		from school.reports.student_enrolment_report.student_enrolment_report import get_data as enrolment_data
		from school.reports.daily_attendance_report.daily_attendance_report import get_data as daily_data
		from school.reports.monthly_attendance_register.monthly_attendance_register import get_data as monthly_data
		from school.reports.student_attendance_summary.student_attendance_summary import get_data as summary_data
		from school.reports.low_attendance_report.low_attendance_report import get_data as low_data
		from school.reports.unmarked_attendance_report.unmarked_attendance_report import get_data as unmarked_data

		# Enrolment report
		res = enrolment_data({"academic_year": self.academic_year.name})
		self.assertEqual(res["summary"][0]["value"], 5)
		self.assertEqual(len(res["data"]), 5)

		# Daily attendance report (cancelled excluded)
		today = nowdate()
		res = daily_data({"from_date": today, "to_date": today})
		statuses = [r["status"] for r in res["data"]]
		self.assertEqual(len(res["data"]), 5)
		self.assertEqual(statuses.count("Present"), 3)
		self.assertEqual(statuses.count("Absent"), 1)
		self.assertEqual(statuses.count("Leave"), 1)

		# Monthly attendance register
		from frappe.utils import get_first_day, get_last_day
		fd = get_first_day(today)
		ld = get_last_day(today)
		res = monthly_data({"month": getdate(today).month, "year": getdate(today).year, "school_class": self.class_5.name})
		self.assertTrue(res["data"] or len(res["columns"]) > 0)

		# Student attendance summary
		res = summary_data({"academic_year": self.academic_year.name, "school_class": self.class_5.name})
		self.assertEqual(len(res["data"]), 5)

		# Low attendance report
		res = low_data({"attendance_percentage_threshold": 50, "school_class": self.class_5.name})
		self.assertIsInstance(res["data"], list)

		# Unmarked attendance report
		res = unmarked_data({"school_class": self.class_5.name, "from_date": today, "to_date": today})
		# All sections marked today -> unmarked should be empty
		unmarked_today = [r for r in res["data"] if r["date"] == today]
		self.assertEqual(len(unmarked_today), 0)

	def test_permission_teacher_isolation(self):
		# Teacher assigned as class teacher of section_a only
		teacher = frappe.get_doc({
			"doctype": "User",
			"email": "teacherdemo@demo.com",
			"first_name": "Teacher",
			"last_name": "Demo",
			"roles": [{"role": "Teacher"}],
			"send_welcome_email": 0,
		}).insert()
		self.section_a.class_teacher = teacher.name
		self.section_a.save()

		frappe.set_user(teacher.name)
		from school.api.dashboard import get_total_active_students
		# Teacher sees only section_a students (Alice, Bob)
		count = get_total_active_students()
		self.assertEqual(count, 2)
		frappe.set_user("Administrator")

	def test_permission_parent_isolation(self):
		parent_user = frappe.get_doc({
			"doctype": "User",
			"email": "parentdemo@demo.com",
			"first_name": "Parent",
			"last_name": "Demo",
			"roles": [{"role": "Parent"}],
			"send_welcome_email": 0,
		}).insert()
		self.guardian_1.user = parent_user.name
		self.guardian_1.save()
		frappe.set_user(parent_user.name)

		from school.api.attendance import get_attendance_stats
		# Alice and Bob are children of guardian_1
		stats = get_attendance_stats(student=self.students[0].name)
		self.assertIsNotNone(stats)
		# Carol is child of guardian_2 -> parent should not see
		with self.assertRaises(frappe.PermissionError):
			get_attendance_stats(student=self.students[2].name)
		frappe.set_user("Administrator")

	def test_workspace_dashboard_exist(self):
		self.assertTrue(frappe.db.exists("Workspace", "School ERP"))
		self.assertTrue(frappe.db.exists("Dashboard", "School ERP"))
		for card in [
			"Total Active Students", "Total Active Classes", "Total Active Sections",
			"New Admissions This Month", "Students Present Today", "Students Absent Today",
			"Students On Leave Today", "Today's Attendance Percentage",
		]:
			self.assertTrue(frappe.db.exists("Number Card", card))
		for chart in [
			"Class-wise Student Distribution", "Gender-wise Student Distribution",
			"Daily Attendance Trend", "Today's Attendance Status Distribution", "Monthly Admission Trend",
		]:
			self.assertTrue(frappe.db.exists("Dashboard Chart", chart))
		for report in [
			"Student Enrolment Report", "Daily Attendance Report", "Monthly Attendance Register",
			"Student Attendance Summary", "Low Attendance Report", "Unmarked Attendance Report",
		]:
			self.assertTrue(frappe.db.exists("Report", report))


if __name__ == "__main__":
	pytest.main([__file__, "-v"])
