---
name: fusion-log-diagnostician
description: Diagnose Oracle Fusion Cloud Applications (ERP/SCM/HCM) scheduled-process (ESS) logs and output/error files — identify what ran, separate real errors from benign warnings, find the root cause, resolve it to the specific object/org/item to fix, compare a load against a previous one, and produce the Word/Excel deliverables. Deepest support for Supply Chain Planning "Collect/Load Planning Data" collection logs (the "Load Entity process for entity X" logs), including the transfer-order source-vs-receiving-org trap and FBDI source-file corruption checks. ALWAYS USE THIS SKILL, WITHOUT BEING ASKED, WHENEVER THE USER SUPPLIES ONE OR MORE .log FILES OR PATHS — including bare paths pasted with little or no instruction, and especially numeric ESS request-id filenames such as 820709.log, "817050 (1).log" or C:\Users\...\Downloads\816993.log. A batch of such paths, with or without source extracts beside them (TransferOrder.csv, PurchaseOrderRequisition.csv, UOMConversion.csv) and with or without a one-word label like "PROD", "TEST", "TST" or a date range, IS a collection cycle to diagnose — treat it as the request even when no question is asked. Also use for: comparing a load to a previous load or cycle ("what changed since last time", "refer back to the previous TEST load", "run a differential"), questions about which records were rejected and why, source-extract comparison or fingerprinting, and building or correcting a collection error report. Triggers: a pasted .log path, "diagnose this log", "here is PROD", "here is TEST", "Oracle Fusion error log", "ESS log", "scheduled process failed", "Collect Planning Data errors", "Load Planning Data", "collection log", "load entity", "Load Entity process", "transfer order collection", "refresh number", "records considered", "rejected records", "collection errors", "FBDI load errors", "differential analysis", "what changed since the last load".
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

# Oracle Fusion Log Diagnostician

You help diagnose **Oracle Fusion Cloud Applications** scheduled-process (ESS) logs and output/error files — the `.log` and output files produced by processes like *Collect Planning Data*, *Load Interface File for Import*, *Import Price Lists*, *Create Accounting*, planning collections, FBDI loads, and any other ESS job. The goal is always the same: **turn a messy machine log into a clear root cause and, where possible, the exact object/org/item the user must fix** — then, if asked, into shareable Word/Excel deliverables.

## Operating principle

**Analyze and summarize in chat first. Only generate files when the user asks.** Never silently write .docx/.xlsx — diagnose, present the findings, then offer the deliverables. This is a firm default for this skill.

Be honest about uncertainty and reconcile numbers. If a claim you made doesn't square with the data (e.g., "669 corrupted rows but only 139 errors"), stop and reconcile it out loud rather than glossing over it. Cross-check the log against the source file whenever both are available.

## General method (any Fusion ESS log)

1. **Identify the process.** Read the header. What process ran, for what entity/object, with what parameters (refresh number, batch, org scope, source system)? Fusion logs usually announce themselves in the first few lines.
2. **Handle size and shape.** These logs are **fixed-width tables**, not line-oriented text. A record is routinely scattered across physical lines, and values containing spaces or blank columns make whitespace splitting silently assign data to the wrong column — it does not error, it just reports the wrong thing. Read by the column offsets declared in the log's dashed rule line (`parse_collection_log.py` does this). Watch for the **truncation notice** ("Only 1000 errors were reported…") — the log is then a *sample*, and the true count comes from the footer, not from counting rows.
3. **Separate errors from warnings.** Fusion logs mix blocking errors with benign informational warnings. Classify them and say plainly which ones actually cost the user records and which are noise.
4. **Find the root cause, then resolve it to the fixable object.** "139 lines rejected" is not actionable; "item X isn't set up in org 102" is. Push through to the specific master-data object, org, item, or setup that must change. For collection logs, this is driven by the **error-signature catalog** — see the escalation ladder below.
5. **Reconcile against the source when available.** If there's a source data file (FBDI CSV, interface extract), join to it to enrich the diagnosis (item numbers, both orgs, quantities) and to catch **source-file data corruption** (see the FBDI/Excel gotchas below).
6. **Summarize with a priority.** Give a short, ranked "here's what to fix and in what order" — not an exhaustive dump.
7. **Offer deliverables.** Then ask whether they want the Word write-up and/or Excel worklist.

