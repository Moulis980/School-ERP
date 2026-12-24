// Load once with Desk. Register buttons only when the relevant form is refreshed.
window.schoolStationeryScan = function (frm, field) {
	if (frm.doc.docstatus !== 0 || frm.doc.product_bundle) return;
	const add = async input => {
		const code = input.trim();
		if (!code || frm.doc.docstatus || frm.doc.product_bundle) return;
		const { message } = await frappe.call({
			method: "school.api.stationery.scan_item",
			args: { code, warehouse: frm.doc.warehouse || "", request: frm.doc.stationery_request || "" },
		});
		if (!message) return;
		const row = (frm.doc.items || []).find(line => line.item === message.item) ||
			frm.add_child("items", { item: message.item, uom: message.uom });
		await frappe.model.set_value(row.doctype, row.name, field, flt(row[field]) + 1);
		frm.refresh_field("items");
	};
	frm.add_custom_button(__("Enter scan code"), () => frappe.prompt(
		[{ fieldname: "code", fieldtype: "Data", label: __("Scan code"), reqd: 1 }],
		({ code }) => add(code), __("Add one unit"), __("Add")
	), __("Scan"));
	if (frappe.ui.Scanner) {
		frm.add_custom_button(__("Use camera"), () => new frappe.ui.Scanner({
			dialog: true, multiple: false, on_scan: result => add(result.decodedText),
		}), __("Scan"));
	}
};
