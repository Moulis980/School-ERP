# School Campus

This change extends the School app for ERPNext v16. It leaves the ERPNext and Frappe repositories unchanged. Test on a copy of the site before using live financial, student or transport data.

## Install on the development bench

Start in the school app repository. Keep uncommitted work safe. If the working tree has changes, save them before switching branches. The existing site must already have ERPNext and School installed. Substitute your staging site for the example below.

```bash
cd ~/frappe3-bench/apps/school
git status --short
git fetch origin
git switch --track origin/feature/school-campus-operations
cd ../..
bench --site schoolerp.local backup --with-files
bench --site schoolerp.local list-apps
bench --site schoolerp.local migrate
(cd apps/school/frontend && npm ci && npm run build)
bench build --app school
bench --site schoolerp.local clear-cache
bench --site schoolerp.local clear-website-cache
bench --site schoolerp.local execute school.campus.check.verify
bench doctor
```

For an existing local branch, use `git switch feature/school-campus-operations` followed by `git pull --ff-only`. A merge into main only needs the updated main checkout. Use the Node version supported by your bench and the frontend. The test build used Node 24. Restart the existing dev processes after Python or hook changes. The built frontend goes in `school/public/campus`. A build clears that generated subdirectory only. Desk works independently.

The verification command checks installed metadata, controllers, reports, print formats and hooks without creating transactions. Expect 27 campus controllers including two child tables, `frontend_built` true and the site's actual HRMS installation flag. Check this again after a second migration. A passing result does not certify transactional workflows.

## Before the first admission

Complete the ERPNext setup wizard, including Company, currency and the fiscal year. In **School Settings** set the school name and choose a valid Currency, Customer Group and Territory. For example, an Indian test site can use INR, Individual and India if those masters exist. The admission flow falls back to the customer group and territory in **Selling Settings**. It stops with a configuration message if either is missing. The installer leaves these choices to the site.

Check existing students separately. For billing, Student.customer must reference the intended Customer, and Customer.student must hold that same Student ID. Migration adds the missing reverse field but never guesses relationships from names. Review any mismatches before generating fees. A standard Student fee must reach a submitted Sales Invoice and a submitted Payment Entry with an allocated reference before a receipt appears on the family page.

## Configure access

Use the Role Permission Manager and test with separate accounts. Desk roles for the School app do not confer general ERPNext selling, stock, accounts, fleet or employee privileges. Give operators only the native permissions required by their duties. Verify that the school roles exist under Role, particularly on an older site using custom fixtures. Do not use the Administrator login to test isolation.

| Responsibility | School records | Additional setup |
|---|---|---|
| School Administrator or Principal | Academic configuration, timetable, front office, circulars and oversight | Use native accounting and stock roles only when doing those jobs. |
| Store Manager | Size profiles and requests | Read eligible Items and Customers, create Sales Orders with the relevant selling role. Student select access is sufficient for a store clerk. |
| Transport Manager | Routes, seats, trips and documents | Read Vehicle and Driver. Maintain native fleet masters with authorized staff. |
| Driver | Assigned trip only | Link the active Driver user, enable Driver Portal and test with two driver accounts. |
| Librarian | Books, accessions and loans | Configure loan period, loan limit and daily rate in School Settings. |
| Hostel Warden | Rooms, stays, meals, roll call and passes | Room dates include both endpoints. |
| Accountant | Submitted allocations and Student Fee drafts | Check Customer.student, Student.customer and the existing Finance role setup before billing. |
| Teacher | Homework, teaching schedule and marks | Set Section.class_teacher to an enabled Teacher **User**. That login can submit attendance for its section. A principal or school administrator handles cancellation. Use the teacher assigned to the exam for marks. |
| Parent | Family page | Enable the Parent portal, link Guardian.user, link the Guardian on Student and tick Receives Notifications. |
| Asset Manager and HR Manager | Physical verification and native registers | Grant native access by job. HR User can draft staff days and HR Manager can approve them. With Frappe HR installed, use its attendance, leave and payroll documents. |

