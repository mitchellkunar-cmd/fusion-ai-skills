# FBDI Error Diagnosis & Reload

This skill owns the **conversion meaning** of load/import errors and the reload procedure. For parsing the raw ESS `.log`/output file itself, hand off to the **`fusion-log-diagnostician`** skill and bring its findings back here.

## Two failure stages — diagnose them differently

1. **Load Interface File for Import fails** (data never reached interface tables). Cause is structural/format: wrong column order, deleted template column, bad ZIP, encoding, wrong date/number format, control-file mismatch. **All-or-nothing:** any bad row rejects the *entire batch* and loaded rows are deleted. → Fix the template/CSV, regenerate the ZIP, reload.
2. **Product import fails/rejects** (data loaded to interface but rejected on import, e.g. Import Payables Invoices). Cause is business/data: missing parent, invalid crosswalk value, closed period, duplicate, failed validation. → Correct the rejected records (ADFdi "Correct Import Errors" spreadsheet where available, or regenerate for the rejects) and reimport.

Always determine **which stage** failed first — the fix is completely different.

## Common conversion reject causes (product-import stage)

| Symptom | Root cause | Fix |
|---|---|---|
| "Supplier/customer not found" | Parent master not loaded, or vendor/customer crosswalk value wrong/blank | Load parent first (sequencing); complete crosswalk |
| "Invalid account combination" / CVR violation | COA value not loaded, or combination fails a cross-validation rule | Load segment values (Wave 0); check CVR |
| "Period not open" | GL/subledger period closed for the accounting date | Open the period, or fix the date |
| "Duplicate invoice/transaction" | Re-running a batch that partially succeeded; or true source dup | Reload only the true remainder; dedupe source |
| "No rate found" | Daily rate missing for currency+date | Load Daily Rates first |
| Row silently missing | Child `*_ID` didn't match a header (e.g. line `INVOICE_ID` ≠ header) | Fix key linkage in source |
| Garbled long ID | Excel scientific-notation corruption | Store IDs as text, regenerate |

## Reload / delta discipline

There is **no built-in delta mode** — a re-run is a corrected resubmission. For conversions:

- **Batch by natural key** (period, LE, source system, letter range) so a failure isolates and you reload one batch, not everything.
- **Track load state per record** (loaded-ok / rejected / not-yet). After a partial success, resubmit only the true remainder to avoid duplicate-key rejects.
- **Purge Interface Tables** to clear a bad upload from the interface tables before a clean re-run.
- Re-run the **same reconciliation** (below) after every reload; the error rate must trend to zero across mocks.

## When to call fusion-log-diagnostician

Hand it the raw ESS `.log`/output when you need: the exact rejected-row list with error messages, the real vs. benign warning split, truncation-cap handling (large logs report only a sample), or FBDI source-file corruption checks. It returns the itemized rejects; this skill maps them to the conversion fix and reload plan.
