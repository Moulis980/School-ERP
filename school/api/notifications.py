import frappe
from frappe import _
from frappe.utils import nowdate, getdate, formatdate


@frappe.whitelist()
def send_absent_notification(student: str, guardian_user: str, date: str):
	"""Send absent notification to guardian"""
	student_doc = frappe.get_doc("Student", student)
	date_formatted = formatdate(date)
	
	frappe.sendmail(
		recipients=[guardian_user],
		subject=_("Absent Notification: {0} ({1})").format(student_doc.student_name, student_doc.admission_no),
		message=_("""
			Dear Guardian,
			
			Your ward <strong>{student_name}</strong> (Admission No: {admission_no}) was marked absent on <strong>{date}</strong>.
			
			Please contact the school if this is an error or if you need to submit a leave application.
			
			Regards,
			{school_name}
		""").format(
			student_name=student_doc.student_name,
			admission_no=student_doc.admission_no,
			date=date_formatted,
			school_name=frappe.get_single("School Settings").school_name
		)
	)


@frappe.whitelist()
def send_fee_reminder(student: str, student_name: str, guardian_user: str, due_date: str, amount: float):
	"""Send fee reminder to guardian"""
	settings = frappe.get_single("School Settings")
	due_formatted = formatdate(due_date)
	
	frappe.sendmail(
		recipients=[guardian_user],
		subject=_("Fee Reminder: {0} - Due {1}").format(student_name, due_formatted),
		message=_("""
			Dear Guardian,
			
			This is a reminder that the fee payment for <strong>{student_name}</strong> is due on <strong>{due_date}</strong>.
			
			<strong>Amount Due: {currency} {amount:,.2f}</strong>
			
			Please make the payment at your earliest convenience to avoid late fees.
			
			Regards,
			{school_name}
		""").format(
			student_name=student_name,
			due_date=due_formatted,
			currency=settings.default_currency,
			amount=amount,
			school_name=settings.school_name
		)
	)


@frappe.whitelist()
def send_document_expiry_alert(driver_user: str, vehicle: str, document_type: str, expiry_date: str):
	"""Send document expiry alert to driver"""
	expiry_formatted = formatdate(expiry_date)
	
	frappe.sendmail(
		recipients=[driver_user],
		subject=_("Document Expiry Alert: {0}").format(document_type),
		message=_("""
			Dear Driver,
			
			The <strong>{document_type}</strong> for vehicle <strong>{vehicle}</strong> expires on <strong>{expiry_date}</strong>.
			
			Please renew the document before the expiry date to avoid compliance issues.
			
			Regards,
			Transport Department
		""").format(
			document_type=document_type,
			vehicle=vehicle,
			expiry_date=expiry_formatted
		)
	)


@frappe.whitelist()
def send_library_overdue_notice(student: str, guardian_user: str, book: str, days_overdue: int, fine_amount: float):
	"""Send library overdue notice to guardian"""
	settings = frappe.get_single("School Settings")
	
	frappe.sendmail(
		recipients=[guardian_user],
		subject=_("Library Book Overdue: {0}").format(book),
		message=_("""
			Dear Guardian,
			
			The book <strong>{book}</strong> issued to your ward is overdue by <strong>{days_overdue} days</strong>.
			
			<strong>Fine Amount: {currency} {fine:,.2f}</strong>
			
			Please return the book at the earliest to avoid further fines.
			
			Regards,
			Library Department
		""").format(
			book=book,
			days_overdue=days_overdue,
			currency=settings.default_currency,
			fine=fine_amount
		)
	)


@frappe.whitelist()
def send_low_stock_alert(user: str, item_code: str, qty: float, warehouse: str):
	"""Send low stock alert to store manager"""
	frappe.sendmail(
		recipients=[user],
		subject=_("Low Stock Alert: {0}").format(item_code),
		message=_("""
			Dear Store Manager,
			
			The item <strong>{item_code}</strong> in warehouse <strong>{warehouse}</strong> has reached low stock level.
			
			<strong>Current Quantity: {qty}</strong>
			
			Please initiate reorder process.
			
			Regards,
			Inventory System
		""").format(
			item_code=item_code,
			warehouse=warehouse,
			qty=qty
		)
	)


