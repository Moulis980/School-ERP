fixtures = [
	{
		"dt": "Role",
		"filters": [
			["name", "in", [
				"School Administrator",
				"Principal",
				"Teacher",
				"Accountant",
				"Librarian",
				"Transport Manager",
				"Hostel Warden",
				"Store Manager",
				"Parent",
				"Driver",
				"Asset Manager"
			]]
		]
	},
	{
		"dt": "Custom Field",
		"filters": [
			["name", "in", [
				"Customer-student",
				"Student-customer"
			]]
		]
	},
	{
		"dt": "Workflow",
		"filters": [
			["name", "in", [
				"Student Approval",
				"Fee Collection Approval"
			]]
		]
	},
	{
		"dt": "Workflow State",
		"filters": [
			["name", "in", [
				"Pending Approval",
				"Approved",
				"Rejected"
			]]
		]
	},
	{
		"dt": "Workflow Action Master",
		"filters": [
			["name", "in", [
				"Approve",
				"Reject"
			]]
		]
	},
	{
		"dt": "Property Setter",
		"filters": [
			["name", "in", [
				"Student-admission_no-options",
				"Student-admission_date-default"
			]]
		]
	},
	{
		"dt": "Workspace",
		"filters": [
			["name", "=", "School ERP"]
		]
	},
	{
		"dt": "Number Card",
		"filters": [
			["name", "in", [
				"Total Active Students",
				"Total Active Classes",
				"Total Active Sections",
				"New Admissions This Month",
				"Students Present Today",
				"Students Absent Today",
				"Students On Leave Today",
				"Today's Attendance Percentage"
			]]
		]
	},
	{
		"dt": "Dashboard Chart",
		"filters": [
			["name", "in", [
				"Class-wise Student Distribution",
				"Gender-wise Student Distribution",
				"Daily Attendance Trend",
				"Today's Attendance Status Distribution",
				"Monthly Admission Trend"
			]]
		]
	},
	{
		"dt": "Dashboard",
		"filters": [
			["name", "=", "School ERP"]
		]
	},
	{
		"dt": "Report",
		"filters": [
			["name", "in", [
				"Student Enrolment Report",
				"Daily Attendance Report",
				"Monthly Attendance Register",
				"Student Attendance Summary",
				"Low Attendance Report",
				"Unmarked Attendance Report"
			]]
		]
	}
]