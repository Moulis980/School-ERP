import frappe
import pytest
from frappe.tests.utils import FrappeTestCase
from frappe.utils import nowdate, add_days, getdate


class TestStudent(FrappeTestCase):
	"""Integration tests for Student management"""
	
	def setUp(self):
		frappe.set_user("Administrator")
		
		# Clean up any existing Academic Year with this year_name
		existing = frappe.get_all("Academic Year", filters={"year_name": "2026-27 Test"}, fields=["name"])
		for ay in existing:
			frappe.delete_doc("Academic Year", ay.name, force=True, ignore_permissions=True)
		frappe.db.commit()
		
		# Create test academic year
		self.academic_year = frappe.get_doc({
			"doctype": "Academic Year",
			"year_name": "2026-27 Test",
			"year_start_date": "2026-04-01",
			"year_end_date": "2027-03-31",
			"is_current": 1
		}).insert()
		
		# Update School Settings to use this academic year
		settings = frappe.get_single("School Settings")
		settings.current_academic_year = self.academic_year.name
		settings.save()
		
		# Create test class
		self.class_5 = frappe.get_doc({
			"doctype": "School Class",
			"class_name": "Class 5 Test",
			"grade_level": 5,
			"is_active": 1
		}).insert()
		
		# Create test section
		self.section_a = frappe.get_doc({
			"doctype": "Section",
			"section_name": "A Test",
			"school_class": self.class_5.name,
			"is_active": 1,
			"max_students": 40
		}).insert()
		
		# Create test guardian
		self.guardian = frappe.get_doc({
			"doctype": "Guardian",
			"first_name": "Robert",
			"last_name": "Doe",
			"phone": "+91-9876543210",
			"email": "robert.doe@test.com",
			"relation": "Father"
		}).insert()
	
	def tearDown(self):
		# Clean up test data - cancel submitted docs first
		for doctype in ["Student Attendance", "Enrolment"]:
			for doc in frappe.get_all(doctype, filters={"docstatus": 1}, fields=["name"]):
				try:
					frappe.get_doc(doctype, doc.name).cancel()
				except:
					pass
		
		# Delete all test data - use appropriate filter field for each doctype
		filters_map = {
			"Student Attendance": {"student": ["like", "%Test%"]},
			"Enrolment": {"student": ["like", "%Test%"]},
			"Student": {"first_name": ["like", "%Test%"]},
			"Guardian": {"phone": ["like", "+91-987654321%"]},
			"Section": {"section_name": ["like", "%Test%"]},
			"School Class": {"class_name": ["like", "%Test%"]},
			"Academic Year": {"year_name": ["like", "%Test%"]},
			"Customer": {"customer_name": ["like", "%Test%"]},
		}
		for doctype, filters in filters_map.items():
			for doc in frappe.get_all(doctype, filters=filters, fields=["name"]):
				try:
					frappe.delete_doc(doctype, doc.name, force=1, ignore_permissions=True)
				except:
					pass
	
	def test_student_creation_with_guardian(self):
		"""Test creating a student with guardian"""
		from school.api.students import create_student
		
		result = create_student({
			"first_name": "John",
			"last_name": "Doe",
			"gender": "Male",
			"date_of_birth": "2015-03-15",
			"blood_group": "A+",
			"admission_date": nowdate(),
			"academic_year": self.academic_year.name,
			"school_class": self.class_5.name,
			"section": self.section_a.name,
			"roll_no": "1",
			"address": "123 Test St",
			"emergency_phone": "+91-9876543210",
			"medical_notes": "None",
			"guardians": [{
				"first_name": "Robert",
				"last_name": "Doe",
				"phone": "+91-9876543210",
				"email": "robert.doe@test.com",
				"relation": "Father",
				"is_primary": 1,
				"is_emergency_contact": 1,
				"receives_notifications": 1
			}]
		})
		
		self.assertTrue(result.get("student"))
		self.assertTrue(result.get("admission_no").startswith("STU-"))
		
		student = frappe.get_doc("Student", result["student"])
		self.assertEqual(student.first_name, "John")
		self.assertEqual(student.last_name, "Doe")
		self.assertEqual(student.gender, "Male")
		self.assertEqual(student.school_class, self.class_5.name)
		self.assertEqual(student.section, self.section_a.name)
		self.assertEqual(student.status, "Active")
		self.assertEqual(len(student.guardians), 1)
		self.assertTrue(student.guardians[0].is_primary)
		self.assertEqual(student.guardians[0].guardian, self.guardian.name)
		
		# Check customer was created
		self.assertTrue(student.customer)
		customer = frappe.get_doc("Customer", student.customer)
		self.assertEqual(customer.customer_name, "John Doe")
		
		# Check enrolment was created
		enrolments = frappe.get_all("Enrolment", filters={"student": student.name})
		self.assertEqual(len(enrolments), 1)
		self.assertEqual(enrolments[0].academic_year, self.academic_year.name)
	
	def test_duplicate_admission_number_prevention(self):
		"""Test that duplicate admission numbers are prevented"""
		from school.api.students import create_student
		
		# Create first student
		create_student({
			"first_name": "John",
			"last_name": "Doe",
			"gender": "Male",
			"admission_date": nowdate(),
			"school_class": self.class_5.name,
			"section": self.section_a.name,
			"guardians": [{
				"first_name": "Robert",
				"last_name": "Doe",
				"phone": "+91-9876543210",
				"relation": "Father",
				"is_primary": 1
			}]
		})
		
		# Try to create another student with same admission_no (manually)
		student1 = frappe.get_doc("Student", {"first_name": "John", "last_name": "Doe"})
		admission_no = student1.admission_no
		
		# Try to create student with same admission_no - should fail
		with self.assertRaises(frappe.ValidationError):
			student2 = frappe.get_doc({
				"doctype": "Student",
				"first_name": "Jane",
				"last_name": "Doe",
				"gender": "Female",
				"admission_date": nowdate(),
				"school_class": self.class_5.name,
				"section": self.section_a.name,
				"admission_no": admission_no,
				"guardians": [{
					"first_name": "Robert",
					"last_name": "Doe",
					"phone": "+91-9876543211",
					"relation": "Father",
					"is_primary": 1
				}]
			}).insert()
	
	def test_invalid_class_section_relationship(self):
		"""Test that invalid class-section combinations are rejected"""
		from school.api.students import create_student
		
		# Create another class and section
		class_6 = frappe.get_doc({
			"doctype": "School Class",
			"class_name": "Class 6 Test",
			"grade_level": 6,
			"is_active": 1
		}).insert()
		
		section_b = frappe.get_doc({
			"doctype": "Section",
			"section_name": "B Test",
			"school_class": class_6.name,
			"is_active": 1
		}).insert()
		
		# Try to assign section from class 6 to class 5
		with self.assertRaises(frappe.ValidationError):
			create_student({
				"first_name": "Jane",
				"last_name": "Smith",
				"gender": "Female",
				"admission_date": nowdate(),
				"school_class": self.class_5.name,
				"section": section_b.name,
				"guardians": [{
					"first_name": "Mary",
					"last_name": "Smith",
					"phone": "+91-9876543212",
					"relation": "Mother",
					"is_primary": 1
				}]
			})
	
	def test_duplicate_enrolment_prevention(self):
		"""Test that duplicate enrolments for same student/year are prevented"""
		# Create student
		student = frappe.get_doc({
			"doctype": "Student",
			"first_name": "Test",
			"last_name": "Student",
			"gender": "Male",
			"admission_date": nowdate(),
			"school_class": self.class_5.name,
			"section": self.section_a.name,
			"academic_year": self.academic_year.name,
			"status": "Active",
			"guardians": [{
				"guardian": self.guardian.name,
				"relation": "Father",
				"is_primary": 1
			}]
		}).insert()
		
		# Try to create another enrolment for same student/year
		with self.assertRaises(frappe.ValidationError):
			frappe.get_doc({
				"doctype": "Enrolment",
				"student": student.name,
				"academic_year": self.academic_year.name,
				"school_class": self.class_5.name,
				"section": self.section_a.name,
				"enrolment_date": nowdate(),
				"outcome": "Active"
			}).insert()
	
	def test_student_transfer(self):
		"""Test student transfer to another class"""
		from school.api.students import create_student, transfer_student
		
		# Create target class
		class_6 = frappe.get_doc({
			"doctype": "School Class",
			"class_name": "Class 6 Test",
			"grade_level": 6,
			"is_active": 1
		}).insert()
		
		section_b = frappe.get_doc({
			"doctype": "Section",
			"section_name": "B Test",
			"school_class": class_6.name,
			"is_active": 1
		}).insert()
		
		# Create student
		result = create_student({
			"first_name": "Transfer",
			"last_name": "Student",
			"gender": "Male",
			"admission_date": nowdate(),
			"school_class": self.class_5.name,
			"section": self.section_a.name,
			"guardians": [{
				"first_name": "Guard",
				"last_name": "Parent",
				"phone": "9876543220",
				"relation": "Father",
				"is_primary": 1
			}]
		})
		
		# Transfer student
		transfer_result = transfer_student(
			student=result["student"],
			to_class=class_6.name,
			to_section=section_b.name,
			reason="Academic transfer"
		)
		
		self.assertEqual(transfer_result["message"], "Student transferred successfully")
		
		student = frappe.get_doc("Student", result["student"])
		self.assertEqual(student.school_class, class_6.name)
		self.assertEqual(student.section, section_b.name)
		
		# Check new enrolment was created
		enrolments = frappe.get_all("Enrolment", filters={"student": student.name, "outcome": "Transferred"})
		self.assertEqual(len(enrolments), 1)
	
	def test_student_leave_and_reactivate(self):
		"""Test marking student as left and reactivating"""
		from school.api.students import create_student, leave_student, reactivate_student
		
		result = create_student({
			"first_name": "Leave",
			"last_name": "Student",
			"gender": "Male",
			"admission_date": nowdate(),
			"school_class": self.class_5.name,
			"section": self.section_a.name,
			"guardians": [{
				"first_name": "Guard",
				"last_name": "Parent",
				"phone": "9876543221",
				"relation": "Father",
				"is_primary": 1
			}]
		})
		
		# Mark as left
		leave_result = leave_student(
			student=result["student"],
			left_on=nowdate(),
			left_reason="Relocating"
		)
		
		student = frappe.get_doc("Student", result["student"])
		self.assertEqual(student.status, "Left")
		self.assertEqual(student.left_reason, "Relocating")
		
		# Reactivate
		reactivate_result = reactivate_student(student=result["student"])
		
		student.reload()
		self.assertEqual(student.status, "Active")
		self.assertIsNone(student.left_on)
		self.assertEqual(student.left_reason, "")
	
	def test_student_export(self):
		"""Test student CSV export"""
		from school.api.students import create_student, export_students
		
		create_student({
			"first_name": "Export",
			"last_name": "Test",
			"gender": "Male",
			"admission_date": nowdate(),
			"school_class": self.class_5.name,
			"section": self.section_a.name,
			"guardians": [{
				"first_name": "Guard",
				"last_name": "Parent",
				"phone": "9876543222",
				"relation": "Father",
				"is_primary": 1
			}]
		})
		
		result = export_students(filters={"first_name": "Export"})
		self.assertTrue(result.get("file_url"))
		self.assertEqual(result.get("count"), 1)


