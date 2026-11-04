# Column Formula & Function Library

Build via **Criteria > column Options > Edit Formula** (Column Formula tab). This affects the column **in this analysis only** — it does not change the seeded subject-area column. Reference columns as `"Folder"."Column Name"`.

Syntax notes:
- Operator/character buttons sit below the formula box; **f(…)** = Insert Function, **Filter** = Insert Filter.
- Check **Custom Headings** to relabel the column.
- This is Oracle Analytics **Logical SQL**, not physical database SQL.

Full function reference: https://docs.oracle.com/en/middleware/bi/analytics-server/user-oas/functions.html

## Aggregate functions

```
SUM(expr)             AVG(expr)            COUNT(expr)
COUNT(DISTINCT expr)  MAX(expr)            MIN(expr)
MEDIAN(expr)          STDDEV(expr)         PERCENTILE(expr)
RANK(expr)            NTILE(expr, n)       MAVG(expr, n)
TOPN(expr, n)         BOTTOMN(expr, n)
```
Rank within a dimension (BY clause):
```
RANK("Sales Measures"."Dollars" BY "Time"."Year")
```

## Running / moving aggregates
```
RSUM(expr)   RCOUNT(expr)   RMAX(expr)   RMIN(expr)   MSUM(expr, n)
```

## CASE (conditional logic)
Search form:
```
CASE WHEN "Market"."Region" = 'West' THEN "Base Facts"."Revenue" * 1.2
     ELSE "Base Facts"."Revenue" END
```
Switch form:
```
CASE "Region"
  WHEN 'North' THEN 'Northern Territory'
  WHEN 'South' THEN 'Southern Territory'
  ELSE 'Other'
END
```
Bucketing example:
```
CASE
  WHEN "Invoice"."Days Outstanding" <= 30 THEN '0-30'
  WHEN "Invoice"."Days Outstanding" <= 60 THEN '31-60'
  WHEN "Invoice"."Days Outstanding" <= 90 THEN '61-90'
  ELSE '90+'
END
```

## FILTER ... USING (pre-aggregate restriction of a measure)
Compute a measure limited to a condition, alongside the unrestricted measure:
```
FILTER("Base Facts"."Revenue" USING "Time"."Year" = 2023)
FILTER("AP"."Invoice Amount" USING "Invoice"."Status" = 'Validated')
```

## Level-based measures (BY / AT) — totals at a chosen grain
```
AGGREGATE("Sales" BY "Time"."Month", "Markets"."Region")
AGGREGATE("Sales" AT "Time"."Year")
```
Use to put a region-level or year-level total on a detail row, e.g. percent-of-total:
```
"Base Facts"."Revenue" / AGGREGATE("Base Facts"."Revenue" BY "Markets"."Region")
```

## Time-series functions
```
AGO(measure, level, n)            -- value n periods ago (e.g., prior year)
TODATE(measure, level)            -- period-to-date (YTD, QTD)
PERIODROLLING(measure, start, end) -- rolling window (e.g., trailing 12 months)
```

## Date/time
```
CURRENT_DATE   CURRENT_TIMESTAMP(n)   NOW()
YEAR(d)  MONTH(d)  DAYOFMONTH(d)  DAYOFWEEK(d)  DAYOFYEAR(d)
QUARTER_OF_YEAR(d)  WEEK_OF_YEAR(d)  MONTHNAME(d)  DAYNAME(d)
HOUR(t)  MINUTE(t)  SECOND(t)
TIMESTAMPADD(interval, n, ts)
TIMESTAMPDIFF(interval, ts1, ts2)
```
Intervals: `SQL_TSI_DAY, SQL_TSI_WEEK, SQL_TSI_MONTH, SQL_TSI_QUARTER, SQL_TSI_YEAR`.
```
TIMESTAMPDIFF(SQL_TSI_MONTH, "Hire Date", CURRENT_DATE)   -- age in months
TIMESTAMPADD(SQL_TSI_MONTH, 12, "Order Date")             -- 12 months out
```

## String
```
CONCAT(a, b)   or   a || b
SUBSTRING(expr FROM start)        SUBSTRING(expr FROM start FOR len)
LEFT(expr, n)  RIGHT(expr, n)     LENGTH(expr)   CHAR_LENGTH(expr)
UPPER(expr)    LOWER(expr)
TRIM(BOTH ch FROM expr)           -- also LEADING / TRAILING
REPLACE(a, b, c)   LOCATE(find, in)   LOCATEN(...)   INSERT(...)
LISTAGG(col, ', ')
```
Full name:
```
CONCAT("Employee"."First Name", CONCAT(' ', "Employee"."Last Name"))
```

## Math
```
ABS(x)  ROUND(x, n)  CEILING(x)  FLOOR(x)  TRUNCATE(x, n)
POWER(a, b)  SQRT(x)  MOD(a, b)  LOG(x)  LOG10(x)  EXP(x)  SIGN(x)
```

## Conversion / null handling
```
CAST(expr AS CHAR(40))            -- also INTEGER, DATE, DOUBLE...
IFNULL(expr, 0)                   COALESCE(a, b, c)
NULLIF(a, b)
VALUEOF(NQ_SESSION."var")         -- session variable
VALUEOF("repositoryVar")          -- repository variable
```

## Using variables in formulas
| Type | In a formula |
|---|---|
| Repository | `VALUEOF("varName")` |
| Session (system) | `VALUEOF(NQ_SESSION.USER)` |
| Session (nonsystem) | `VALUEOF(NQ_SESSION."varName")` |
| Presentation | `@{varName}{default}` (quote strings: `'@{varName}{def}'`) |
| Global | `@{global.variables.varName}` |

Example with a presentation variable from a what-if prompt:
```
"Base Facts"."Revenue" * (1 + @{growthPct}{0.10})
```

> Quoting rule: the BI server does **not** auto-quote presentation-variable strings — wrap varchar references in single quotes yourself.

## Common business-report patterns

Percent of column total (pivot does this too, but as a formula):
```
"AP"."Invoice Amount" / AGGREGATE("AP"."Invoice Amount" BY "Business Unit"."Name")
```
Year-over-year growth:
```
("Revenue" - AGO("Revenue", "Time"."Year", 1)) / AGO("Revenue", "Time"."Year", 1)
```
Conditional count (count only validated invoices):
```
COUNT(CASE WHEN "Invoice"."Status" = 'Validated' THEN "Invoice"."Invoice Id" END)
```
