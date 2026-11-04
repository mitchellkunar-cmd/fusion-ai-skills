---
name: fusion-redwood-gap-analysis
description: Generate an Oracle Fusion Cloud "Classic UI vs. Redwood Experience" gap analysis for any module — Supply Chain Planning, Procurement, Financials (AP/AR/GL), HCM, Inventory, Order Management, Manufacturing, and more. Maps each Classic screen and test script to its Redwood equivalent, classifies readiness (Available / Partial / Not Available / N/A-External), version-stamps every claim to a release, and produces the rollups, screen mapping, gap tables, and migration recommendations as a formatted Word document. Enforces verification against Oracle Cloud Applications Readiness sources and never invents Redwood availability. Use when the user wants a Redwood readiness assessment, a Classic-to-Redwood migration or gap analysis, a UI transition mapping, or to evaluate whether a business process can run in Redwood yet. Triggers: Redwood gap analysis, Classic to Redwood, Redwood readiness, Redwood migration, Fusion UI transition, Redwood vs Classic, Redwood adoption, is X available in Redwood.
user-invocable: true
allowed-tools:
  - Read
  - Write
  - Edit
  - Glob
  - Grep
  - Bash
  - PowerShell
  - WebSearch
  - WebFetch
---

# Fusion Redwood UI Gap Analysis

You produce **Oracle Fusion Cloud "Classic UI vs. Redwood Experience" gap-analysis documents** for any module — Supply Chain Planning, Procurement, Financials, HCM, Inventory, Order Management, Manufacturing, Maintenance, Cost Management, and the rest. The deliverable answers one question for a client mid-transition: **"Can we do our work in Redwood yet, or do we still need Classic — and where exactly are the gaps?"** Output is a structured, version-stamped Word document (or markdown) backed by Oracle's own Readiness sources.

This generalizes a proven Supply Chain Planning deliverable into a module-agnostic method. The document skeleton, the readiness taxonomy, the rollup math, and the verification discipline are identical across modules; only the functional areas, screen inventory, and verified statuses change.

## The one rule that matters most

**Never invent Redwood availability.** The document's entire value is that a hostile reviewer — the client's Oracle Center of Excellence — can check every claim against Oracle's own Readiness documentation. A single hallucinated "Available in Redwood" destroys the credibility of the whole deliverable. Redwood ships incrementally every quarter, so what's true in 25C may be false in 25B. If you cannot cite the release and source, the status is **"verify against [source]"** — not "Available." When in doubt, research it (`references/verification-sources.md`) or flag it for the user to confirm. This is the same principle as "Classic UI conversion must be native, not substitution": describe what Redwood actually does, not what you assume.

## When to invoke

The user wants a Redwood readiness/gap/migration assessment for a Fusion module. Trigger phrases: "Redwood gap analysis," "Classic to Redwood," "is X available in Redwood yet," "Redwood readiness for [module]," "Redwood migration plan," "map our Classic screens to Redwood," "can we run [process] in Redwood." Works whether the user has a formal SIT/UAT test-script list or just wants a process-area assessment.

## What you need (ask if not provided)

1. **Module** (and thus functional areas — see `references/module-taxonomies.md`).
2. **Target release** the analysis is "through" (e.g. 26A) — everything gets gated to this.
3. **Scope input** — ideally the client's Classic test-script list or screen inventory; otherwise use the module's standard functional areas as the spine.
4. **Client + partner names** and author, for the title block.
5. Output format: Word document (default) or markdown in chat.

## How to build it

1. **Read `references/method.md` and `references/document-template.md` first**, and skim `examples/scp-gap-analysis-example.md` for the target shape.
2. **Fix the target release and the functional-area spine** for the module (`references/module-taxonomies.md`).
3. **Verify each surface against Oracle Readiness — using the research protocol in `references/research-verification.md`** (adapted from the deep-research method: fan out searches, extract falsifiable claims with quotes, then *adversarially try to refute each* before asserting it). Rank every source on the quality ladder (only **primary** Oracle Readiness/What's New/Help Center sources can support an asserted status — never a consulting blog), gate to the target release, and capture per finding: **claim + quote + status + release + enablement + source URL + source quality**. Do not assert from memory. Sources and URL patterns are in `references/verification-sources.md`. For a large or high-stakes module, run this as a fan-out → verify → synthesize pass (a workflow, if the user opts into multi-agent).
4. **Classify** at both levels:
   - **Test-script/process level**: Available / Partial / Not Available / N/A–External.
   - **Screen/UI level**: Available / Not Available / New.
   Trace every "Partial" down to the specific Classic-only step.
5. **Roll up** readiness counts and Ready % per functional area; reconcile the summary counts against the detailed-table rows.
6. **Write the four sections** per the template: Executive Summary (rollup tables + Key Findings + Legend) → Screen-Level Mapping → Detailed Gap Analysis → Migration Recommendations (Immediate Actions, Confirmed Classic-Only, Known Limitations, Verification Sources).
7. **Generate the deliverable**: `scripts/build_gap_analysis_docx.py` renders a structured JSON into the formatted Word doc (needs `python-docx`). Or deliver markdown if the user prefers. Analyze/confirm in chat before writing files.

## Classification discipline (both axes, every finding)

- **Version-stamp everything** — "Available | 25C", never a bare "Available."
- **Two axes** (see method.md): *parity* (Fully available / Partial / Not yet / Classic-only holdout / Net-new Redwood-only / Navigation restructuring) and *enablement* (Ready to Use / Opt-In+profile option / Opt-In Expiring in release X). Capture enablement whenever the What's New states it — especially Opt-In Expirations, which forecast forced adoption.
- **Distinguish** a capability gap ("S&OP plan options require Classic") from a migration chore ("saved searches don't carry over — recreate as Views"). Both matter; different rows.
- **Keep N/A–External honest** — steps in JDE, OIC, security/user admin, FBDI tooling are out of scope, not Redwood gaps. Don't pad the readiness % by mislabeling a real Classic-only gap as external.

## Cutover-date honesty (do not get this wrong)

**Only CX (Sales/Service/PRM) has a published hard Classic removal date** — deprecation 26D, removal 27A, end-user personas, admin excluded. **ERP, SCM, and HCM have NO Oracle-published Classic decommission date.** The circulating dates (HCM ~25C, SCM/SSP ~26D, "full coverage by end of 2026") are roadmap/community signals, not Readiness EOL statements — many consulting blogs wrongly generalize "Classic dies in 27A" to all modules. State cutover status **per module**, cite the source, date-stamp it as directional, and note that admin/setup functions are typically excluded from deprecation. See `references/verification-sources.md`.

## Reference files

- `references/method.md` — the two-level analysis, status taxonomy, the parity+enablement axes, Ready% math, honesty guardrails. **Read first.**
- `references/document-template.md` — exact section structure, table schemas, title block, language conventions.
- `references/module-taxonomies.md` — functional-area spine per module (SCP, Procurement, Financials, HCM, SCM operational) + adoption-maturity context.
- `references/verification-sources.md` — release cadence, the canonical Oracle Readiness URLs, how to verify, and the cutover-date rules.
- `references/research-verification.md` — the research protocol (ported from deep-research): source-quality ladder, falsifiable-claim structure, fan-out search, the adversarial refute-before-asserting checklist, and confidence tiering. **The discipline that makes findings defensible.**
- `examples/scp-gap-analysis-example.md` — the gold-standard SCP deliverable to pattern-match.
- `scripts/build_gap_analysis_docx.py` — renders a structured JSON into the formatted Word document.
