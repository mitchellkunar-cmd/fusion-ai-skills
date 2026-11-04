# Financials FBDI Object Catalog

Authoritative per-object reference, grouped by functional area. Harvested from Oracle's `oefbf` FBDI-for-Financials guide (versions 24c–26b as noted) and its companion interface-table guides.

## How to read this catalog (grounding tiers)

FBDI facts come from three sources — know which one confirms what:

- **`oefbf` (FBDI for Financials) object page** confirms: object name, object owner, **XLSM template file**, **control (.ctl) file**, **UCM account**, **interface table(s)**, and the **import ESS process** name. It does **NOT** publish per-column required/optional flags.
- **The XLSM template itself** is the authoritative source for **required columns**: every interface-table sheet marks required headers with a leading `*` (row 3 shows a `* Required` legend). The **Required (26B template)** lists below were extracted directly from the 26B templates with `scripts/fbdi_required.py` — this is the strongest tier. Re-run it against another release's template if the user is on a different version.
- **Companion interface-table / "How X Data Is Processed" guides** (`fappp` Payables, `faofc`/`fairp` Receivables, `oedmf`) add **conditional-requirement logic and nuances** the template's simple `*` flag can't express (e.g. "supplier id is one-of several", "required only for foreign currency").

**Template vs. processing-guide nuance:** the template `*` marks a column required for a typical load; the processing guide may show a starred column is really *one-of a set* (e.g. AP marks Supplier Name **and** Number **and** Site, but functionally you supply one). Where both are known, both are given.

**Rule:** state a required-column claim only if it is tagged **Required (26B template)** or confirmed in an interface-table guide below. Anything still marked *unconfirmed* must be verified against the XLSM (run the script) before you rely on it — never fill it from memory. To refresh: `scripts/download_templates.ps1` fetches the XLSM, `scripts/fbdi_required.py <file>.xlsm --comments` prints the required set.

Object-page numeric suffixes (e.g. `-3177`) change every release; if a link 404s, search the object name in the current `oefbf` version.

### Authoritative guide structure (18 chapters, from the 25D/26A `toc.js`)

Overview · Assets · Budgetary Control · Cash Management · Customer Data Model · Financials Common Module · Financials for AsiaPacific · Financials for EMEA · Financials for Regional Localizations · Financials for the Americas · General Ledger · **Lease Accounting** · Payables · **Payments** · Receivables · **Revenue Management** · **Subledger Accounting** · Tax.

There is **no Expenses chapter** — Expense Management is not an FBDI area (see below). Use this list to confirm whether a requested object even belongs in FBDI before mapping it.

---

## PAYABLES

### Payables Standard Invoice Import
- **Import ESS process:** **Import Payables Invoices**
- **Owner:** FIN:Payables:Payables Invoice
- **XLSM:** `PayablesStandardInvoiceImportTemplate.xlsm` (tabs: Invoice Header, Invoice Lines)
- **Interface tables:** `AP_INVOICES_INTERFACE` (header), `AP_INVOICE_LINES_INTERFACE` (lines)
- **Required (26B template) — AP_INVOICES_INTERFACE:** Invoice ID `[INVOICE_ID]`, Business Unit `[OPERATING_UNIT]`, Source, Invoice Number `[INVOICE_NUM]`, Invoice Amount `[INVOICE_AMOUNT]`, Invoice Date `[INVOICE_DATE]`, Supplier Name `[VENDOR_NAME]`, Supplier Number `[VENDOR_NUM]`, Supplier Site `[VENDOR_SITE_CODE]`, Invoice Type `[INVOICE_TYPE_LOOKUP_CODE]`, Payment Terms `[TERMS_NAME]`
- **Required (26B template) — AP_INVOICE_LINES_INTERFACE:** Invoice ID `[INVOICE_ID]`, Line Type `[LINE_TYPE_LOOKUP_CODE]`, Amount
- **Processing-guide nuance** (`fappp`) — the template flags all three supplier fields, but functionally the header needs `INVOICE_ID` + **one** supplier identifier:
  - `INVOICE_ID` — unique; ties header to lines
  - Supplier id — at least ONE of `VENDOR_ID`, `VENDOR_NUM`, `VENDOR_SITE_ID`, `VENDOR_SITE_CODE`, or `PO_NUMBER`
- **Conditionally required — AP_INVOICES_INTERFACE:**
  - `INVOICE_NUM` — when loading multiple invoices for the same supplier; unique per supplier
  - `EXCHANGE_RATE` — if `EXCHANGE_RATE_TYPE` = User
  - `EXCHANGE_RATE_TYPE` — if `INVOICE_CURRENCY_CODE` is foreign
  - `EXCHANGE_DATE` — foreign-currency invoices (Spot/Corporate/user rate)
  - `LEGAL_ENTITY_ID` or `LEGAL_ENTITY_NAME` — when PO-matching
  - `GL_DATE` or `PREPAY_GL_DATE` — if invoice is in a future period
- **Required — AP_INVOICE_LINES_INTERFACE** (confirmed, `fappp`):
  - `INVOICE_ID` — must match a header row or the line is dropped
  - `LINE_NUMBER` — unique; duplicates rejected
  - `LINE_TYPE_LOOKUP_CODE` — `ITEM` | `TAX` | `MISCELLANEOUS` | `FREIGHT`
  - `AMOUNT`
- **Conditionally required — AP_INVOICE_LINES_INTERFACE:**
  - `DIST_CODE_COMBINATION_ID` — if not entering via the invoice spreadsheet
  - `PO_HEADER_ID`/`PO_NUMBER`, `PO_LINE_ID`/`PO_LINE_NUMBER` — when PO-matching
  - `STAT_AMOUNT` — needs a valid `PO_UNIT_OF_MEASURE`
  - `PRICE_CORRECT_INV_NUM` — when `PRICE_CORRECTION_FLAG` = Y
- **Gotchas:** duplicate invoice # per supplier → rejected; if `INVOICE_TYPE_LOOKUP_CODE` omitted, derived from amount (neg = CREDIT, else STANDARD); accounting-date precedence line → header → process param → Invoice Options; future accounting date allows accounting but not payment; don't populate Distribution Set when PO-matching/prorating/entering an account.

