# Worked Example — Supply Chain Planning Redwood Gap Analysis

This is the gold-standard document the skill generalizes from (client-neutralized). It shows the exact structure, tone, table schemas, and version-stamping to reproduce for any module. The Detailed Gap Analysis shows Demand Planning and Administration in full (every status type appears) and Supply Planning / S&OP condensed — in a real deliverable, all functional areas are shown in full.

---

**Oracle Redwood SCP Gap Analysis**
Classic UI vs. Redwood Experience through Release 26A
Prepared for: <Partner> and <Client> Management
94 Test Scripts Analyzed
DP: 22 | SP: 43 | AD: 10 | S&OP: 19
February 2026 | Verified against Oracle Readiness 25A / 25B / 25C / 25D / 26A
Author: <name>

## 1. Executive Summary

This analysis evaluates 94 SIT test scripts from the <Client> Oracle Cloud Planning implementation against the Redwood Supply Chain Planning experience through Release 26A. Each classification has been verified against Oracle Cloud Applications Readiness documentation for releases 25A, 25B, 25C, 25D, and 26A.

### Test Script Readiness (Gap Analysis)
Process-level assessment: can each SIT test script be executed end-to-end in Redwood?

| Functional Area | Available | Partial | Not Available | N/A External | Total | Ready % |
|---|---|---|---|---|---|---|
| Demand Planning | 18 | 3 | 0 | 1 | 22 | 86% |
| Supply Planning | 39 | 1 | 0 | 0 | 43 | 98% |
| Administration | 1 | 1 | 2 | 0 | 7 | 25% |
| S&OP | 15 | 1 | 1 | 2 | 19 | 88% |
| TOTAL | 72 | 3 | 0 | 12 | 94 | ~90% |

### Screen-Level Readiness (Classic to Redwood Mapping)
UI-level assessment: does each Classic screen or element have a Redwood equivalent?

| UI Area | Available | Not Available | New | Total | Ready % |
|---|---|---|---|---|---|
| Navigation & Work Areas | 11 | 0 | 0 | 11 | 100% |
| Plan Management | 9 | 0 | 0 | 9 | 100% |
| Plan Analysis | 12 | 0 | 0 | 12 | 100% |
| Supplies and Demands | 17 | 0 | 0 | 14 | 100% |
| Exceptions | 5 | 0 | 0 | 5 | 100% |
| Build Plan | 6 | 0 | 0 | 6 | 100% |
| Planning Cycles (S&OP) | 7 | 0 | 2 | 9 | 100% |
| Items & Resources | 7 | 0 | 0 | 10 | 100% |
| TOTAL | 74 | 0 | 2 | 76 | 100% |

### Key Findings
- Classic tables and graphs carry over automatically. No conversion required (confirmed 25B). Tables/graphs using advanced filters (member criteria) may need reconfiguration. Page layouts must be recreated as Redwood pages.
- Edit Plan Options available in Redwood. Supply Plan and Demand & Supply Plan options configurable via guided process (25C). S&OP and standalone Demand Plan options not yet available.
- Planning Visualizations page supports full create, edit, delete, duplicate, and ownership management (25B).
- S&OP Planning Cycles fully ready since 25B. 26A adds AI Planning Cycle Assistant.
- Remaining Classic-only functions: S&OP plan options, standalone Demand Plan options, Supply Network Model detail tabs, Waterfall/Trend Analysis configuration, external links (OTBI/OAC/OAP).
- Known limitations: plans with errors not accessible in Redwood; max 20 visualizations per session; some Classic graph types unsupported; saved searches, page layouts, and Build Plan criteria do not migrate.

### Status Legend
**Gap Analysis (Test Scripts):**
- **Available** — Test script can be executed in Redwood through 26A.
- **Partial** — Core steps available; some functions still require Classic.
- **Not Available** — Primary function requires Classic UI as of 26A.
- **N/A – External** — Operates outside Oracle SCP (JDE, OIC, etc.).

**Screen Mapping:**
- **Available** — Redwood equivalent exists.
- **Not Available** — Must continue using Classic UI.
- **New** — New capability in Redwood not present in Classic.

## 2. Screen-Level Classic to Redwood Mapping

Quick-reference mapping each Classic UI screen/element to its Redwood equivalent. (Two areas shown; a full doc lists every UI area.)

### Navigation & Work Areas
| Classic UI | Redwood Equivalent | Status | Since |
|---|---|---|---|
| Navigator > Supply Chain Planning > Demand Management | SCP work area > Plan Selector (filter by Demand Plan type) | Available | 25B |
| Navigator > Supply Chain Planning > Supply Planning | SCP work area > Plan Selector (filter by Supply Plan type) | Available | 25B |
| Tasks > Configuration > Manage Sourcing Rules | Available via Redwood SCP | Available | 26A |
| Tools > Scheduled Processes | Tools > Scheduled Processes (unchanged) | Available | — |

