# Output Conventions & Script Usage

## Workflow

1. Copy the log (and source CSV, if any) paths. Work in the session scratchpad.
2. Run `parse_collection_log.py` to produce `errors.json` + `meta.json`. Check `reconciles_to_footer` before showing the user anything — a log that did not reconcile must be reported as a partial read, never as a clean count.
3. For a full cycle deliverable, run `build_full_report.py --cycle cycle.json --indir parsed/`. That is the default report format; it computes every total itself and refuses to save if the appendix does not reconcile. See `full-detail-report.md`. The single-log `build_report_docx.py` / `build_report_xlsx.py` remain for one-off transfer-order worklists.
3. Present the diagnosis in chat. **Stop here unless the user wants files.**
4. On request, run `build_report_docx.py` and/or `build_report_xlsx.py`, writing to the user's chosen location (default: their Downloads folder).

## Running the scripts

```bash
cd <scratchpad>
python parse_collection_log.py --log "C:\...\607830.log" --csv "C:\...\TransferOrder.csv" --outdir .
python build_report_docx.py --outdir . --dest "C:\Users\mkunar\Downloads\Report.docx"
python build_report_xlsx.py --outdir . --dest "C:\Users\mkunar\Downloads\Report.xlsx"
```
- `--csv` is optional. Without it, the parser still classifies and counts errors by the primary key column; with it (and entity `TRANSFER_ORDERS`), it resolves true culprit orgs and adds item numbers.
- The builders read `errors.json`/`meta.json` from `--outdir`.

## Data contract

`meta.json` fields: `entity`, `refresh`, `considered`, `valid`, `error`, `deleted`, `truncated` (bool), `key_columns` (list), `has_enrichment` (bool), `source_csv`.

`errors.json` is a list; each record has the raw key columns (named by the log header) plus `code` (ERROR_REC/WARNING_REC) and `message`. When enrichment ran, transfer-order records also carry `item`, `from_org`, `recv_org`, `variant` (FROM_ORGANIZATION_CODE | ORGANIZATION_CODE), `missing_in` (Source org | Receiving org), and `culprit_org`.

## Deliverable structure (match this for any hand-built output too)

**Word** — navy headings, then:
1. Title + run stats (considered / valid / rejected / deleted; source files).
2. "What this report covers" + the receiving-vs-source caveat when relevant.
3. "The two error types" — the log message, plain-language meaning, and which org to fix, for each.
4. "Summary — where the fixes are needed" — culprit-org table (source vs receiving split, totals; highlight clusters ≥5).
5. "Full error detail — all N rejected lines" — one row per rejection, with the true culprit org highlighted.
6. "How to fix" — numbered remediation, ending with re-run-collection order.
7. Footnote on any separate source-file corruption issue.

**Excel** — two tabs:
- *Summary by Org*: culprit org, errors-as-source, errors-as-receiving, total; clusters ≥5 shaded; a TOTAL row; frozen header.
- *Error Detail*: `#`, Order Number, Line, **Item Name (text format)**, Source Org, Receiving Org, Error Type (plain language), Attribute Flagged, Item Not Set Up In, Org to Fix, and blank **Fixed? (Y/N)** + **Notes** working columns; AutoFilter on; header frozen.

## Non-negotiables

- **Item numbers as text** in Excel (`number_format = "@"`), so 15-digit IDs never render as `2.65E+14`.
- Sort the detail by where the fix belongs (Source first, then Receiving), then by culprit org, then order/line — so the worklist reads as a to-do.
- Never invent counts: totals must tie to the log footer. If the log was truncated, say so and label displayed rows as a sample.