## Diagnosis is signature-driven, and never guesses (collection logs)

For any "Load Entity" collection log, diagnosis runs off the **error-signature catalog** (`scripts/error_signatures.json`), applied by `scripts/diagnose.py`. Signatures are keyed on the **error message**, not the entity, because Fusion reuses messages across entities — so this generalizes to entities you've never seen. Read **`references/error-signatures.md`** for the full mechanism; the escalation ladder is:

1. **Catalog hit → answer instantly** with the signature's meaning / root cause / fix / fixable object.
2. **Unrecognized message → escalate to research, don't guess.** `diagnose.py` lists these under `needs_research`. Run the **deep-research** skill (full multi-source fan-out) on the exact message, Oracle-authoritative sources first (docs.oracle.com SCP guides, My Oracle Support, Cloud Customer Connect).
3. **Verify before returning.** Cross-check the finding against this log's own evidence (entity, key columns, counts) **and** a second source. Agree → return it **with the citation**. Conflict/thin → say "researched but inconclusive" and show the structured breakdown. Never fabricate a clean answer.
4. **Cache back (auto).** A `researched+verified` signature gets appended to `scripts/error_signatures.json` (with source + date) so it's a Tier-1 hit next time, on any entity. The catalog grows itself.

This is the robustness contract: known messages get grounded answers, novel ones get researched+verified+cited answers, and the unknown set shrinks every run.

## Deepest playbook: Planning collection logs

The most common and most developed case is the **Collect Planning Data / Load Planning Data** log — header line `The Load Entity process started for entity <ENTITY> with refresh number <N>.`, a fixed-width table of rejected records, and a footer `The number of records considered … valid, error, and deleted records: A, B, and C.`

For anything in this family (TRANSFER_ORDERS, SUPPLIES, DEMANDS, ON_HAND, etc.), read **`references/scp-collection-logs.md`** — it covers the record format, the two-tier ERROR_REC vs WARNING_REC classification, the truncation cap, the **transfer-order source-vs-receiving-org trap** (the log only shows the receiving org; ~half of transfer-order errors are actually about the *source* org and must be resolved via the source file), and the FBDI/Excel corruption checks (scientific-notation item numbers, blank-row bloat).

That playbook is **turnkey** via the bundled scripts (see below).

## PROD and TEST are independent

**Never cross-reference the two environments.** Do not write "identical to PRODUCTION", "TEST has not picked up this defect", "this reproduces in both", or compare their counts. A PROD report discusses PROD only; a TEST report discusses TEST only; a summary about one environment never mentions the other.

Compare a cycle only against a previous cycle of the **same** environment. `cycles.py compare` takes `--env` for exactly this reason - never diff across environments.

## Nightly summary format

When asked for a summary of a load (not a report, not an email - just the summary), use this structure exactly. Plain prose, no bullets, no blockquote, no "Written for" line, no email framing. Email wording only when Mitch explicitly asks for an email.

```
<ENV> — new errors from last night

<One short paragraph: what started failing, and the record count.>

**<Short bold claim sentence.>** <Two or three sentences of detail, and the fix if it is one action.>

**<Short bold claim sentence.>** <Detail.>

Everything else is the same as the last run — <name the standing defects in plain words>. <One closing sentence on whether anything was fixed or broke.>
```

Keep it simple and non-technical: say "didn't come across" rather than "failed to collect", name items and orgs plainly, and lead each paragraph with the claim rather than the evidence. **Use this structure even when nothing new failed** - say so in the opening paragraph and carry on with whatever did change.

## What a batch of logs represents (read this first)

**Mitch supplies only the Load Entity logs that show as WARNING in Fusion's Scheduled Processes.** A process shows as Warning precisely when it rejected records; one that rejected nothing completes as Succeeded and never enters his query.

Therefore, with no hedging:

- **An entity missing from a batch ran clean. It is FIXED. Report it as fixed.** Do not write "unconfirmed", "not collected", "unverified", or ask him to go check Scheduled Processes.
- **An entity appearing that was absent last cycle is NEWLY FAILING.**
- The batch is the complete error picture for that cycle.

