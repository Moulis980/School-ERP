frappe.ui.form.on("Hostel Allocation", {
    setup(frm) {
        frm.set_query("fee_structure", () => ({filters:{custom_school_service:"Hostel",docstatus:1}}));
    },
    refresh(frm) {
        if (frm.doc.docstatus !== 1 || !frm.doc.fee_structure || !frappe.model.can_create("Student Fee")) return;
        frm.add_custom_button(__("Prepare fee drafts"), () => frappe.call({
            method: "school.api.fees.generate_fees", freeze:true, args:{structure:frm.doc.fee_structure,student:frm.doc.student},
            callback({message}) { frappe.msgprint(__("Created {0} drafts. Skipped {1} existing fees.",[message.created,message.skipped])); }
        }));
    }
});
