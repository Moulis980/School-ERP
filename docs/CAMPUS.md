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

For an existing local branch, use `git switch feature/school-campus-operations` followed by `git pull --ff-only`. A merge into main only needs the updated main checkout. Use Node 22.17 or newer supported by Vite. Restart the existing dev processes after Python or hook changes. The built frontend goes in `school/public/campus`. A build clears that generated subdirectory only. Desk works independently.

The verification command checks installed metadata, controllers, reports, print formats and hooks without creating transactions. Expect 26 campus controllers including two child tables, `frontend_built` true and the site's actual HRMS installation flag. Check this again after a second migration. A passing result does not certify transactional workflows.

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
| Teacher | Homework, teaching schedule and marks | Set Section.class_teacher. Use a teacher who can read the student and is assigned to the exam. |
| Parent | Family page | Enable the Parent portal, link Guardian.user, link the Guardian on Student and tick Receives Notifications. |
| Asset Manager and HR Manager | Physical verification and native registers | Grant ERPNext access by job. Frappe HR supplies leave, attendance, payroll and any optional vehicle logs present on the site. |

Open **School Campus** with Desk search or use **/school**. The Vue pages show up to 15 recently modified permitted documents per selection. Use Open to access native filtering, bulk actions, corrections and printing. Reports use Frappe's report runner. If a record is absent from the tabs, check installed apps and native read permission. The launch menu checks school roles and server permissions independently.

## Demo using one fictional family

1. Sign in with a test account and open **/admissions**. Submit the application. In Desk open **School Application**, set Accepted, save and choose **Enrol student**. Review the prefilled name and birth date, select the correct class, section and academic year, and add a guardian. Save through the existing Student controller. Check that the linked customer points back to the same student. A rejected application must fail enrolment.
2. In **Item**, set up a shirt template with a Size attribute. Flag the actual sellable variant as School Uniform and optionally restrict it by class and gender. For a set, use an ERPNext Product Bundle with a flagged non-stock parent and size-specific stock components. Use Item Prices, stock receipts and reorder rules in ERPNext. Record **Student Uniform Size**. Open preorders on the student's Academic Year. In **/parent**, request two shirts. In **Uniform Request** accept and save, then **Prepare sales order**. Verify the customer, item, UOM, quantity, warehouse, rates and delivery date before submitting. Deliver and invoice using native actions. For an exchange return the original item against the delivery or invoice, then sell the replacement size. Avoid billing the sale again through Student Fee. **School Uniform Demand** counts quantities requested by decision, including accepted orders already fulfilled.
3. Create a **Vehicle** with two School passenger seats. Link an active **Driver** to a driver login. Add a **School Bus Route** with stops and coordinates, then a **Transport Allocation** with dates and stop. Submit. A third simultaneous booking must fail. The map joins entered stops in order and does not calculate road directions. Track expiry through **Transport Document**. Use native Vehicle Log for fuel and service where installed.
4. Create a **Bus Trip** for today. In **/driver** start it, mark each child Boarded or Absent, then mark boarded children Dropped. Finish the trip. Sharing a location sends one browser position on demand over HTTPS or localhost. A linked parent can refresh to see the last shared position on a running trip. Completing a trip clears its location. There is no background tracking. Check that another driver cannot open or edit the trip.
5. Create a **Hostel**, **Hostel Room**, **Hostel Allocation** and submit it. Add a **Mess Menu**, take **Hostel Roll Call**, submit a **Hostel Outpass** as approval and enter the actual return time. To transfer rooms, close any open pass, shorten the old allocation and start the new one the next day. Test capacity in **School Hostel Occupancy**.
6. For each optional service set **Charge only allocated students** to Transport or Hostel on its Fee Structure before submission. Select the same structure on the allocation. Use **Prepare fee drafts** as an accountant or use **Generate fee drafts** from the structure. Repeat to verify existing instalments are skipped. Only confirmed allocations for that plan qualify. Each plan charges its scheduled instalments once per student, including if the room changes. There is no automatic proration. Use the school's concession, adjustment and refund process where needed. Cancelling the final allocation with live fee records is blocked. Submission and collection remain explicit accounting actions.
7. Create **Library Book** and **Library Copy**. Use an accession number as the barcode. Scan or type it into **Library Loan** and submit. Try issuing the same copy twice. Renew before the deadline. Use Return copy or Report loss. Check **School Overdue Books**. Accrued fines and replacement amounts are operational amounts only. The accountant decides whether to bill them through ERPNext. No automatic ledger posting occurs.
8. Schedule and submit **School Session** records for classes and exams. Confirm that conflicting teachers, rooms and sections are blocked. In School Settings enter optional thresholds using one line per boundary, such as `90 A`, `75 B`, `50 C`, `0 D`. After an exam ends submit **School Result** for each pupil. Print **School Report Card** for the reporting period and compare **School Exam Rankings**. Results appear in **/parent** after submission. A teacher can review **Homework Submission** and add feedback to a parent's answer to **School Homework**.
9. Publish a dated **School Circular** with the correct audience. Only tick email on a test site with mail delivery isolated or explicitly authorized. Check the family and teacher pages. Use **Event** and **Holiday List** for the calendar, **Issue** and Issue Type for complaints, **School Visitor** with the School Gate Pass print format for reception, and **School Certificate** with the Student Certificate print format for issuance.
10. Verify an existing ERPNext **Asset** using **Campus Asset Check**. Compare **School Asset Discrepancies** and correct the actual register through Asset Movement or Asset Repair. Check **Employee** and **Department** in HR. Attendance, leave and payroll stay with Frappe HR if installed. This branch installs no additional app.

## Release checks

Run only on a test site with test execution enabled and disposable records. Use a backup and isolated email before rehearsing.

```bash
bench --site schoolerp.local run-tests --module school.tests.test_campus_rules
bench --site schoolerp.local run-tests --module school.tests.test_campus_controllers
bench --site schoolerp.local run-tests --module school.tests.test_campus_site
bench --site schoolerp.local run-tests --module school.tests.test_school_fees
bench --site schoolerp.local run-tests --module school.tests.test_stationery
bench --site schoolerp.local run-tests --module school.tests.test_portal_pages
```

Also check the following manually before release.

- Test with two unrelated parents, two drivers and a teacher. Try direct document links, list filters, revoked family links, disabled portals and cancelled submissions.
- Submit simultaneous last-seat reservations from two sessions. Confirm exactly one succeeds. Close and rebook a stay, run fee drafts twice and reconcile invoices, payments, refunds, day closing and stock movements.
- Check scheduled job logs and Notification Log for overdue loans, late outpasses, documents and warranties. Check mail queue settings, backups and a restore drill. Make sure HRMS-only actions appear only on an appropriately configured site.
- Confirm real device GPS consent, site-specific print layouts, native Report permissions, PDF exports and performance with production-like data. A managed rollout, training and local acceptance are still required.
- If migration fails, stop and review the failing migration before retrying. Keep the full verified site backup and previous app revision together for recovery. Switching branches alone does not roll back database changes.