### Payables Payment Request Import
- **Import ESS process:** **Import Payables Payment Requests** (oefbf page labels it singular)
- **Owner:** FIN:Payables:Payables Payment Request
- **XLSM:** `PayablesPaymentRequestImportTemplate.xlsm` · **Control:** `ApPaymentRequestsInterface.ctl`
- **Interface table:** `AP_PAYMENT_REQUESTS_INT`
- **Required process params:** `Ledger`, `Source`
- **Required (26B template) — AP_PAYMENT_REQUESTS_INT:** Transaction Identifier `[INVOICE_ID]`, Party Name `[PARTY_NAME]`, Party Original System Reference `[PARTY_ORIG_SYSTEM_REFERENCE]`, Party Type `[PARTY_TYPE]`, Location Original System Reference `[LOCATION_ORIG_SYSTEM_REFERENCE]`, Business Unit `[OPERATING_UNIT]`, Source, Invoice Number `[INVOICE_NUM]`, Invoice Date `[INVOICE_DATE]`, Currency `[INVOICE_CURRENCY_CODE]`, Amount
- **Gotchas:** `Source` must exist in BOTH Payables Lookups (type `SOURCE`) AND TCA (Manage Trading Community Source Systems); only "Payment Request" invoice type supported; **prepayments NOT supported**; not for employees/AR customers; reusing Party Original System Reference across rows creates one party (updates name on reuse).

> **Suppliers are NOT in the Financials FBDI guide** — supplier master import lives in the Procurement/SCM `oefsc` guide (sibling skill). Do not look for it here.

---

## RECEIVABLES

### AutoInvoice Import
- **Import ESS process:** **Import AutoInvoice**
- **Owner:** FIN:Receivables (Invoice / Credit Memo / Debit Memo)
- **XLSM:** `AutoInvoiceImportTemplate.xlsm`
- **Interface tables:** `RA_INTERFACE_LINES_ALL` (`RaInterfaceLinesAll.ctl`), `RA_INTERFACE_DISTRIBUTIONS_ALL`, `RA_INTERFACE_SALESCREDITS_ALL`, `AR_INTERFACE_CONTS_ALL`
- **Required (26B template) — RA_INTERFACE_LINES_ALL:** Business Unit Name `[BU_NAME]`, Transaction Batch Source Name `[BATCH_SOURCE_NAME]`, Transaction Type Name `[CUST_TRX_TYPE_NAME]`, Transaction Line Type `[LINE_TYPE]`, Transaction Line Description, Currency Code `[CURRENCY_CODE]`, Currency Conversion Type `[CONVERSION_TYPE]`
- **Required (26B template) — RA_INTERFACE_DISTRIBUTIONS_ALL:** Business Unit Name `[BU_NAME]`, Account Class `[ACCOUNT_CLASS]` · **RA_INTERFACE_SALESCREDITS_ALL:** Business Unit Name `[BU_NAME]` · **AR_INTERFACE_CONTS_ALL:** Business Unit Name `[BU_NAME]`, Contingency Name `[CONTINGENCY_NAME]`
- **Processing-guide detail** (`faofc`) — required/conditional at the transaction-line level:
  - `BATCH_SOURCE_NAME`, `CURRENCY_CODE`, `DESCRIPTION`, `INTERFACE_LINE_CONTEXT`, `INTERFACE_LINE_ATTRIBUTE1-15` (enabled Line Transaction Flexfield attrs), `LINE_TYPE` (`LINE`|`TAX`|`FREIGHT`|`CHARGES`)
- **Conditionally required:**
  - `LINE_TYPE`=LINE → `AMOUNT`; bill-to `ORIG_SYSTEM_BILL_CUSTOMER_ID`/`_REF`; address `ORIG_SYSTEM_BILL_ADDRESS_ID`/`_REF`; txn type `CUST_TRX_TYPE_ID`/`_NAME`
  - `DOCUMENT_NUMBER` — manual numbering; `TRX_NUMBER` — if auto-numbering off
  - `LINE_TYPE`=TAX → `TAX_CODE` + at least one of `AMOUNT`/`TAX_RATE`
  - Rules: `ACCOUNTING_RULE_ID`/`_NAME`, `ACCOUNTING_RULE_DURATION` (and do NOT enter `GL_DATE`)
  - Link tax/freight to line: `LINK_TO_LINE_ATTRIBUTE1-15`, `LINK_TO_LINE_CONTEXT`
  - Credit memos: `REFERENCE_LINE_*`, `CREDIT_METHOD_FOR_ACCT_RULE`
  - `PRIMARY_SALESREP_ID`/`_NUMBER` — if "Require salesperson" system option on
- **Gotchas:** dummy freight/tax-only lines leave `AMOUNT` null; no `chr(10)`/`chr(13)` in DFF cols; `GL_DATE` in Open/Future-Enterable period only; passed `LINE_NUMBER` ignored (renumbered from 1); leave null: `CUSTOMER_TRX_ID`, `INTERFACE_LINE_ID`, `INTERFACE_STATUS`, `ORIGINAL_GL_DATE`, `REQUEST_ID`, etc.

### Customer Import
- **Import ESS process:** *unconfirmed* (data-import-batch mechanism; confirm ESS job name in the target pod)
- **Owner:** Trading Community / Receivables (customer master → TCA Registry + Receivables)
- **XLSM:** `CustomerImportTemplate.xlsm` — instruction tab + **19** interface-table tabs (confirmed)
- **Interface tables (19):** 16 TCA `HZ_IMP_*` tables + 3 Receivables `RA_*_INT_ALL` tables (below)
- **Universal key:** **Batch Identifier `[BATCH_ID]`** is required on **every** tab — it groups the whole load; the tables link parent→child by it plus source-system references.
- **Required (26B template) by tab:**
  - `HZ_IMP_PARTIES_T`: Batch Identifier, Party Type `[PARTY_TYPE]`
  - `HZ_IMP_PARTYSITES_T`: Batch Identifier, Identifying Address `[IDENTIFYING_ADDRESS_FLAG]`
  - `HZ_IMP_PARTYSITEUSES_T`: Batch Identifier, Party Site Use Type `[SITE_USE_TYPE]`
  - `HZ_IMP_ACCOUNTS_T`: Batch Identifier
  - `HZ_IMP_ACCTSITES_T`: Batch Identifier, Account Address Set `[SET_ID]`
  - `HZ_IMP_ACCTSITEUSES_T`: Batch Identifier, Purpose `[SITE_USE_CODE]`, Account Address Purpose Set `[SET_ID]`
  - `HZ_IMP_ACCOUNTRELS`: Batch Identifier, Account Relationship Set `[SET_ID]`
  - `HZ_IMP_ACCTCONTACTS_T`: Batch Identifier, Role Type `[ROLE_TYPE]`
  - `HZ_IMP_CONTACTPTS_T`: Batch Identifier, Contact Point Type `[CONTACT_POINT_TYPE]`
  - `HZ_IMP_RELSHIPS_T`: Batch Identifier, Relationship Type `[RELATIONSHIP_TYPE]`, Relationship Code `[RELATIONSHIP_CODE]`
  - `HZ_IMP_CONTACTS_T`, `HZ_IMP_CONTACTROLES`, `HZ_IMP_LOCATIONS_T`, `HZ_IMP_ROLERESP`, `HZ_IMP_CLASSIFICS_T`, `HZ_IMP_PERSONLANG`: Batch Identifier only
  - `RA_CUSTOMER_PROFILES_INT_ALL`: Batch Identifier, Insert Update Indicator `[INSERT_UPDATE_FLAG]`, Customer Account Source System `[CUST_ORIG_SYSTEM]`, Source System Reference `[CUST_ORIG_SYSTEM_REFERENCE]`, Credit Hold `[CREDIT_HOLD]`, Organization ID `[ORG_ID]`
  - `RA_CUST_PAY_METHOD_INT_ALL`: + Receipt Method `[PAYMENT_METHOD_NAME]`, Primary `[PRIMARY_FLAG]`, Start Date `[START_DATE]`
  - `RA_CUSTOMER_BANKS_INT_ALL`: + Bank Account Name `[BANK_ACCOUNT_NAME]`, Country `[COUNTRY_CODE]`, Primary Owner `[PRIMARY_ACCT_OWNER]`
