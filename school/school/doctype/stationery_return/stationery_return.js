frappe.ui.form.on("Stationery Return", {
	setup(frm) {
		frm.set_query("stationery_request", () => ({
			filters: { docstatus: 1, status: ["in", ["Issued", "Partially Returned"]] },
		}));
	},
	refresh(frm) {
		window.schoolStationeryScan?.(frm, "qty");
		if (frm.doc.docstatus === 0) {
			frm.set_intro(__("Keep only the units physically returned. Submit to post a Material Receipt to the original store."));
		}
	},
});