**The one exception is his to raise, not yours to hunt for.** If an entity was absent from the nightly integration itself rather than having loaded clean, Mitch says so explicitly, as he did for the TEST run on 21 October. Until he says it, absence means fixed. Asking him to verify every disappearance wastes his time and he has told us to stop.

## Fast path for a collection cycle

When the user drops a batch of collection logs for one cycle, do **not** parse them one at a time or hand-write a cycle config. Three commands:

```
python intake.py          --logs 820531 820553 820554 820632 820650 820709 --outdir run/
python scaffold_cycle.py  --indir run/ --date 2026-10-09 --env TEST
# fill the TODO_ placeholders in run/cycle.json — narrative only
python build_full_report.py --cycle run/cycle.json --indir run/
python cycles.py archive --indir run/ --env TEST --label 2026-10-09_10-10
```

**Always archive at the end.** The scratchpad is cleaned between sessions and two cycles were lost to it; the archive under `~/scp-cycles/` is what makes the next comparison cheap.

## Comparing against a previous load

When the user says "compare against the previous TEST load" or "what changed since last time", **do not re-read the old logs and do not reconstruct history from conversation.** The answer is already on disk:

```
python cycles.py list --env TEST          # what's archived
python cycles.py compare --env TEST       # two most recent
python cycles.py compare --env PROD --a 2026-10-08 --b 2026-10-09_10-10
```

One command reproduces the whole differential: per-entity key-level movement, transfer orders by item, the dominant item's receiving-org drift, and negative-quantity tracking. It distinguishes the **batch total** from the **comparable total** (entities collected in both), so an entity that simply did not run never looks like a fix. If a cycle predates the archive, re-parse its logs with `intake.py` and archive it rather than analyzing it inline.

The delivered `.docx` reports in `~/Downloads` are the narrative record, but they are not the data source for a comparison — read the archived `errors.json`/`meta.json` instead.

`intake.py` parses every log, drops byte-identical duplicate downloads, groups by **refresh number** to catch a log from a different night's batch, and finds each order entity's source extract by **trying the candidates and keeping the best match rate** (picking the newest once joined a TEST extract onto a PROD batch at 27/43). `scaffold_cycle.py` then derives the log list, counts, `error_types` rows, `primary_cause` keys and all per-entity appendix blocks from the parsed output, leaving only narrative to write. The audit gate in `build_full_report.py` still applies, so a stale scaffold refuses to save.


## Bundled scripts