- **Gotchas:** hierarchical (Parties → Accounts → Sites → Site Uses); all populated tabs must share consistent `BATCH_ID` + source-system refs.

### Receivables Standard Receipt Import (Lockbox)
- **Import ESS process:** **Process Receipts Through Lockbox**
- **Owner:** FIN:Receivables:Receivables Standard Receipt
- **XLSM:** `ReceivablesStandardReceiptImportTemplate.xlsm` · **Control:** `arlockboximportc.ctl`
- **Interface table:** `AR_PAYMENTS_INTERFACE_ALL` → flows to `AR_INTERIM_CASH_RECEIPTS_ALL`, `AR_INTERIM_CASH_RCPT_LINES_ALL`
- **Required (26B template)** by record type: **Payment (Record 6):** Item Number `[ITEM_NUMBER]`, Remittance Amount `[REMITTANCE_AMOUNT]`, Receipt Number `[CHECK_NUMBER]`, Receipt Date `[RECEIPT_DATE]` · **Lockbox Header/Trailer (5/8):** Lockbox Number `[LOCKBOX_NUMBER]` · **Batch Header/Trailer (3/7):** Batch Name `[BATCH_NAME]` · **Overflow (Record 4):** Item Number, Overflow Sequence `[OVERFLOW_SEQUENCE]`
- **Required — AR_PAYMENTS_INTERFACE_ALL** (confirmed, `fairp`):
  - `RECORD_TYPE`, `REMITTANCE_AMOUNT`, `CHECK_NUMBER`, `ITEM_NUMBER` (required even with no batch/lockbox records)
- **Conditionally required:** `LOCKBOX_NUMBER` (on lockbox headers/trailers); `BATCH_NAME` (batch header/trailer); `BILL_TO_LOCATION` (if "Require billing location" option on); `TRANSIT_ROUTING_NUMBER` + `ACCOUNT` (both together if either present)
- **Gotchas:** overflow records carry same `ITEM_NUMBER` + `OVERFLOW_INDICATOR`/`OVERFLOW_SEQUENCE`; `AMOUNT_APPLIED1-8` must sit on the same record as the invoice number applied; don't reorder/delete template columns (hiding ok); cross-currency needs application info to derive rate.

---

## TAX

### Tax Entry Repository Data Upload Interface
- **Import ESS process:** **Import External Transactions to the Tax Repository**
- **Owner:** FIN:Tax:Transactions
- **XLSM:** `ZX_TER_IMPORT.xlsm` · **Control:** `ZxTERDataUploadInterface.ctl` · **UCM:** `fin/tax/import`
- **Interface tables:** `ZX_TRANSACTION`, `ZX_TRANSACTION_LINES`, `ZX_ITEM_DISTRIBUTIONS`, `ZX_TAX_LINES_INTERFACE`, `ZX_TAX_DISTS_INTERFACE`, `ZX_TAX_ALLOCS_INTERFACE`
- **Required (26B template)** — every tab keyed by **Batch Name `[BATCH_NAME]` + Document Number `[TRX_NUMBER]`**:
  - **Transaction Headers:** + Event Class `[EVENT_CLASS_CODE]`, Legal Entity Identifier, Document Date `[TRX_DATE]`, Accounting Date `[HDR_GL_DATE]`, Currency Code `[TRX_CURRENCY_CODE]`, Currency Conversion Date/Rate/Type, First-Party Tax Registration Number
  - **Transaction Lines:** + Line Number `[TRX_LINE_NUMBER]`, Line Class `[LINE_CLASS]`, Amount `[LINE_AMT]`, Debit Account `[DEBIT_ACCT_STRING]`, Credit Account `[CREDIT_ACCT_STRING]`
  - **Tax Lines:** + Line Number, Summary Tax Line Number, Tax Regime `[TAX_REGIME_CODE]`, Tax, Tax Status, Tax Rate Code, Tax Rate, Tax Amount `[TAX_AMT]`
  - (Transaction Line Distributions / Tax Line Distributions / Tax Allocations similarly keyed — see template)
- **Purpose:** bring externally-calculated tax transactions into the Tax Repository for reporting.

### China Value Added Tax Invoice Import (regional)
- **Import ESS process:** **Import VAT Invoices for China**
- **Owner:** FIN:Financials for Asia/Pacific:China Value Added Tax Invoice
- **Control:** `JaInvoicesImport.ctl` · **UCM:** `fin/receivables/import` · **Interface table:** `JA_CN_TRXIMP_RPT`
- **XLSM / required columns:** *unconfirmed*

> **NOT FBDI objects** (do not treat as convertible via FBDI): Tax Rates, Tax Registrations, Tax Exemptions, Party Tax Profiles, Tax Zones — these are **Tax setup**, loaded via the **Tax Configuration Content Upload** (ESS: *Import Tax Configuration Content*) / rapid-implementation spreadsheets, not `oefbf`. Tax Reporting Ledger is a reporting solution, not an import object.

---

## CASH MANAGEMENT

