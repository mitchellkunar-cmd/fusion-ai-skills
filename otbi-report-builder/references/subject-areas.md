# Subject Areas — Structure, Selection, Cross-Subject Rules

A **subject area** is a pre-built logical grouping of Fusion data for reporting. Each is a **star schema**: one **fact** at the center, joined to several **dimensions**. OTBI queries them in real time against live transactional data (no ETL). The semantic model (RPD) is Oracle-managed and **not customer-customizable**.

## Anatomy of a subject area

| Component | What it holds | You use it to… |
|---|---|---|
| **Fact folder** (one per subject area) | **Measures** — numeric, aggregatable values (amounts, quantities, counts, headcount) | Report the *number* |
| **Dimension folders** (many) | **Attributes** (descriptive: code, name, category, status) and **hierarchical columns** | Group, filter, slice |
| **Degenerate dimension** (the `...Details` folder, listed right after the fact) | Transaction-level attributes local to the fact, incl. the **currency code** | Get the currency for an amount measure; transaction-level details |
| **Common (conformed) dimensions** (Time, Department/Org, Location, Ledger...) | Dimensions that exist in *multiple* subject areas | Enable cross-subject-area analysis |

## Naming convention

Subject areas follow `<Pillar/Product> - <Fact/Business Object> Real Time`. The **`Real Time`** suffix signals live transactional querying.

Examples:
- `General Ledger - Transactional Balances Real Time`
- `Procurement - Procure to Pay Real Time`
- `Payables Invoices - Transactions Real Time`
- `Receivables - Transactions Real Time`
- `Expenses - Expense Transactions Real Time`
- `Manufacturing - Work Order Performance Real Time`

## How to choose the right subject area (heuristic)

1. **Start from the measure** (the number being reported — invoice amount, on-hand quantity, headcount). The subject area is named after its fact, so match the measure to the fact.
2. **Confirm the pillar/product** (Financials / Procurement / SCM / HCM / Projects) and find the matching `... Real Time` area.
3. **Verify the needed attributes exist** in that area's dimension folders. If a required attribute is missing, you likely have the wrong subject area.
4. **If the need spans two facts**, check whether they share **conformed dimensions** for a cross-subject analysis. If not cleanly joinable, use **BI Publisher with custom SQL** instead.
5. **Look it up in the authoritative per-pillar Oracle reference** (below) — these enumerate every subject area, folder, and column for a module/release. **Never invent column names.** When unsure of an exact name, point the user to the doc.

## Authoritative per-pillar subject-area references (docs.oracle.com)

These "Subject Areas, Folders, and Attributes" / "Subject Areas for Transactional Business Intelligence" guides are the lookup of record. Release segment (e.g., `25b`, `24d`) changes by pod — adjust to the user's release.

- **Financials:** search "Subject Areas, Folders, and Attributes" for the module, e.g. Receivables — https://docs.oracle.com/en/cloud/saas/financials/25b/faofc/receivables-subject-areas-folders-and-attributes.html ; General Ledger / Payables under the same `faofc` guide.
- **Procurement:** https://docs.oracle.com/en/cloud/saas/procurement/20b/fapaa/subject-areas.html
- **HCM:** https://docs.oracle.com/en/cloud/saas/human-resources/24d/fahca/hcm-subject-areas-for-transactional-business-intelligence.html
- **SCM / Manufacturing:** https://docs.oracle.com/en/cloud/saas/supply-chain-and-manufacturing/25c/faumf/overview-of-otbi-for-oracle-fusion-manufacturing.html
- General hub: search `site:docs.oracle.com "subject areas" "Real Time" <module>` — or use WebSearch to find the exact `... Real Time` name for the user's module.

> If you (the assistant) cannot confirm an exact subject-area or column name for the user's module/release from these docs, **say so and point to the doc** rather than guessing.

## Dual currency

OTBI amounts are often exposed in more than one currency type — e.g., **ledger currency**, **reporting/corporate currency**, and (Projects) **project currency**. Which one renders is governed by the user's **Analytics Currency** preference:

> Navigator > Tools > Reports and Analytics > Browse Catalog > (My Account) Preferences

Pitfall: if the user picks Ledger currency and corporate currency is USD but **no exchange rate is configured**, amounts show as **zero**. Always pull the **currency code from the fact's `...Details` (degenerate) folder** alongside an amount, and confirm rates exist.

## Dual language

Many dimensions expose both a code and language-sensitive descriptions, so analyses render in the user's session language. Use the description column for display, the code for filtering/joining stability.

## Cross-subject-area analysis (strict rules)

OTBI runs a **separate query per subject area** and merges them on **common dimensions**. Two supported mechanisms:

### Mechanism A — single result set via conformed dimensions
- Use **only conformed (common) dimensions** — dimensions that exist in **all** selected subject areas (Time, Department, Location, Ledger...).
- **Include at least one measure from EACH subject area** — the measures are what let the BI server stitch the queries together. Omitting one causes a blank/incorrect table.
- **Degenerate dimensions are NOT supported** across subject areas (they're local to one fact) → incorrect/empty data.
- **Non-conforming dimensions are NOT supported** → missing data in those columns.

### Mechanism B — multiple result sets via set operators
Combine independent queries with **Union / Union All / Intersect / Minus (Difference)**:
- Each result set must have the **same number of columns with compatible data types**.
- **Union** = distinct rows; **Union All** = keeps duplicates; **Intersect** = rows in all; **Minus** = rows in one not the other.
- If each sub-query stays within a single subject area, the conforming-dimension rule does **not** apply to it.

### Hard restrictions
- **Security-bound:** you can only join subject areas you have the duty role for.
- **Schema-bound:** joins are only possible through common dimensions in the underlying schema.
- **Performance:** cross-subject joins are expensive — use sparingly; validate totals against a single-subject control to catch **fan-out inflation**.

If a requirement needs joins beyond conformed dimensions, route to **BI Publisher** (single-source SQL) or **OAC/ADW / FDI**.
