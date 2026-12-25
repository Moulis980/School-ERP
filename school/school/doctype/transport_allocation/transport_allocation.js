frappe.ui.form.on("Transport Allocation", {
    async bus_route(frm) {
        await frm.set_value("stop_name", "");
        if (!frm.doc.bus_route) return;
        const route = await frappe.db.get_doc("School Bus Route", frm.doc.bus_route);
        if (route.name === frm.doc.bus_route) {
            frappe.prompt([{fieldtype:"Select",fieldname:"stop",label:__("Stop"),reqd:1,
                options:route.stops.map(row => row.stop_name).join("\n")}],
                values => frm.set_value("stop_name", values.stop), __("Choose a stop"));
        }
    },
    setup(frm) {
        frm.set_query("fee_structure", () => ({filters:{custom_school_service:"Transport",docstatus:1}}));
    },
    refresh(frm) {
        if (frm.doc.docstatus !== 1 || !frm.doc.fee_structure || !frappe.model.can_create("Student Fee")) return;
        frm.add_custom_button(__("Prepare fee drafts"), () => frappe.call({
            method: "school.api.fees.generate_fees", freeze:true, args:{structure:frm.doc.fee_structure,student:frm.doc.student},
            callback({message}) { frappe.msgprint(__("Created {0} drafts. Skipped {1} existing fees.",[message.created,message.skipped])); }
        }));
    }
});