### Cash Management Bank Statement Data Import
- **Import ESS process:** **Import Bank Statement from a Spreadsheet** (after Load Interface File for Import)
- **Owner:** FIN:Cash Management:Bank Statement
- **XLSM:** `CashManagementBankStatementImportTemplate.xlsm`
- **Interface tables:** `CE_STATEMENT_HEADERS_INT`, `CE_STATEMENT_LINES_INT`, `CE_STMT_BALANCES_INT`, `CE_STMT_BAL_AVALBTY_INT`, `CE_STMT_LINE_AVALBTY_INT`, `CE_STMT_LINE_CHARGES_INT`
- **Control files:** `CeBankStmtHeaderInterface.ctl`, `CeBankStmtLineInterface.ctl`, `CeBankStmtBalanceInterface.ctl`, `CeBankStmtBalAvailInterface.ctl`, `CeBankStmtLineAvailInterface.ctl`, `CeBankStmtLineChargesInterface.ctl`
- **Required (26B template)** — every sheet keyed by **Statement Number + Bank Account Number**:
  - **Statement Headers:** + Intra-Day Statement, Statement Date, Currency Code, Statement From Date, Statement To Date
  - **Statement Lines:** + Line Number, Transaction Code, Transaction Type, Amount, Bank Account Currency, Booking Date
  - **Statement Balances:** + Balance Code, Balance Amount, Balance Currency, Credit-Debit Indicator, Balance Date (availability/charges sheets similarly keyed)

### Cash Management External Transactions Import
- **Import ESS process:** **Import External Transactions**
- **Owner:** FIN:Cash Management:Cash Transactions
- **XLSM:** `CashManagementExternalTransactionsImportTemplate.xlsm` · **Interface table:** `CE_EXT_TRX_INTERFACE` (template sheet `CE_EXTERNAL_TRANSACTIONS`)
- **Required (26B template):** Bank Account `[BANK_ACCOUNT]`, Amount, Date `[TRANSACTION_DATE]`, Account Transaction `[ACCOUNTING_FLAG]`

