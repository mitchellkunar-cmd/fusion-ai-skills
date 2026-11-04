# AIAS Import & Runtime Rules

Confirmed through incremental testing of JSON imports into Oracle AIAS (Vision instance) and long debugging sessions. AIAS fails **silently** — these are the rules that keep you out of the failure modes.

## What imports vs what must be configured in the UI

| Component | Auto-imports? | Notes |
|---|---|---|
| Agent Team metadata (Name, Family, Product, Description, WorkflowCode) | ✅ | Top-level fields |
| Pipeline nodes | ✅ (with rules below) | From `Specification.dataPipeline.pipelineNodes` |
| Business Object dependencies | ⚠️ Creates NEW **or overwrites existing** | From `dependencies.boFunctionNodes`. Matching ObjectCode overwrites the BO's definition — can break other agents. Conflicts with seeded/registered BOs **silently fail the whole save**. Prefer creating BOs in the UI. |
| Variables | ❌ | Configure in Variables tab |
| Triggers (REST/Email/Schedule) | ❌ | Configure in Triggers tab |
| Error Handlers | ❌ | Configure in Error Handling tab |
| Security / Roles | ❌ | Configure in Security tab |
| LLM Provider | ❌ | Select in LLM tab |

## Critical import rules

**Rule 1 — Must use a real export as base.** From-scratch JSON silently creates an empty shell (agent team, blank canvas). Start from an exported real agent and modify nodes within it. Base: `aias-agent-builder/test-imports/LOOP_REAL_EXPORT.json`.

**Rule 2 — No two Returns under one Switch.** If a Switch has Return on **both** branches, the whole import silently loads zero nodes — even with intermediate nodes between Switch and Returns.
```
Switch → FOUND: Return / NOT_FOUND: Return          ❌
Switch → FOUND: LLM → Return / NOT_FOUND: Return    ❌
Switch → FOUND: LLM → END / NOT_FOUND: Return       ✅
Switch → FOUND: nodes → nested Switch / NOT_FOUND: Return  ✅
```
One branch Returns; the other chains onward to END or a different Switch's Return.

**Rule 3 — BOs auto-create OR overwrite.** New ObjectCode → created. Existing ObjectCode → **overwritten** (fields, path, params) — DANGER to other agents. Always use unique ObjectCodes. Confirmed: a matching code added invalid fields to an existing BO and caused 400s in both agents. **JSON import will NOT reliably register/redefine a BO** — importing an agent whose `boFunctionNodes` conflicts with what's registered = silent save error (tried ~4 ways). Create/edit BOs in the UI; the agent just references them.

**Rule 4 — All node types work individually.** START, END, LLM, CODE, BO_FUNCTION, SWITCH, RETURN confirmed by generation; EMAIL, HUMAN, LOOP confirmed by re-import of real exports.

**Rule 5 — LOOP is a container.** `type:"FOR_LOOP"` is WRONG (UI crash "No data to display"). Correct = `"LOOP"` with body nodes nested in `metadata.dataPipeline.pipelineNodes` + inner START/END; input name `"collection"` (not `"list"`); only a `"success"` outcome (no `"loop"`). See json-schema.md for the exact shape. Confirmed working import: START → LLM → LOOP[inner START → LLM → inner END] → LLM → END.

**Rule 6 — Seeded BOs are immutable.** Cannot delete/edit a seeded BO (e.g. `purchaseOrderLifeCycleDetails`), cannot add `?expand=`. Importing an agent that redefines a seeded BO silently fails to save. For child/line data, create a NEW custom BO on the child resource (`.../{id}/child/schedules`).

**Rule 7 — Imported prompts: keep short at import time.** Long multi-line prompts with `\n\n` can cause silent save failures after import. Generate with short placeholder prompts; deliver the full prompt text for the user to paste in the UI. (Nuance: post-import, long prompts save fine in the UI — a 4321-char prompt works. The import-time limiter is real but the bigger prompt killers are structural: bare `$`, and `.$output.subfield` on a `{}`-schema node.)

**Rule 8 — AIAS may strip ObjectCode suffixes on import.** A BO imported as `..._MKUN` appeared without `_MKUN`. Verify the actual BO name in the UI after import.

**Rule 9 — WorkflowCode collisions silently fail save.** Bump the code for a new agent.

