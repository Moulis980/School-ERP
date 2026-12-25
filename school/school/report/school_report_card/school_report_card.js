frappe.query_reports["School Report Card"] = {
    filters: [
        {fieldname:"student", label:__("Student"), fieldtype:"Link", options:"Student", reqd:1},
        {fieldname:"from_date", label:__("From date"), fieldtype:"Date", reqd:1},
        {fieldname:"to_date", label:__("To date"), fieldtype:"Date", reqd:1}
    ]
};
