frappe.query_reports["Outstanding Fee Report"] = {
	filters: [
		{fieldname:"company", label:__("Company"), fieldtype:"Link", options:"Company", reqd:1, default:frappe.defaults.get_user_default("Company")},
		{fieldname:"academic_year", label:__("Academic Year"), fieldtype:"Link", options:"Academic Year"},
		{fieldname:"school_class", label:__("School Class"), fieldtype:"Link", options:"School Class"},
		{fieldname:"student", label:__("Student"), fieldtype:"Link", options:"Student"},
		{fieldname:"fee_head", label:__("Fee Head"), fieldtype:"Link", options:"Fee Head"},
		{fieldname:"view", label:__("View"), fieldtype:"Select", options:"Outstanding\nAll", default:"Outstanding"}
	]
};
