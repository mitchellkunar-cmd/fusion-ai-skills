# The FULL_DETAIL cycle report

`scripts/build_full_report.py` is the default deliverable for a client-cycle
collection cycle: executive summary, error summary by run, root cause and fix per
error type, owner-tagged recommendations, and a landscape appendix listing **every**
rejected record individually with its root cause and owner.

## Run it

```bash
# 1. parse every log (add --csv where a source extract exists)
python parse_collection_log.py --log 774751.log --csv "Transfer Orders (10)/TransferOrder.csv" --outdir parsed/774751
python parse_collection_log.py --log 774504.log --outdir parsed/774504
# ... one per log

# 2. classify (optional but recommended - fills in root cause for anything the
#    cycle file does not author)
python diagnose.py --indir parsed/774751

# 3. build
python build_full_report.py --cycle cycle.json --indir parsed/
```

Run `scaffold_cycle.py` to generate a cycle JSON skeleton, then fill in the TODO fields.

## The split that matters

**Computed from the parsed logs — never authored:** total records, records
considered, load rate, run count, refresh range, the error-summary-by-run table,
every appendix table and its row counts, the appendix total, the enrichment match
rates, and the methodology paragraph.

This exists because the report used to be built by copying the previous cycle's
script and editing it. Five numbers survived that copy into a draft of the
2026-09-23 report — "222 records", "247,811 considered", "99.91%", "refresh
35028-35069", "9 collection runs" — all of them the *previous* cycle's values, all
of them wrong, none of them flagged by anything. Numbers that are derived cannot
go stale.

**Authored in `cycle.json` — the judgment:** which findings matter, the
cycle-over-cycle story, root cause and fix per error type, the recommendations,
ownership. Those need someone reading the data.

## The audit is a gate, not a report

The build refuses to save when:

- any log's appendix row count differs from its footer error count (unless that
  log is truncated at the 1,000-row cap)
- the appendix total differs from the parsed total
- the authored `error_types` counts do not sum to the batch total
- any log did not reconcile to its footer during parsing

`--force` saves anyway and still prints the failures. Use it only when the reason
is understood and stated in the report.

## cycle.json

Required: `date`, `logs` (log ids, in the order the appendix should read).

Optional top level: `environment`, `environment_label`, `environment_note`,
`dest`, `closing_note`, `concentration`, `ownership_note`, `executive_points[]`,
`primary_cause{log: text}`, `error_types[{type, log, count, root_cause, fix}]`,
`recommendations[]`, `ownership_key`, `methodology_note`, `appendix_order[]`.

Per log under `appendix`:

| key | effect |
|---|---|
| `title` | overrides the entity name in the table heading |
| `label` | short descriptor inside the parentheses: `(25 records - duplicate category)` |
| `via` | suffix after a pipe, for how the data was resolved |
| `note` | maroon italic note under the table |
| `owner` | fixed owner for every row; otherwise taken from the signature's `owner` |
| `columns` | explicit `[{header, field}]`; otherwise inferred from what the entity emits |
| `keep_blank_columns` | keep columns blank on every record, rendering them `(blank)` — use when the blank IS the finding |
| `sort` | field list; `_bucket` sorts by which `root_cause_rules` entry matched |
| `root_cause_rules` | ordered `[{when: {FIELD: value or [values]}, text}]`, last entry with no `when` is the default |

`root_cause_rules` text may contain `{FIELD}`, which resolves per record — so one
rule can still name the specific org: `"Item not valid/collected in receiving org
{ORGANIZATION_CODE}"`.

Records matching no rule fall back to the catalog signature's root cause, so every
record is explained even on a cycle where nothing was authored for that entity.

## Columns

Inferred columns come from what the entity actually emits, plus any `F_` columns
from a joined source file, dropping columns blank on every record. Only report a
field as the log's own if it is *not* `F_`-prefixed — `F_` means it came from the
CSV, not the log.

## Carrying a cycle forward

Copy the previous `cycle.json`, change `date`, `logs`, `dest`, and rewrite the
narrative. Do **not** carry a number forward in prose without re-deriving it —
the concentration statement and the cycle-over-cycle counts in `executive_points`
are free text and the audit cannot check them.