### Plan Management
| Classic UI | Redwood Equivalent | Status | Since |
|---|---|---|---|
| Manage Plans list page | Plans page (keyword search, filters, columns) | Available | 25B |
| Actions > Edit Plan Options | Action > Edit Plan Options (guided process, 6–7 steps) | Available | 25C |
| Actions > Review Plan Messages | Plan Messages visualization (keyword search, suggested filters) | Available | 25C |
| Actions > Save Plan to Database | More Actions > View More > Save Plan to Database | Available | 25B |

## 3. Detailed Gap Analysis

### 3.1 Demand Planning (DP.01 – DP.22)
| Script ID | Test Script Name | Classic UI Screen/Area | Redwood Status | Notes |
|---|---|---|---|---|
| DP.01 | Collect Planning Data | JDE/OIC Integration | N/A – External | Data collection via JDE/OIC. No Redwood UI involvement. |
| DP.02 | Review Collected Demand Info | Plan Inputs; Supply Network Model; Collected Measure Data | Available | Plan Inputs and Collected Measure Data accessible from Redwood (25B+). Supply Network Model detail tabs may still require Classic. |
| DP.03 | Configure Demand Plan | Demand Mgmt > Edit Plan Options (Scope, Demand, Advanced) | Partial | Demand & Supply plan type: Edit Plan Options fully available via guided process (25C). Standalone Demand Plan type: not yet confirmed. Verify plan type. |
| DP.04 | Run Demand Plan | Manage Plans > Actions > Run; Scheduled Processes | Available | All run options supported via Redwood guided process (25B+). |
| DP.05 | Review Demand Plan | Page Layouts; Tiles; Drill-down graphs | Available | Redwood configurable pages with pivot tables and graphs (25B+). Classic tables/graphs carry over; page layouts recreated; tiles deprecated. |
| DP.06 | Run Plan for New Product Intro | Manage Product Launch; Forecast Analysis layout | Available | Redwood guided process for Product Launches (25D+). Requires MSC_REDWOOD_ENABLE_PRODUCT_LAUNCH. |
| DP.07 | Run Plan with Forecast Methods Detail | Manage Plans > Run (Include Details) | Available | Supported (25B+); output viewable as Redwood visualizations. |
| DP.08 | Shipment History Adjustments | Forecast Analysis layout; measure editing | Available | Measure editing in Redwood pivot tables supported (25B+). |
| DP.09 | Statistical Forecast Adjustments | Demand Analysis layout; editing; Export | Available | Measure editing and export supported (25B+). |
| DP.10 | Compare Forecast to Archive | Actions > Compare > Plan or Archive | Available | Plan comparison including archives (25B+). |
| DP.11 | Review Forecast Accuracy | Page layouts; Drill To; Waterfall Analysis; Compare Options | Partial | Core review and drill-to supported (25B+). Comparison Options tab (Waterfall/Trend config) not in Redwood — new accuracy tables with these features must be configured in Classic. |
| DP.12 | Compare External vs Statistical Forecast | Forecast Analysis layouts | Available | Multi-measure table views with inline editing (25B+). |
| DP.13 | New Product - No Comparable History | Demand Analysis; manual entry | Available | Manual measure entry in Redwood pivot tables (25B+). |
| DP.14 | Run Plan with Specific Forecast Method | Manage Forecasting Profile; Edit Plan Options; Run | Available | Manage Forecasting Profiles now in Redwood (26A). |
| DP.15 | Update Promotion Causal Factor | Manage Forecasting Profile; plan run | Available | Manage Forecasting Profiles now in Redwood (26A). |
| DP.16 | Perform Forecast Simulation | Open Sim Plan; Forecast Analysis; Sim Output config | Partial | Sim plan open/review and run supported. Simulation output configuration may require Classic. |
| DP.17 | Update Holiday Causal Factor | Manage Forecasting Profile; plan run | Available | Manage Forecasting Profiles now in Redwood (26A). |
| DP.18 | Manage Product Lifecycle | Product Lifecycle Management; linked tables | Available | Viewable in Redwood (25B+); deep linking enhanced 26A. |
| DP.19 | Review Forecast by Container | Custom container-based layout | Available | Standard plan review and custom tables (25B+). |
| DP.20 | Review Plan Changes Audit | Audit Trail of Measure Updates | Available | Redwood native (25B+): right-click cell > View Audit Trail. |
| DP.21 | Forecast Tuning | Bookings Forecast Methods; Outlier Details; Drill To | Available | Classic tables carry over; drill-to supported (25B+). |
| DP.22 | Review CPA Demand | Custom tables; Drill To; Date overrides | Available | Classic custom tables carry over (25B+). |

