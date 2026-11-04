# Redwood Gap Analysis — Method

A Redwood UI gap analysis answers one question for a client mid-transition: **"Can we do our work in the new Redwood UI yet, or do we still need Classic — and where exactly are the gaps?"** It is a factual, version-stamped readiness assessment, not a sales pitch for Redwood and not a design critique.

## Two levels of analysis (always both)

1. **Test-script / process level** — "Can this end-to-end business process (usually one SIT/UAT test script) be executed start-to-finish in Redwood as of release X?" This is what stakeholders actually care about: can the team run their day-to-day work. A script is only as ready as its weakest step.
2. **Screen / UI level** — "Does this specific Classic screen, action, or element have a Redwood equivalent, and since which release?" This is the planner's transition cheat-sheet: where did each thing move to.

The two levels reinforce each other. A script can be "Partial" because one screen it depends on is "Not Available." Always trace script gaps down to the specific screen that causes them.

## Status taxonomy — use these exact labels

**Test scripts / processes:**
- **Available** — the whole script can be executed in Redwood through release X.
- **Partial** — core steps work in Redwood; one or more steps still require Classic. Name the step(s).
- **Not Available** — the primary function still requires Classic UI as of release X.
- **N/A – External** — the step operates outside this Oracle module entirely (a bolt-on ERP like JDE, an integration layer like OIC, security/user administration, FBDI tooling). This is not a Redwood gap — it's out of scope — and labeling it honestly keeps the readiness % truthful.

**Screens / UI elements:**
- **Available** — a Redwood equivalent exists.
- **Not Available** — must continue using Classic UI.
- **New** — a net-new capability in Redwood with no Classic predecessor (surface these — they're upside).

## Two independent axes: parity AND enablement

A Redwood finding has **two orthogonal dimensions** — the SCP gold standard captured only the first, but a rigorous analysis captures both:

**Axis 1 — Parity (the six recurring categories)** — maps onto the status labels above:
1. **Fully available** — Redwood page is functionally equivalent (or superior) to Classic → *Available*.
2. **Partially available** — Redwood page exists but is missing sub-functions, fields, actions, or flows Classic still has → *Partial* (name what's missing).
3. **Not yet available** — feature is Classic-only today, on the roadmap or unannounced → *Not Available* (the core risk bucket).
4. **Classic-only holdout** — admin/setup/config/niche flows Oracle has not committed to move → *Not Available* (note: deprecation notices repeatedly carve out administrator functions).
5. **Net-new Redwood-only** — no Classic equivalent (AI agents, agentic apps, Journeys, guided processes) → *New*. These are opportunity/change-management items, not gaps, but belong in the analysis.
6. **Navigation & work-area restructuring** — even at feature parity, Redwood reorganizes pages/springboards/search, so the *findability path* differs. This is the whole point of the Screen-Level Mapping section (§2).

**Axis 2 — Enablement status** — capture Oracle's delivery status verbatim, because "available" doesn't mean "on":
- **Ready to Use** — delivered Enabled; live on update, no action needed.
- **Opt-In / Action Required** — delivered Disabled; an admin must enable it (Opt-In UI or a profile option like `ORA_..._REDWOOD_ENABLED`), often with setup still required.
- **Opt-In Expiration** — a formerly-optional feature whose opt-in is removed in a stated future release, after which it auto-enables. This forecasts *forced* Redwood adoption — flag it.

So each finding ideally carries **parity category + enablement status + release** (e.g. "Available, Opt-In, 25C" or "New, Ready to Use, 26A"). At minimum, every finding is version-stamped (below); add the enablement tag whenever the What's New doc states it, especially for anything with an Opt-In Expiration.

## The "Since [release]" discipline (non-negotiable)

Every Redwood availability claim carries the release it became available (e.g. "Available | 25B"). Redwood ships incrementally each quarter, so a bare "Available" is meaningless without a version. If you cannot cite the release from an Oracle Readiness source, the status is **unknown — go verify**, not "Available."

**Never invent Redwood availability.** This is the integrity core of the skill. The document's value is that a hostile reviewer (the client's Oracle CoE) can check every claim against Oracle's own Readiness docs. A single hallucinated "Available" destroys the credibility of the whole document. When you don't know, write "verify against [source]" and flag it for the user to confirm — do not guess, and do not let a plausible-sounding capability become an asserted fact. (This is the same principle as "Classic UI conversion must be native, not substitution" — describe what Redwood actually does, not what you assume it does.)

## Release cadence

Oracle names releases `YYx` by quarter: 25A, 25B, 25C, 25D, 26A, 26B, … (A=first quarter of the calendar update cycle). Redwood capabilities are typically delivered as **Optional → Controlled availability → Enabled by default**, and a feature's "Since" is when it became usable (often the Optional/opt-in release). Note the target release the analysis is "through" (e.g. "through 26A") in the title and gate every claim to it.

## Readiness rollup math

Per functional area, count scripts by status and compute **Ready %**. The defensible formula treats N/A–External as out of scope:

```
Ready % = (Available + Partial) / (Total − N/A_External)
```

Some prior docs computed it more simply (Available / Total) — pick one, state it, and apply it consistently. Show the raw counts in the table so the reader can recompute. Round to a whole percent. A "Partial" counts as ready-with-caveats, not a failure — but the Key Findings must then name the caveat.

## The recurring gap patterns (what actually lags in Redwood)

Across every module, the same categories of Classic-only holdout recur — use these as a checklist when analyzing:
- **Complex setup / configuration pages** (multi-tab plan/setup options, network models) migrate last.
- **Certain administration functions** (some security, some batch/config admin).
- **Advanced inquiry / reporting configuration** (waterfall/trend analysis config, links out to OTBI / Analytics Cloud / Analytics Publisher).
- **Deprecated concepts with no equivalent** (e.g. SCP "tiles/tile sets" — flag these as removed, not merely moved).
- **Things that do NOT migrate and must be recreated**: saved searches, page layouts, custom criteria/views. This is a migration-effort finding, distinct from a capability gap — call it out separately in Immediate Actions.

## Honesty guardrails

- Reconcile the numbers: the counts in the per-area summary table must equal the rows in the detailed tables. A reviewer who counts will catch a mismatch.
- Distinguish "moved" from "gone." "Save Plan to Database is now under More Actions" is available; "Tiles are deprecated" is a genuine loss.
- Distinguish a capability gap ("S&OP plan options require Classic") from a migration chore ("saved searches don't carry over"). Both matter; they're different rows.
- Keep N/A–External honest — don't pad the readiness % by mislabeling a real Classic-only gap as external.
