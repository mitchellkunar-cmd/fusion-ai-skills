# How a Load Entity collection log is laid out, and how the parser reads it

`parse_collection_log.py` reads these logs from the layout the log itself declares.
This note records why, because the obvious approaches all produce silently wrong
data rather than an error.

## The layout is declared by the dashed rule

Under the column header is a rule line:

```
--------------------  --------------------  ------------------------------------------
```

Each dash run is one column's exact width; columns are separated by two spaces.
That line is the authoritative layout. Everything else follows from it.

## Why splitting on whitespace fails

The original parser tokenized on whitespace and assumed the N tokens before each
`ERROR_REC` marker were the N key columns. That silently mis-assigns any row where
a value contains a space or a column is blank. Real cases it got wrong:

| Log | Column | Whitespace split gave | Actually |
|---|---|---|---|
| 774524 | `UNIT_OF_MEASURE` | `Liter` | `9 Liter` |
| 774269 | `PARTNER_NAME` | `Caroline` / `Connell` | `Caroline O'Connell Law, LLC - 109915` |
| 774469 | `SOURCE_ORGANIZATION_CODE` | blank | `109P`, `123` |
| 774470 | `REGION_TYPE` | `0` | blank — the `0` is `CUSTOMER_NAME` |

The last two produced **wrong findings in a delivered client report**: the report
stated that `SOURCE_ORGANIZATION_CODE` was missing and that the blank *was* the
error, when the field actually holds a value that does not resolve. Read columns by
offset, never by token position.

## Four layout behaviors the walk handles

1. **Overflow marker.** When a value exceeds its column, Oracle truncates it and
   *inserts* a `-` right after the column, shifting every column to its right by
   one character. Fixed-offset slicing desynchronizes from this point on. The walk
   consumes the marker and stays aligned:

   ```
   Caroline O'Connell L-  109915                Caroline O'Connell L-  ERROR_REC
   aw, LLC - 109915                             aw, LLC - 109915
   ```

2. **Continuation rows.** The remainder appears on a following row in the same
   column. A continuation row is identified by a **blank ERROR CODE column** — not
   by a blank ERROR TEXT column, because a long message wraps into that column too
   (`"...for a differen-"` / `"t Category."`).

3. **Rows broken across a hard newline.** A row can be split at an arbitrary point,
   sometimes with a blank line between the halves. A line too short to reach the
   ERROR CODE column is either the tail of a row that was itself cut short, or the
   head of a row whose remainder is on the next line. The parser tells these apart
   by whether the preceding row was truncated, and falls back to checking whether
   joining the two lands a real record code in the ERROR CODE column.

4. **Many records on one physical line.** Some logs emit every record on a single
   line with no newlines at all, so the walk loops across the line.

Trailing padding is trimmed at arbitrary points, so a physical line is **not**
reliably one full row, and the data region is **not** a uniform stream of
row-width chunks. Both of those models were tried and both lose records.

## Never pad slices artificially

Column slices are taken from the line as-is. Padding a short line out to the row
width and then stripping the padding back off destroys real trailing spaces, which
turns `"for source type " + "1."` into `"for source type1."` and
`"LOH - Paper Label - " + "Out of House"` into `"LOH - Paper Label -Out of House"`.
Slice raw, concatenate raw.

## The footer is authoritative, but it is not always one per printed row

- **Truncation cap.** *"Only 1000 errors were reported…"* means the log shows at
  most 1,000 error+warning rows. The true count is the footer. Findings from a
  truncated log are a sample — say so.
- **Entities that count a rejection more than once.** `INTERORG_SHIPMETHODS`
  log 526632 prints 9 records and its footer says 18. Nothing was lost.

The parser sets `reconciles_to_footer` in `meta.json` and prints the mismatch
rather than hiding it. **Never report counts from a log that did not reconcile
without explaining why.**

## Regression baseline

Across all 520 collection logs in `~/Downloads`, 519 reconcile to their footer.
The one exception (8976318, an old SOURCE_ORGS log) parses 111 of 112 printed
records and reports that it does not reconcile.

Re-run after any parser change:

```bash
for f in *.log; do python parse_collection_log.py --log "$f" --outdir "/tmp/$f" ; done
```

## Measure-load logs (CUSTOM_MEASURES_LOAD / SHIPHIST_LOAD)

Measure collections (SHIPMENTS_HISTORY and other custom measures) are Load Entity
logs too, but they differ in three ways that each broke the parser until fixed:

1. **Banner rules before the table.** These logs print `----` separators and
   section rules long before the error table, so taking the first dashed line in
   the file reads a completely wrong layout. The parser now anchors on the
   `ERROR CODE` header line and takes the rule directly beneath it.
2. **A different footer.** Instead of one sentence, they print four labelled
   lines: `Total number of records considered for Load Entity process`,
   `...processed successfully`, `Total number of Error records`,
   `Total Number of deleted records`.
3. **A much smaller print cap.** *"Log files can include a maximum of 5 records
   that didn't pass validations."* Five, not a thousand. The cap is read from the
   log rather than assumed, and the log's own `SELECT ... FROM
   fusion.MSC_ST_MEASURE_DATA WHERE refresh_number = N AND process_flag = 2`
   is how to get the rest.

Their columns are dimension members, not order keys: `PRD_LVL_MEMBER_NAME` is the
item, `ORG_LVL_MEMBER_NAME` the org, plus customer, customer site, time and DCS
members.

**A measure log is almost always a sample.** Report the footer count as the
finding and the printed rows as examples, and say which is which. The printed
rows are the earliest periods in the collected window, so two runs over different
windows show different items for the same underlying defect.

Entity and refresh also appear differently: `Load Entity Started for X` for the
entity, and the refresh only inside the printed review SQL.