### 3.2 Supply Planning (SP.01 – SP.43) — condensed
| Script ID | Test Script Name | Classic UI Screen/Area | Redwood Status | Notes |
|---|---|---|---|---|
| SP.01 | Collect Planning Data | JDE/OIC Integration | N/A – External | No Redwood UI involvement. |
| SP.03 | Configure Supply Plan | Edit Plan Options (Scope, Safety Stock, Supply, Advanced) | Available | Redwood guided process (25C); all tabs supported. |
| SP.09 | Release Planned Order to PO | Supplies and Demands; Mark for Release; Release | Available | Full order-release workflow (25A+). 26A adds AI Planning Order Release Assistant. |
| SP.30 | View Build Plan | Supplies and Demands; Build Plan; Configure | Available | Build Plan supported (25C Supply / 25D S&OP). Classic Build Plan criteria/layouts do NOT migrate — recreate. |
| … | *(SP.02–SP.43, 39 Available + 1 Partial, all 25A–26A)* | | | |

### 3.3 Administration (AD.01 – AD.10)
| Script ID | Test Script Name | Classic UI Screen/Area | Redwood Status | Notes |
|---|---|---|---|---|
| AD.01 | Add a New User | Navigator > My Team > Users and Roles | N/A – External | Security/user management outside SCP work area. |
| AD.02 | Create Saved Search | Advanced Search; Add Fields; Save Search | Partial | Saved Searches do NOT migrate. Redwood uses keyword search, filter chips, saved Views. Recreate manually. |
| AD.03 | Validate JDE Shopfloor Calendar | JDE > P00071 | N/A – External | JDE-only. No Redwood involvement. |
| AD.04 | Create a Tile | Manage Tables, Graphs, Analysis Sets > Type=Tile | Not Available | Tiles deprecated; removed with Classic decommission (27A). Replaced by Redwood page visualizations. |
| AD.05 | Create a Tile Set | … > Type=Tile Set | Not Available | Tile Sets deprecated; replaced by page groups. |
| AD.06 | Process Released Messages to JDE | OIC > Integrations | N/A – External | OIC integration; no Redwood SCP involvement. |
| AD.08 | Save Plan to Database | Actions > Save Plan to Database | Available | Available from Redwood More Actions menu. |

### 3.4 Sales & Operations Planning (SOP.01 – SOP.19) — condensed
| Script ID | Test Script Name | Classic UI Screen/Area | Redwood Status | Notes |
|---|---|---|---|---|
| SOP.03 | Configure S&OP | S&OP > Edit Plan Options | Not Available | No Redwood guided process for S&OP plan options through 26A. 25C process covers Supply and Demand & Supply plans only. |
| SOP.06 | Create Planning Cycle | Tasks > Manage Planning Cycles > Create | Available | Four-step Redwood guided process (25B+). 26A adds AI Planning Cycle Assistant. |
| SOP.17 | Manually Load Planning Measures (FBDI) | Tools > File Import and Export | N/A – External | FBDI via standard Tools interface, not SCP work area. |
| … | *(SOP.01–SOP.19: 15 Available, 1 Partial, 1 Not Available, 2 N/A-External)* | | | |

## 4. Migration Recommendations

### 4.1 Immediate Actions (Pre-26D)
- **Page Layouts**: Classic tables/graphs carry over automatically; those with advanced filters may need reconfiguration. Recreate page layouts. Tiles/tile sets are deprecated. ~30+ page layouts require recreation.
- **Recreate Saved Searches**: Saved Searches do NOT migrate. Document all existing and recreate as Views + filter chips.
- **Enable Profile Options**: MSC_REDWOOD_ENABLE_PRODUCT_LAUNCH, ORA_MSC_REDWOOD_MAX_VISUALISATIONS, Redwood SCP Work Area enablement.
- **Pilot with S&OP Planning Cycles**: highest-readiness area; begin training and leverage 26A AI Planning Cycle Assistant.
- **Recreate Build Plan Criteria/Views**: Classic Build Plan criteria/layouts do NOT migrate.

### 4.2 Confirmed Classic-Only Functions (through 26A)
- S&OP Plan Options (Edit Plan Options for S&OP plans)
- Supply Network Model detail tabs (customers, resources, suppliers)
- Waterfall Analysis and Trend Analysis configuration
- Links to external systems (OTBI, Oracle Analytics Cloud, Oracle Analytics Publisher)

### 4.3 Known Redwood Limitations
- Plans with errors or incomplete run state are not accessible from the Redwood plan list.
- Maximum 20 visualizations per session (ORA_MSC_REDWOOD_MAX_VISUALIZATIONS; keep <10 per page group for performance).
- Some Classic graph types not supported (certain dual Y-axis, stacked line, percentage, gauge).
- Saved Searches do not migrate; recreate as Views and filter chips.
- Page layouts and Build Plan criteria do not migrate; recreate. Tiles/tile sets deprecated with no equivalent.

### 4.4 Verification Sources
- Oracle Cloud Applications Readiness: Supply Chain Planning 25A–26A
- Oracle Cloud Applications Readiness: Demand Management 25B–26A
- Oracle Cloud Applications Readiness: Sales and Operations Planning 25C, 26A
- Oracle SCM Blog: Supply Chain Planning Update 26A
- Oracle Help Center: Using Supply Chain Planning Common Features