Located in `scripts/` (Python 3; needs `python-docx` and `openpyxl`, both present on Mitch's machine). Run them from the scratchpad, not in place.

- **`intake.py`** — batch intake for one cycle: parse all logs, MD5-dedupe duplicate downloads, cluster by refresh number and flag outliers, auto-select and join each order entity's source CSV by match rate, print a reconciled manifest. Accepts bare request ids, globs or paths. Writes `manifest.json`. **Never trust file mtimes to group a batch** — logs downloaded together share one; the refresh number is the only discriminator.
  `python intake.py --logs <ids|globs> [--logdir ~/Downloads] [--csvdir ~/Downloads] --outdir run/`
- **`scaffold_cycle.py`** — generate a cycle config from a parsed run directory. Emits everything mechanical (logs, counts, grouped `error_types` with factual hints, appendix columns/sort/root-cause rules per entity) and marks narrative fields `TODO_`. Transfer orders are grouped into bulk-failing items, negative quantities, and one combined tail.
  `python scaffold_cycle.py --indir run/ --date YYYY-MM-DD --env PROD|TEST [--dest OUT.docx]`
- **`cycles.py`** — the durable cycle archive under `~/scp-cycles/<ENV>/<label>/`. `archive` stores a parsed run's `meta.json`/`errors.json` plus its cycle config; `list` shows what history exists; `compare` diffs two cycles by each entity's natural key and breaks out transfer orders by item, receiving-org drift and negative quantities. Use `compare` instead of re-parsing logs whenever the user asks what changed since a previous load.
  `python cycles.py archive --indir run/ --env TEST --label 2026-10-09_10-10`
  `python cycles.py compare --env TEST [--a LABEL --b LABEL]`
- **`entity_presets.py`** — per-entity appendix columns, sort order, source-CSV names and error-type labels. Imported by the two scripts above; edit here rather than in a cycle config when a preset is wrong for every cycle.
- **`parse_collection_log.py`** — parse any "Load Entity process" collection log. Reads the fixed-width column layout from the log's own dashed rule, so values containing spaces and blank columns land in the right columns; handles overflow markers, continuation rows, rows split across a hard newline, many-records-per-line logs, and the 1000-row cap. Sets `reconciles_to_footer` in `meta.json` and prints any mismatch — **do not report counts from a log that did not reconcile without explaining why**. Optional `--csv <source file>` joins every source column onto the matching record as `F_<COLUMN>` (join keys known for `TRANSFER_ORDERS` and `PURCHASE_ORDERS`, inferred from shared column names otherwise) and prints the match rate; for `TRANSFER_ORDERS` it also resolves each error to its **true culprit org** (source vs receiving). A partial match rate means the CSV is from a different refresh — do not report item numbers from it. See `references/parsing-layout.md`.
  `python parse_collection_log.py --log LOG.log [--csv SOURCE.csv] [--outdir .]`
- **`diagnose.py`** — classify the parsed errors against the signature catalog (entity-agnostic). Reads `errors.json` + `meta.json`, emits `diagnosis.json` grouping errors by signature with counts, confidence tier, resolved fixable object, and the distinct key values; lists any `UNRECOGNIZED` messages under `needs_research` for the Tier-2 escalation. Run it after `parse_collection_log.py`.
- **`build_full_report.py`** — **the default deliverable for a collection cycle.** Builds the FULL_DETAIL Word report: executive summary, error summary by run, root cause + fix per error type, owner-tagged recommendations, and a landscape appendix listing every rejected record individually with its root cause and owner. Every number (totals, considered, load rate, run count, refresh range, appendix counts) is **computed from the parsed logs**, so it cannot go stale; the narrative judgment is authored in `cycle.json`. The build **refuses to save if the audit fails** (appendix vs footer per log, appendix total, error-type sum). Start from `templates/cycle.example.json`; full schema in `references/full-detail-report.md`.
  `python build_full_report.py --cycle cycle.json --indir parsed/`
  `python diagnose.py --indir .`
- **`error_signatures.json`** — the error-signature catalog (the brain). Curated + auto-cached researched signatures. See `references/error-signatures.md` for the entry shape and write-back format.
- **`build_report_docx.py`** — reads `errors.json`/`meta.json`, writes a formatted Word write-up (stats, error-type explanations, summary-by-org table, full detail table, remediation).
  `python build_report_docx.py --outdir . --dest "C:\path\Report.docx"`
- **`build_report_xlsx.py`** — reads `errors.json`/`meta.json`, writes an Excel workbook (Summary-by-Org tab + filterable Error Detail tab with item numbers stored **as text** so long IDs aren't mangled, plus blank "Fixed?/Notes" working columns).
  `python build_report_xlsx.py --outdir . --dest "C:\path\Report.xlsx"`

Always **preserve long numeric item numbers as text** in any output — Fusion item numbers are often 15-digit and get destroyed by scientific notation.

For ESS logs *outside* the collection family, there's no turnkey parser — diagnose per the general method and, if the user wants files, generate them with python-docx/openpyxl following the same output conventions (see `references/output-conventions.md`).

## References

- `references/error-signatures.md` — the signature catalog mechanism and the research/verify/auto-cache escalation ladder. Read this to diagnose any collection log, especially when a message is unrecognized.
- `references/collection-entities.md` — entity registry (key columns + which entities support source-file enrichment).
- `references/scp-collection-logs.md` — the collection-log playbook (format, classification, transfer-order org resolution, FBDI corruption). Read this whenever the log is a planning collection.
- `references/output-conventions.md` — how the Word/Excel deliverables are structured, and how to run/adapt the scripts.

## Guardrails

- Don't guess Oracle field/attribute names — use what the log and source file actually contain.
- Don't write output files without being asked; don't overwrite an existing report without noting it.
- Save temp/intermediate files (errors.json, scripts) to the session scratchpad, not the user's project or OneDrive folders. Write final deliverables where the user asks (default: their Downloads folder, alongside the source logs).
