# Planning Collection Logs — Deep Playbook

Covers the **Collect Planning Data / Load Planning Data** logs in Oracle SCM Cloud (Supply Chain Planning). These are produced when planning data is loaded, especially via the **file-based (FBDI-style) collection** — you fill a CSV template, zip it, upload, and run the load, which runs a **"Load Entity process"** per entity.

## How to recognize one

Header lines look like:
```
Is Project-Driven Supply Chain enabled = 1
Is Attribute-Based Planning enabled = 1
The Load Entity process started for entity TRANSFER_ORDERS with refresh number 16133.
ORGANIZATION_CODE  TO_LINE_NUMBER  ORDER_NUMBER  FG_ORDER_TYPE  ERROR CODE  ERROR TEXT
------------------ --------------- ------------- -------------- ----------- ----------
<fixed-width rows of rejected records>
...
The number of records considered by the Load Entity process: 2989. The number of valid, error, and deleted records: 2850, 139, and 0.
```
The **entity** (TRANSFER_ORDERS, SUPPLIES, DEMANDS, ON_HAND, SAFETY_STOCK, etc.) drives which columns appear. The **footer** gives the authoritative totals (considered / valid / error / deleted).

## Parsing gotchas (why naive reads fail)

These logs are fixed-width tables whose exact column widths are declared by the dashed rule line under the header. A single logical record is routinely scattered across several physical lines. The failure mode that matters is silent: naive reads do not error, they put values in the wrong columns.

- **Read by column offset, never by whitespace token.** Values contain spaces (`9 Liter`, `Josh Cellars`, `Caroline O'Connell Law, LLC - 109915`) and columns are frequently blank, so token position does not correspond to column. This produced wrong findings in a delivered client report.
- **Overflow marker:** a value too wide for its column is truncated and an inserted `-` shifts every column to its right by one character. Its remainder continues on a following row in the same column.
- **Continuation rows** are identified by a blank **ERROR CODE** column. A blank ERROR TEXT column is not a reliable test, because long messages wrap into it.
- **Rows split across a hard newline**, sometimes with a blank line between halves.
- **Hard-space token splits** in messages: `FROM_ORGA NIZATION_CODE`. To classify reliably, compare on the message with all spaces removed (`message.replace(" ","")`).
- **Truncation cap:** *"Only 1000 errors were reported in the log file..."* means the log shows at most 1000 error+warning rows; the real count is in the **footer**. (Example: a footer said 183 errors but only 64 were displayed, because 936 warning rows filled the 1000-row budget first.)
- **The footer is not always one count per printed row.** `INTERORG_SHIPMETHODS` counts a rejection per direction: log 526632 prints 9 records against a footer of 18.

`parse_collection_log.py` handles all of the above. It reads `reconciles_to_footer` into `meta.json` and reports any mismatch rather than hiding it. See `parsing-layout.md` for the full layout contract and the regression baseline.

## Classification — ERROR_REC vs WARNING_REC

- **ERROR_REC** = the record was **rejected** and did **not** load. These are what matter.
- **WARNING_REC** = informational; the record **still loaded**. Common benign example on transfer orders: *"The SHIPMENT_HEADER_NUM/SHIPMENT_LINE_NUM/RECEIPT_NUM attribute isn't applicable if the value of the FG_ORDER_TYPE attribute is 9400."* — order type 9400 is a transfer/in-transit type; the feed carries shipment/receipt columns that only apply to other types, and planning ignores them. Tell the user to ignore these.

Always report the two separately. A log can look alarming (900+ warning lines) while only having a modest number of real rejections.

## The transfer-order source-vs-receiving-org trap (important)

For `TRANSFER_ORDERS`, the log's **first column is `ORGANIZATION_CODE` = the RECEIVING (destination) org**. Material flows `FROM_ORGANIZATION_CODE → ORGANIZATION_CODE`. But the rejection can be about either end, and the message tells you which:

| Log message (attribute flagged) | Item is missing in… | Culprit org shown in log? |
|---|---|---|
| `… ITEM_NAME and FROM_ORGANIZATION_CODE is invalid` | the **SOURCE** (shipping) org | **No** — the source org is never displayed; only in the source CSV |
| `… ITEM_NAME and ORGANIZATION_CODE is invalid` | the **RECEIVING** org | Yes — it's the org shown |

**Consequence:** if you work the org list straight from the log, you only see receiving orgs and you will chase the wrong orgs for roughly half the errors. In a real case, the single biggest culprit org (58 of 139 errors) was a **source** org that never appeared anywhere in the log — it only surfaced after joining to the source CSV and resolving each error to its true culprit org. Always resolve to the true culprit org when a source file is available.

To resolve: join each log error `(ORGANIZATION_CODE, TO_LINE_NUMBER, ORDER_NUMBER)` to the source CSV to get `ITEM_NAME` and `FROM_ORGANIZATION_CODE`; then culprit org = FROM_ORGANIZATION_CODE for the source-variant, ORGANIZATION_CODE for the receiving-variant.

## Root causes and fixes (item-org "invalid combination" errors)

Both variants mean the same underlying thing: **the item is not a valid, collected, planning-enabled item in that org.** Ranked causes:
1. Item not assigned to that inventory org in **Product Information Management**.
2. Item assigned but **not enabled for planning**.
3. The org is **not in the collection scope**, so its item-org assignments were never collected (a whole-org gap — suspect this when one org has a large, stable error count across runs).

Fix sequence:
1. Work the culprit-org summary top-down (biggest clusters first).
2. Assign / planning-enable each flagged item in the flagged org (PIM).
3. Confirm the org and the **Items** + **Organizations** entities are in the Collect Planning Data scope.
4. Re-run collection in order: **targeted collection of Organizations + Items first, then Transfer Orders** (or a net-change run). Rejections clear as gaps close.

## Source-file / FBDI data-quality checks

When the source is an FBDI/collection CSV (or was touched by Excel), check for corruption that Excel introduces — these are separate from collection setup errors but worth flagging:

- **Scientific-notation item numbers:** long numeric item numbers (often 15-digit) become `2.65135E+14`. This is **unrecoverable** — Excel truncated to ~6 significant digits, so the remaining digits are gone; reformatting to Text only yields zero-padded garbage. The true value must be re-extracted from the source system with the item column protected as Text (import via Data → From Text/CSV, set column to Text *before* loading; never double-click the .csv). Grep the source for `E+` to find them.
- **Blank-row bloat:** a file "saved in Excel" can carry hundreds of thousands of empty rows (just commas). Usually harmless (the loader ignores them) but bloats the file; worth trimming.
- **Reconcile against the log:** corrupted rows only cause collection errors if those orgs are actually being collected. In one case 669 corrupted rows existed but 85% were in orgs not in the collection scope, so they did **not** cause the logged errors — don't over-attribute. Verify the overlap before blaming the corruption.