**Rule 10 — Function names with hyphens fail at runtime.** "Function name not found," fails in ~0.05s before any REST call. AIAS auto-names child-resource functions with a hyphen (`getall_purchaseOrderLifeCycleDetails-schedules`) — rename to underscores and re-select on the node.

## Post-import checklist

1. ✅ Agent team + nodes on canvas
2. ✅ BOs present in Business Object tab (verify names — suffixes may be stripped)
3. ⚙️ Variables (Variables tab)
4. ⚙️ Triggers (Triggers tab)
5. ⚙️ LLM Provider (LLM tab)
6. ⚙️ Security Roles (Security tab)
7. ⚙️ Error-handler email (Error Handling tab)
8. ⚙️ Paste full LLM prompts; reconfigure Email/Document/External-REST auth if used
9. ✅ Save each BO/node; **Publish**
10. 🧪 Test by pasting a trace; iterate on content; republish

## Generator strategy

1. Maintain a base template JSON from a real agent (correct outer structure).
2. Inject nodes into `pipelineNodes`, BO defs into `dependencies.boFunctionNodes` (unique codes).
3. Switch branches: one → Return, the other → END or chain onward.
4. 13-digit timestamp-like node IDs; input IDs `<nodeId>_<n>`.
5. Short placeholder prompts; full prompt text delivered separately.
6. BOs: include only the query parameter (`q`/`{id}`, `isToken:true`); NO `&fields=`; NO invented response fields. User adds real fields via "Add Fields from Specification."
7. Unique ObjectCodes always.
8. Output final JSON; user imports and configures Variables/Triggers/Security/LLM manually.

## BO field-name rules — NEVER guess

Real Fusion field names differ from the obvious guess. Include response fields only when they come from a **real export** or a confirmed API response. Otherwise import the BO with just the query param and let the user "Add Fields from Specification."

| Guessed | Real | Resource |
|---|---|---|
| OrderedAmount | **Total** | purchaseOrders |
| CurrencyCode | **Currency** | purchaseOrders |
| Status | Status | purchaseOrders (matched) |
| Supplier | Supplier | purchaseOrders (matched) |

**Confirmed field names (from real API responses):**
- **purchaseOrders**: `POHeaderId` (int), `OrderNumber` (str), `Status` (str), `Supplier` (str), `Total` (num), `Currency` (str), child `lines.Quantity` (num), `lines.Item` (str). For invoice creation also available: `SupplierSite`, `BillToBU`, `CurrencyCode`, `PaymentTerms`.
- **purchaseOrderLifeCycleDetails**: `POHeaderId`, `OrderNumber`, `OrderedAmount`, `DeliveredAmount`, `InReceivingAmount`, `InTransitAmount`, `PaidAmount`, `UnpaidAmount`, `CurrencyCode`; child `schedules.ReceivedAmount`, `.ReceivedQuantity`, `.OrderedAmount`, `.OrderedQuantity`, `.UOM`, `.LineNumber`, `.LineDescription`, `.InvoicedAmount`, `.InvoicedQuantity`
- **invoices** (Payables `/fscmRestApi/resources/11.13.18.05/invoices`): `InvoiceId`, `InvoiceNumber`, `Supplier`, `InvoiceCurrency`, `InvoiceAmount`, `PaymentCurrency`, `InvoiceDate`, `AccountingDate`, `BusinessUnit`, `SupplierSite`, `PaymentTerms`, `InvoiceType`, `InvoiceSource`
- **invoiceLines** (child `invoices/{invoices_Id}/child/invoiceLines`): `LineNumber`, `LineType` (Item vs Tax/Freight), `Quantity`, `UnitPrice`, `LineAmount` (NOT "Amount"), `Description`/`ItemDescription`, `UOM`, `MatchType` (ITEM_TO_PO), `MatchBasis`, and the match keys `PurchaseOrderNumber`, `PurchaseOrderLineNumber`, `PurchaseOrderScheduleLineNumber`, `ReceiptNumber`. ⚠️ `invoiceLines` responses are **gzipped** — curl needs `--compressed`. Filter to item lines (`LineType=Item` AND `PurchaseOrderNumber` present) before matching — real invoices mix in tax/freight lines with null qty.
- **invoiceHolds**: POST to apply a hold (manual `HoldName` + `HoldReason`); set `ReleaseName` to release.

