# Redwood Gap Analysis — Document Template

The exact section structure, table schemas, and language conventions, generalized from the gold-standard SCP document (`examples/scp-gap-analysis-example.md`). Keep this skeleton for any module; only the module name, functional areas, screen inventory, and verified statuses change.

## Title block

```
Oracle Redwood <MODULE> Gap Analysis
Classic UI vs. Redwood Experience through Release <TARGET RELEASE, e.g. 26A>
Prepared for: <Partner> and <Client> Management
<N> Test Scripts Analyzed
<AREA1>: <n>  |  <AREA2>: <n>  |  <AREA3>: <n>  |  …
<Month Year>  |  Verified against Oracle Readiness <25A / 25B / … / target>
Author: <name>
```

## 1. Executive Summary

Opening paragraph: what was evaluated (N scripts, which client/implementation), against which Redwood release, verified against which Oracle Readiness releases. One sentence establishing that **every classification is verified against Oracle Cloud Applications Readiness documentation** — this is the credibility anchor.

**Test Script Readiness (Gap Analysis)** — process-level rollup table:

| Functional Area | Available | Partial | Not Available | N/A External | Total | Ready % |
|---|---|---|---|---|---|---|
| <Area 1> | … | … | … | … | … | …% |
| … | | | | | | |
| TOTAL | | | | | | ~…% |

**Screen-Level Readiness (Classic to Redwood Mapping)** — UI-level rollup table:

| UI Area | Available | Not Available | New | Total | Ready % |
|---|---|---|---|---|---|
| <UI Area 1> | … | … | … | … | …% |
| … | | | | | |
| TOTAL | | | | | |

**Key Findings** — 5–8 bullets. Each states a concrete, version-stamped fact: what carries over automatically, what's newly available and since when, what remains Classic-only, and the top migration chores. Lead with the highest-readiness area (good news) and the sharpest gap.

**Status Legend** — reproduce both legends verbatim so the tables are self-explanatory:
- *Gap Analysis (Test Scripts):* Available / Partial / Not Available / N/A – External (with the one-line definition of each from `method.md`).
- *Screen Mapping:* Available / Not Available / New.

## 2. Screen-Level Classic to Redwood Mapping

A quick-reference for planners transitioning between interfaces. One table per **UI Area** (Navigation & Work Areas, <core work pages>, <analysis/inquiry>, Administration, …). Each table:

| Classic UI | Redwood Equivalent | Status | Since |
|---|---|---|---|
| <Classic navigation path or screen/action> | <Redwood location/equivalent> | Available / Not Available / New | <release, e.g. 25B> |

Conventions:
- Classic side uses the real navigation path (`Navigator > … > …`, `Tasks > …`, `Actions > …`).
- Redwood side names where it actually lives now (`<work area> > …`, `More Actions > …`, `Actions > …`).
- Unchanged utilities (Scheduled Processes, File Import/Export) → "unchanged", Since "—".
- Net-new Redwood items use Classic cell "(not in Classic)" and Status "New".

## 3. Detailed Gap Analysis

One subsection (H2) per functional area (3.1, 3.2, …). Each contains a test-script table:

| Script ID | Test Script Name | Classic UI Screen/Area | Redwood Status | Notes |
|---|---|---|---|---|
| <AREA.NN> | <script name> | <Classic screen/area the script uses> | Available / Partial / Not Available / N/A – External | <the nuance> |

The **Notes** column is where the real analysis lives — keep it specific and version-stamped:
- What is supported and since which release ("supported via Redwood guided process (25C)").
- What carries over automatically vs. must be recreated ("Classic tables carry over; page layouts must be recreated").
- Any profile option / prerequisite ("requires MSC_REDWOOD_ENABLE_PRODUCT_LAUNCH").
- For **Partial**: name the exact step that still needs Classic.
- For **N/A – External**: name the external system (JDE, OIC, security).

## 4. Migration Recommendations

- **4.1 Immediate Actions (Pre-<next release>)** — the do-now list: what to recreate (page layouts, saved searches → Views, criteria), profile options to enable, and where to pilot first (highest-readiness area). These are migration chores, not capability gaps.
- **4.2 Confirmed Classic-Only Functions (through <target release>)** — the definitive "still requires Classic" list. Each item is a genuine capability gap a reviewer can verify.
- **4.3 Known Redwood Limitations** — constraints even where Redwood is "Available" (session/volume caps, unsupported chart types, error-state access, non-migrating artifacts).
- **4.4 Verification Sources** — the Oracle Cloud Applications Readiness pages (per functional area, per release), relevant Oracle blogs, and Oracle Help Center guides that back every claim. See `verification-sources.md`. This section is mandatory — it's what makes the document defensible.

## Language conventions

- Factual and terse. Version-stamp everything. No marketing adjectives ("powerful", "seamless").
- Present tense for current state ("Edit Plan Options is available via a guided process").
- Name real Redwood UI locations and real profile options — never approximate.
- No emojis. Numbers reconcile across tables.
