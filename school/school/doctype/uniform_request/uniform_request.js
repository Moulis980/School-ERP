frappe.ui.form.on("Uniform Request", {
    setup(frm) {
        frm.set_query("item_code", () => ({ filters: {custom_school_uniform: 1, disabled: 0, has_variants: 0} }));
    },
    refresh(frm) {
        if (frm.is_new() || frm.doc.decision !== "Accepted" ||
            !["Store Manager", "School Administrator"].some(role => frappe.user.has_role(role))) return;

        const prepare = async () => {
            if (frm.is_dirty()) return frappe.msgprint(__("Save the request before preparing an order."));
            const request = frm.doc.name;
            const {message: result} = await frappe.call({
                method: "school.api.staff_portal.prepare_order",
                args: {request},
                freeze: true,
                freeze_message: __("Checking order details…"),
            });
            if (!result || frm.doc.name !== request || frm.is_dirty()) return;
            if (result.existing) return frappe.set_route("Form", "Sales Order", result.existing);
            if (result.restricted) return frappe.msgprint(__("An order is already linked. Ask the sales team to review it."));
            if (result.needs_access) {
                return frappe.msgprint({
                    title: __("Sales access required"),
                    message: __("Ask your administrator for Sales Order create and Customer read access. You can copy this request link for an authorised store colleague."),
                    primary_action: {
                        label: __("Copy request link"),
                        action() {
                            frappe.utils.copy_to_clipboard(window.location.origin + frappe.utils.get_form_link(frm.doctype, request));
                            frappe.hide_msgprint();
                        },
                    },
                });
            }
            const [draft] = frappe.model.sync(result.draft);
            return frappe.set_route("Form", "Sales Order", draft.name);
        };
        frm.add_custom_button(__("Prepare sales order"), prepare);
        const url = new URL(window.location.href);
        if (url.searchParams.get("prepare_order") === frm.doc.name && frm.auto_order !== frm.doc.name) {
            frm.auto_order = frm.doc.name;
            url.searchParams.delete("prepare_order");
            window.history.replaceState(window.history.state, "", url);
            if (frappe.route_options) delete frappe.route_options.prepare_order;
            return prepare();
        }
    },
});
