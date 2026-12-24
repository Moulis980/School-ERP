// Load once with Desk. Register buttons only when the relevant form is refreshed.
window.schoolStationeryScan = function (frm, field) {
	const doctype = frm.doctype;
	if (frm.doc.docstatus !== 0 || frm.doc.kit) return;
	const add = async input => {
		const code = input.trim();
		if (!code || frm.doc.docstatus || frm.doc.kit) return;
		const { message } = await frappe.db.get_value(
			"Stationery Supply", { scan_code: code, is_active: 1 }, ["name", "item", "uom", "warehouse"]
		);
		if (!message?.name) return frappe.msgprint(__("No active supply matches this code."));
		if (doctype === "Stock Audit" && frm.doc.warehouse !== message.warehouse) {
			return frappe.msgprint(__("Select the matching warehouse before scanning."));
		}
		const row = (frm.doc.items || []).find(line => line.supply === message.name) ||
			frm.add_child("items", { supply: message.name, item: message.item, uom: message.uom });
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
