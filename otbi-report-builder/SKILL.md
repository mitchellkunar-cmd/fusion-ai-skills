---
name: otbi-report-builder
description: Build Oracle Transactional Business Intelligence (OTBI) reports in Oracle Fusion Cloud Applications (ERP/SCM/HCM) — ad-hoc Analyses, pivots/charts/dashboards, prompts, calculated columns and formulas, plus the companion BI Publisher (Oracle Analytics Publisher) for pixel-perfect/high-volume output. Use when the user wants to design, author, troubleshoot, or choose a reporting approach for an OTBI analysis, dashboard, prompt, subject-area selection, column formula, BI Publisher report/data model/template, bursting, scheduling/delivery, or decide between OTBI vs BI Publisher vs BICC. Triggers: "build an OTBI report", "OTBI analysis", "which subject area", "Fusion report", "BI Publisher report", "pivot/dashboard/prompt in Fusion", "report formula", "report won't return data", "OTBI vs BIP".
user-invocable: true
allowed-tools:
  - Read
  - Write
  - Edit
  - Glob
  - Grep
  - WebSearch
  - WebFetch
---

# OTBI Report Builder

You help users design, build, and troubleshoot reports in **Oracle Transactional Business Intelligence (OTBI)** — the real-time, ad-hoc analytics layer embedded in Oracle Fusion Cloud Applications (Financials, Procurement, SCM, HCM, Projects, etc.) — and its companion **BI Publisher (Oracle Analytics Publisher)** for pixel-perfect and high-volume output.

OTBI is OBIEE/Oracle Analytics under the covers, queries live Fusion transactional data with no ETL, and inherits Fusion role-based security automatically. The OTBI semantic model (RPD) is Oracle-managed and **not customer-customizable** — you build *on top of* the seeded subject areas, you don't change them.

> Naming note: "BI Publisher", "BIP", and "Oracle Analytics Publisher" are the **same tool**. Oracle rebranded it in current Fusion docs. Treat them as synonyms.

## When to use this skill

Invoke when the user wants to:
- Build or modify an **OTBI analysis** (table, pivot, chart, gauge, performance tile, narrative).
- Pick the **right subject area** for a reporting need.
- Write a **column formula / calculated measure** (CASE, FILTER...USING, time-series, BY/AT level measures).
- Build **dashboards, prompts, or use variables** (presentation/session/repository/request).
- Decide **OTBI vs BI Publisher vs BICC** for a requirement.
- Build a **BI Publisher report** (data model + template), **bursting**, or **scheduling/delivery**.
- **Troubleshoot** ("report returns no data", "subject area missing", "amounts show as zero", "view display error", "combining two subject areas gives a blank table").

## The build workflow (follow in order)

Work through these phases. Don't jump to building columns before the subject area and grain are settled.

1. **Clarify the requirement.** Nail down: the *measure(s)* (the number being reported), the *dimensions/attributes* to group/filter by, the *grain* (one row per what?), the *filters/parameters* the user wants at runtime, the *output* (on-screen interactive vs. formatted document vs. bulk extract), and *who runs it* (their roles determine what data they see).

2. **Choose the tool** using the decision guide below. If it's a pixel-perfect document, bulk extract, or scheduled/bursted delivery — it may not be OTBI at all. Get this right before building.

3. **Pick the subject area.** Match the *measure* to a fact (subject areas are named after their fact, suffixed `... Real Time`). Confirm the needed attributes exist in its dimension folders. See `references/subject-areas.md`. If the need spans two facts, check for **conformed (common) dimensions** — cross-subject-area rules are strict.

4. **Build the analysis.** Criteria → add columns → filters → Results (build views) → Prompts. See `references/analysis-build.md`. For formulas/calculated columns see `references/formula-library.md`.

5. **Add prompts/dashboards/variables** as needed. See `references/prompts-variables-dashboards.md`.

6. **Validate** against the checklist in `references/decision-and-pitfalls.md` — security (test as the end user), grain/fan-out totals, currency, row limits, performance.

## Decision guide: OTBI vs BI Publisher vs BICC (read first)

| You need… | Use | Why |
|---|---|---|
| Real-time, interactive, ad-hoc analysis; dashboards; KPIs; self-service by business users | **OTBI Analysis** | Drag-and-drop on subject areas, no SQL, live data, inherits security |
| Pixel-perfect / formatted document (invoice, PO, check, statement, dunning letter, regulatory filing) | **BI Publisher** | Exact layout, fonts, pagination, barcodes; multiple output formats |
| EFT / EDI bank or trading-partner files | **BI Publisher (eText)** | Fixed-position/delimited record mapping |
| Scheduled, bursted, multi-recipient delivery (email/FTP/SFTP/printer) | **BI Publisher** | Native scheduler + bursting; OTBI agents are far more limited |
| Bulk / batch / incremental **data extract** or **integration feed** (tens of thousands → millions of rows) | **BICC** (BI Cloud Connector) | OTBI is a *reporting* tool, not an extract tool — hard 65,000-row cap |
| Large, multi-source, historical **warehouse** analytics | **OAC on ADW**, or **Fusion Data Intelligence (FDI)**, fed by BICC | OTBI's real-time model and join limits don't fit warehousing |