@frappe.whitelist()
def send_warranty_expiry_alert(user: str, asset: str, asset_name: str, expiry_date: str):
	"""Send warranty expiry alert to asset manager"""
	expiry_formatted = formatdate(expiry_date)
	
	frappe.sendmail(
		recipients=[user],
		subject=_("Warranty Expiry Alert: {0}").format(asset_name),
		message=_("""
			Dear Asset Manager,
			
			The warranty for asset <strong>{asset_name}</strong> ({asset}) expires on <strong>{expiry_date}</strong>.
			
			Please plan for renewal or replacement.
			
			Regards,
			Asset Management System
		""").format(
			asset=asset,
			asset_name=asset_name,
			expiry_date=expiry_formatted
		)
	)


@frappe.whitelist()
def send_unmarked_attendance_reminder(teacher_user: str, section: str, section_name: str, class_name: str, date: str):
	"""Send unmarked attendance reminder to class teacher"""
	date_formatted = formatdate(date)
	
	frappe.sendmail(
		recipients=[teacher_user],
		subject=_("Attendance Not Marked: {0} - {1}").format(class_name, section_name),
		message=_("""
			Dear Teacher,
			
			Attendance for <strong>{class_name} - {section_name}</strong> has not been marked for <strong>{date}</strong>.
			
			Please mark attendance at the earliest.
			
			Regards,
			School Administration
		""").format(
			class_name=class_name,
			section_name=section_name,
			date=date_formatted
		)
	)


@frappe.whitelist()
def send_overdue_outpass_alert(user: str, outpass: str, student: str, expected_return: str):
	"""Send overdue outpass alert"""
	student_doc = frappe.get_doc("Student", student)
	
	frappe.sendmail(
		recipients=[user],
		subject=_("Overdue Outpass: {0}").format(student_doc.student_name),
		message=_("""
			Dear Recipient,
			
			The outpass <strong>{outpass}</strong> for student <strong>{student_name}</strong> (Admission No: {admission_no}) is overdue.
			
			Expected Return: {expected_return}
			
			Please take necessary action.
			
			Regards,
			Hostel Administration
		""").format(
			outpass=outpass,
			student_name=student_doc.student_name,
			admission_no=student_doc.admission_no,
			expected_return=expected_return
		)
	)


@frappe.whitelist()
def send_weekly_report(recipients: list, week_start: str, week_end: str, fee_report: list, attendance_report: list, new_admissions: list):
	"""Send weekly report to administrators"""
	settings = frappe.get_single("School Settings")
	week_start_formatted = formatdate(week_start)
	week_end_formatted = formatdate(week_end)
	
	total_collected = sum(r.total_collected for r in fee_report)
	
	frappe.sendmail(
		recipients=recipients,
		subject=_("Weekly Report: {0} to {1}").format(week_start_formatted, week_end_formatted),
		message=_("""
			Dear Administrator,
			
			<h3>Weekly Report: {week_start} to {week_end}</h3>
			
			<h4>Fee Collection</h4>
			<p>Total Collected: <strong>{currency} {total:,.2f}</strong></p>
			
			<h4>New Admissions</h4>
			<p>Count: <strong>{admissions_count}</strong></p>
			
			<h4>Attendance Summary</h4>
			<p>Classes with attendance marked: <strong>{attendance_count}</strong></p>
			
			Regards,
			{school_name}
		""").format(
			week_start=week_start_formatted,
			week_end=week_end_formatted,
			currency=settings.default_currency,
			total=total_collected,
			admissions_count=len(new_admissions),
			attendance_count=len(set(r.section for r in attendance_report)),
			school_name=settings.school_name
		)
	)