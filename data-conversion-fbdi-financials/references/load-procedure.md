# FBDI Load Procedure (Financials)

Grounded in Oracle docs.oracle.com. Core mechanics are stable across 25d/26a/26b; exact step names confirmed against the Financials 26b guide. Re-verify UCM account names and process names against the user's pod version before a cutover.

## The five-step flow (Oracle's own wording)

1. **Download** the Microsoft Excel (XLSM) template for the object and enter the required data.
2. **Run the macro** to generate the comma-separated (CSV) file(s).
3. **Combine** the CSV file(s) into a compressed **ZIP** archive.
4. **Upload** the ZIP to the content repository (UCM).
5. **Load** the data into the interface tables, then run the product import.

### Operational sub-steps

| # | Step | Detail |
|---|------|--------|
| 1 | Download XLSM | From the FBDI guide on Oracle Help Center, click the object's **XLSM** link. |
| 2 | Populate | Enter data in the template's data tabs. |
| 3 | Generate CSV | On the **"Instructions and CSV Generation"** tab, click **Generate CSV File**. The macro writes the CSV(s) and bundles them into a ZIP. |
| 4 | ZIP | Produced automatically by the macro (one or many CSVs). |
| 5 | Upload to UCM | Two methods — see below. |
| 6 | Load to interface tables | Run **Load Interface File for Import**. |
| 7 | Product import | Run the object's import process (e.g. **Import Journals**, **Import Payables Invoices**) — moves data from interface to base tables. |
| 8 | Correct errors | Review logs/output; correct via the object's **ADFdi "Correct Import Errors" spreadsheet** where one exists. |
| 9 | Reload | Regenerate the ZIP for the corrected/rejected records and resubmit. |

### Hard limits (ERP solution guide)

- **≤ 100,000 records** per import, or **5 concurrent** import activities.
- **ZIP ≤ 250 MB**; each file inside the ZIP **≤ 1 GB**.
- Plan large conversions into batches under these caps; batching also limits blast radius when a load fails (see all-or-nothing below).

## UCM upload — two methods

The ZIP lands in **Oracle WebCenter Content (UCM / Universal Content Management)**.

### (a) File Import and Export work area (manual UI)
- **Navigator > Tools > File Import and Export**.
- Search Results > **Actions > Upload**.
- **Browse** to the ZIP, select the **account** (the UCM account for the target import), **Save and Close**.
- Then separately run **Load Interface File for Import**.

### (b) Load Interface File for Import with a local Data File (upload + load in one)
- Submitting the ESS job with the **Data File** parameter pointing to a local file makes the job transfer the ZIP to UCM (via its **Transfer File** child) and then load it — skipping the manual File Import and Export step.

### UCM account naming
Accounts display with slashes in the UI; internally / via RIDC/REST they use **dollar signs**. Financials examples (each import process's doc "Details" section lists its own account — confirm there):
- Account combinations / GL setup: `fin/generalLedger/import` → `fin$/generalLedger$/import$`
- Journals: `fin/journal/import` → `fin$/journal$/import$`
- Federal SAM: `fin/federal/import`
- (SCM contrast: `scm/item/import`)

## The "Load Interface File for Import" ESS job

- **Exact name:** `Load Interface File for Import`.
- **Purpose:** loads external setup/transaction data from a data file in UCM to interface tables.
- **Parameters (both required):**
  - **Import Process** — select the target product import job (e.g. *Import Payables Invoices*).
  - **Data File** — the relative path of the **.zip** in UCM. If it sits in a subaccount, give the full path relative to the predefined account, including subaccounts and file name.
- **Child processes:** **Transfer File** (ZIP → UCM account) and **Load File to Interface** (UCM → interface tables).
- **Submit:** Navigator > **Tools > Scheduled Processes > Schedule New Process > Load Interface File for Import > OK**, set Import Process + Data File, **Submit**. Verify via the **Log and Output** attachment.

## Error handling & reload

**Where errors surface**
- **Load Interface File for Import** ends in error if the load fails on any row; its **Load File to Interface** child ends as error/warning. Check child status + Log and Output attachments.
- Product import phase: review the import **log** and the process **Output** (often an Excel listing rejected rows with Error Message / reason / resolution columns).

**All-or-nothing on load:** if any single row fails during the *load*, all rows loaded by that process are deleted and the entire batch is rejected. → Keep batches small enough to isolate failures.

**Correction / reload**
- *Load (structural/format) errors:* fix the template → regenerate ZIP → re-upload → resubmit Load Interface File for Import until clean.
- *Import errors:* correct rejected records via the **"Correct Import Errors" ADFdi spreadsheet** (e.g. Payables), then **Upload and Import**; or regenerate the CSV/ZIP for the corrected records and resubmit the import.
- **Purge Interface Tables** process clears data from a specific import's interface tables (use to remove bad uploaded data before a clean re-run).
- There is **no special "delta" mode** — a re-run is a corrected resubmission of the failed/rejected records (or the whole batch, since a failed load rejects everything in it). For conversions, this is why you (a) batch, and (b) track which records already loaded so you only resubmit the true remainder.

## Automation alternatives (for scale / repeatable mocks)

- **ERP Integrations REST service:**
  - `importBulkData` — uploads the ZIP to UCM, loads interface tables, and launches the import in **one call** (also decrypts encrypted files). ZIP must include the data file(s) plus a **manifest/property file** with the job name + parameter list.
  - `uploadFileToUCM` — uploads a file to UCM in one step (`DocumentAccount` param).
  - `submitEssJobRequest` — submits the ESS job.
- **Oracle Integration (OIC) ERP Cloud Adapter** — "Import Bulk Data into Oracle ERP Cloud" action wraps the same ZIP + manifest mechanism.
- Oracle explicitly recommends **REST + FBDI** for high volume. Useful to script repeated mock-conversion loads.

**Unconfirmed (do not state as fact):** a user-submittable scheduled process literally named "Import Bulk Data using FBDI" (confirmed only as the `importBulkData` REST op + OIC action); any formal deprecation of the manual File Import and Export path (still current in docs).

## Sources
- https://docs.oracle.com/en/cloud/saas/financials/26b/fauus/run-the-load-interface-file-for-import-process.html
- https://docs.oracle.com/en/cloud/saas/financials/25d/fafcf/correcting-import-load-process-errors-explained.html
- https://docs.oracle.com/en/cloud/saas/financials/25d/fappp/how-payables-standard-invoice-import-data-is-processed.html
- https://docs.oracle.com/en/solutions/import-data-for-enterprise-resource-planning/generate-file-based-data-import-fbdi-file.html
- https://docs.oracle.com/en/cloud/saas/supply-chain-and-manufacturing/25d/faspf/erp-integrations-rest-service.html