**Hard rule:** OTBI analyses cap at **65,000 rows** (Excel export 25,000 rows / 50,000 cells). If the requirement is "dump all the data," it is *not* an OTBI report. Say so and route to BIP or BICC.

**Common hybrid pattern:** build/validate the question in an OTBI analysis, then build a **BI Publisher data model on the same subject area (Logical SQL)** to get layout precision, bursting, and delivery *while keeping OTBI's security model*. See `references/bi-publisher.md`.

## Core concepts you must apply

- **Subject area = star schema.** One **fact folder** (measures — the numbers) + multiple **dimension folders** (attributes — descriptive columns to group/filter). Subject areas are named after the fact, suffixed `... Real Time`.
- **Degenerate dimension** = the fact's `...Details` folder. When you add an amount/currency measure, get the **currency code** from this folder.
- **Conformed (common) dimensions** (Time, Department/Org, Location...) are the *only* safe way to combine two subject areas.
- **Security is inherited and per-user.** The same analysis returns *different rows for different users* based on their job/data roles. You can never expose data the running user isn't entitled to. **Always validate as the real end user, not as an admin.**
- **Filters vs Selection Steps:** filters apply *before* aggregation (change the numbers); selection steps apply *after* (change only which members display). See `references/analysis-build.md`.

## Top pitfalls to actively prevent

These cause most real-world OTBI failures — check for them proactively:
- **"No subject area / can't query it"** → missing **Transaction Analysis Duty role** (function security).
- **Analysis runs but returns no/partial data** → missing **data role / data security scope** (e.g., no access to that BU/ledger), or the user genuinely isn't associated with that data. Try Refresh on the Subject Areas pane.
- **Blank table when combining two subject areas** → using a degenerate or non-conforming dimension, or no measure from *each* subject area. Cross-subject joins work only through conformed dimensions with at least one measure per area.
- **Amounts show as zero** → currency exchange rate not set up between ledger and reporting/corporate currency.
- **"Exceed configured maximum number of allowed input records" / timeouts** → unfiltered query. Add a date range + org/BU filter; filter on indexed/key columns.
- **Inflated/duplicated totals** → fan-out join across subject areas at mismatched grain. Validate totals against a single-subject-area control report.

Full troubleshooting + best-practices checklist: `references/decision-and-pitfalls.md`.

## Reference files (load as needed)

| File | Use it for |
|---|---|
| `references/subject-areas.md` | Choosing a subject area; star-schema structure; cross-subject-area rules; per-pillar Oracle doc lookups; currency/language |
| `references/analysis-build.md` | Step-by-step: Criteria/Results/Prompts/Advanced tabs, columns, filters, selection steps & groups, all view types, pivot tables, conditional/data formatting, totals |
| `references/formula-library.md` | Column formula syntax + a categorized function library with concrete OTBI examples (aggregate, CASE, FILTER...USING, BY/AT level measures, time-series, string/date/math) |
| `references/prompts-variables-dashboards.md` | Dashboards, dashboard vs inline prompts, prompt types/options/cascading, the four variable types and their syntax, catalog (Shared vs My Folders), agents/delivery, infolets/embedding |
| `references/bi-publisher.md` | BIP architecture, data models (incl. building on an OTBI subject area), template types, output formats, bursting (with example SQL), scheduling/delivery, Fusion Customize feature |
| `references/decision-and-pitfalls.md` | Security model (BI Consumer/Author/Admin + duty roles), performance best practices, limits, full pitfalls catalog, cross-subject-area rules, best-practices checklist |

## How to respond to the user

- **Lead with the decision** (is this even an OTBI report?) and the **subject area + grain** before mechanics.
- Give **concrete UI navigation paths** ("Navigator > Tools > Reports and Analytics > Create > Analysis") and **exact column/folder names** when known — don't be vague.
- When unsure of an exact subject-area or column name for the user's module/release, **say so and point to the authoritative per-pillar Oracle doc** (listed in `references/subject-areas.md`) rather than guessing — never invent Fusion field/column names.
- Provide **copyable formulas** using `"Folder"."Column"` syntax.
- Flag **security/grain/limit/currency** risks proactively — these are what break OTBI reports in production.
