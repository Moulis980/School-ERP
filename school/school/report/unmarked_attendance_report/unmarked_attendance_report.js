frappe.query_reports["Unmarked Attendance Report"] = {
	filters: [
		{ fieldname: "from_date", label: __("From Date"), fieldtype: "Date", default: frappe.datetime.get_today(), reqd: 1 },
		{ fieldname: "to_date", label: __("To Date"), fieldtype: "Date", default: frappe.datetime.get_today(), reqd: 1 },
		{ fieldname: "academic_year", label: __("Academic Year"), fieldtype: "Link", options: "Academic Year" },
		{ fieldname: "school_class", label: __("School Class"), fieldtype: "Link", options: "School Class" },
		{ fieldname: "section", label: __("Section"), fieldtype: "Link", options: "Section" },
	],
};
