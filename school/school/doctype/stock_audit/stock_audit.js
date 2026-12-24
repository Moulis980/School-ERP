frappe.ui.form.on("Stock Audit", {
	setup(frm) {
		frm.set_query("warehouse", () => ({ filters: { is_group: 0, disabled: 0 } }));
		frm.set_query("supply", "items", () => ({ filters: { warehouse: frm.doc.warehouse, is_active: 1 } }));
	},
	refresh(frm) {
		window.schoolStationeryScan?.(frm, "counted_qty");
		if (frm.doc.reconciliation) {
			frm.add_custom_button(__("Review reconciliation"), () =>
				frappe.set_route("Form", "Stock Reconciliation", frm.doc.reconciliation));
		}
		if (frm.doc.docstatus !== 0) return;
		frm.set_intro(__("Save to compare counts. Verify each line, including zero counts. Submit to prepare a draft reconciliation for any differences."));
		frm.add_custom_button(__("Load supplies"), async () => {
			if (!frm.doc.warehouse) return frappe.msgprint(__("Choose a warehouse first."));
			const supplies = await frappe.db.get_list("Stationery Supply", {
				filters: { warehouse: frm.doc.warehouse, is_active: 1 },
				fields: ["name", "item", "uom"], limit: 201,
			});
			if (supplies.length > 200) return frappe.msgprint(__("Audit this store in batches of up to 200 supplies."));
			const seen = new Set((frm.doc.items || []).map(row => row.supply));
			for (const s of supplies) {
				if (!seen.has(s.name)) frm.add_child("items", { supply: s.name, item: s.item, uom: s.uom, counted_qty: 0 });
			}
			frm.refresh_field("items");
			frm.dirty();
		});
	},
});
