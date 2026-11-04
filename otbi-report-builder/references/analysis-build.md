# Building an OTBI Analysis — Step by Step

OTBI's analysis editor is OBIEE/Oracle Analytics "Answers." Access: **Navigator > Tools > Reports and Analytics > Browse Catalog**, then **New > Analysis** (or **Create > Analysis**).

## The four tabs

| Tab | Purpose |
|---|---|
| **Criteria** | Define columns, filters, sorts — *what data the analysis returns* |
| **Results** | See results; build/edit views (table, pivot, chart...) |
| **Prompts** | Add runtime prompts |
| **Advanced** | View/edit Analysis XML and the generated Logical SQL; advanced SQL clauses |

## Create from scratch

1. **New > Analysis** → **Select Subject Area** dialog → pick the subject area. Editor opens on **Criteria**.
2. Add columns to the **Selected Columns** pane: double-click in the Subject Areas pane, or drag, or Ctrl-click several then drag, or drag a saved column from the Catalog pane.
3. Reorder by dragging column handles (this is the default display order).
4. Click **Results** to render. Default view = **Table** (attributes/measures only) or **Pivot Table** (if any hierarchical column present).

**Subject Areas pane toolbar:** Search; Sort; **Add/Remove Subject Areas** (must do this before adding a column/filter from another subject area); Refresh (use when results look stale/unexpected).

**Advanced tab:** read/write **Analysis XML** (+ Apply XML); read-only **SQL Issued**; **Advanced SQL Clauses** (Subject Area, GROUP BY, HAVING, DISTINCT, **Prefix** — e.g. `SET VARIABLE DISABLE_CACHE_HIT=1, LOGLEVEL=2;`).

## Columns

Click the column's **Options** (gear) in the Selected Columns pane:
- **Sort** (Ascending/Descending/custom) — not on hierarchy levels.
- **Edit Formula** — see `formula-library.md`. Affects this analysis only.
- **Column Properties** — Style, Column Format, Data Format, Conditional Format, Interaction, Write Back.
- **Add Filter**.
- **Delete Column** — removes from the query entirely (and all views).
- **Save Column As** — saves a customized column to the catalog (filters, selections, conditional formatting are **not** saved with it).

**Custom headings:** in Edit Formula check **Custom Headings** to override folder/column labels. Column reference syntax: `"Folder"."Column Name"`.

### Hiding vs Excluding vs Deleting (important distinction)
- **Hide from one view** (layout-only): in the view's Layout pane, drag the column to the **Excluded** drop target. Stays in the query and other views.
- **Delete from analysis** (Criteria > Options > Delete): removes from the query entirely.
- **Value suppression** (Column Format tab: Default / Suppress / Repeat): controls repeating-value display.

## Filters

In the **Filters** pane (Criteria tab) click **Create a filter for the current Subject Area** → pick a column (or **More Columns**) → **New Filter** dialog: choose **Operator**, enter **Value(s)** (semicolon-separated or Search). Then **OK**.

**Operators:** is equal to / is in; is not equal to / is not in; is greater/less than; ≥ / ≤; is between; is null / is not null; contains / begins with / ends with / like (text); **is prompted**; **is based on the results of another analysis**.

**Options inside New Filter:**
- **Add More Options** — insert SQL expression, or a session/repository/presentation/global variable.
- **Protect Filter** — prevents override by prompts/navigation.
- **Convert this filter to SQL** — opens Advanced SQL Filter (one-way, irreversible).

**Combining filters:** a second filter joins with **AND**; click the **AND** word to toggle to **OR**; group three+ for precedence.

**Filter on a column not displayed:** just add it; if it's in another subject area, click **Add/Remove Subject Areas** first.

**Saved (named) filters:** create via **New > Filter**; stored in catalog; apply from the Catalog pane (choose copy vs reference). Editing a named filter propagates everywhere it's used.

**EVALUATE_PREDICATE** (DB Boolean functions, needs privilege):
`EVALUATE_PREDICATE('length(%1)>6', "A - Sample Sales"."Products"."P4 Brand")`

**Filter based on another analysis:** Operator = *is based on the results of another analysis* → set Saved Analysis, the column to use, and the Relationship.

### Filters vs Selection Steps (core concept)

