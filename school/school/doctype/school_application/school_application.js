frappe.ui.form.on("School Application", {
    refresh(frm) {
        if (frm.is_new() || frm.is_dirty() || frm.doc.student || frm.doc.decision !== "Accepted" || !frappe.model.can_create("Student")) return;
        frm.add_custom_button(__("Enrol student"), () => {
            const [first_name, ...family] = frm.doc.applicant_name.trim().split(/\s+/);
            frappe.new_doc("Student", {first_name, last_name: family.join(" "), date_of_birth: frm.doc.date_of_birth, custom_school_application: frm.doc.name});
        });
    }
});
