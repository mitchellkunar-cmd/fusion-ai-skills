# BI Publisher (Oracle Analytics Publisher) — the pixel-perfect / high-volume companion

"BI Publisher", "BIP", and "Oracle Analytics Publisher" are the **same tool**. Use it for formatted documents, multiple output formats, scheduling, and bursting — things OTBI analyses can't do well.

## Architecture: Data Model → Layout → Report

BIP separates **data** from **presentation**:
1. **Data Model** — *what* data, and its structure. Holds data sets, group/hierarchy relationships, **parameters**, **lists of values (LOVs)**, event triggers, **bursting** definition, sample data. Output = **XML**.
2. **Layout / Template** — *how* it looks. One or more templates applied to the same XML.
3. **Report** — the runnable object binding a data model to layouts; sets default format, properties, security.

Decoupling means one data model can drive many layouts (branded PDF + CSV extract), and a layout can be swapped without touching the query.

Reach BIP authoring via the **`/xmlpserver`** URL; catalog permissions via **`/analytics`**.

## Data Models & data sets

Build in the **Data Model editor**. **New Data Set** → choose a type:

### a) SQL Query (against tables / view objects)
New Data Set > SQL Query > Name > Data Source > Type of SQL = Standard SQL > type SQL or use **Query Builder** (visual) > OK. Max **60 columns per query**. Bind variables prompt you to create parameters.

### b) Subject-area / "Logical SQL" data set ← build pixel-perfect on OTBI data
This is the recommended bridge to get BIP layout/bursting **while keeping OTBI's security**:
1. New Data Set > SQL Query > Name.
2. **Data Source = Oracle BI Server / Oracle BI EE** connection.
3. **Query Builder** > from the **Catalog** drop-down pick an OTBI **subject area** > drag it in > select columns > Save > OK.
- Generates **Logical SQL** against the BI Server → inherits OTBI joins **and data security**.
- Joins are pre-built (no manual joins).
- Limits: hierarchical columns return highest level only; Sort/Group-By on the Conditions tab not supported (group in the data-model editor instead); max **two element-level links** per data model.

### c) Web service / d) Other
Web service (SOAP/REST returning XML), plus **BI Analysis** (point at a saved analysis), View Object (ADF), Excel/CSV/XML file, LDAP, MDX/Essbase.

### Parameters & LOVs
- Parameter types: **Text**, **Menu** (from an LOV), **Date** (Date data type + Java date format); Menu supports multi-select, Select All, cascading.
- LOVs: **Fixed Data** (typed label/value pairs) or **SQL Query** (fetched).
- Bind to query: `and "DEPARTMENT_NAME" in (:P_DEPTNAME)` → editor offers to create the matching parameter.
- **Lexical references** (`&param`) swap whole clauses at runtime (advanced).

### Sample data
Generate & save sample XML — template designers need it (Word/Excel add-ins load it offline to map fields).

**Fusion data quirk:** `to_char(sysdate,'mon')` returns the month *number*. Format dates in the **layout** instead, e.g. `<?format_date:field;'MM/DD/YYYY'?>`.

## Layout template types — when to use each

| Template | Built with | Outputs | Use for |
|---|---|---|---|
| **RTF** | Word + **Template Builder add-in** | PDF, HTML, Excel, RTF, PPT | Default for branded pixel-perfect docs (invoices, POs, statements, checks); grouping, conditional formatting, images, **1D/2D barcodes (QR/PDF417)** |
| **Excel** | Excel + Publisher add-in | Excel (.xlsx) | Native spreadsheet output with formulas/multiple sheets |
| **Online Layout Editor (XPT)** | Browser (no install) | PDF, HTML, Excel, CSV | Interactive/web layouts, prototyping, charts/pivots/gauges |
| **eText** | RTF-based command syntax | Flat text | **EFT & EDI** — bank payment files, EDI to trading partners |
| **Style template** | RTF uploaded as Style Template | applies to RTF reports | Enterprise-wide fonts/colors/headers across many reports |
| **Sub-template** | RTF or XSL | called from parent templates | Reusable block (logo header, standard footer) |

## Output formats
PDF · Excel (.xlsx) · HTML · CSV · **Data (XML)** · eText · RTF · PowerPoint. Availability depends on template type (eText only from eText templates; CSV/Data straight from the data model).

## Bursting — one run, many documents, many recipients

Run the data model **once**, split by a key, apply a different template/format/locale/delivery/recipient per segment (e.g., email each customer only their invoice).

