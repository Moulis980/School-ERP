# School stationery with ERPNext v16

Use **School Stationery** in Desk. ERPNext owns the item catalogue, barcodes, reorder rules, purchasing, physical counts and stock ledger. The school app handles who can request supplies, which class can use a bundle, approvals, annual budgets and returns against an issue.

| Task | Where to do it |
| --- | --- |
| Register pens, paper and other stock | Item and Item Group |
| Authorize an item for a store and set a school rate | Item → Inventory → Auto re-order → expand the warehouse row |
| Reorder from projected stock | Stock Settings and Item Reorder |
| Define a kit | Non-stock Item and Product Bundle |
| Set an annual limit | Stationery Budget |
| Request, approve and issue | Stationery Request and the generated Stock Entry |
| Return unused items | Stationery Return and the generated Stock Entry |
| Enter physical counts | Stock Reconciliation |
| Review buying | Material Request → Purchase Order → Purchase Receipt → Purchase Invoice |

## Update an existing bench

Test on a development site first. Check that the working tree is clean and origin is the School-ERP repository. The commands use the original feature branch for PR #4. If you already merged the older PR locally, use the updated feature branch for the demo or merge the updated remote branch into your local integration branch. Pulling main alone will not include an open PR.

```bash
cd ~/frappe3-bench
bench --site schoolerp.local backup --with-files
cd apps/school
git status --short
git fetch origin
git switch feature/stationery-management
git merge --ff-only origin/feature/stationery-management
cd ../..
bench --site schoolerp.local migrate
bench build --app school
bench --site schoolerp.local clear-cache
```

Restart development processes, sign in again and refresh Desk. The optional Vue app in `frontend` has its own Vite build. Deploy that build separately if you use it. The Desk demo runs without Vue.

### What changes on upgrade

The school app calls Frappe's Custom Field API on install and migration. Do not add the fields manually or edit ERPNext core.

| ERPNext record | New fields |
| --- | --- |
| Item | School Stationery |
| Item Reorder | Stationery Budget Rate |
| Product Bundle | Stationery Kit, School Class, Academic Year |

The migration reads existing school records before Frappe removes obsolete DocType metadata. It saves the full old Stationery Supply, Stationery Kit and Stock Audit data, including their child rows, in a private JSON archive on the site.

- Find the JSON snapshot under `sites/schoolerp.local/private/school-migrations/stationery-*.json`. Keep it with the pre-upgrade backup. Old physical counts are historical records. Existing Stock Reconciliations remain in ERPNext. The migration never reposts counts.
- Active supplies become Item settings. An existing reorder row keeps its type, threshold and quantity. Existing barcode assignments and positive budget rates take precedence. When automatic ordering is already enabled, the patch gives newly added warehouse rows zero reorder level and quantity to prevent unexpected orders. Review these rows before enabling them. With automatic ordering off, valid previous thresholds are copied to new rows.
- Active kits with eligible components become Product Bundles with new non-stock parents. Review their names, Item Group and UOM. The parent uses the first component's group and the Nos unit when available, otherwise the first component's stock unit. An existing Item code collision or unsupported kit requires manual review. Draft requests link to the new bundle when matched. Submitted requests retain the previous kit ID, original items, quantities and prices. Existing stock postings, returns and budgets are not recalculated.
- Check the migration output and **Error Log** for **Review school stationery migration**. Compare all migrated items, barcodes, rates and kit quantities with the backup. Resolve flagged rows before using them. Existing purchase drafts are still valid. Check them before enabling automatic purchasing.
- The patch does not enable the global Stock Settings switch, grant stock access, submit a purchase request, or change Bin quantities. For rollback restore both the pre-upgrade backup and matching app code.

## Set up access

Use Desk System Users. Add only the permissions required through **Role Permission Manager** and scope User Permissions to the relevant companies, warehouses and items. School roles do not grant broad access to ERPNext masters.

| User | Permissions and responsibility |
| --- | --- |
| Teacher | Assign as Class Teacher on the active Section. Give Select access to Item, Warehouse and Product Bundle for Link fields. Department-funded requests also require Department read. Teachers see their own requests. |
| Principal | Manage Stationery Budget and review other users' requests. Give Select access to Item and read access to the applicable Company and Department. |
| Store Manager | Review requests, maintain catalogue and process issues and returns. Grant Item and Product Bundle editing rights only to staff managing those records. |
| Store Keeper | Issue and return stock with Item, Warehouse, Bin and Stock Entry read plus Stock Entry create and submit rights. Store Managers who post stock need these rights too. |
| Stock Manager and purchasing staff | Manage stock settings, counts, and the normal ERPNext purchasing cycle under company policy. |

