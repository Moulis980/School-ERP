frappe.ui.form.on("Uniform Request", {
    setup(frm) {
        frm.set_query("item_code", () => ({ filters: {custom_school_uniform: 1, disabled: 0, has_variants: 0} }));
    },
    refresh(frm) {
        if (frm.is_new() || frm.is_dirty() || frm.doc.decision !== "Accepted" || !frappe.model.can_create("Sales Order")) return;
        frm.add_custom_button(__("Prepare sales order"), async () => {
            const {message} = await frappe.call("school.api.campus.order_customer", {request: frm.doc.name});
            if (!message) return frappe.msgprint(__("Link a customer to this student first."));
            frappe.new_doc("Sales Order", {customer: message, custom_uniform_request: frm.doc.name}, doc => {
                const row = frappe.model.add_child(doc, "Sales Order Item", "items");
                row.item_code = frm.doc.item_code;
                row.qty = frm.doc.quantity;
            });
        });
    }
});