class TestStudentAttendance(FrappeTestCase):
	"""Integration tests for Student Attendance"""
	
	def setUp(self):
		frappe.set_user("Administrator")
		
		# Clean up any existing Academic Year with this year_name
		existing = frappe.get_all("Academic Year", filters={"year_name": "2026-27 Test"}, fields=["name"])
		for ay in existing:
			frappe.delete_doc("Academic Year", ay.name, force=True, ignore_permissions=True)
		frappe.db.commit()
		
		self.academic_year = frappe.get_doc({
			"doctype": "Academic Year",
			"year_name": "2026-27 Test",
			"year_start_date": "2026-04-01",
			"year_end_date": "2027-03-31",
			"is_current": 1
		}).insert()
		
		# Update School Settings to use this academic year
		settings = frappe.get_single("School Settings")
		settings.current_academic_year = self.academic_year.name
		settings.save()
		
		self.class_5 = frappe.get_doc({
			"doctype": "School Class",
			"class_name": "Class 5 Test",
			"grade_level": 5,
			"is_active": 1
		}).insert()
		
		self.section_a = frappe.get_doc({
			"doctype": "Section",
			"section_name": "A Test",
			"school_class": self.class_5.name,
			"is_active": 1,
			"max_students": 40
		}).insert()
		
		self.guardian = frappe.get_doc({
			"doctype": "Guardian",
			"first_name": "Robert",
			"last_name": "Doe",
			"phone": "+91-9876543210",
			"email": "robert.doe@test.com",
			"relation": "Father"
		}).insert()
		
		self.student = frappe.get_doc({
			"doctype": "Student",
			"first_name": "John",
			"last_name": "Doe",
			"gender": "Male",
			"admission_date": nowdate(),
			"school_class": self.class_5.name,
			"section": self.section_a.name,
			"academic_year": self.academic_year.name,
			"status": "Active",
			"guardians": [{
				"guardian": self.guardian.name,
				"relation": "Father",
				"is_primary": 1
			}]
		}).insert()
	
	def tearDown(self):
		# Clean up test data - cancel submitted docs first
		for doctype in ["Student Attendance", "Enrolment"]:
			for doc in frappe.get_all(doctype, filters={"docstatus": 1}, fields=["name"]):
				try:
					frappe.get_doc(doctype, doc.name).cancel()
				except:
					pass
		
		# Delete all test data - use appropriate filter field for each doctype
		filters_map = {
			"Student Attendance": {"student": ["like", "%Test%"]},
			"Enrolment": {"student": ["like", "%Test%"]},
			"Student": {"first_name": ["like", "%Test%"]},
			"Guardian": {"first_name": ["like", "%Test%"]},
			"Section": {"section_name": ["like", "%Test%"]},
			"School Class": {"class_name": ["like", "%Test%"]},
			"Academic Year": {"year_name": ["like", "%Test%"]},
		}
		for doctype, filters in filters_map.items():
			for doc in frappe.get_all(doctype, filters=filters, fields=["name"]):
				try:
					frappe.delete_doc(doctype, doc.name, force=1, ignore_permissions=True)
				except:
					pass

	def test_duplicate_attendance_prevention(self):
		"""Test that duplicate attendance for same student/date is prevented"""
		from school.api.attendance import bulk_mark_attendance
		
		# Mark attendance first time
		bulk_mark_attendance([{
			"student": self.student.name,
			"section": self.section_a.name,
			"date": nowdate(),
			"status": "Present"
		}])
		
		# Try to mark again - should be skipped
		result = bulk_mark_attendance([{
			"student": self.student.name,
			"section": self.section_a.name,
			"date": nowdate(),
			"status": "Absent"
		}])
		
		# Should not create new record (marked_count = 0)
		self.assertEqual(result["marked_count"], 0)
		
		# Verify original record still exists
		attendance = frappe.get_all("Student Attendance", filters={
			"student": self.student.name,
			"date": nowdate(),
			"docstatus": 1
		})
		self.assertEqual(len(attendance), 1)
		self.assertEqual(attendance[0].status, "Present")
	
	def test_concurrent_attendance_submission(self):
		"""Test that concurrent attendance submissions don't create duplicates"""
		from school.api.attendance import bulk_mark_attendance
		import threading
		import time
		
		results = []
		
		def mark_attendance():
			result = bulk_mark_attendance([{
				"student": self.student.name,
				"section": self.section_a.name,
				"date": nowdate(),
				"status": "Present"
			}])
			results.append(result)
		
		# Simulate concurrent requests
		threads = [threading.Thread(target=mark_attendance) for _ in range(5)]
		for t in threads:
			t.start()
		for t in threads:
			t.join()
		
		# Only one should succeed
		total_marked = sum(r["marked_count"] for r in results)
		self.assertEqual(total_marked, 1)
	
	def test_attendance_correction(self):
		"""Test attendance correction with audit trail"""
		from school.api.attendance import bulk_mark_attendance, correct_attendance
		
		# Mark attendance
		bulk_mark_attendance([{
			"student": self.student.name,
			"section": self.section_a.name,
			"date": nowdate(),
			"status": "Present"
		}])
		
		attendance = frappe.get_all("Student Attendance", filters={
			"student": self.student.name,
			"date": nowdate(),
			"docstatus": 1
		})[0]
		
		# Correct attendance
		result = correct_attendance(
			attendance_name=attendance.name,
			new_status="Absent",
			correction_reason="Parent informed late"
		)
		
		self.assertTrue(result["success"])
		
		# Verify correction
		new_attendance = frappe.get_doc("Student Attendance", result["new_attendance"])
		self.assertEqual(new_attendance.status, "Absent")
		self.assertEqual(new_attendance.correction_reason, "Parent informed late")
		self.assertIn("Corrected from Present", new_attendance.note)
	
	def test_attendance_teacher_isolation(self):
		"""Test that teachers can only mark attendance for their sections"""
		from school.api.attendance import bulk_mark_attendance
		
		# Create another teacher user
		teacher_user = frappe.get_doc({
			"doctype": "User",
			"email": "teacher2@test.com",
			"first_name": "Teacher",
			"last_name": "Two",
			"roles": [{"role": "Teacher"}],
			"send_welcome_email": 0
		}).insert()
		
		# Create another section with different teacher
		class_6 = frappe.get_doc({
			"doctype": "School Class",
			"class_name": "Class 6 Test",
			"grade_level": 6,
			"is_active": 1
		}).insert()
		
		section_b = frappe.get_doc({
			"doctype": "Section",
			"section_name": "B Test",
			"school_class": class_6.name,
			"class_teacher": teacher_user.name,
			"is_active": 1
		}).insert()
		
		# Create student in section B
		student_b = frappe.get_doc({
			"doctype": "Student",
			"first_name": "Student",
			"last_name": "B",
			"gender": "Male",
			"admission_date": nowdate(),
			"school_class": class_6.name,
			"section": section_b.name,
			"academic_year": self.academic_year.name,
			"status": "Active",
			"guardians": [{
				"guardian": self.guardian.name,
				"relation": "Father",
				"is_primary": 1
			}]
		}).insert()
		
		# Set user to teacher2
		frappe.set_user(teacher_user.name)
		
		# Try to mark attendance for section A (not their class) - should fail
		with self.assertRaises(frappe.PermissionError):
			bulk_mark_attendance([{
				"student": self.student.name,
				"section": self.section_a.name,
				"date": nowdate(),
				"status": "Present"
			}])
		
		# Should be able to mark for their own section
		result = bulk_mark_attendance([{
			"student": student_b.name,
			"section": section_b.name,
			"date": nowdate(),
			"status": "Present"
		}])
		self.assertEqual(result["marked_count"], 1)
		
		frappe.set_user("Administrator")
	
	def test_attendance_parent_isolation(self):
		"""Test that parents can only view their children's attendance"""
		from school.api.attendance import get_attendance_stats
		
		# Create parent user linked to guardian
		parent_user = frappe.get_doc({
			"doctype": "User",
			"email": "parent@test.com",
			"first_name": "Parent",
			"last_name": "User",
			"roles": [{"role": "Parent"}],
			"send_welcome_email": 0
		}).insert()
		
		# Link guardian to parent user
		self.guardian.user = parent_user.name
		self.guardian.save()
		
		frappe.set_user(parent_user.name)
		
		# Parent should be able to see their child's attendance
		stats = get_attendance_stats(student=self.student.name)
		self.assertIsNotNone(stats)
		
		# Create another student not linked to this parent
		guardian2 = frappe.get_doc({
			"doctype": "Guardian",
			"first_name": "Other",
			"last_name": "Parent",
			"phone": "9876543230",
			"relation": "Father"
		}).insert()
		
		student2 = frappe.get_doc({
			"doctype": "Student",
			"first_name": "Other",
			"last_name": "Student",
			"gender": "Male",
			"admission_date": nowdate(),
			"school_class": self.class_5.name,
			"section": self.section_a.name,
			"academic_year": self.academic_year.name,
			"status": "Active",
			"guardians": [{
				"guardian": guardian2.name,
				"relation": "Father",
				"is_primary": 1
			}]
		}).insert()
		
		# Parent should NOT be able to see other student's attendance
		with self.assertRaises(frappe.PermissionError):
			get_attendance_stats(student=student2.name)
		
		frappe.set_user("Administrator")


