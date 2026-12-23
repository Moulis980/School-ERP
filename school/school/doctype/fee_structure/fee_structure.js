frappe.ui.form.on("Fee Structure", {
    refresh(frm) {
        if (frm.doc.docstatus !== 1 || !frappe.model.can_create("Student Fee")) return;
        frm.add_custom_button(__("Generate fee drafts"), () => {
            frappe.prompt([
                {fieldname: "student", fieldtype: "Link", options: "Student", label: __("Student"),
                    description: __("Leave blank for all accessible active students in this class and year."),
                    get_query: () => ({filters: {school_class: frm.doc.school_class, academic_year: frm.doc.academic_year, status: "Active"}})},
                {fieldname: "instalment_no", fieldtype: "Int", label: __("Instalment number"), default: 0,
                    description: __("Zero generates all instalments. Existing bills are skipped.")}
            ], values => frappe.call({
                method: "school.api.fees.generate_fees",
                args: {...values, structure: frm.doc.name}, freeze: true,
                callback({message}) {
                    frappe.msgprint(__("Created {0} drafts. Skipped {1} existing fees.", [message.created, message.skipped]));
                }
            }), __("Generate fee drafts"), __("Create drafts"));
        });
        frm.add_custom_button(__("View fees"), () => frappe.set_route("List", "Student Fee", {fee_structure: frm.doc.name}));
    }
});
