# School Stationery

Use the **School Stationery** workspace on Frappe Desk. Teachers request materials for their own sections, another user reviews the quantities, and store staff issue the approved units. Stock and purchasing use ERPNext documents. A request is for consumables from a single warehouse. Use ERPNext Material Transfer when moving inventory between stores.

## Install on a development site

Check that your app working tree is clean and that `origin` points to the School-ERP repository. If the branch has already been merged, update your local main branch instead of switching to the feature branch.

```bash
cd ~/frappe3-bench/apps/school
git status --short
git fetch origin
git switch --track origin/feature/stationery-management
cd ~/frappe3-bench
bench --site schoolerp.local backup
bench --site schoolerp.local migrate
bench build --app school
bench --site schoolerp.local clear-cache
```

If you already have the local branch, use `git switch feature/stationery-management` and `git pull --ff-only`. Restart the development processes with your normal bench startup procedure. Sign in again after changing roles. Search the Desk command bar for **School Stationery**, **Stationery Supply** or **Stationery Request**. The standard JSON definitions sync through migrate. Do not create duplicate custom DocTypes.

The separate Vue frontend uses the existing Vite deployment under `/school`. Rebuild it with `npm run build` from `apps/school/frontend` in an environment with its dependencies installed if you deploy that application. Desk functions independently of the Vue frontend.

## Set up access

Use System Users for Desk. Assign only the ERPNext rights needed for each user and the relevant company, warehouse, item and department. A school role alone does not grant stock posting or purchasing rights.

| Role | School actions | Related access |
| --- | --- | --- |
| Teacher | Create, submit and track own requests. Read supplies and kits. | Set the user's ID as Class Teacher on the active Section. Department-funded requests need Department read access. |
| Principal | Manage class kits and budgets, review requests, see reports. | Company and Department access as applicable. Stock figures require Bin read. |
| Store Manager | Maintain supplies and kits, review, issue, return, create replenishment drafts and audit. | Item, Warehouse and Bin read. Stock Entry create, read and submit. Material Request and Stock Reconciliation create and read as needed. |
| Store Keeper | Issue and return supplies, request missing units and conduct counts. | The same ERPNext rights for the actions performed. |
| School Administrator | Manage the school workflow and budgets. | Native permissions still apply. |
| Purchasing staff | Process approved purchase requisitions and receive goods. | Standard Material Request, Purchase Order, Purchase Receipt and Purchase Invoice permissions. |

A reviewer cannot approve or reject their own request, including as Administrator. Use separate logins. The parent portal does not expose inventory. Desk-enabled teachers can reach their requests from My classes. For the monthly purchase report, grant Purchase Receipt read access to a member of the school staff roles above.

## Five-minute demonstration

Use test records and a development company with stock accounts, cost centre and valuation configured. Stock postings are real ERPNext transactions.

1. Choose an open **Academic Year**, active **School Class** and **Section** assigned to a teacher. Create a stock Item called Blue Pen with stock UOM Nos. Use an active, non-group Warehouse. Record 20 pens at ₹7 each through a submitted ERPNext Material Receipt.
2. As Store Manager, create **Stationery Supply** for that item and warehouse. Set a budget rate of ₹10, reorder level 12, reorder quantity 20 and an optional unique scan code. The company and unit come from ERPNext. Serial and batch items are excluded.
3. As Principal, submit **Stationery Budget** for the same company, academic year and class with ₹1,000. Choose exactly one class or department per budget. The budget must exist before approval.
4. Create a **Stationery Kit** for that year and class with two pens per student. As the assigned teacher, create a **Stationery Request**, select Class, the section, a date inside the year, purpose, kit and five students. Save to expand ten pens, then submit. A kit replaces manual rows. Alternatively, leave Kit blank and choose supplies directly. Department, Personal and Event requests charge a department budget.
5. Sign in as Principal or Store Manager. Open **Pending Stationery Requests**, choose the request and click **Review quantities**. Approve eight of the ten pens. A reviewer can also reject the request with a reason. An approval reserves funds only.
6. As Store Manager or Store Keeper, click **Issue stock** and confirm. ERPNext submits one Material Issue for the approved quantity. Open **Stationery Low Stock Report** to see 12 pens available, assuming no other stock reservations.
7. Open the issued request and select **Return supplies**. Change the suggested quantity from eight to two. Remove any rows that were not returned. Submit the return to create a Material Receipt at the original issue rate. More returns are allowed up to the outstanding quantity.

| Step | On hand | Reserved budget | Net spending | Available budget |
| --- | ---: | ---: | ---: | ---: |
| Submit request | 20 | ₹0 | ₹0 | ₹1,000 |
| Approve 8 | 20 | ₹80 | ₹0 | ₹920 |
| Issue 8 | 12 | ₹0 | ₹80 | ₹920 |
| Return 2 | 14 | ₹0 | ₹60 | ₹940 |

Check **Stationery Budget vs Actual** and **Stationery Consumption Report**. Six pens at the saved ₹10 budget rate cost ₹60 against the class budget. At a constant ₹7 valuation, ERPNext records ₹42 of net stock consumption. The budget rate is a planning rate. ERPNext controls ledger valuation. Budgets use two decimals, quantities support up to three, and whole-number UOMs disallow fractions.

## Purchasing, counts and reports

- For a shortage, approve 18 pens with 14 available. **Issue stock** must fail. **Purchase shortage** prepares a draft Purchase Material Request for four pens. For routine replenishment, open a low supply and click **Reorder** to draft the configured reorder quantity. Review outstanding orders across all requests before placing another order. Duplicate draft protection is per source record.
- Submit the Material Request under your purchasing process. Create a Purchase Order with the selected supplier, submit it, receive the units using Purchase Receipt, then record the supplier invoice. Return to the approved request and issue once sufficient units are available. The system never selects a vendor or posts an order automatically.
- **Monthly Stationery Purchase Summary** uses submitted Purchase Receipt lines for registered item and warehouse pairs, net of returns in company currency. **Department-wise Stationery Consumption** excludes class requests. Consumption reports select by issue date and deduct returns recorded to date.
- **Stock Audit** loads active supplies for one store. Count, save and verify every line, including a true zero. Submit to create a draft Stock Reconciliation for differences. Review the valuation, posting time and adjustment account before submitting it separately. No differences means no draft. Confirm inventory has not moved between counting and posting. Use batches of up to 200 lines.
- **Scan** on a draft request, return or audit adds one unit per matching code. A keyboard scanner or manual entry works with Enter scan code. The camera option requires the Frappe scanner and browser camera access. When scanning a return from scratch, start with an empty table instead of the suggested full return.
- The daily scheduler alerts Store Managers when available units are at or below the reorder level. Availability is on-hand quantity less reserved stock, floored at zero. Missing bins count as zero. Confirm the site scheduler and workers are running.
- Cancel unissued requests to release reservations. Resolve any linked purchase draft first. Once issued, use returns. Do not edit Bin, posted vouchers, request statuses or budget counters directly.

## Checks before merging

Run the isolated rules and metadata tests on a Frappe test site with the school app installed.

```bash
bench --site test_schoolerp.local run-tests --app school --module school.tests.test_stationery
```

On a disposable site, repeat the demonstration and verify the stock ledger and accounting entries. Try another teacher's request URL, self-approval, a quantity over the budget, two simultaneous issue clicks, a second return above the remaining quantity, an unverified count, and an issue by a user without Stock Entry submit rights. Each invalid action must leave stock and budget unchanged. Check that an audit with a variance creates only a draft. Confirm all six reports open and filter as expected.
