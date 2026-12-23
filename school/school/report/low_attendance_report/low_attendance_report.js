frappe.query_reports["Low Attendance Report"] = {
	filters: [
		{ fieldname: "from_date", label: __("From Date"), fieldtype: "Date", default: frappe.datetime.get_today().slice(0, 8) + "01", reqd: 1 },
		{ fieldname: "to_date", label: __("To Date"), fieldtype: "Date", default: frappe.datetime.get_today(), reqd: 1 },
		{ fieldname: "academic_year", label: __("Academic Year"), fieldtype: "Link", options: "Academic Year" },
		{ fieldname: "school_class", label: __("School Class"), fieldtype: "Link", options: "School Class" },
		{ fieldname: "section", label: __("Section"), fieldtype: "Link", options: "Section" },
		{ fieldname: "student", label: __("Student"), fieldtype: "Link", options: "Student" },
		{ fieldname: "attendance_percentage_threshold", label: __("Attendance Threshold (%)"), fieldtype: "Float", default: 75 },
	],
};