Stock figures require read access to Item, Warehouse and Bin. Stock reports also require the relevant report rights. The purchase summary requires Purchase Receipt read. Use a different login to approve requests, even if the requester is Administrator.

## Five-minute Desk demonstration

Use an open academic year and an active Class 5 section with a teacher. Use an INR test company, a non-group warehouse, a cost centre and configured stock accounts. Posting stock creates real ERPNext transactions.

1. **Item.** Create Blue Pen with Maintain Stock enabled, stock UOM Nos, and an optional standard Item barcode for one unit. Use a stationery Item Group if desired. Tick **School Stationery**. Serialized, batched and template items are excluded.
2. **Auto re-order.** On that same Item add a row for Main Store. Select Purchase, reorder level 12, reorder quantity 20 and check availability in Main Store. Expand the row and set **Stationery Budget Rate** to ₹10. A single positive rate per Item and Warehouse makes that pair available to teachers. Additional stores can use different rates. For a manual store set both reorder numbers to zero. Save the Item.
3. **Stock Entry.** Submit a Material Receipt for 20 pens into Main Store at ₹7 each. Leave site-wide auto ordering off for a controlled demo unless it is already part of your site's process.
4. **Product Bundle.** Create a second Item called Class 5 Examination Kit with Maintain Stock cleared. Choose it as the parent on Product Bundle, tick **Stationery Kit**, select Class 5 and the academic year, and add Blue Pen with quantity 2 and UOM Nos. Save. Use each component's stock UOM. Ordinary sales bundles are unaffected.
5. **Stationery Budget.** As Principal submit ₹1,000 for the same company, academic year and class. Select one class or department. A submitted budget is required for approval.
6. **Stationery Request.** As the assigned teacher choose Class, the section, academic year, expected date inside the year, purpose, Main Store, Product Bundle and student count 5. Save. The bundle replaces manual lines with ten pens. Submit for review. You can also leave Product Bundle blank and enter items directly.
7. **Approval.** Sign in as Principal or Store Manager. Open Pending Stationery Requests, choose the request and click **Review quantities**. Approve eight. Show the reserved amount. No stock has moved.
8. **Issue.** As authorized store staff click **Issue stock** and confirm. Open the submitted Material Issue. With no other reservations or incoming orders, the projected quantity is 12. Open Stationery Low Stock Report.
9. **Return.** Reopen the request, click **Return supplies**, change the suggested eight to two, then submit. The generated Material Receipt uses the original issue rate. Further returns cannot exceed the outstanding quantity.

| Step | Pens on hand | Reserved budget | Net budget spend | Budget available |
| --- | ---: | ---: | ---: | ---: |
| Submit | 20 | ₹0 | ₹0 | ₹1,000 |
| Approve eight | 20 | ₹80 | ₹0 | ₹920 |
| Issue eight | 12 | ₹0 | ₹80 | ₹920 |
| Return two | 14 | ₹0 | ₹60 | ₹940 |

Open **Stationery Budget vs Actual** and **Stationery Consumption Report**. Six pens at the saved ₹10 budget rate cost ₹60 against the class budget. At constant ₹7 valuation the ledger records ₹42 of consumption. The school rate is a planning rate. ERPNext controls stock valuation.

## Replenishment and physical counts

**Stock Settings → Raise Material Request when stock reaches re-order level** is a site-wide switch. Review all Item reorder rules first. With the scheduler enabled ERPNext uses projected stock, including incoming supply, and can automatically submit Material Requests. A school approval reserves funds only. It does not reduce ERPNext projected stock. If an issue is blocked, check **Stock Projected Qty**, outstanding Material Requests and orders before manually raising any urgent shortage. There is no second school reorder job or order button.

The school low-stock report compares local projected stock with the priced warehouse row. Group warehouse rules remain in ERPNext and are excluded from this local comparison. Department-wise Stationery Consumption groups department issues at saved rates. Monthly Stationery Purchase Summary uses submitted Purchase Receipt lines, net of returns, for currently registered item and warehouse pairs. Pending Stationery Requests shows the review queue.

For a physical count, use **Stock Reconciliation**. Select the company, warehouse and items, enter the actual counted quantities, review the posting date, valuation and difference account, then submit only after checking the adjustment. Use native barcode scanning for counts. On a manual school request or return, **Scan** adds one unit via the Item barcode. When scanning a return from scratch, start with an empty table.

## Before merging

Run `bench --site test_schoolerp.local run-tests --app school --module school.tests.test_stationery` on an isolated test site. Rehearse both a fresh install and an upgrade from the earlier version. Verify real role permissions, repeated migration, concurrent issue, partial returns, projected stock with incoming orders, the scheduler and Stock Ledger. Check that standard Items and sales Product Bundles with the school flags cleared continue to work.
