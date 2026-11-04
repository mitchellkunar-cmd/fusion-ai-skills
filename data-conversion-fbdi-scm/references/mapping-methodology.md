# Source-to-Target Mapping, Crosswalks & CSV Rules

How to turn legacy data into a loadable FBDI file that passes on the first serious attempt.

## The source-to-target mapping spec (one per object)

For each FBDI object, build a mapping spec with one row per **target** column (columns come from the XLSM template / interface-table guide — never from memory). Columns of the spec:

| Field | Meaning |
|---|---|
| Target column | Exact FBDI/interface column name |
| Required? | Required / Conditional (state the condition) / Optional — from the interface-table guide or template |
| Source field | Legacy table.column, or "derived", or "constant", or "crosswalk" |
| Transformation | Trim, pad, date reformat, sign flip, concatenation, lookup |
| Crosswalk | Name of the value-map table, if the value is a coded field |
| Default | Value when source is null |
| Notes | Edge cases, sample values |

Keep the spec's target-column order identical to the template. A blank template file is in `templates/mapping-spec-template.csv`.

## Crosswalks (value maps) — the #1 reject source

A crosswalk translates a legacy code to its Fusion equivalent. Every coded column needs one, and it must be **complete and validated** before you generate the CSV.

- Typical crosswalks: legacy company/cost-center/account → COA segment values; legacy vendor id → Fusion supplier + site; legacy customer id → account/site; legacy currency → ISO code; legacy payment terms → Fusion terms; legacy UOM, tax code, category.
- **Validate the crosswalk target actually exists in Fusion** (the value was loaded in Wave 0/1). A crosswalk that maps to a value not yet configured just relocates the failure.
- Track crosswalk coverage: `% of distinct source values mapped`. Unmapped values = guaranteed rejects. Report the unmapped list back to the business — do not silently default them.
- Keep crosswalks in version-controlled files, one per domain. They are reused across every mock.

## Data cleansing (do before mapping, not during load)

- **Dedupe** master data (suppliers, customers) on natural keys before assigning Fusion numbers.
- **Trim/normalize** whitespace, case, leading zeros. Decide leading-zero policy per field and apply consistently (accounts, item numbers).
- **Standardize dates** to the target format up front (see below).
- **Resolve orphans**: transactions whose parent (supplier/customer/account) is missing must be fixed or excluded before load — they will reject as a batch.
- **Range/domain checks**: amounts within currency precision, dates within open periods, lengths within column limits.

## CSV & file formatting rules (where silent failures hide)

- **Generate the CSV with the template macro**, not by hand — the macro emits the exact column set/order the control file expects. Hand-built CSVs drift from the control file and fail the load.
- **Do not add, delete, or reorder template columns.** Hiding/skipping unused columns is allowed; deleting them breaks the positional load.
- **Dates:** use the format the template specifies (commonly `YYYY/MM/DD`, e.g. Intercompany). Confirm per object; a wrong date format is a top reject cause.
- **Numbers:** no thousands separators; respect currency precision; watch sign conventions (credits negative where required).
- **Long numeric IDs (item, account, invoice numbers):** keep as **text** so Excel doesn't convert 15+ digit values to scientific notation and corrupt them. (This exact corruption is a documented FBDI trap — see the `fusion-log-diagnostician` skill.)
- **No embedded newlines** (`chr(10)`/`chr(13)`) in descriptive/DFF fields (AutoInvoice rejects them).
- **Encoding:** save as the template's expected encoding; non-ASCII in names/addresses needs UTF-8 handling.
- **ZIP:** the macro bundles CSV(s) into the ZIP. Respect limits — ZIP ≤ 250 MB, each file ≤ 1 GB, ≤ 100k records/import (see `load-procedure.md`). Batch beyond that.

## Pre-load validation checklist (run before every generate)

1. Every **required** column populated for every row (per the interface-table guide, not a guess).
2. Every **conditional** column's trigger evaluated (e.g. foreign currency → exchange rate fields present).
3. Every coded column resolved through a crosswalk with **100% coverage**; unmapped values listed and dispositioned.
4. Dates/amounts/signs in the target format and precision.
5. Parent records confirmed loaded (sequencing — see `sequencing-and-dependencies.md`).
6. Row count within batch caps; long IDs stored as text.
7. Control totals captured for reconciliation (see `reconciliation.md`) **before** load.
