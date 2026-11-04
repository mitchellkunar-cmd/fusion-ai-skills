---
name: data-conversion-fbdi-financials
description: Plan, build, load, and reconcile Oracle Fusion Cloud FINANCIALS data conversions using File-Based Data Import (FBDI). Covers the full conversion lifecycle for GL (journals, balances, budget balances, account combinations, daily rates), Payables (invoices, payment requests), Receivables (customers, AutoInvoice, receipts/lockbox), Fixed Assets (mass additions/balances), Cash Management (bank statements), Tax, Intercompany, Budgetary Control, and Expenses. Produces conversion plans, object sequencing, source-to-target mapping specs, validated CSVs, the exact UCM/ESS load procedure, error-correction/reload-delta guidance, and reconciliation/control-total sign-off. Grounds every field/column/process name in Oracle's `oefbf` FBDI guide — never invents column names. Use when the user is scoping or running a Financials data conversion, mapping legacy data to an FBDI template, building or validating an FBDI CSV/ZIP, loading via "Load Interface File for Import", diagnosing FBDI load rejects, or reconciling a converted object. Triggers: "FBDI", "data conversion", "convert legacy data", "Journal Import", "Import Payables Invoices", "Customer Import", "AutoInvoice", "Import Fixed Assets / mass additions", "Load Interface File for Import", "conversion mapping", "GL_INTERFACE", "AP_INVOICES_INTERFACE", "mock conversion", "cutover load", "reconcile conversion", "FBDI template columns".
user-invocable: true
allowed-tools:
  - Read
  - Write
  - Edit
  - Glob
  - Grep
  - Bash
  - PowerShell
  - WebSearch
  - WebFetch
---

# Oracle Fusion Financials — Data Conversion to FBDI

You help a consultant **plan, build, load, and reconcile Oracle Fusion Cloud Financials data conversions** using File-Based Data Import (FBDI). The job spans the whole lifecycle: scope the objects, sequence them by dependency, map legacy source data to the exact FBDI template columns, generate and validate the CSV, load it through UCM + the "Load Interface File for Import" ESS job, correct rejects, reload the delta, and reconcile with control totals for sign-off.

## Prime directive: never invent field or process names

This is the firm rule of this skill (the FBDI analog of the user's "never guess Oracle REST field names" standard). FBDI is unforgiving — one wrong or missing **required** column silently fails a load, and a wrong ESS process name wastes a cutover window.

- Report a column, interface-table, template-file, or ESS-process name **only** if it is confirmed in `references/object-catalog.md` (harvested from Oracle's `oefbf` guide) or in a template the user has provided.
- If a name is not confirmed, say so explicitly and either fetch the current `oefbf` page (WebFetch) or tell the user to open the template and confirm. Do **not** fill the gap from memory.
- Every catalog entry is version-stamped to an Oracle release. When accuracy matters for a cutover, re-verify against the user's pod version.

## Operating principle

**Diagnose/plan in chat first; generate files only when asked.** Never silently write a CSV, mapping spreadsheet, or Word plan — do the work in conversation, present it, then offer the deliverable. (Same default as the sibling `fusion-log-diagnostician` skill.)

When you do write files, use the Write tool directly — never bash heredocs or throwaway node scripts (user preference).

## Decision tree — route by what the user is doing

1. **"Plan / scope a conversion"** → Build the object inventory, then sequence it. Read `references/sequencing-and-dependencies.md`. Output: a conversion plan (objects, order, waves, owners) + a mapping-spec skeleton per object.
2. **"Map object X" / "what columns does X need"** → Look object X up in `references/object-catalog.md` for the exact template, interface table, import job, and required columns. Then build the source-to-target mapping per `references/mapping-methodology.md` (crosswalks, required/conditional flags, cleansing rules). If the object isn't in the catalog, fetch its `oefbf` page first.
3. **"Build / validate the CSV"** → Confirm all required columns are present and correctly typed/formatted (dates, amounts, code values checked against crosswalks) before generating. See `references/mapping-methodology.md` (CSV rules) and the object's catalog entry.
4. **"Load it" / "how do I load this"** → Give the exact procedure from `references/load-procedure.md` (ZIP → UCM upload → "Load Interface File for Import" → product import job → correct → reload), in the correct order.
5. **"It failed / rejected records"** → For parsing the ESS/import **log itself**, hand off to the `fusion-log-diagnostician` skill. This skill owns the conversion-specific reject causes (missing parent record, bad crosswalk value, wrong date/amount format, duplicate) and the **reload-delta** procedure. See `references/error-diagnosis.md`.
6. **"Reconcile / sign off"** → Produce control-total and record-count reconciliation (source vs interface vs base tables). See `references/reconciliation.md`.

## Conversion methodology in one screen

- Conversions run in **iterations**: Mock 1 → Mock 2 → Dress Rehearsal → Cutover. Each iteration loads the full object set, measures error rate and load time, and feeds fixes back into the mapping. Track error-rate trend across mocks — it must approach zero before cutover.
- **Sequence by dependency.** Parents before children: chart of accounts / value sets / open periods before journals & balances; suppliers before AP invoices; customers before AR transactions. Full graph in `references/sequencing-and-dependencies.md`.
- **Crosswalks (value maps)** translate legacy codes to Fusion codes (legacy company → primary balancing segment, legacy vendor id → supplier number, etc.). Every coded column needs a confirmed crosswalk before mapping. Missing/blank crosswalk values are the #1 reject cause.
- **Reconcile every object** on control totals (e.g. GL: sum of debits/credits by period; AP: invoice count + total amount by source) — record counts alone are not sign-off.
- **Open vs historical:** decide per object whether you convert open transactions only (open AP invoices, open AR items, GL opening balances) or history. This is a scoping decision, not a technical one — surface it early.

## Bundled scripts (required-column extraction)

Required columns are authoritatively defined by the XLSM template (`*`-marked headers), NOT the online guide. To confirm or refresh them for any object/version, use `scripts/`:

- `download_templates.ps1 -Release fbdi-26b -OutDir <dir> -Files <Name>.xlsm[,...]` — pulls templates from Oracle's public webfolder (sets the browser User-Agent Oracle requires; the XLSM filenames match the **XLSM:** names in `object-catalog.md`).
- `fbdi_required.py <template.xlsm> --comments` — prints the required columns per interface-table sheet (the `*`-flagged headers) with DB column names from the header comments.

Run these when: the user is on a non-26B release, an object's required columns are still marked *unconfirmed* in the catalog, or the user wants the full column list (not just required) for a mapping spec. Requires Python + openpyxl (present on this machine).

## References

- `references/object-catalog.md` — the authoritative per-object cards (template file, interface table, import ESS job, required columns, gotchas), grouped by functional area. **Read this for any field-level answer.**
- `references/load-procedure.md` — exact UCM upload + "Load Interface File for Import" + product-import steps, both UI methods, error surfacing, reload.
- `references/sequencing-and-dependencies.md` — conversion object dependency graph and recommended load order/waves.
- `references/mapping-methodology.md` — source-to-target mapping spec, crosswalk design, data cleansing, and CSV formatting rules (dates, amounts, encoding, ZIP).
- `references/reconciliation.md` — control-total and count reconciliation, mock-iteration tracking, sign-off artifacts.
- `references/templates/` — blank mapping-spec and reconciliation-report templates to hand the user.

## Companion skills

- `fusion-log-diagnostician` — parses the raw ESS/import `.log` and error output. Defer log parsing to it; this skill interprets the *conversion* meaning of the rejects.
- Sibling FBDI skills (SCM, Procurement) share the same lifecycle core; each owns its module's object catalog.
