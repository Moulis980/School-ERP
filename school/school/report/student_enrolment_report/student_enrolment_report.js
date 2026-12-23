frappe.query_reports["Student Enrolment Report"] = {
	filters: [
		{ fieldname: "academic_year", label: __("Academic Year"), fieldtype: "Link", options: "Academic Year" },
		{ fieldname: "school_class", label: __("School Class"), fieldtype: "Link", options: "School Class" },
		{ fieldname: "section", label: __("Section"), fieldtype: "Link", options: "Section" },
		{ fieldname: "student", label: __("Student"), fieldtype: "Link", options: "Student" },
	],
};