| | **Filters** | **Selection Steps** |
|---|---|---|
| Applied | **Before** aggregation | **After** aggregation |
| Affects | Query AND aggregated measure values | Only which members **display** (values unchanged) |
| Column types | Attribute, measure, hierarchical | Attribute & hierarchical only (NOT measure) |
| Order | First | After filters, in step order |

## Selection Steps and Groups

On **Results**, show the **Selection Steps** pane → **Then, New Step** for a column. Step types: explicit list (Add / Keep Only / Remove); Apply a Condition (Top/Bottom N, measure-based); Based on hierarchy; Add Groups or Calculated Items.

- **Group** = a saved set of members from one column (reuses existing aggregation, never double-counts).
- **Calculated item** = a computation across members shown as a single, non-drillable member (overrides default aggregation).

Calculated item formula examples:
```
sum('SoftDrinkA','SoftDrinkB','SoftDrinkC')   -- sum of named members
sum(*)                                          -- sum all items in outer layer
sum($1,$2,$3)                                   -- positional ($1=first row, $-1=last)
'SoftDrinkA' + 'SoftDrinkB'                     -- '+' = sum (default)
max('A'+'dietA', 'B'+'dietB')
```

## Views and the Compound Layout

On **Results**, the **Compound Layout** is the canvas; the **Views** pane lists view types. **New View** to add; **Edit View** (pencil) to edit; **View Properties** (gear) for display props.

| View | Use |
|---|---|
| **Table** | Attribute/measure grid |
| **Pivot Table** | Multi-edge cross-tab (see below) |
| **Graph/Chart** | bar, line, area, pie, line-bar combo, scatter, bubble, radar... (set via **Graph Type**) |
| **Gauge** | dial/bar/bulb vs thresholds |
| **Narrative** | text per row; `@` = first column, `@1`/`@2` = specific columns; Prefix/Narrative/Row separator/Postfix |
| **Title** | title/subtitle/logo/timestamp; supports variables |
| **Legend** | documents colors/symbols |
| **Column Selector** | user swaps which column displays (drop-down per "Column Group") |
| **View Selector** | user picks which saved view shows |
| **Performance Tile** | single aggregate KPI value; sizes, themes, conditional format, abbreviation (123,456 → 123K). **Required for infolets.** |
| Others | Trellis, Treemap, Funnel, Filters view, Selection Steps view, Static Text, Ticker, Map |

## Pivot tables

Edit the pivot → **Layout** pane drop targets:
- **Sections** (Pages) — a separate table per section value.
- **Rows** — row-edge columns.
- **Columns** — column(top)-edge columns.
- **Measures** — numeric body values.
- **Excluded** — in the analysis but hidden in this view.

**Build:** drag columns into Rows/Columns/Measures/Sections.

**Totals/subtotals:** next to a drop-target name click **Totals** → position: Before / After / At Beginning / At End / None. Grand totals go on the outer Columns/Measures edge. Totals use each measure's defined **aggregation rule** (not set manually here). Customize label via **Caption** (`@` inserts the value, e.g. "All values in the @").

**Running sum:** Measures > More Options > **Display as Running Sum** (resets per section).

**Show Data As (relative):** More Options > optionally **Duplicate Layer** > **Show Data As > Percent of / Index of** relative to Column / Row / Section.

**Section properties:** Insert Page Break (visible in PDF), Show Blank Rows.

## Conditional & data formatting

**Conditional formatting:** Column Options > Column Properties > **Conditional Format** > **Add Condition** (the evaluated column can differ from the formatted column — e.g., color Region green when Sales > $30M) > set format. **Stoplight** formatting available. Grain rule: a format applies when the formatted column is at the same or finer grain than the condition's column; at higher grain only if the condition is on a **measure**.

**Data formatting:** Column Properties > **Data Format** > check **Override Default Data Format**:
- Numeric: Number / Currency / Percentage; decimals; negative format; thousands separator; or **Custom Numeric Format**.
- Date/time: pick or **Custom Date Format** (`MM/DD/YYYY`, `[FMT:dateShort]`, `[FMT:timeStampLong]`).

**Save as Default:** in Column Properties — this column only / systemwide for the data type / systemwide for the column (needs privileges).

## Row limits (hard caps — design around them)
- **Analysis: 65,000 rows.**
- **Excel export: 25,000 rows / 50,000 cells.**
- Error "Exceed configured maximum number of allowed input records" → add filters (date range, org/BU), reduce columns. OTBI is a reporting tool, not a bulk extract — see `decision-and-pitfalls.md`.
