frappe.query_reports["Monthly Attendance Register"] = {
	filters: [
		{ fieldname: "month", label: __("Month"), fieldtype: "Select", options: "1\n2\n3\n4\n5\n6\n7\n8\n9\n10\n11\n12", default: String(Number(frappe.datetime.get_today().slice(5, 7))), reqd: 1 },
		{ fieldname: "year", label: __("Year"), fieldtype: "Int", default: Number(frappe.datetime.get_today().slice(0, 4)), reqd: 1 },
		{ fieldname: "academic_year", label: __("Academic Year"), fieldtype: "Link", options: "Academic Year" },
		{ fieldname: "school_class", label: __("School Class"), fieldtype: "Link", options: "School Class" },
		{ fieldname: "section", label: __("Section"), fieldtype: "Link", options: "Section" },
		{ fieldname: "student", label: __("Student"), fieldtype: "Link", options: "Student" },
	],
};
