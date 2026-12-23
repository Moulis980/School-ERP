# School reports

After deploying the branch, back up the site and run these commands from the bench directory. Replace the site argument for another environment.

```sh
bench --site schoolerp.local migrate
bench --site schoolerp.local clear-cache
```

Restart production workers with your usual deployment process. Reload Desk and search for a report by its exact title. The six standard Script Reports sync from the School module. Existing site-specific sidebar layouts are preserved. A custom Report with the same name should be backed up and reviewed before migration.

| Report | What to check |
| --- | --- |
| Student Enrolment Report | Current active Student records by academic year, class and section, with counts by class. |
| Daily Attendance Report | Submitted marks, including historical marks for former students. Defaults to today. |
| Monthly Attendance Register | Select a month and year. Blank days have no submitted mark. February follows leap-year rules. |
| Student Attendance Summary | Counts by status and weighted attendance for each student. Defaults to month to date. |
| Low Attendance Report | Students strictly below the threshold, initially 75%. A student with no marks has no rate and is excluded. |
| Unmarked Attendance Report | Active sections with missing submissions by calendar day. Partial sections show expected, submitted and missing counts. |

## Counting rules

The roster uses active, non-cancelled Student records including active drafts, matching the project's demo students. It reflects current assignments and does not reconstruct previous enrolment periods. Academic Year filters the student roster. Date ranges filter attendance separately. Dates are inclusive and limited to 366 days. Unmarked attendance excludes dates before admission and includes weekends and holidays. Choose teaching dates when following up.

Only submitted Student Attendance documents count. Present and Late each earn one day, Half Day earns half, and Absent and Leave earn zero. Divide by all submitted marks. Overall percentages use all marks together. For example, Late and Half Day produce 75%, which meets a 75% threshold. Missing marks never become absences.

## Verification

Use a development site. Check report access as School Administrator, Principal, a teacher with one assigned section and a parent with one linked student. The Report roles come from the original fixtures. Student, Student Attendance and Section have the corresponding report permissions. Site-specific custom permissions may override these defaults. Link suggestions also depend on the user's master data access.

Check the daily report with a draft, a submission and a cancellation. Only the submission should appear. Leave one student unmarked and confirm that the section is partial. Submit the remaining mark and refresh the report. The section should disappear. Check that a teacher cannot retrieve another section's records and that parent results contain only linked children.

The isolated pytest cases in school/tests/test_school_reports.py replace database calls. For an additional Frappe integration check use a test site with developer tests enabled.

```sh
bench --site test.local run-tests --module school.tests.test_dashboard_components --test test_reports
```