class TestStudentPromotion(FrappeTestCase):
	"""Integration tests for Student Promotion"""
	
	def setUp(self):
		frappe.set_user("Administrator")
		
		# Clean up any existing Academic Year with this year_name
		existing = frappe.get_all("Academic Year", filters={"year_name": "2026-27 Test"}, fields=["name"])
		for ay in existing:
			frappe.delete_doc("Academic Year", ay.name, force=True, ignore_permissions=True)
		frappe.db.commit()
		
		self.academic_year = frappe.get_doc({
			"doctype": "Academic Year",
			"year_name": "2026-27 Test",
			"year_start_date": "2026-04-01",
			"year_end_date": "2027-03-31",
			"is_current": 1
		}).insert()
		
		# Update School Settings to use this academic year
		settings = frappe.get_single("School Settings")
		settings.current_academic_year = self.academic_year.name
		settings.save()
		
		self.target_year = frappe.get_doc({
			"doctype": "Academic Year",
			"year_name": "2027-28 Test",
			"year_start_date": "2027-04-01",
			"year_end_date": "2028-03-31"
		}).insert()
		
		self.class_5 = frappe.get_doc({
			"doctype": "School Class",
			"class_name": "Class 5 Test",
			"grade_level": 5,
			"is_active": 1
		}).insert()
		
		self.class_6 = frappe.get_doc({
			"doctype": "School Class",
			"class_name": "Class 6 Test",
			"grade_level": 6,
			"is_active": 1
		}).insert()
		
		self.section_a = frappe.get_doc({
			"doctype": "Section",
			"section_name": "A Test",
			"school_class": self.class_5.name,
			"is_active": 1
		}).insert()
		
		self.section_b = frappe.get_doc({
			"doctype": "Section",
			"section_name": "B Test",
			"school_class": self.class_6.name,
			"is_active": 1
		}).insert()
		
		self.guardian = frappe.get_doc({
			"doctype": "Guardian",
			"first_name": "Robert",
			"last_name": "Doe",
			"phone": "+91-9876543210",
			"relation": "Father"
		}).insert()
		
		# Create multiple students
		self.students = []
		for i in range(3):
			student = frappe.get_doc({
				"doctype": "Student",
				"first_name": f"Student{i}",
				"last_name": "Promo",
				"gender": "Male",
				"admission_date": nowdate(),
				"school_class": self.class_5.name,
				"section": self.section_a.name,
				"academic_year": self.current_year.name,
				"status": "Active",
				"roll_no": str(i+1),
				"guardians": [{
					"guardian": self.guardian.name,
					"relation": "Father",
					"is_primary": 1
				}]
			}).insert()
			self.students.append(student)
	
	def tearDown(self):
		# Clean up test data - cancel submitted docs first
		for doctype in ["Student Attendance", "Enrolment"]:
			for doc in frappe.get_all(doctype, filters={"docstatus": 1}, fields=["name"]):
				try:
					frappe.get_doc(doctype, doc.name).cancel()
				except:
					pass
		
		# Delete all test data - use appropriate filter field for each doctype
		filters_map = {
			"Student Attendance": {"student": ["like", "%Test%"]},
			"Enrolment": {"student": ["like", "%Test%"]},
			"Student": {"first_name": ["like", "%Test%"]},
			"Guardian": {"first_name": ["like", "%Test%"]},
			"Section": {"section_name": ["like", "%Test%"]},
			"School Class": {"class_name": ["like", "%Test%"]},
			"Academic Year": {"year_name": ["like", "%Test%"]},
		}
		for doctype, filters in filters_map.items():
			for doc in frappe.get_all(doctype, filters=filters, fields=["name"]):
				try:
					frappe.delete_doc(doctype, doc.name, force=1, ignore_permissions=True)
				except:
					pass
	
	def test_promotion_preview(self):
		"""Test promotion preview shows eligible students"""
		from school.api.students import get_promotion_preview
		
		preview = get_promotion_preview(
			current_academic_year=self.current_year.name,
			target_academic_year=self.target_year.name,
			source_class=self.class_5.name,
			source_section=self.section_a.name,
			target_class=self.class_6.name,
			target_section=self.section_b.name
		)
		
		self.assertEqual(preview["total_count"], 3)
		self.assertEqual(preview["eligible_count"], 3)
		self.assertEqual(preview["already_enrolled_count"], 0)
		self.assertEqual(len(preview["students"]), 3)
	
	def test_promotion_validation(self):
		"""Test promotion validation catches errors"""
		from school.api.students import validate_promotion
		
		# Valid promotion
		result = validate_promotion(
			current_academic_year=self.current_year.name,
			target_academic_year=self.target_year.name,
			source_class=self.class_5.name,
			source_section=self.section_a.name,
			target_class=self.class_6.name,
			target_section=self.section_b.name
		)
		self.assertTrue(result["valid"])
		
		# Invalid: target class lower grade
		result = validate_promotion(
			current_academic_year=self.current_year.name,
			target_academic_year=self.target_year.name,
			source_class=self.class_6.name,
			source_section=self.section_b.name,
			target_class=self.class_5.name,
			target_section=self.section_a.name
		)
		self.assertFalse(result["valid"])
		self.assertIn("Target class must be a higher grade level", result["errors"])
	
	def test_student_promotion(self):
		"""Test promoting students"""
		from school.api.students import promote_students, get_promotion_preview
		
		# Get preview
		preview = get_promotion_preview(
			current_academic_year=self.current_year.name,
			target_academic_year=self.target_year.name,
			source_class=self.class_5.name,
			source_section=self.section_a.name,
			target_class=self.class_6.name,
			target_section=self.section_b.name
		)
		
		# Promote all students
		promotions = []
		for student in preview["students"]:
			promotions.append({
				"student": student["name"],
				"to_class": self.class_6.name,
				"to_section": self.section_b.name,
				"academic_year": self.target_year.name,
				"outcome": "Promoted"
			})
		
		result = promote_students(promotions)
		self.assertEqual(result["promoted"], 3)
		
		# Verify students updated
		for student in self.students:
			student.reload()
			self.assertEqual(student.school_class, self.class_6.name)
			self.assertEqual(student.section, self.section_b.name)
			self.assertEqual(student.academic_year, self.target_year.name)
		
		# Verify new enrolments created
		for student in self.students:
			enrolments = frappe.get_all("Enrolment", filters={
				"student": student.name,
				"academic_year": self.target_year.name
			})
			self.assertEqual(len(enrolments), 1)
			self.assertEqual(enrolments[0].outcome, "Promoted")
	
	def test_repeated_promotion_prevention(self):
		"""Test that repeated promotion requests are handled"""
		from school.api.students import promote_students
		
		promotions = [{
			"student": self.students[0].name,
			"to_class": self.class_6.name,
			"to_section": self.section_b.name,
			"academic_year": self.target_year.name,
			"outcome": "Promoted"
		}]
		
		# First promotion
		result = promote_students(promotions)
		self.assertEqual(result["promoted"], 1)
		
		# Second promotion for same student/year - should fail due to duplicate enrolment check
		with self.assertRaises(frappe.ValidationError):
			promote_students(promotions)


