frappe.ui.form.on("Fee Head", {
    setup(frm) {
        frm.set_query("income_account", () => ({filters: {company: frm.doc.company, root_type: "Income", is_group: 0}}));
        frm.set_query("cost_center", () => ({filters: {company: frm.doc.company, is_group: 0}}));
        frm.set_query("item", () => ({filters: {disabled: 0, is_sales_item: 1, is_stock_item: 0}}));
    }
});
