frappe.ui.form.on("Stationery Request", {
	setup(frm) {
		frm.set_query("section", () => ({ filters: { is_active: 1 } }));
		frm.set_query("product_bundle", () => ({
			filters: { disabled: 0, custom_is_stationery_kit: 1, custom_school_class: frm.doc.school_class, custom_academic_year: frm.doc.academic_year },
		}));
		frm.set_query("warehouse", () => ({ filters: { disabled: 0, is_group: 0 } }));
		frm.set_query("item", "items", () => ({
			query: "school.api.stationery.item_query", filters: { warehouse: frm.doc.warehouse || "" },
		}));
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
			frm.set_intro(__("Choose a warehouse and items, or select a Product Bundle and save to expand the kit. Submit for review."), "blue");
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
			if (frappe.model.can_read("Material Request")) {
				frm.add_custom_button(__("Material Requests"), () => frappe.set_route("List", "Material Request"));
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
							{ item: row.item, uom: row.uom, qty });
					}
				}
			));
		}
	},
});
