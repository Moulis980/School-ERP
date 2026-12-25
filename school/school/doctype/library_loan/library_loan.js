frappe.ui.form.on("Library Loan", {
    setup(frm) {
        frm.set_query("library_copy", () => ({filters: {status: "Available"}}));
    },
    refresh(frm) {
        if (frm.doc.docstatus !== 1 || frm.doc.status !== "Issued" || !frm.perm[0]?.write) return;
        for (const [label, value] of [["Return copy","Returned"],["Report loss","Lost"],["Renew loan","Issued"]]) {
            frm.add_custom_button(__(label), () => frappe.confirm(__(label) + "?", async () => {
                await frm.set_value({status:value, renew:Number(value === "Issued")});
                await frm.save("Update");
            }));
        }
    }
});
