frappe.ui.form.on("Stationery Supply", {
	setup(frm) {
		frm.set_query("item", () => ({
			filters: { is_stock_item: 1, disabled: 0, has_variants: 0, has_batch_no: 0, has_serial_no: 0 },
		}));
		frm.set_query("warehouse", () => ({ filters: { is_group: 0, disabled: 0 } }));
	},
	refresh(frm) {
		if (frm.is_new() || frm.is_dirty()) return;
		if (frm.doc.last_material_request && frappe.model.can_read("Material Request")) {
			frm.add_custom_button(__("Last purchase request"), () =>
				frappe.set_route("Form", "Material Request", frm.doc.last_material_request));
		}
		if (frm.doc.is_active && frm.doc.reorder_qty > 0 && frm.perm[0].write && frappe.model.can_create("Material Request")) {
			frm.add_custom_button(__("Reorder"), () => frappe.confirm(
				__("Prepare a draft purchase request for {0} units?", [frm.doc.reorder_qty]),
				async () => {
					const { message } = await frappe.call({
						method: "school.api.stationery.reorder_supply",
						args: { supply_name: frm.doc.name }, freeze: true,
					});
					await frm.reload_doc();
					if (message) frappe.set_route("Form", "Material Request", message);
				}
			));
		}
	},
});