class TestStudentImport(FrappeTestCase):
	"""Integration tests for Student Bulk Import"""
	
	def setUp(self):
		frappe.set_user("Administrator")
		
		# Clean up any existing Academic Year with this year_name
		existing = frappe.get_all("Academic Year", filters={"year_name": "2026-27 Test"}, fields=["name"])
		for ay in existing:
			frappe.delete_doc("Academic Year", ay.name, force=True, ignore_permissions=True)
		frappe.db.commit()
		
		self.academic_year = frappe.get_doc({
			"doctype": "Academic Year",
			"year_name": "2026-27 Test",
			"year_start_date": "2026-04-01",
			"year_end_date": "2027-03-31",
			"is_current": 1
		}).insert()
		
		# Update School Settings to use this academic year
		settings = frappe.get_single("School Settings")
		settings.current_academic_year = self.academic_year.name
		settings.save()
		
		self.class_5 = frappe.get_doc({
			"doctype": "School Class",
			"class_name": "Class 5 Test",
			"grade_level": 5,
			"is_active": 1
		}).insert()
		
		self.section_a = frappe.get_doc({
			"doctype": "Section",
			"section_name": "A Test",
			"school_class": self.class_5.name,
			"is_active": 1
		}).insert()
	
	def tearDown(self):
		# Clean up test data - cancel submitted docs first
		for doctype in ["Student Attendance", "Enrolment"]:
			for doc in frappe.get_all(doctype, filters={"docstatus": 1}, fields=["name"]):
				try:
					frappe.get_doc(doctype, doc.name).cancel()
				except:
					pass
		
		# Delete all test data - use appropriate filter field for each doctype
		filters_map = {
			"Student Attendance": {"student": ["like", "%Test%"]},
			"Enrolment": {"student": ["like", "%Test%"]},
			"Student": {"first_name": ["like", "%Test%"]},
			"Guardian": {"first_name": ["like", "%Test%"]},
			"Section": {"section_name": ["like", "%Test%"]},
			"School Class": {"class_name": ["like", "%Test%"]},
			"Academic Year": {"year_name": ["like", "%Test%"]},
			"Student Import Job": {"file_name": ["like", "%Test%"]},
		}
		for doctype, filters in filters_map.items():
			for doc in frappe.get_all(doctype, filters=filters, fields=["name"]):
				try:
					frappe.delete_doc(doctype, doc.name, force=1, ignore_permissions=True)
				except:
					pass
	
	def test_import_students_csv(self):
		"""Test importing students from CSV"""
		import base64
		from school.api.students import import_students
		
		csv_content = """first_name,last_name,gender,date_of_birth,admission_date,school_class,section,guardian_1_first_name,guardian_1_last_name,guardian_1_phone,guardian_1_relation,guardian_1_is_primary
Import1,Student,Male,2015-01-01,2026-04-01,Class 5 Test,A Test,Guard1,Parent1,9876543210,Father,1
Import2,Student,Female,2015-02-01,2026-04-01,Class 5 Test,A Test,Guard2,Parent2,9876543211,Mother,1"""
		
		file_content = base64.b64encode(csv_content.encode()).decode()
		
		result = import_students(file_content=file_content, file_type="csv")
		
		self.assertTrue(result["success"])
		self.assertEqual(result["imported"], 2)
		self.assertEqual(len(result["errors"]), 0)
		
		# Verify students created
		students = frappe.get_all("Student", filters={"first_name": ["like", "Import%"]})
		self.assertEqual(len(students), 2)
	
	def test_import_duplicate_detection(self):
		"""Test that duplicate admission numbers are detected during import"""
		import base64
		from school.api.students import import_students, preview_import_students
		
		csv_content = """first_name,last_name,gender,date_of_birth,admission_date,school_class,section,guardian_1_first_name,guardian_1_last_name,guardian_1_phone,guardian_1_relation,guardian_1_is_primary
Import1,Student,Male,2015-01-01,2026-04-01,Class 5 Test,A Test,Guard1,Parent1,9876543210,Father,1
Import2,Student,Female,2015-02-01,2026-04-01,Class 5 Test,A Test,Guard2,Parent2,9876543211,Mother,1"""
		
		file_content = base64.b64encode(csv_content.encode()).decode()
		
		# First import
		import_students(file_content=file_content, file_type="csv")
		
		# Second import - should detect duplicates
		result = import_students(file_content=file_content, file_type="csv")
		
		# Should fail or skip duplicates
		self.assertFalse(result["success"])
		self.assertGreater(len(result["errors"]), 0)
	
	def test_import_preview_validation(self):
		"""Test import preview validates required fields"""
		import base64
		from school.api.students import preview_import_students
		
		# Missing required fields
		csv_content = """first_name,last_name,gender,admission_date,school_class,guardian_1_first_name,guardian_1_phone
Import1,Student,Male,2026-04-01,Class 5 Test,Guard1,9876543210
,Student,Female,2026-04-01,Class 5 Test,Guard2,9876543211"""
		
		file_content = base64.b64encode(csv_content.encode()).decode()
		
		result = preview_import_students(file_content=file_content, file_type="csv")
		
		self.assertEqual(len(result["preview"]), 2)
		self.assertTrue(result["preview"][0]["valid"])
		self.assertFalse(result["preview"][1]["valid"])
		self.assertIn("First name is required", result["preview"][1]["error"])
	
	def test_background_import_job(self):
		"""Test background import job creation"""
		import base64
		from school.api.students import import_students
		
		csv_content = """first_name,last_name,gender,date_of_birth,admission_date,school_class,section,guardian_1_first_name,guardian_1_last_name,guardian_1_phone,guardian_1_relation,guardian_1_is_primary
Import1,Student,Male,2015-01-01,2026-04-01,Class 5 Test,A Test,Guard1,Parent1,9876543210,Father,1"""
		
		file_content = base64.b64encode(csv_content.encode()).decode()
		
		result = import_students(file_content=file_content, file_type="csv", background=True)
		
		self.assertTrue(result["success"])
		self.assertIn("job_id", result)
		
		job = frappe.get_doc("Student Import Job", result["job_id"])
		self.assertEqual(job.status, "Queued")


