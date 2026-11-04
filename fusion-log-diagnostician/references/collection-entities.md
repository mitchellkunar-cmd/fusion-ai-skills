# Collection Entity Registry

Reference metadata for the entities collected by **Collect Planning Data** ("Load Entity process for entity X"). Used to (a) sanity-check that the parser found the right key columns, and (b) know which entities support **source-file enrichment** (joining the log back to the FBDI/collection CSV for richer diagnosis).

This registry is **advisory, not a gate.** `parse_collection_log.py` derives key columns from each log's own header, so an entity missing from this table still parses and diagnoses fine. Add rows as new entities are observed.

## Enrichment principle

Enrichment = join each log error back to the source CSV to recover fields the log omits (item numbers, the source org, quantities). It matters most when the log hides the true culprit — the canonical case is **TRANSFER_ORDERS**, where the source org is never printed (see `scp-collection-logs.md`). `parse_collection_log.py` implements the TRANSFER_ORDERS join today; other entities can be enriched the same way when a source file is available and the log is missing the actionable field.

## Observed entities

| Entity | Typical key columns (before ERROR CODE) | Source-file enrichment | Notes |
|---|---|---|---|
| TRANSFER_ORDERS | ORGANIZATION_CODE, TO_LINE_NUMBER, ORDER_NUMBER, FG_ORDER_TYPE | **Yes** — implemented (source vs receiving org) | Log shows receiving org only; join reveals FROM_ORGANIZATION_CODE + ITEM_NAME |
| PURCHASE_ORDERS | PURCH_LINE_NUM, SCHEDULE_LINE_NUM, ORDER_TYPE, ORDER_NUMBER, ORGANIZATION_CODE | Optional | Log omits the item number; a PO source file can supply it |
| UOM_CONVERSIONS | UNIT_OF_MEASURE, UOM_CODE, UOM_CLASS, CONVERSION_RATE, ITEM_NAME, DEFAULT_CONVERSION_FLAG | Not needed | Item number is already in the log |
| WIP_COMP_DEMANDS | ORGANIZATION_CODE, WIP_ENTITY_NAME, OPERATION_SEQ_NUM, ITEM_NAME | Not needed | Item + job already in the log |
| ASSIGNMENTS | ORGANIZATION_CODE, ASSIGNMENT_TYPE, ASSIGNMENT_SET_NAME, ITEM_NAME, REGION_CODE, REGION_TYPE, CUSTOMER_NAME, DEMAND_CLASS_ID, COUNTRY_CODE | Not needed | Very large entity; errors usually a tiny fraction |
| SOURCE_ORGS | ORGANIZATION_CODE, VENDOR_NAME, VENDOR_SITE_CODE, EFFECTIVE_DATE, SOURCE_ORGANIZATION_CODE, SOURCING_RULE_NAME, SOURCE_TYPE, QUANTITY_UOM | Not needed | Self-reference errors point at the sourcing rule |
| ITEM_CATSET_CAT_ASSIGNMENT | ORGANIZATION_CODE, ITEM_NAME, CATEGORY_NAME, CATEGORY_SET_NAME | Not needed | Duplicate-category conflicts |
| BOMS | ASSEMBLY_NAME, ORGANIZATION_CODE, ALTERNATE_BOM_DESIGNATOR | Not needed | Duplicate-key errors name the colliding key attributes |

## Entities seen in Oracle collections but not yet observed here

These commonly appear in Collect Planning Data and will mostly throw messages already in the catalog (item-not-collected, missing-attribute-value, invalid-combination, duplicate-key). When one shows up with a **novel** message, run the Tier-2 research escalation and cache the result.

`SUPPLIES`, `DEMANDS`, `ON_HAND`, `SAFETY_STOCK`, `SUPPLIER_CAPACITY`, `RESERVATIONS`, `WORK_ORDERS`, `WORK_ORDER_SUPPLIES`, `WORK_ORDER_COMPONENT_DEMANDS`, `ITEMS`, `ITEM_STRUCTURES`, `ROUTINGS`, `RESOURCES`, `RESOURCE_AVAILABILITY`, `CALENDARS`, `CUSTOMERS`, `SUPPLIERS`, `SOURCING_RULES`, `CARRIERS`, `INTERLOCATION_SHIPPING_NETWORKS`, `PRICE_LISTS`, `CURRENCY_CONVERSIONS`, `MEASURES`.

(Exact entity token comes from the log header — always trust the header over this list.)