Open **School Campus** with Desk search or use **/school**. The generic campus lists show up to 15 recently modified permitted documents per selection. The [Library desk](#library-desk) searches all permitted records. Use Open to access native filtering, bulk actions, corrections and printing. Reports use Frappe's report runner. If a record is absent from the tabs, check installed apps and native read permission. The launch menu checks school roles and server permissions independently.

## Demo using one fictional family

1. Sign in with a test account and open **/admissions**. Submit the application. In Desk open **School Application**, set Accepted, save and choose **Enrol student**. Review the prefilled name and birth date, select the correct class, section and academic year, and add a guardian. Save through the existing Student controller. Check that the linked customer points back to the same student. A rejected application must fail enrolment.
2. In **Item**, set up a shirt template with a Size attribute. Flag the actual sellable variant as School Uniform and optionally restrict it by class and gender. For a set, use an ERPNext Product Bundle with a flagged non-stock parent and size-specific stock components. Use Item Prices, stock receipts and reorder rules in ERPNext. Record **Student Uniform Size**. Open preorders on the student's Academic Year. In **/parent**, request two shirts. In **Uniform Request** accept and save, then **Prepare sales order**. Verify the customer, item, UOM, quantity, warehouse, rates and delivery date before submitting. Deliver and invoice using native actions. For an exchange return the original item against the delivery or invoice, then sell the replacement size. Avoid billing the sale again through Student Fee. **School Uniform Demand** counts quantities requested by decision, including accepted orders already fulfilled.
3. Create a **Vehicle** with two School passenger seats. Link an active **Driver** to a driver login. Add a **School Bus Route** with stops and coordinates, then a **Transport Allocation** with dates and stop. Submit. A third simultaneous booking must fail. The map joins entered stops in order and does not calculate road directions. Track expiry through **Transport Document**. Use native Vehicle Log where available. For a single-vehicle supplier bill, choose **School vehicle** and **Vehicle expense** on a Purchase Invoice, optionally recording the odometer. Use the actual invoice lines for fuel quantity, service costs and taxes. The invoice and vehicle must refer to the same company when the vehicle has one. The transport tab lists tagged invoices only for users with native Purchase Invoice read access. The reading is evidence on the bill and leaves Vehicle.last_odometer unchanged.
4. Schedule today's **Bus Trip** and start it on **/driver**. While parked, test **Share once** or **Share while this page is open** on HTTPS or localhost with device permission. Emergency contact links require a student emergency phone. On **/parent**, open the family page after the trip starts. The map link refreshes every 30 seconds for a child who is waiting or boarded. A click opens OpenStreetMap with the coordinates. Mark Boarded then Dropped, or Absent. After drop-off or absence, that child no longer receives the position. Stop sharing and finish the trip after accounting for every passenger. Hiding the driver tab stops updates and requests removal. The one cached position expires in 90 seconds even if the connection fails. The app writes no GPS trail to the trip or its Version history. Check the site's infrastructure logging and retention settings before enabling this for real drivers.
5. Create a **Hostel**, **Hostel Room**, **Hostel Allocation** and submit it. Add a **Mess Menu**, take **Hostel Roll Call**, submit a **Hostel Outpass** as approval and enter the actual return time. To transfer rooms, close any open pass, shorten the old allocation and start the new one the next day. Test capacity in **School Hostel Occupancy**.
6. For each optional service set **Charge only allocated students** to Transport or Hostel on its Fee Structure before submission. Select the same structure on the allocation. Use **Prepare fee drafts** as an accountant or use **Generate fee drafts** from the structure. Repeat to verify existing instalments are skipped. Only confirmed allocations for that plan qualify. Each plan charges its scheduled instalments once per student, including if the room changes. There is no automatic proration. Use the school's concession, adjustment and refund process where needed. Cancelling the final allocation with live fee records is blocked. Submission and collection remain explicit accounting actions.
7. Create **Library Book** and **Library Copy**. Print the **Library Accession Label** with a QR code for the accession. Active students are members. Optionally set **Library membership valid through** or **Library borrowing suspended** on Student to block issues and renewals. Returns and losses remain available. Scan or type it into **Library Loan** and submit. Try issuing the same copy twice. Renew before the deadline. Use Return copy or Report loss. Check **School Overdue Books**. Accrued fines and replacement amounts are operational amounts only. The accountant decides whether to bill them through ERPNext. No automatic ledger posting occurs.
8. Schedule and submit **School Session** records for classes and exams. Confirm that conflicting teachers, rooms and sections are blocked. In School Settings enter optional thresholds using one line per boundary, such as `90 A`, `75 B`, `50 C`, `0 D`. After an exam ends submit **School Result** for each pupil. Print **School Report Card** for the reporting period and compare **School Exam Rankings**. Results appear in **/parent** after submission. A teacher can review **Homework Submission** and add feedback to a parent's answer to **School Homework**.
9. Publish a dated **School Circular** with the correct audience. Only tick email on a test site with mail delivery isolated or explicitly authorized. Check the family and teacher pages. Use **Event** and **Holiday List** for the calendar, **Issue** and Issue Type for complaints, **School Visitor** with the School Gate Pass print format for reception, and **School Certificate** with the Student Certificate print format for issuance.
10. Verify an existing ERPNext **Asset** using **Campus Asset Check**. Compare **School Asset Discrepancies** and correct the actual register through Asset Movement or Asset Repair. Check the warranty date on Asset. This verification does not alter ERPNext depreciation or move the asset.
11. In **Employee**, set department, attach staff documents privately and set **School leave days per calendar year**. Without Frappe HR, HR User records a full day in **School Staff Day** as Present, Absent or On Leave. Leave requires a reason and available days. HR Manager submits to approve. Another manager must approve their own entry. Cancel to release a day before recording a correction. **School Staff Attendance** shows submitted days for a single calendar year and the remaining annual leave including future approvals. Zero allowance blocks leave. This register has no payroll, half days, accrual or carryover.
12. If you already use Frappe HR, use Attendance, Leave Application, Leave Allocation and Leave Ledger instead. School Staff Day stops accepting changes and drops out of the campus HR menu. The report reads native Attendance and groups other statuses separately. Before switching, reconcile existing approvals and balances, choose a cutover date and keep the old register for reference. No automatic conversion or app installation is performed.
13. Mark one pupil Present for today. Saving a draft leaves the count unchanged. Submit it as the assigned teacher, refresh the dashboard and verify **Students Present Today** increases by one. The chart hook handles five School charts and delegates other charts and previews to Frappe.

## Library desk

Sign in as a Librarian and open **/school/library**. The menu switches between **Loans**, **Book catalogue** for titles and authors, and **Book copies** for individual accessions and shelf locations. On a phone, open the menu in the top left. Use **Campus** to switch to other permitted areas.

1. Add a title in **Book catalogue**, then register each physical copy in **Book copies**. Both actions open native Desk forms.
2. In **Loans**, choose **Issue book**, select a student, scan or type the accession, then save and submit in Desk. Return to Library and refresh. Drafts and cancelled loans do not count as borrowed.
3. Select **Due today** or **Overdue** to filter open loans using the school site's date. These loans are also included in **On loan**. The four totals cover all permitted records even when search narrows the list. Results appear ten per page.
4. Choose **Return or renew** and search by student, title or accession. Select **Manage** to review the date, renewal count and accrued fine. Confirm **Renew loan** on or before the due date or **Return copy** to make the copy available. If someone else changed the loan, refresh and review it again. Use the loan's Desk link to report a loss.

On an existing campus installation, rebuild the frontend and School assets as in the install section, clear the website cache and restart the development processes. This screen adds no schema changes.

## Release checks

Use an empty disposable site with ERPNext and School installed, setup wizard completed, a current fiscal year, standard selling and stock masters, outgoing mail isolated and tests enabled. The workflow suite creates temporary accounts, an academic year, a grade 5 class, and real stock and accounting entries, then rolls back. Existing classes or an overlapping academic year can invalidate these fixtures. Use the actual test site name below. Do not run tests against schoolerp.local if it holds your work.

```bash
bench --site test_school.local run-tests --module school.tests.test_campus_rules
bench --site test_school.local run-tests --module school.tests.test_campus_controllers
bench --site test_school.local run-tests --module school.tests.test_campus_site
bench --site test_school.local run-tests --module school.tests.test_campus_flow
bench --site test_school.local run-tests --module school.tests.test_school_fees
bench --site test_school.local run-tests --module school.tests.test_stationery
bench --site test_school.local run-tests --module school.tests.test_portal_pages
```

Also check the following manually before release.

- Test with two unrelated parents, two drivers and a teacher. Try direct document links, list filters, revoked family links, disabled portals and cancelled submissions.
- Submit simultaneous last-seat reservations from two sessions. Confirm exactly one succeeds. Close and rebook a stay, run fee drafts twice and reconcile invoices, payments, refunds, day closing and stock movements.
- Check scheduled job logs and Notification Log for overdue loans, late outpasses, documents and warranties. Check mail queue settings, backups and a restore drill. Make sure HRMS-only actions appear only on an appropriately configured site.
- Confirm real device GPS consent, site-specific print layouts, native Report permissions, PDF exports and performance with production-like data. A managed rollout, training and local acceptance are still required.
- If migration fails, stop and review the failing migration before retrying. Keep the full verified site backup and previous app revision together for recovery. Switching branches alone does not roll back database changes.

## Hostel office and uniform store

Open `/school/hostel` or `/school/uniforms` directly for the matching sign-in page. Use **Workspaces** to change area or sign out. The School app chooses a staff landing page based on the roles and module access returned by the server. Explicit links take precedence. A Frappe default workspace or site login redirect can override the role homepage outside the School app.

- **Hostel Warden**. Pick a count to show the matching register, or switch between allocations, outpasses and roll calls. Residents are submitted stays including both endpoints. Roll calls count entries, so a student with morning and evening attendance contributes twice. Approved and overdue passes remain open until returned. The overdue count uses the hourly job's saved status. Use **Occupancy report** to review actual room capacity.
- **Store Manager**. Filter requests by decision, search by request ID, student ID or item code, and record measurements separately. Counts reflect requests across years. The demand report shows quantities by academic year. Student names are shown only with Student read permission.
- To prepare an order, open an accepted request and save changes first. **Prepare sales order** works from either the register or Desk. It loads the existing linked order when readable, otherwise prepares one unsaved native Sales Order for review. Check the default company, customer, item, quantity, price, warehouse and delivery date before saving. Cancelled orders can be replaced.
- Store Manager alone can review requests and copy a link for an authorised colleague. To create an order the same user also needs ERPNext selling permissions, including Sales Order creation and Customer and Item read access. Use the site's existing selling role when appropriate. The standard **Sales User** role also grants other selling rights, including submission on a default site. No additional privileges are assigned by this update. For restricted clerks use the site's permission policy. Check the Student's Customer and the Customer's Student link match. Sign out and back in after role changes.

Rebuild the Vue files with `npm ci && npm run build` in `apps/school/frontend`. From the bench root run `bench build --app school`, clear the site's cache and restart local development processes. This update has no schema changes.
