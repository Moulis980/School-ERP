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
	}
]