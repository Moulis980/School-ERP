# Principal portal

Open `/school/dashboard` with a Principal account. The sidebar and the page finder (Ctrl K or Cmd K) use the existing session permissions. On a phone, open the menu in the top left. The sun or moon switches the theme. Other staff see the redesign on shared pages they can already open.

## What to try

1. Select an attendance alert or open Student Attendance. Choose a day, class or section and open Mark. Confirm the class, section and date before saving. Submitted rows are read-only. Review drafts in Desk. The overview uses active students in the selected sections as the denominator. A half day counts as 0.5 and late counts as 1.
2. Open the monthly view to see the daily marks. Scroll within the register to see later days. Individual reports use an inclusive date range. The monthly register excludes drafts and cancellations.
3. Filter Students, select a name and review the profile, guardians and enrolments. Create and edit controls use existing permissions.
4. Select Pending or Ready to issue in Stationery, then clear the filter. All tools lists the permitted stationery workflows. Stock quantities and reorder warnings require stock access. Without that access the fourth card counts available supply listings.
5. In Fees, Front office, Teaching & exams, Transport, Circulars and Settings, select a record type. Search covers the most recent 15 visible records. Open list goes to the full Desk list. New appears when creation is permitted. In Reports filter by source or title and open a report in Desk.
6. Check the three dedicated workspaces at `/school/uniforms`, `/school/library` and `/school/hostel`. They retain their existing screens.

## Deployment and checks

Use the existing campus branch with the staff portals installed. Build from the school app directory with Node 24.

```bash
(cd frontend && npm ci && npm run build)
```

Clear the site and website caches from the bench. Restart the local development server to reload Python, then hard-refresh the browser. No schema migration or role changes are needed.

Run the principal frontend tests with Vitest in the frontend directory and the attendance test on a disposable ERPNext test site with setup complete and no overlapping academic year.

```bash
npx vitest run tests/services/principal.test.ts
bench --site TEST_SITE run-tests --app school --module school.tests.test_campus_flow --test test_principal_attendance_reports
```
