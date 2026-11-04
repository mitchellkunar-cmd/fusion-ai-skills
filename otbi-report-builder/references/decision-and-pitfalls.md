# Decision Guide, Security, Performance, Pitfalls & Checklist

## Tool selection — OTBI vs BI Publisher vs BICC vs OAC/FDI

| Requirement | Use | Why |
|---|---|---|
| Real-time interactive analysis, dashboards, KPIs, self-service | **OTBI Analysis** | Drag-and-drop on subject areas; live data; inherits security |
| Pixel-perfect formatted document (invoice, PO, check, statement, filing) | **BI Publisher** | Exact layout, fonts, pagination, barcodes; many formats |
| EFT/EDI files | **BI Publisher (eText)** | Fixed-position/delimited record mapping |
| Scheduled, bursted, multi-recipient delivery | **BI Publisher** | Native scheduler + true bursting (OTBI agents can't burst) |
| Bulk/batch/incremental **extract** or **integration feed** (10k → millions of rows) | **BICC** (BI Cloud Connector) | OTBI is a *reporting* tool, not an extract tool; **65k-row cap**. BICC has no such guardrails. |
| Large multi-source historical **warehouse** analytics | **OAC on ADW** or **Fusion Data Intelligence (FDI)**, fed by BICC | OTBI's real-time model + join limits don't fit warehousing |

> **Oracle's own line:** "OTBI is a reporting tool and not an extract tool." Don't use OTBI or BIP for synchronous integrations or integration-grade extraction.

## Security model (OTBI inherits Fusion RBAC)

Two layers, both automatic and **per-user**:
- **Functional security** — which **subject areas, analyses, catalog folders** a user can open. Controlled by **Transaction Analysis Duty roles** (role codes often `FBI_...`), inherited by Fusion **job roles**. Most inherit the **BI Consumer** role.
- **Data security** — which **rows** a user sees. Each Transaction Analysis Duty role inherits one or more **Reporting Data Duty roles**, scoped by **security profiles** (business unit, ledger, person, project access).

**Tool-capability roles** (layer on top of subject-area/data roles):
| Role | Capability |
|---|---|
| **BI Consumer** | View/run analyses & reports (view-only) |
| **BI Author** | Create, edit, run analyses & reports |
| **BI Administrator** | Everything incl. data model & granting edit privileges; needed to view catalog permissions |

**Critical implications for report builders:**
- The same analysis returns **different rows for different users**. A report empty for one user may be full for another — by design.
- You **cannot expose data the running user isn't entitled to**. Filters restrict; they never bypass the security predicate.
- **Always validate as the real end user**, not as a privileged developer.
- Predefined BI/Transaction Analysis Duty roles **can't be copied or modified** — build **custom job roles** that inherit them. To grant several subject areas, assign several Transaction Analysis Duty roles to the custom role.

## Performance best practices

OTBI queries run **in real time against the live transactional DB**, competing with operational processing — so volume control is everything.

1. **Filter early and aggressively** — default date range + org/BU filter on every analysis. "If a dashboard slows down, start with filters."
2. **Filter on indexed/key columns** (IDs, dates) — directly helps the optimizer pick a good plan. Avoid filtering on derived/high-cardinality descriptive attributes.
3. **Select only the columns you need** — every extra column (especially text/flexfield) can defeat aggregation and inflate rows.
4. **Make prompts actually constrain** — each prompt must map to an "is prompted" filter on the same column/operator.
5. **Validate subject-area choice** — a neighboring subject area may perform better if its fact grain matches the question.
6. **Minimize cross-subject and cross-report joins** — each is queried separately and merged.
7. **Use the OTBI "Performance Real Time" subject area / Usage Tracking** to find and tune slow analyses (note one OTBI query can issue multiple DB SQL statements; the data retains ~6 months and grows — filter it too).

## Hard limits (design around these)
- **Analysis: 65,000 rows.**
- **Excel export: 25,000 rows / 50,000 cells.**
- **Agent Excel/CSV delivery: 25,000 rows.** Max **20 agents** concurrent; **15-min** minimum frequency; **no event triggers; no bursting** (use BIP).
- "Exceed configured maximum number of allowed input records" / "View Display Error" → too much data for the view → add filters.
- (CSV/PDF export caps are release/config-dependent — verify in the target pod.)

## Pitfalls catalog (diagnose by symptom)

| Symptom | Likely cause | Fix |
|---|---|---|
| "No subject area" / can't query it | Missing **Transaction Analysis Duty role** (function security) | Grant the right duty role to the user's job role |
| Analysis runs but **no/partial data** | Missing **data role / data security scope** (no access to that BU/ledger), or user genuinely not associated with the data | Check data roles/security profiles; try **Refresh** on Subject Areas pane; validate as the end user |
| **Blank table combining two subject areas** | Degenerate or non-conforming dimension used; or no measure from *each* area | Use **conformed dimensions only**; include **≥1 measure per subject area** |
| **Inflated / duplicated totals** | Fan-out join across subject areas at mismatched grain | Match measure grain to dimension grain; validate against a single-subject-area control |
| **Amounts show as zero** | Exchange rate not set up between ledger and reporting/corporate (e.g., USD) currency | Confirm currency preference + that rates exist; pull currency code from the fact's `...Details` folder |
| Date-bucketed counts **shift by user** | Time-zone preference differs; wrong date column | Be deliberate: transaction-date vs system-date; document the TZ assumption |
| Rows silently **dropped/misgrouped** | NULL join keys / NULL dimension values | Use populated-key columns; treat unexpected gaps as possible NULL-key joins |
| Slow / timeout / "Exceed max input records" | Unfiltered or weakly filtered query exceeding limits | Add date + org/BU filters; reduce columns; filter on indexed columns |
| **Prompt doesn't filter** | No matching **"is prompted"** filter, or column/operator mismatch | Add an "is prompted" filter on the same column; confirm it applies before run |

## Cross-subject-area rules (summary — full detail in `subject-areas.md`)
- OTBI runs a **separate query per subject area** and merges on **common dimensions**.
- **Mechanism A** (single result set): use **conformed dimensions only** + **≥1 measure per area**. Degenerate & non-conforming dimensions unsupported.
- **Mechanism B** (set operators Union/Union All/Intersect/Minus): each result set needs same column count + compatible types; single-subject sub-queries aren't bound by the conforming rule.
- You can only join subject areas you have **security access** to.
- For joins beyond conformed dimensions → **BI Publisher** (single-source SQL) or **OAC/ADW/FDI**.

## Best-practices checklist

**Security & access**
- [ ] Running user has the right **Transaction Analysis Duty role(s)** + a BI role (Consumer to view, Author to build).
- [ ] Validate as the **real end user** — results are per-user.
- [ ] Don't attempt to expose data beyond the user's data roles (impossible).

**Subject area & grain**
- [ ] Subject area's **fact grain matches the question**; test a neighbor if slow.
- [ ] Cross-subject: **conformed dimensions only** + **≥1 measure per area**; avoid degenerate/non-conforming.
- [ ] Pull **currency code** from the fact's `...Details` folder for amount measures.

**Performance & volume**
- [ ] Default **date range + org/BU filter** on every analysis.
- [ ] Filter on **indexed/key columns**; select **only needed columns**.
- [ ] Prompts genuinely **constrain** (matching "is prompted" filter).
- [ ] Within limits: **65k rows / analysis, 25k rows or 50k cells / Excel**.

**Correctness**
- [ ] Validate **totals** vs a single-subject control (catch fan-out).
- [ ] Verify **currency** choice + exchange rates exist (zero-amount bug).
- [ ] Be explicit about **time-zone** and which **date column**.
- [ ] Watch for **NULL join keys**.

**Tool selection (don't force OTBI)**
- [ ] Pixel-perfect/printed → **BI Publisher**.
- [ ] Bulk/batch/incremental extract or integration → **BICC** (HCM Extracts for HCM).
- [ ] Large multi-source warehouse analytics → **OAC on ADW / FDI** (fed by BICC).