class TestAcademicConfiguration(FrappeTestCase):
	"""Integration tests for Academic Configuration"""
	
	def setUp(self):
		frappe.set_user("Administrator")
	
	def tearDown(self):
		# Clean up test data - cancel submitted docs first
		for doctype in ["Student Attendance", "Enrolment"]:
			for doc in frappe.get_all(doctype, filters={"docstatus": 1}, fields=["name"]):
				try:
					frappe.get_doc(doctype, doc.name).cancel()
				except Exception as e:
					print(f"Error cancelling {doctype} {doc.name}: {e}")
		
		# Delete all test data - use appropriate filter field for each doctype
		filters_map = {
			"Student Attendance": {"student": ["like", "%Test%"]},
			"Enrolment": {"student": ["like", "%Test%"]},
			"Academic Year": {"year_name": ["like", "%Test%"]},
			"School Class": {"class_name": ["like", "%Test%"]},
			"Section": {"section_name": ["like", "%Test%"]},
		}
		for doctype, filters in filters_map.items():
			docs = frappe.get_all(doctype, filters=filters, fields=["name", "year_name"] if doctype == "Academic Year" else ["name"])
			print(f"tearDown [{self._testMethodName}]: Found {len(docs)} {doctype} records to delete")
			for doc in docs:
				yn = doc.get('year_name', '') if doctype == "Academic Year" else ''
				print(f"  {doctype}: name={doc.name}, year_name={yn}")
				try:
					frappe.delete_doc(doctype, doc.name, force=1, ignore_permissions=True)
					print(f"  Deleted {doctype} {doc.name}")
				except Exception as e:
					print(f"  Error deleting {doctype} {doc.name}: {e}")
		
		# Commit deletions to persist across test transactions
		frappe.db.commit()
		
		# Commit deletions to persist across test transactions
		frappe.db.commit()
	
	def test_academic_year_overlap_validation(self):
		"""Test that overlapping academic years are prevented"""
		from school.api.academic import validate_academic_year_overlap
		
		# Create first academic year
		year1 = frappe.get_doc({
			"doctype": "Academic Year",
			"year_name": "2026-27 Test",
			"year_start_date": "2026-04-01",
			"year_end_date": "2027-03-31",
			"is_current": 1
		}).insert()
		
		# Try to create overlapping year
		result = validate_academic_year_overlap(
			year_name="2027-28 Test",
			start_date="2027-01-01",
			end_date="2028-03-31",
			exclude_name=None
		)
		
		self.assertFalse(result["valid"])
		self.assertEqual(len(result["overlapping"]), 1)
		self.assertEqual(result["overlapping"][0].year_name, "2026-27 Test")
	
	def test_current_year_setting(self):
		"""Test setting current academic year"""
		from school.api.academic import set_current_year, get_current_academic_year
		
		year1 = frappe.get_doc({
			"doctype": "Academic Year",
			"year_name": "2026-27 Test",
			"year_start_date": "2026-04-01",
			"year_end_date": "2027-03-31",
			"is_current": 1
		}).insert()
		
		year2 = frappe.get_doc({
			"doctype": "Academic Year",
			"year_name": "2027-28 Test",
			"year_start_date": "2027-04-01",
			"year_end_date": "2028-03-31"
		}).insert()
		
		# Set year2 as current
		set_current_year(year=year2.name)
		
		current = get_current_academic_year()
		self.assertEqual(current["year"].year_name, "2027-28 Test")
		self.assertTrue(current["year"].is_current)
		
		# Year1 should no longer be current
		year1.reload()
		self.assertFalse(year1.is_current)
	
	def test_class_section_validation(self):
		"""Test class and section validation"""
		class_5 = frappe.get_doc({
			"doctype": "School Class",
			"class_name": "Class 5 Test",
			"grade_level": 5,
			"is_active": 1
		}).insert()
		
		section_a = frappe.get_doc({
			"doctype": "Section",
			"section_name": "A Test",
			"school_class": class_5.name,
			"is_active": 1
		}).insert()
		
		# Duplicate section in same class should fail
		with self.assertRaises(frappe.ValidationError):
			frappe.get_doc({
				"doctype": "Section",
				"section_name": "A Test",
				"school_class": class_5.name,
				"is_active": 1
			}).insert()
		
		# Section in wrong class should fail
		class_6 = frappe.get_doc({
			"doctype": "School Class",
			"class_name": "Class 6 Test",
			"grade_level": 6,
			"is_active": 1
		}).insert()
		
		with self.assertRaises(frappe.ValidationError):
			frappe.get_doc({
				"doctype": "Section",
				"section_name": "B Test",
				"school_class": class_5.name,
				"is_active": 1
			}).insert()


if __name__ == "__main__":
	pytest.main([__file__, "-v"])