Define on the **Data Model > Bursting > Create new Bursting**:
- **Type = SQL Query** (only type), **Data Source** (where delivery info lives).
- **Split By** — element dividing the data (e.g., `CUSTOMER_ID`); the data set must be sorted/grouped by it.
- **Deliver By** — element governing format/delivery (often the same).
- **Delivery SQL** returns one row per segment with these **exact-case** column aliases:
  - Required: **`KEY`** (matches Deliver By).
  - Optional: `TEMPLATE, TEMPLATE_FORMAT, LOCALE, OUTPUT_FORMAT, SAVE_OUTPUT, DEL_CHANNEL, TIMEZONE, CALENDAR, OUTPUT_NAME, PARAMETER1`–`PARAMETER10`.
- **PARAMETER1–n per channel:**
  - **EMAIL:** 1=To, 2=Cc, 3=From, 4=Subject, 5=Body, 6=Attachment('true'/'false'), 7=Reply-To, 8=Bcc.
  - **FTP/SFTP:** 1=Server, 2=Username, 3=Password, 4=Remote Dir, 5=Remote File, 6=Secure('true' for SFTP).

Example (email each customer their invoice):
```sql
select distinct
  CUSTOMER_ID                       as "KEY",
  CST_TEMPLATE                      TEMPLATE,
  CST_LOCALE                        LOCALE,
  CST_FORMAT                        OUTPUT_FORMAT,
  CUSTOMER_ID                       OUTPUT_NAME,
  'EMAIL'                           DEL_CHANNEL,
  CST_EMAIL_ADDRESS                 PARAMETER1,
  'ar@example.com'                  PARAMETER3,
  'Your Invoices'                   PARAMETER4,
  'Please find attached.'           PARAMETER5,
  'true'                            PARAMETER6
from CUSTOMERS
```
Enable: Report Properties > **Enable Bursting**; when scheduling choose **"Use Bursting Definition to Determine Output and Delivery Destination."**

## Scheduling & delivery

Open **Schedule Report Job** (Schedule link / Actions > Schedule / New > Report Job). Tabs:
- **General** — Report + Parameters. Dynamic dates: `{$SYSDATE()-7$}`, `{$FIRST_DAY_OF_MONTH()$}`, `{$LAST_DAY_OF_YEAR()$}`.
- **Output** — per row: Name, Layout, Format, Locale, Timezone, Save Output. Globals: Use Bursting Definition, Make Output Public, Save Data for Republishing. **Destinations:** Email, Printer, Fax, **FTP/SFTP** (dynamic names `myfile_%d_%m_%y.pdf`), **WebDAV**, content server.
- **Schedule** — Once / Hourly / Daily / Weekly / Monthly (day-of-month or "1st Monday") / Annually / Specific Dates, with start/end; or **Use Trigger** (run only when a condition is met).
- **Notification** — on completed / with warnings / failed / skipped via Email or HTTP.

Monitor recurring jobs at **Open > Report Jobs**; run history at **Open > Report Job History** (view saved output only if Save Output was set; republish only if Save Data for Republishing was set). Delivery servers (SMTP/FTP/WebDAV/printer) must be configured by an admin first.

## Fusion-specific

- **Catalog:** seeded reports under `Shared Folders/Applications/...`. Custom objects go under **`Shared Folders/Custom`** — never My Folders if they must be shared/scheduled.
- **Customize feature:** copies a seeded report into Custom and links it (patches don't overwrite). **Data model is NOT copied** — for data-model changes, copy & rename the data model and repoint. **Security grants are NOT copied** — reapply catalog permissions via `/analytics`.
- **Data sources in SaaS:** you generally can't add arbitrary JDBC sources — use the provided application source or, preferably, the **Oracle BI Server (subject-area) connection** so OTBI security carries through.
- **Roles:** **BI Author** (or `oracle.bi.publisher.developReport`) to create reports; Read+Run on the original; Read+Write on Custom.

## Decision guide (from the BIP side)

**Use OTBI** for exploration/interactive analysis: "show overdue AP invoices for this BU", variance analysis, operational dashboards, quick ad-hoc Excel pulls.

**Use BI Publisher** for:
- Customer/regulator-facing **documents** (invoices, POs, statements, dunning letters, checks, board-ready financials).
- **EFT/EDI** files (eText).
- **High-volume bursting** (thousands of payslips/invoices, one per recipient).
- **Scheduled, delivered** reports (nightly extract FTP'd to a partner; monthly statement emailed).
- **Pixel-perfect on governed OTBI data** — build the data model on an **OTBI subject area (Logical SQL)** for security, then apply an RTF/Excel template.

**Standard pattern:** validate the question in OTBI → build a BIP data model on that same subject area → attach a template. Governed security + layout precision + bursting/delivery.
