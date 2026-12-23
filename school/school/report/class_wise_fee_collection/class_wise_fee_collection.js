frappe.query_reports["Class-wise Fee Collection"] = {
	filters: [
		{fieldname:"company", label:__("Company"), fieldtype:"Link", options:"Company", reqd:1, default:frappe.defaults.get_user_default("Company")},
		{fieldname:"from_date", label:__("From Date"), fieldtype:"Date", reqd:1, default:frappe.datetime.get_today().slice(0, 8) + "01"},
		{fieldname:"to_date", label:__("To Date"), fieldtype:"Date", reqd:1, default:frappe.datetime.get_today()},
		{fieldname:"academic_year", label:__("Academic Year"), fieldtype:"Link", options:"Academic Year"},
		{fieldname:"school_class", label:__("School Class"), fieldtype:"Link", options:"School Class"},
		{fieldname:"student", label:__("Student"), fieldtype:"Link", options:"Student"},
		{fieldname:"fee_head", label:__("Fee Head"), fieldtype:"Link", options:"Fee Head"}
	]
};
