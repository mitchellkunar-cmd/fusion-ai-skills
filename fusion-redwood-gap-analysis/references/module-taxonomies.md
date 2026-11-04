# Module Functional-Area Taxonomies

The organizing spine for a gap analysis: how each Fusion module decomposes into functional areas. Use these as the rows of the Executive-Summary readiness table and the H2 subsections of the Detailed Gap Analysis. These area *lists* are durable; the Redwood *status* of each is version-dependent and must be verified per release (see `verification-sources.md`).

> Confirm area membership for the client's release against the module's Redwood adoption tracker and What's New — Oracle's Feature Summary tables sometimes use finer-grained headings (e.g. "Payables Invoice Processing," "Payment Execution Options") than the clean product list below.

## Supply Chain Planning (SCP) — the reference module
Demand Planning · Supply Planning · Sales & Operations Planning (S&OP) · Administration. (Screen-level UI areas: Navigation & Work Areas, Plan Management, Plan Analysis, Supplies and Demands, Exceptions, Build Plan, Planning Cycles, Items & Resources.) See `examples/scp-gap-analysis-example.md`.

## Procurement (docs live under the SCM readiness path)
1. Self-Service Procurement — requisitions, shopping, approvals
2. Purchasing — purchase orders, change orders
3. Purchasing Agreements — Blanket (BPA) and Contract (CPA) agreements
4. Supplier Model — supplier profile, registration, qualification data
5. Supplier Portal — external supplier-facing experience
6. Supplier Qualification — qualification areas, initiatives, assessments
7. Sourcing — negotiations/auctions (incl. new "Seller Negotiations")
8. Procurement Contracts — enterprise contract authoring
9. Receiving — receipts, returns (overlaps SCM/Cost Management)
10. Spend Classification / procurement analytics (reporting-adjacent)

## Financials (ERP readiness path)
1. Payables — invoice processing, payments, payment execution
2. Receivables — invoices, revenue management, billing
3. General Ledger / Accounting & Control — journals, period close, allocations, reporting
4. Fixed Assets — acquisition, maintenance, lease accounting
5. Expenses — expense entry/audit, corporate cards
6. Cash Management — bank reconciliation, cash forecasting, treasury
7. Advanced Collections — collections/dunning
8. Tax — transaction tax, tax partners
9. Intercompany
10. Joint Venture Management (heavily built out in Redwood)
11. Cross-cutting: Collaboration Messaging, Budgetary Control, U.S. Federal Financials, Local Compliance & Reporting

## HCM
Core HR / Human Resources (person, employment, work structures, positions/assignments) · HCM Common (checklists/journeys, approvals, HR Help Desk, document records) · Absence Management · Payroll (Global + localizations) · Benefits · Compensation (Workforce Comp, Individual Comp, Total Comp Statements) · Talent Management (Performance, Goals, Career Development, Succession, Talent Review, Profile Management) · Dynamic Skills · Recruiting (ORC, incl. Agency Hiring, Onboarding) · Time & Labor · Learning · Workforce Management (scheduling, health & safety) · Self-Service ("Me") · Workforce Directory / Analytics

## SCM — operational (non-Planning)
- **Inventory Management** — on-hand/balances, transactions (issues/receipts/subinventory transfers), transfer orders, cycle counting & physical inventory, min-max/reorder replenishment, movement requests, inventory workbench; Advanced Inventory Management is a distinct sub-area
- **Order Management** — order capture/entry, pricing, orchestration (drop-ship, back-to-back, configure-to-order), fulfillment monitoring/exceptions, global order promising (adjacent)
- **Manufacturing** — work definitions, work orders, work execution/MES (Production Supervisor Workbench, dispatch list, work instructions), material/resource transactions, quality/inspection, Kanban (discrete + process)
- **Cost Management** — cost accounting, receipt accounting, inventory valuation, cost books, landed cost
- **Maintenance** — assets, maintenance work definitions, maintenance work orders/execution, preventive/predictive maintenance, work-order costing
- Adjacent: Supply Chain Orchestration, PLM / Product Hub

## Adoption-maturity context (directional only — always verify per release)
- **HCM** is one of the most Redwood-advanced pillars — self-service ("Me"), Core HR, journeys/checklists Redwood-first; Recruiting/Learning/Benefits/Comp advancing. New AI/agentic features are Redwood-only.
- **SCM operational** — all SCM products had *some* Redwood presence by 24D; execution/transactional surfaces (Inventory landing page 25B, Manufacturing Production Supervisor Workbench, Order Management creation) progress fastest; depth is uneven.
- **Procurement** — actively building end-user flows (Self-Service Procurement mandatory-adoption push; Supplier Qualification 26B; Sourcing "Seller Negotiations" 26C).
- **Financials** — mixed; strongest Redwood build-out in Joint Venture Management and the AI Agents (Payables/Payments/Ledger/Expenses/Cash Processing Agents, all "Setup Required," embedded — not full page replacements). Payables/Expenses/Cash growing; **Receivables and Advanced Collections are comparatively thin as of 26C**. Core GL journal/close still substantially Classic.

**Do not convert "directional" into asserted coverage.** These tell you where to expect readiness vs. gaps; the actual per-feature status comes from the tracker/What's New for the client's release.
