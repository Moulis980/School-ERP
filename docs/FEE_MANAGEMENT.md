# School Fees · Frappe Desk

Use a development copy of the school site for the first migration. The module issues real ERPNext Sales Invoices on Student Fee submission. Generating drafts makes no ledger postings. No opening balances or existing invoices are imported.

## Install and verify

After checking out the change in the school app, run the following from the bench directory. Substitute your test site's name.

```sh
bench --site schoolerp.local backup
bench --site schoolerp.local migrate
bench --site schoolerp.local clear-cache
bench --site schoolerp.local clear-website-cache
```

Restart the Python processes in the normal way for your environment. Open **School Fees** from Desk search. If the workspace is absent from a customized sidebar, search for the individual DocTypes and reports. This implementation uses Frappe Desk and the existing family website. The separate Vue fee routes are still placeholders.

## Access and prerequisites

- School Administrator and Accountant can manage fee schedules and bills. Accountants can prepare concessions, adjustments and refund records. Principal or School Administrator submits those approvals. If the optional Fee Collection Approval workflow is active, use a second Accountant for Student Fee approval. Verify the workflow uses approval_state on existing sites. A custom or previously imported workflow may require updating in Desk.
- The billing operator needs standard ERPNext rights to read accounting masters, Student and Customer, and create and submit Sales Invoices and Payment Entries. Assign these independently through Role Permission Manager. Report users need read access to Student Fee, Sales Invoice and Payment Entry and report access to Student Fee. Use a company-wide accounting user for Day Closing as the register observes the operator's document restrictions.
- Configure Company, default selling price list, an active non-stock sales Item, income ledger and cost center. Use a two-decimal company currency and matching customer receivable currency. The fee amount is the expected invoice total. Taxes or payment terms that change the total or due date stop billing.
- Confirm Student.customer and Customer.student identify each other. Use the Student Fee wizard only for active, non-cancelled students. Active drafts are included to match the existing school roster. Verify admission approvals before issuing bills.

## First transaction

1. Create a Fee Head such as Tuition. Select the accounting dimensions. Leave the one-time late fee at zero until a policy has been approved.
2. Submit a Fee Structure for the academic year, class, term and head. Use the exact academic term if terms are defined. Enter the **total** amount, first due date, instalment count (1–36) and interval in months. For 10,000.00 over three instalments the schedule is 3,333.34, 3,333.33 and 3,333.33.
3. Choose **Generate fee drafts**. Select a single student first. Zero means all instalments. Run again and verify existing drafts are skipped. Leaving Student blank selects the accessible class. For large intakes process one instalment at a time.
4. Optionally submit a Concession or signed Fee Adjustment for that student, structure and instalment, then select it on the draft. Each bill accepts one of each. Save to recalculate. A zero net bill is recorded as waived without an invoice. For an already posted invoice use ERPNext accounting corrections.
5. Review the posting date. It must be no later than today or the due date. Submit Student Fee and open the resulting Sales Invoice. A posting failure should roll back the fee submission. Do not create another invoice manually.
6. Choose **Collect payment**. ERPNext opens an unsaved Payment Entry. Check mode, bank or cash account and references. For a partial payment, set both the payment and allocated amounts to the amount received. Submit, then print the standard Payment Entry receipt. Refresh the Outstanding Fee Report and the parent portal.
7. Use **Outstanding Fee Report → View → All** for settled and waived items. Current balances use Sales Invoice outstanding amounts. Settled may include credits and write-offs. Collections use submitted Payment Entry allocations for school invoices and their credit notes. Unallocated advances and journal entries are outside the cash register.
8. For a refund, complete the authorized credit note and outgoing customer Payment Entry against that credit note in ERPNext. In Refund, link the original Student Fee, credit note and outgoing Payment Entry. The approver verifies the allocation. This is a verification record and never pays the customer twice. Cancel the verification before reversing source transactions.
9. For Day Closing select the company and posting date, then enter counted net receipts across payment modes. Review collected amounts, refunds and difference. Explain any variance before submission. This is a snapshot. Reopen and reconcile after any backdated changes.
10. To cancel a fee, reverse downstream transactions first. Cancel Student Fee to cancel the linked untouched invoice. Confirm the ledger reversal before generating a replacement.

## Reports and family access

The workspace provides Daily Fee Collection, Class-wise Fee Collection, Outstanding Fee Report, Fee Defaulters, Fee Ageing and Fee Concession Report. Collection dates refer to payment posting dates. Other reports show current balances and applied concessions. The dashboard uses the user's default company.

Visit /parent as a guardian with the Parent role, parent portal enabled and Receives Notifications checked on the linked student. Expand Fees and receipts. The page shows only submitted bills for children resolved by the existing server-side guardian checks, with allocated receipt references and amounts. It does not grant access to accounting documents or offer online payment.

## Scheduled actions

Enable Parent Fee Reminders in School Settings only after testing guardian associations. When enabled, daily jobs create generic in-app alerts before the due date, on the due date and seven days later for outstanding bills. Check Fee Reminder Log. With Late Fee Enabled and a positive fixed amount on the Fee Head, an overdue instalment can generate one late fee **draft**. Review and submit manually. Settlement before approval blocks the late fee.

## Release checks

Run the fee and portal tests on a disposable bench with the app installed. Verify draft generation, submit, part payment, receipt, full settlement, cancelled payment, credit note, refund, closing variance and portal isolation with two independent families. Test the scheduler twice. Check that a second company and unrelated invoices never enter the selected register. Compare against ERPNext's Accounts Receivable and General Ledger before enabling production use.
