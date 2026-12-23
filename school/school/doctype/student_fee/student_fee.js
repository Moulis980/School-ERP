frappe.ui.form.on("Student Fee", {
    setup(frm) {
        for (const field of ["concession", "fee_adjustment"]) {
            frm.set_query(field, () => ({filters: {student: frm.doc.student, fee_structure: frm.doc.fee_structure,
                instalment_no: frm.doc.instalment_no, docstatus: 1}}));
        }
    },
    refresh(frm) {
        if (frm.doc.docstatus !== 1) return;
        frm.add_custom_button(__("Student account"), () => frappe.set_route("query-report", "Outstanding Fee Report",
            {company: frm.doc.company, student: frm.doc.student, view: "All"}));
        if (!frm.doc.sales_invoice) return;
        frm.add_custom_button(__("Open invoice"), () => frappe.set_route("Form", "Sales Invoice", frm.doc.sales_invoice));
        if (frappe.model.can_create("Payment Entry")) {
            frm.add_custom_button(__("Collect payment"), () => frappe.call({
                method: "erpnext.accounts.doctype.payment_entry.payment_entry.get_payment_entry",
                args: {dt: "Sales Invoice", dn: frm.doc.sales_invoice},
                freeze: true,
                callback({message}) {
                    if (!message) return;
                    const [payment] = frappe.model.sync(message);
                    frappe.set_route("Form", payment.doctype, payment.name);
                }
            }));
        }
    }
});