### Cash Management Bank Statement Reconciliation Data Import
- **Import ESS process:** **External Bank Statement Reconciliation Data**
- **XLSM:** `CashManagementBankStmtReconImportTemplate.xlsm` · **Control:** `CeBankStmtReconImport.ctl` · **Interface table:** `CE_EXTERNAL_RECON_INT`
- **Gotcha:** Reconciliation Reference groups transactions for auto-reconciliation (it's a column, not a separate object).
- **Required (26B template) — CE_EXTERNAL_RECON_INT** (all 5 columns required): External Recon Reference `[EXTERNAL_RECON_REFERENCE]`, Bank Account ID `[BANK_ACCOUNT_ID]`, Source Code `[RECON_SOURCE_CODE]`, Source ID `[SOURCE_ID]`, Source Line ID `[SOURCE_LINE_ID]`

### Cash Management Cash Position Data Import
- **Import ESS process:** `Load Interface File for Import` → auto-invokes **Cash Position Data Transfer** (loads to Cash Position Transaction Cube)
- **Interface tables:** `CE_CP_STMT_HEADERS_INT`, `CE_CP_STMT_LINES_INT`, `CE_CP_SYS_TRX_INT`
- **Gotcha (confirmed):** for dimensional columns with no valid value, supply defaults `NO_BANK_VALUE`, `NO_BANK_ACCOUNT_VALUE`, `NO_LEGAL_ENTITY_VALUE`, `NO_CURR_VALUE`, `NO_TRANSACTION_TYPE_VALUE`.
- **XLSM / control / required columns:** *unconfirmed* (object de-emphasized in newest guide versions)

---

## GENERAL LEDGER

All 9 GL objects share UCM account `fin/generalLedger/import` **except** Budget Balances, which uses `fin/generalLedgerBudgetBalance/import`. Required columns are **not published in `oefbf`** for any GL object — confirm in the XLSM or `oedmf`.

### Journal Import
- **Import ESS process:** **Import Journals** · **Owner:** FIN:General Ledger:Journal
- **XLSM:** `JournalImportTemplate.xlsm` · **Control:** `GlInterface.ctl` · **Interface table:** `GL_INTERFACE`
- **Required (26B template) — GL_INTERFACE:** Status Code (`STATUS`, use `NEW`), Ledger ID `[LEDGER_ID]`, Effective Date of Transaction `[ACCOUNTING_DATE]`, Journal Source `[USER_JE_SOURCE_NAME]`, Journal Category `[USER_JE_CATEGORY_NAME]`, Currency Code `[CURRENCY_CODE]`, Journal Entry Creation Date `[DATE_CREATED]`, Actual Flag `[ACTUAL_FLAG]` (`A`/`B`/`E`). Plus the account via `SEGMENT1-30` and amount via `ENTERED_DR`/`ENTERED_CR` (functionally required though not `*`-flagged).
- The workhorse of GL conversion (opening balances + historical journals).

### Import Account Combinations
- **Import ESS process:** **Import Account Combinations** · **Owner:** FIN:General Ledger:Chart of Accounts
- **XLSM:** `AccountCombinationsImportTemplate.xlsm` · **Control:** `GlAccountCombinationsInterface.ctl` · **Interface table:** `GL_BULK_COMBINATIONS_INT`
- **Required (26B template) — GL_BULK_COMBINATIONS_INT:** Chart of Accounts Code `[STRUCTURE_INSTANCE_CODE]`, Import Group Identifier `[GROUP_NUMBER]` (plus the segment value columns for the combination being created).

### Import Segment Values and Hierarchies (COA value set values)
- **Import ESS process:** **Import Segment Values and Hierarchies** · **Owner:** FIN:General Ledger:Chart of Accounts
- **XLSM:** `ChartofAccountsSegmentValuesandHierarchiesImportTemplate.xlsm`
- **Controls:** `GlSegmentHierInterface.ctl`, `GlSegmentValuesInterface.ctl` · **Interface tables:** `GL_SEGMENT_HIER_INTERFACE`, `GL_SEGMENT_VALUES_INTERFACE`
- **Required (26B template) — GL_SEGMENT_VALUES_INTERFACE:** Value Set Code `[VALUE_SET_CODE]`, Value, Summary Flag `[SUMMARY_FLAG]`, Enabled Flag `[ENABLED_FLAG]`, Allow Posting Flag `[ALLOW_POSTING_FLAG]`, Allow Budgeting Flag `[ALLOW_BUDGETING_FLAG]`
- **Required (26B template) — GL_SEGMENT_HIER_INTERFACE:** Value Set Code `[VALUE_SET_CODE]`, Tree Code `[TREE_CODE]`, Tree Version Name `[TREE_VERSION_NAME]`, Tree Version Start Date `[TREE_VERSION_START_DATE_ACTIVE]`
- This is how you load chart-of-accounts value-set values + hierarchies (a Wave-0 prerequisite).

### Import and Calculate Daily Rates
- **Import ESS process:** **Import and Calculate Daily Rates** · **Owner:** FIN:General Ledger:Currency Conversion Rate
- **XLSM:** `DailyRatesImportTemplate.xlsm` · **Control:** `GlDailyRatesInterface.ctl` · **Interface table:** `GL_DAILY_RATES_INTERFACE`
- **Required (26B template) — GL_DAILY_RATES_INTERFACE:** From Currency, To Currency, From Conversion Date, To Conversion Date, Conversion Rate Type, Conversion Rate
- Prerequisite for any foreign-currency conversion object.

### Import Historical Rates
- **Import ESS process:** **Import Historical Rates** · **Owner:** FIN:General Ledger:Historical Conversion Rate
- **XLSM:** `GlHistoricalRatesImportTemplate.xlsm` · **Control:** `GlHistoricalRatesInterface.ctl` · **Interface table:** `GL_HISTORICAL_RATES_INT`
- **Required (26B template) — GL_HISTORICAL_RATES_INT:** Ledger `[LEDGER_NAME]`, Action `[IMPORT_ACTION_CODE]`, Accounting Period `[PERIOD_NAME]`, Target Currency `[TARGET_CURRENCY_CODE]`, Value Type `[VALUE_TYPE_CODE]`, Credit Amount or Rate `[CREDIT_AMOUNT_RATE]`, Roll Forward `[AUTO_ROLL_FORWARD_FLAG]`

### Import General Ledger Budget Balances
- **Import ESS process:** **Validate and Upload Budgets** · **Owner:** FIN:General Ledger:General Ledger Budget Balance
- **XLSM:** `GeneralLedgerBudgetBalanceImportTemplate.xlsm` · **Control:** `GlBudgetInterface.ctl` · **UCM:** `fin/generalLedgerBudgetBalance/import` · **Interface table:** `GL_BUDGET_INTERFACE`
- **Required (26B template):** the template marks **no** columns with `*`. Functionally you must supply the budget name, ledger, period, account (`SEGMENT1-30`), and amount — confirm against the template instructions / `oedmf` before loading.
- **Gotcha:** loads to the GL balances cube ONLY (analysis/reporting). To load an expense budget into BOTH GL and Budgetary Control, use the Budgetary Control Budget Import instead.

### Chart of Accounts Mapping Rules Import
- **Import ESS process:** **Import Chart of Accounts Mapping Segment Rules** · **Owner:** FIN:General Ledger:Chart of Accounts Mappings
- **XLSM:** `ChartofAccountsMappingRulesImportTemplate.xlsm`
- **Controls:** `GlCoaMapSegmentRulesInterface.ctl`, `GlCoaMapRollupRulesInterface.ctl` · **Interface tables:** `GL_COA_MAP_SEGMENT_RULES_INT`, `GL_COA_MAP_ROLLUP_RULES_INT`
- **Required (26B template) — GL_COA_MAP_SEGMENT_RULES_INT:** Chart of Accounts Mapping Name `[COA_MAPPING_NAME]`, Action, Target Chart of Accounts Code `[TO_CHART_OF_ACCOUNTS_CODE]`, Source Chart of Accounts Code `[FROM_CHART_OF_ACCOUNTS_CODE]`
- **Required (26B template) — GL_COA_MAP_ROLLUP_RULES_INT:** Chart of Accounts Mapping Name `[COA_MAPPING_NAME]`, Action `[IMPORT_ACTION_CODE]`, Target Segment Code `[TO_SEGMENT_CODE]`, Target Value `[TO_SEGMENT_VALUE]`, First Source Segment Low Value `[FROM_SEGMENT1_VALUE_LOW]`
- One template loads both segment rules and rollup rules.

### Cross-Validation Combinations Import
- **Import ESS process:** **Manage Account Combination Validation Rules** · **Owner:** FIN:General Ledger:Chart of Accounts
- **XLSM:** `CrossValidationCombinationsImportTemplate.xlsm` · **Control:** `GlCvCombinationsInt.ctl` · **Interface table:** `GL_PACS_COMBINATIONS_INT`
- **Required (26B template) — GL_CV_COMBINATIONS_INT:** Name `[PACS_DEFINITION_NAME]`, Action `[IMPORT_ACTION_CODE]`, First Validation Segment Value `[SEGMENT_VALUE1]`, Second Validation Segment Value `[SEGMENT_VALUE2]` (template sheet loads via `GL_CV_COMBINATION_SETS` → `GL_CV_COMBINATIONS_INT`)

### Cross-Validation Rules Import
- **Import ESS process:** **Manage Account Combination Validation Rules** (shared with Combinations Import) · **Owner:** FIN:General Ledger:Chart of Accounts
- **XLSM:** `CrossValidationRulesImportTemplate.xlsm` · **Control:** `GlCrossValidationRulesInt.ctl` · **Interface table:** `GL_CROSS_VALIDATION_RULES_INT`
- **Required (26B template) — GL_CROSS_VALIDATION_RULES_INT:** Chart of Accounts Code `[CHART_OF_ACCOUNTS_CODE]`, Action `[IMPORT_ACTION_CODE]`, Name `[RULE_CODE]`, Enabled `[ENABLED_FLAG]`, Rule Error Message `[RULE_ERROR_MESSAGE_TEXT]`

---

## BUDGETARY CONTROL

### Budgetary Control Budget Import
- **Import ESS process:** **Import Budget Amounts** (BC only) OR **Import Budget for Budgetary Control and General Ledger** (both)
- **Owner:** FIN:Budgetary Control:Budgetary Control Budget Entry
- **XLSM:** `BudgetImportTemplate.xlsm` · **UCM:** `fin/budgetaryControl/import`
- **Control files:** `XccBudgetInterface.ctl` (single period), `XccBudgetMultiPeriodInt.ctl` (multi period)
- **Interface tables:** `XCC_BUDGET_INTERFACE` (single period), `XCC_BUDGET_MULTI_PERIOD_INT` (multi period)
- **Required (26B template) — XCC_BUDGET_INTERFACE:** Source Budget Type `[SOURCE_APPLICATION]`, Source Budget Name `[SOURCE_BUDGET]`, Budget Entry Name `[DATA_SET]`, Line Number `[LINE_NUMBER]`, Amount, Currency Code `[CURRENCY_CODE]`, Period Name `[PERIOD_NAME]`
- **Required (26B template) — XCC_BUDGET_MULTI_PERIOD_INT:** Source Budget Type, Source Budget Name, Budget Entry Name, Line Number, Currency Code (amounts are positional `AMOUNT1…AMOUNT260`, not a single `*` column)
- **Gotchas:** one template feeds two tables — single-period rows → `XCC_BUDGET_INTERFACE` (`AMOUNT` + `PERIOD_NAME`); multi-period rows → `XCC_BUDGET_MULTI_PERIOD_INT` (positional `AMOUNT1…AMOUNT260` keyed to `BUDGET_YEAR`). Balances are system-derived — no separate BC balances import object.

---

## INTERCOMPANY

### Intercompany Transaction Import
- **Import ESS process:** **Import Intercompany Transactions**
- **Owner:** FIN:Financials Common Module:Intercompany Transaction
- **XLSM:** `IntercompanyTransactionImportTemplate.xlsm` · **Control:** `funtransactionsimport.ctl` · **UCM:** `fin/intercompany/import`
- **Interface tables (5):** `FUN_INTERFACE_CONTROLS`, `FUN_INTERFACE_BATCHES`, `FUN_INTERFACE_HEADERS`, `FUN_INTERFACE_DIST_LINES`, `FUN_INTERFACE_BATCHDISTS`
- **Structure (from template header markers):** single flat file; an **Interface Line Code** (C/B/H/L/D) routes each row to its table:
  - **C (Controls):** Source
  - **B (Batches):** Source, Batch Number, Provider, Transaction Type Name, Batch Date, Accounting Date, Currency
  - **H (Headers):** Transaction Number, Receiver, Debit, Credit
  - **L (Dist Lines):** Distribution Number, Party Type, Debit, Credit
  - **D (Batch Dists):** Line Number, Percentage
- **Gotchas:** Debit/Credit both flagged required but only one used per line (one-of-pair); **Transaction Type Name** required, Code is not; header/batch/line links built at load time via SQL*Loader sequences → **row ordering/grouping in the file matters**; explicit-amount distributions → L, percentage allocations → D; dates `YYYY/MM/DD`; Provider/Receiver must match existing intercompany organizations. **Intercompany Organizations & Balancing Rules are NOT FBDI objects** (FSM setup) — only this one Intercompany FBDI object exists.

---

## PAYMENTS

Chapter 14 contains exactly two objects: Import Legacy Credit Cards and Supplier Bank Account Import.

### Supplier Bank Account Import
- **Import ESS process:** **Import Supplier Bank Accounts** · **UCM:** `fin/payables/import`
- **Owner:** FIN:Payments:External Payee / External Bank Account
- **XLSM:** `SupplierBankAccountImportTemplate.xlsm`
- **Controls:** `IbyTempExtPayees.ctl`, `IbyTempExtBankAccts.ctl`, `IbyTempPmtInstrUses.ctl`
- **Interface tables:** `IBY_TEMP_EXT_PAYEES`, `IBY_TEMP_EXT_BANK_ACCTS`, `IBY_TEMP_PMT_INSTR_USES`
- **Required (26B template)** — all keyed by **Import Batch Identifier `[FEEDER_IMPORT_BATCH_ID]` + Payee Identifier `[TEMP_EXT_PAYEE_ID]`**:
  - `IBY_TEMP_EXT_PAYEES`: + Supplier Number `[VENDOR_NUM]`, Pay Each Document Alone `[EXCLUSIVE_PAYMENT_FLAG]`
  - `IBY_TEMP_EXT_BANK_ACCTS`: + Payee Bank Account Identifier `[TEMP_EXT_BANK_ACCT_ID]`, Bank Name, Branch Name, Account Country Code `[COUNTRY_CODE]`, Account Number `[BANK_ACCOUNT_NUM]`
  - `IBY_TEMP_PMT_INSTR_USES`: + Payee Bank Account Identifier, Assignment Identifier `[TEMP_PMT_INSTR_USE_ID]`, Primary Flag `[PRIMARY_FLAG]`
- **Sequencing:** load **after** suppliers exist (SCM `oefsc` guide) — bank accounts attach to payees.

### Import Legacy Credit Cards
- **Import ESS process:** **Import Legacy Credit Cards**
- **XLSM:** `IbyLegacyCreditCardImportTemplate.xlsm` · **UCM:** `fin/payments/import` · **Sheet:** `TokenizedCreditCardDetails`
- **Required (26B template):** Origin Source System `[ORIG_SYSTEM]`, Token Number, Origin Site Purpose Source Reference `[ORIG_SYSTEM_REFERENCE]`, Expiry Date, Card Brand `[CARD_ISSUER_CODE]`, Origin System Reference of Owner `[OWNER_ORIG_SYSTEM_REFERENCE]`, Owner Level `[OWNER_LEVEL]`, Card Holder Name `[CARD_HOLDER_NAME]`
- **Purpose:** loads legacy/historical corporate credit-card data. NOT the live corporate-card transaction feed loader.

---

## EXPENSES — not an FBDI area

**There is no "Expenses" functional area in the `oefbf` guide.** Do not attempt Expense Management via FBDI. Where these actually load:
- **Expense reports** — no FBDI template exists (Oracle support-confirmed); use the **Expenses REST API** / UI.
- **Corporate-card transaction feeds** (MasterCard CDF3, Amex GL1025) — loaded via **Upload/Process Corporate Card Transactions**, not FBDI.
- **Per diem / mileage rates, expense templates** — Setup and Maintenance configuration, not FBDI.
- Employee **payment requests** → use **Payables Payment Request Import** (Payables section above).

> **Naming trap:** `oefbf` objects with "Expense" in the name (*Expense Lease Contract Import*, *Miscellaneous Expense Payments Import*, etc.) belong to **Lease Accounting**, NOT Expense Management.

---

## FIXED ASSETS (Assets)

7 objects, owner FIN:Assets:Fixed Asset. **UCM trap:** all use `fin/fixedAsset/import` **except Fixed Asset Lease Import**, which uses `fin/assets/import`. Required columns are **not published in `oefbf`** — confirm in the XLSM. **There is no separate "asset balances" object** — asset opening balances (cost + accumulated depreciation / NBV at go-live) load through **Mass Additions**.

### Fixed Asset Mass Additions Import
- **Import ESS process:** **Post Mass Additions** · **UCM:** `fin/fixedAsset/import`
- **XLSM:** `FixedAssetMassAdditionsImportTemplate.xlsm`
- **Interface tables:** `FA_MASS_ADDITIONS`, `FA_MASSADD_DISTRIBUTIONS`, `FA_MC_MASS_RATES`
- **Controls:** `FaMassAdditions.ctl`, `FaMassaddDistributions.ctl`, `FaMcMassRates.ctl`
- **Required (26B template) — FA_MASS_ADDITIONS:** Interface Line Number, Asset Book `[BOOK_TYPE_CODE]`, Asset Description, Cost `[FIXED_ASSETS_COST]`, Asset Units `[FIXED_ASSETS_UNITS]`, Posting Status `[POSTING_STATUS]`, Depreciate `[DEPRECIATE_FLAG]` · **FA_MASSADD_DISTRIBUTIONS:** Units Assigned
- **The primary asset-conversion object.** `FA_MC_MASS_RATES` is only relevant when reporting/MRC books are used.

### Fixed Asset Mass Adjustments Import
- **Import ESS process:** **Post Mass Fixed Asset Financial Transactions**
- **XLSM:** `FixedAssetMassAdjustmentsImportTemplate.xlsm`
- **Interface tables:** `FA_ADJUSTMENTS_T`, `FA_ADJ_SRC_LINES_T`, `FA_ADJ_RATES_INT_V` · **Controls:** `FaAdjustmentsT.ctl`, `FaAdjSrcLinesT.ctl`, `FaAdjRatesInt.ctl`
- **Required (26B template)** — all tabs keyed by **Batch Name `[BATCH_NAME]` + Asset Book `[BOOK_TYPE_CODE]` + Asset Number `[ASSET_ID]` + Transaction Type `[TRANSACTION_TYPE_CODE]`**; FA_ADJUSTMENTS_T also requires **Posting Status `[POSTING_STATUS]`**, FA_ADJ_SRC_LINES_T also **Source Line Number `[SOURCE_LINE_ID]`**

### Fixed Asset Mass Revaluations Import
- **Import ESS process:** **Post Mass Fixed Asset Financial Transactions** (shared with Adjustments)
- **XLSM:** `FixedAssetMassRevaluationsImportTemplate.xlsm`
- **Interface table:** `FA_ADJUSTMENTS_T` · **Control:** `FaAdjustmentsT.ctl`
- **Required (26B template) — FA_ADJUSTMENTS_T:** Transaction Group `[BATCH_NAME]`, Asset Book `[BOOK_TYPE_CODE]`, Asset Number `[ASSET_ID]`, Transaction Type `[TRANSACTION_TYPE_CODE]`, Posting Status `[POSTING_STATUS]`
- **Gotcha:** loads into the **same** `FA_ADJUSTMENTS_T` table/control/process as Adjustments — only the XLSM differs.

### Fixed Asset Mass Retirements Import
- **Import ESS process:** **Post Mass Retirements**
- **XLSM:** `FixedAssetMassRetirementsImportTemplate.xlsm`
- **Interface tables:** `FA_RETIREMENTS_T`, `FA_RETIREMENT_DIST_T`, `FA_RET_SRC_LINES_T` · **Controls:** `FaRetirementsT.ctl`, `FaRetirementDistsT.ctl`, `FaRetSrcLinesT.ctl`
- **Required (26B template)** — keyed by **Batch Name `[BATCH_NAME]` + Asset Book `[BOOK_TYPE_CODE]` + Asset Number `[ASSET_ID]`**; FA_RETIREMENTS_T also **Transaction Type**, FA_RETIREMENT_DIST_T also **Units Retired `[UNITS_RETIRED]`**, FA_RET_SRC_LINES_T also **Source Line `[SOURCE_LINE_ID]`**
- Handles retirements + reinstatements. After load: "Ready to Post" on the Retirements infotile, then Post.

### Fixed Asset Mass Transfers Import
- **Import ESS process:** **Post Mass Transfers**
- **XLSM:** `FixedAssetMassTransfersImportTemplate.xlsm`
- **Interface tables:** `FA_TRANSFERS_T`, `FA_TRANSFER_DISTS_T`, `FA_BOOK_TRANSFERS_INT`, `FA_BOOK_TRANSFER_RATES_INT_V`
- **Controls:** `FaTransfersT.ctl`, `FaTransferDistsT.ctl`, `FaBookTransfersInt.ctl`, `FaBookTransferRatesInt.ctl`
- **Required (26B template)** — keyed by **Batch Name `[BATCH_NAME]` + Asset Book `[BOOK_TYPE_CODE]` + Asset Number `[ASSET_NUMBER]` + Transaction Type `[TRANSACTION_TYPE_CODE]`**; FA_BOOK_TRANSFERS_INT also **Destination Asset Book `[DEST_BOOK_TYPE_CODE]`, Book Transfer Type `[BOOK_TRANSFER_TYPE_CODE]`, Cost Basis `[COST_BASIS_CODE]`**

### Fixed Asset Lease Import
- **Import ESS process:** **Import Asset Lease** · **UCM:** `fin/assets/import` (⚠ different from other FA objects)
- **XLSM:** `FixedAssetLeasesImportTemplate.xlsm`
- **Interface tables:** `FA_LEASES_INT`, `FA_LEASE_BOOKS_INT`, `FA_LEASE_SCH_INT`, `FA_LEASE_SCHEDULE_ITEMS_INT`
- **Controls:** `FaLeasesINT.ctl`, `FaLeaseBooksINT.ctl`, `FaLeaseSchINT.ctl`, `FaLeaseScheduleItemsINT.ctl`
- **Required (26B template)** — all tabs keyed by **Transaction Group `[BATCH_NAME]` + Transaction Type `[TRANSACTION_TYPE_CODE]` + Lease Number `[LEASE_NUMBER]`**:
  - **FA_LEASES_INT:** + Payables Business Unit `[BU_NAME]`, Lessor Name/Number/Site, Lease Start Date, Payment Frequency `[TERM_FREQUENCY_CODE]`, Payment Option `[INSTALLMENT_TYPE_CODE]`, Generate Lease Payment Invoice `[GENERATE_PAYMENT_INVOICE_CODE]`
  - **FA_LEASE_BOOKS_INT:** + Book `[BOOK_TYPE_CODE]`, Noncancelable Period in Months, Lease Classification `[LEASE_TYPE_CODE]`, Lease Assignment `[LEASE_ASSIGNMENT_FLAG]`
  - **FA_LEASE_SCHEDULES_INT:** + Book, Schedule Line Number, Payment Type, Start Date, Interest Due Date, Amount, Number of Payments, Exclude from Liability/Cost flags

### Physical Inventory Interface
- **Process:** **Asset Physical Inventory Comparison** (after Load Interface File for Import)
- **Interface table:** `FA_INVENTORY_INT` · **XLSM / control:** *unconfirmed* ("Manage Physical Inventory" spreadsheet)
- **Gotcha:** book must have "Allow Physical Inventory" enabled and each asset "In Physical Inventory" checked to be compared.

## REVENUE MANAGEMENT

Both objects use UCM `fin/revenueManagement/import`. Required columns *unconfirmed* (XLSM / `oedmf`).

### Billing Data Import
- **Import ESS process:** **Import Billing Data**
- **XLSM:** `BillingDataImportTemplate.xlsm` · **Control:** `vrmbillingimportcloud.ctl` · **Interface table:** `VRM_BILLING_LINE_DETAILS`
- **Required (26B template) — Billing Line Details:** Bill unique identifier `[BILL_ID]`, Billing application `[BILLING_APPLICATION]`, Bill line unique identifier `[BILL_LINE_ID]`, Bill number `[BILL_NUMBER]`, Bill date `[BILL_DATE]`, Bill accounting date `[BILL_ACCOUNTING_DATE]`, Bill line number `[BILL_LINE_NUMBER]`, Billed amount entered `[BILL_AMOUNT]`, Billed amount ledger `[BILL_ACCTD_AMOUNT]`, Source Document Type Code `[DOCUMENT_TYPE_CODE]`, Source system `[SOURCE_SYSTEM]`

### Revenue Basis Data Import
- **Import ESS process:** **Import Revenue Basis Data**
- **XLSM:** `RevenueDataImportTemplate.xlsm` · **Control:** `vrmrevenueimportcloud.ctl`
- **Interface tables:** `VRM_SOURCE_DOCUMENTS`, `VRM_SOURCE_DOC_LINES`, `VRM_SOURCE_DOC_SUB_LINES`, `VRM_SOURCE_DOC_ADDL_SUBLINES`
- **Required (26B template)** — each sheet starts with **Record Type** + **Source Document Type Code `[DOCUMENT_TYPE_CODE]`** + **Source System `[SOURCE_SYSTEM]`**:
  - **Source Documents:** + Document Date `[DOCUMENT_DATE]`, Document Number `[DOCUMENT_NUMBER]`, Currency Code `[CURRENCY_CODE]`, Business Unit Name `[ORGANIZATION_NAME]`, Legal Entity Name `[LEGAL_ENTITY_NAME]`
  - **Source Doc Lines:** + Line Number `[LINE_NUM]`, UOM Code `[UOM_CODE]`, Quantity, Unit Selling Price `[UNIT_SELLING_PRICE]`, Line Amount `[LINE_AMOUNT]`
  - **Sub Lines:** + Sub line type code `[DOC_SUB_LINE_TYPE]` (Additional Sub Lines: keys only)

---

## SUBLEDGER ACCOUNTING

### Mapping Set Values Import
- **Load process:** **Load Interface File for Import** (no distinct named downstream import process on the page — *unconfirmed*)
- **XLSM:** `XlaMappingsImportTemplate.xlsm` · **Control:** `XlaMappingSetValuesInterface.ctl` · **UCM:** `fin/fusionAccountingHub/import`
- **Interface table:** `XLA_MAPPING_SET_VALUES_INT`
- **Required (26B template):** only **Application Name** is `*`-flagged (the template is example-heavy); the input/output value columns per the chosen mapping output type are functionally required — confirm in the template's example tabs.
- Only object in the Subledger Accounting chapter.

---

## LEASE ACCOUNTING

11 objects, owner **Lease Contract**, UCM **`fin/fla/import`**. Two load processes: **Process Lease Actions** (expense leases) and **Process Properties and Revenue Lease Actions** (properties + revenue leases). Required columns *unconfirmed* for all. Most objects fan a single template across many `FLA_*_INT` tables — row/section structure matters.

**Expense side → Process Lease Actions:**
- **Expense Lease Contract Import** — `LeaseContractImportTemplate.xlsm` → 11 tables (`FLA_LEASES_INT`, `FLA_ASSETS_INT`, `FLA_ASSET_SERIALS_INT`, `FLA_INCREMENT_HEADERS_INT`, `FLA_INCREMENT_PERIODS_INT`, `FLA_MILESTONES_INT`, `FLA_OBLIGATIONS_INT`, `FLA_PAYMENT_ACCOUNTS_INT`, `FLA_PAYMENT_HEADERS_INT`, `FLA_PAYMENT_LINES_INT`, `FLA_RIGHTS_INT`)
- **Expense Lease Contract Amendments Import** — `LeaseContractAmendTemplate.xlsm`
- **Expense Lease Contract Impairment Import** — `LeaseContractImpairmentTemplate.xlsm` → `FLA_LEASES_INT`, `FLA_ASSETS_INT`, `FLA_ASSET_IMPAIRMENTS_INT`
- **Expense Lease Contract Manage Import** — `LeaseContractManageTemplate.xlsm`
- **Miscellaneous Expense Payments Import** — `ExpenseLeaseMiscellaneousPaymentsTemplate.xlsm` → `FLA_MISCELLANEOUS_PAYMENTS_INT`

**Properties/revenue side → Process Properties and Revenue Lease Actions:**
- **Lease Properties Import** — `LeasePropertyImportTemplate.xlsm` → `FLA_PROPERTIES_INT`
- **Revenue Lease Contract Import** — `RevenueLeaseContractImportTemplate.xlsm`
- **Revenue Lease Contract Amendments Import** — `RevenueLeaseContractAmendTemplate.xlsm`
- **Revenue Lease Contract Manage Import** — `RevenueLeaseContractManageTemplate.xlsm`
- **Miscellaneous Revenue Payments Import** — `RevenueLeaseMiscellaneousPaymentsTemplate.xlsm` → `FLA_MISCELLANEOUS_PAYMENTS_INT`

(Full per-object control-file lists are extensive; pull them from the object's `oefbf` page when building a specific lease template.)

---

## Regional localizations (AsiaPacific / EMEA / Americas / Regional)

The four regional chapters contain country-specific FBDI objects (e.g. China VAT — see Tax). Harvest on demand for a specific country requirement; not enumerated here.

---

## Sources
- **Required (26B template)** lists: extracted directly from the Oracle 26B FBDI XLSM templates (public webfolder `.../fbdi-26b/fbdi/xlsm/`) via `scripts/fbdi_required.py` — the `*`-marked headers. Regenerate for another release with `scripts/download_templates.ps1` + the script.
- oefbf FBDI-for-Financials guide (24c–26b) — object metadata per section above
- Payables interface tables: `fappp`; Receivables: `faofc`/`fairp` — conditional-requirement nuances

## Still template-unconfirmed (next deepening targets)
- **Lease Accounting** FLA_* objects (11) — required columns not yet extracted (download `LeaseContractImportTemplate.xlsm` etc. and run the script).
- **Cash Management Cash Position** and **Physical Inventory Interface** — template names unconfirmed in oefbf.
- **China VAT Invoice Import** — template name unconfirmed.
