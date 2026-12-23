# School website portal

Open /school_portal after signing in. Users with one available view see it immediately. Users with several views choose from the pages their account can open. Each direct route checks the server session independently. The website home hook is a default and does not replace Desk login or a user’s configured workspace. The existing Vue application under /school is separate.

| Route | Required role | Visible records |
| --- | --- | --- |
| /parent | Parent | Linked children, enrolment details and 30 days of submitted attendance |
| /teacher | Teacher | Active sections assigned to the user as class teacher and today’s roster |
| /school_overview | Principal or School Administrator | Active sections and today’s attendance within the user’s Frappe permissions |

## Setup on a development bench

Deploy the school app revision, restart its Python processes and run these commands from the bench directory.

```sh
bench --site schoolerp.local clear-cache
bench --site schoolerp.local clear-website-cache
```

No new database schema or frontend build is required. Existing School DocTypes and roles must already be installed.

1. Enable Parent Portal in School Settings. Link a unique Guardian to the parent User and add that guardian to the appropriate Student records with Receives Notifications checked. This follows the existing Student permission rule. Turning this checkbox off also hides that child here.
2. Set Class Teacher on each active Section to the teacher’s User. Check that the Student has the right section, active status and an admission date no later than today.
3. Use separate test accounts for each role. Test direct URLs and the landing page in separate browser sessions. A guest should reach login. An unrelated role should be denied. Verify that parents and teachers cannot see another family or section. Check a disabled parent portal and an account with multiple roles.
4. Compare the daily counts with submitted attendance. Drafts and cancellations do not count. A missing mark remains unmarked. The parent rate gives one day for Present or Late and half for Half Day, divided by submitted marks.

These pages are read-only. They do not revoke existing Desk or API permissions. Audit the site's User Types, role profiles and document permissions separately before onboarding external accounts. The Driver and fee modules require their own DocTypes and access rules before integration.
