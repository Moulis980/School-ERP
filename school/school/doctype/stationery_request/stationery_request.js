frappe.ui.form.on("Stationery Request", {
	setup(frm) {
		frm.set_query("section", () => ({ filters: { is_active: 1 } }));
		frm.set_query("kit", () => ({
			filters: { is_active: 1, school_class: frm.doc.school_class, academic_year: frm.doc.academic_year },
		}));
		frm.set_query("supply", "items", () => ({ filters: { is_active: 1 } }));
	},
	refresh(frm) {
		window.schoolStationeryScan?.(frm, "qty_requested");
		const doc = frm.doc;
		const can = (...roles) => frappe.session.user === "Administrator" ||
			["School Administrator", ...roles].some(role => frappe.user_roles.includes(role));
		const store = can("Store Manager", "Store Keeper");
		const call = async (action, params = {}, target = null) => {
			const { message } = await frappe.call({
				method: "school.api.stationery." + action,
				args: { request_no: doc.name, ...params },
				freeze: true,
			});
			await frm.reload_doc();
			if (message && target) frappe.set_route("Form", target, message);
		};
		if (doc.docstatus === 0) {
			frm.set_intro(__("Choose supplies from one store, or select a kit and save to expand its contents. Submit for review."), "blue");
			return;
		}
		if (doc.docstatus !== 1) return;
		if (doc.status === "Pending" && can("Store Manager", "Principal") && doc.requested_by !== frappe.session.user) {
			frm.add_custom_button(__("Review quantities"), () => {
				const fields = doc.items.map((row, i) => ({
					fieldtype: "Float", fieldname: "qty_" + i, default: row.qty_requested,
					label: frappe.utils.escape_html(row.item + " (" + row.uom + ")"),
					description: __("Requested {0}. Enter zero to skip this line.", [row.qty_requested]),
				}));
				frappe.prompt(fields, values => {
					const approved = {};
					doc.items.forEach((row, i) => { approved[row.name] = values["qty_" + i] ?? 0; });
					return call("approve_request", { approved_items: JSON.stringify(approved) });
				}, __("Approve stationery"), __("Approve"));
			}).addClass("btn-primary");
			frm.add_custom_button(__("Reject"), () => frappe.prompt(
				[{ fieldtype: "Small Text", fieldname: "reason", label: __("Reason"), reqd: 1 }],
				values => call("reject_request", values), __("Reject request"), __("Reject")
			));
		}
		if (store && ["Approved", "Partially Approved"].includes(doc.status)) {
			if (frappe.model.can_create("Stock Entry")) {
				frm.add_custom_button(__("Issue stock"), () => frappe.confirm(
					__("Submit a Material Issue for all approved quantities?"),
					() => call("issue_stock", {}, "Stock Entry")
				)).addClass("btn-primary");
			}
			if (frappe.model.can_create("Material Request")) {
				frm.add_custom_button(__("Purchase shortage"), () => frappe.confirm(
					__("Create a draft Material Request for missing units?"),
					() => call("purchase_shortage", {}, "Material Request")
				));
			}
		}
		if (doc.material_request && frappe.model.can_read("Material Request")) {
			frm.add_custom_button(__("Open purchase request"), () =>
				frappe.set_route("Form", "Material Request", doc.material_request));
		}
		if (store && ["Issued", "Partially Returned"].includes(doc.status) && frappe.model.can_create("Stationery Return")) {
			frm.add_custom_button(__("Return supplies"), () => frappe.new_doc(
				"Stationery Return", { stationery_request: doc.name }, draft => {
					for (const row of doc.items) {
						const qty = flt(row.qty_issued - row.qty_returned, 3);
						if (qty > 0) Object.assign(frappe.model.add_child(draft, "Stationery Return Item", "items"),
							{ supply: row.supply, item: row.item, uom: row.uom, qty });
					}
				}
			));
		}
	},
});