**Master confirmed list — READ THIS FILE for any resource not fully listed above:** `aias-agent-builder/src/lib/knowledge/confirmed-fields.txt`. It carries full confirmed field lists **and each resource's child sub-collections** for ~20 resources: `purchaseOrders` (fuller set: StatusCode, ProcurementBU, RequisitioningBU, BillToBU, Buyer, SupplierSite, Ordered, Total, TotalTax, PaymentTerms, ShippingMethod, children DFF/attachments/contractDocuments/globalDFFs/lines/...), `purchaseOrderLifeCycleDetails` (+PartiallyPaidAmount, Retainage, RetainageReleased, NetRetainage; children invoices/receipts/schedules/shipments/workConfirmations), `purchaseRequisitions`, `suppliers`, `invoices`, `receivingReceiptRequests`, `shipments`, `shipmentLines`, `itemsV2`, `inventoryOnhandBalances`, `inventoryMovementRequests`, `inventoryItemLots`, `inventoryCountTasks`, `inventoryOrganizations`, `subinventories`, `physicalInventories`, `transferOrders`, `demandAndSupplyPlans` (children PlanningDemands/PlanningSupplies/Items/Resources/Runs), `workOrders`, `salesOrdersForOrderHub`. For a single-field lookup across everything, `field-index.json` (2.8MB) in the same folder is a full searchable index.

## Child-resource BO patterns (get line/schedule data past a seeded parent)

- A custom BO on a **child resource** avoids the `expand` fight on a seeded parent. Path shape: `.../purchaseOrderLifeCycleDetails/{purchaseOrderLifeCycleDetails_Id}/child/schedules`. AIAS auto-names the function with a hyphen (`getall_purchaseOrderLifeCycleDetails-schedules`) → **rename to underscores** (`getall_poScheduleLines`) or it fails at runtime.
- **Keyed per-line fetch inside a Loop** beats position-based indexing: a BO with path `.../child/schedules?q=LineNumber={lineNum}` fetched as the *first* node inside the match loop returns just the one line (`items[0]`) — no array `.find()` (which the Code sandbox bans), and it survives non-contiguous / >25-row PO lines that a bulk first-page fetch would miss. Params: parent id + `lineNum` = `{{$context.$nodes.<LOOP>.$currentItem.<lineField>}}`. Guard: an empty `lineNum` produces `?q=LineNumber=` → 400 "expression token not found" → the loop errors → your fail-safe should hold, not approve.

## REST behavior

- Defaults to **25 records** — add `&limit=500` (or a tighter cap for token control).
- **Don't manually URL-encode** isToken params — the BO encodes natively; `%20` double-encodes → zero results. Pass raw strings; never `.split(" ").join("%20")`.
- Empty/null query value returns an **arbitrary first row**, not zero rows — a "not found" branch won't fire. Validate non-empty before the lookup.
- LIKE is case-sensitive — wrap both sides: `q=UPPER(Name) LIKE UPPER('%{X}%')`. Cap with `limit=20` when a substring can match many rows.
- Exact match `Name='{x}'` for precise intents (fewer tokens, no "Copy of..." noise); LIKE for fuzzy. Both coexist as separate BO scenarios.

## Test history (what actually passed/failed)

| Test | Nodes | Result |
|---|---|---|
| From-scratch JSON | 10 | ❌ shell only |
| Real export re-import (renamed) | 30 | ✅ |
| Trimmed to START+LLM+END | 3 | ✅ |
| Custom LLM on real base | 3 | ✅ |
| LLM + Code | 4 | ✅ |
| LLM + Code + BO_FUNCTION | 5 | ✅ |
| Real Switch + Return (rewired) | 6 | ✅ |
| Our Switch / our Return (real base) | 6 | ✅ |
| Full PO checker, all our nodes | 10 | ❌ |
| Full PO checker, no Returns | 8 | ✅ |
| + one Return on NOT_FOUND | 9 | ✅ |
| + second Return on FOUND | 10 | ❌ (Rule 2) |
| Return w/ literal value / no convergenceTargetId | 10 | ❌ |
| Switch → two Returns directly | 8 | ❌ (Rule 2) |
| `type:FOR_LOOP` | 5 | ❌ UI crash |
| `type:LOOP`, no sub-pipeline | 5 | ❌ empty canvas |
| `type:LOOP` container w/ nested pipeline | 5 | ✅ |
| LOOP + BO + CODE + EMAIL, long prompts | 8 | ❌ save fails |
| LOOP + short prompts | 6 | ✅ |
| Full workflow, short prompts | 8 | ✅ |
