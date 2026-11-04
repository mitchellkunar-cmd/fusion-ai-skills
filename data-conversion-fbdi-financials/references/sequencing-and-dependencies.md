# Conversion Sequencing & Dependencies (Financials)

Conversions fail most often not on a single object but on **order**: a child object loaded before its parent exists rejects wholesale. Sequence by dependency, group into waves, and load setup/master data before transactions.

## Golden rule

**Parents before children.** A record that references a code, account, supplier, customer, or period that does not yet exist in Fusion will reject. Every crosswalk target must already be loaded/configured before the referencing object runs.

## Prerequisite configuration (must exist BEFORE any conversion load)

These are **setup**, not FBDI conversion objects, but nothing loads correctly without them:

- **Enterprise structures:** ledgers, legal entities, business units, chart of accounts structure & instance.
- **Chart of accounts value sets + values** — every segment value that legacy data maps to must exist (or be loaded first via the account-combinations / value-set path).
- **Open GL periods** for every period you will post to (opening balances, historical journals).
- **Calendars, currencies, and daily rates** for any foreign-currency transactions.
- **Banks / bank accounts** (for AP payments, AR receipts, cash management).
- **Payment terms, tax configuration, lookups** referenced by transactions.

Surface these as gating items in the conversion plan — they are often owned by the functional config team, not the conversion team, and are a common cutover blocker.

## Financials load order (waves)

```
WAVE 0  Setup / reference (config team)
        └─ COA structure, value sets + values, ledgers, LEs, BUs, periods,
           currencies + daily rates, banks, payment terms, tax setup

WAVE 1  Master data
        ├─ Suppliers (+ sites, site assignments)          [Procurement/Financials]
        ├─ Customers (accounts, sites, contacts)          [Import Customers]
        └─ Fixed-asset categories / prerequisites

WAVE 2  Opening balances
        ├─ GL opening balances / historical journals      [Journal Import → Import Journals]
        ├─ Fixed assets - mass additions / balances       [Post Mass Additions]
        └─ (Budget balances, if in scope)                 [Import Budget Balances]

WAVE 3  Open transactions
        ├─ Open AP invoices (unpaid/partially paid)       [Import Payables Invoices]
        ├─ Open AR transactions (open items)              [AutoInvoice → Import AutoInvoice]
        └─ Bank statements / open cash items              [Cash Management]

WAVE 4  In-flight / dependent
        └─ AP payments, AR receipts, applications, tax repository entries
```

### Cross-object dependencies to enforce
- **Suppliers → AP invoices.** Invoice's supplier + site must already exist. Vendor crosswalk (legacy vendor id → Fusion supplier/site) must be complete.
- **Customers → AR transactions.** Bill-to/ship-to must exist before AutoInvoice.
- **COA values + open periods → GL journals & balances.** Every account combination on a journal must be valid and the period open.
- **GL balances reconcile to subledgers.** If you convert open AP/AR *and* GL opening balances, decide whether subledger opens are *included in* or *additive to* the GL opening trial balance — double-counting here is a classic reconciliation break. Document the treatment before Mock 1.
- **Daily rates → any foreign-currency object.** Missing rate on the conversion date rejects the row.

## Open vs. historical (scoping decision, decide per object)

For each object, the business must decide the conversion depth — this drives volume, effort, and reconciliation:

| Object | Typical minimum | Common extended scope |
|---|---|---|
| GL | Opening trial balance (one balancing entry per account) | N periods of history / full-year actuals |
| AP | Open (unpaid) invoices | Paid-invoice history for 1099/reporting |
| AR | Open items | Transaction history |
| Fixed Assets | Net book value as of go-live | Full cost + accumulated depreciation history |

Surface this early — it is a business/scoping call, not a technical one, and it changes the object list and volumes materially.

## Batching within an object

Even a correctly-sequenced object must respect the load caps (≤100k records/import; ZIP ≤250 MB — see load-procedure.md) and the **all-or-nothing load** behavior. Batch by a natural key (period, source system, legal entity, letter range) so a failure isolates to one batch and you can reload just that batch.
