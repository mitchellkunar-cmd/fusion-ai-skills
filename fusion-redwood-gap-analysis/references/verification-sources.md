# Verification Sources & How to Verify

Redwood availability is **release-volatile** — it changes every quarter. This skill bakes in the *method* for verifying against Oracle's own sources, never a static gap list. Every finding must be gated to a release and traceable to one of these sources. If you can't cite it, it's "verify," not "Available."

## Release cadence (durable)

- Releases are `YYx`: 2026 = **26A, 26B, 26C, 26D**; 2027 starts **27A**. Quarterly.
- Rough timing: 26A ≈ Q1 (Jan–Mar), 26B ≈ Q2 (Apr–Jun), 26C ≈ ~Jul/Q3, 26D ≈ Q4 (Oct–Dec).
- Update mechanics: test/stage pods update the **first Friday** of the update month; production **two weeks later, the third Friday**.
- Fix the client's **target release first** ("through 26B") and gate every finding to it.

## Canonical sources (cite these, not consulting blogs)

**Redwood adoption trackers** — best for per-feature status; include a downloadable spreadsheet per pillar:
- All pillars: `https://docs.oracle.com/en/cloud/saas/readiness/redwood-adoption/index.html`
- ERP/Financials: `https://docs.oracle.com/en/cloud/saas/readiness/redwood-adoption/raoac/rw-erp.html`
- SCM/Procurement: `https://docs.oracle.com/en/cloud/saas/readiness/redwood-adoption/raoac/rw-scm.html`
- HCM: `https://docs.oracle.com/en/cloud/saas/readiness/redwood-adoption/raoac/rw-hcm.html`

**Readiness hub & per-pillar What's New** (the authoritative per-feature record):
- Hub: `https://docs.oracle.com/en/cloud/saas/readiness/index.html`
- ERP `/erp.html` · SCM `/scm.html` · HCM `/hcm.html` · Sales `/sales.html` · Service `/service.html`
- Per-release What's New URL pattern: `https://docs.oracle.com/en/cloud/saas/readiness/<pillar>/<release>/<module><release>/index.html`
  - e.g. Financials 26B → `.../erp/26b/fins26b/...`; Procurement 26C → `.../scm/26c/proc26c/...`; Self-Service Procurement → `.../scm/<rel>/ssproc<rel>/...`
- In What's New docs, Redwood features carry a **"Redwood:"** / **"Redwood Experience:"** title prefix — a reliable filter.

**Features with Opt-In Expiration** (forecasts forced adoption — when the choice is removed and a feature auto-enables):
- `https://docs.oracle.com/en/cloud/saas/readiness/common/opt-in-features/index.html`

**Readiness feature-report tool** (generate feature lists filtered by module/release/status):
- `https://www.oracle.com/webfolder/technetwork/tutorials/tutorial/readiness/app/index.html`

**Oracle Help Center** (parity truth — what the Redwood page actually does):
- `https://docs.oracle.com/en/cloud/saas/` (e.g. Financials Get Started `.../financials/<rel>/`, SCM `.../supply-chain-and-manufacturing/<rel>/`)

**Community-grade (roadmap signal only — flag as such, never as a firm date):**
- Cloud Customer Connect: `https://community.oracle.com/customerconnect`

## The Classic cutover date — get this right

**Only CX (Sales/Service/PRM) has a published hard Classic removal date:** deprecation begins **26D**, full removal **27A**; end-user Sales/Service/PRM personas must transition — **administrator/setup functions are excluded**. Source: `https://docs.oracle.com/en/cloud/saas/readiness/service/26a/bsvc-26a/26A-b2b-service-wn-f42705.htm`.

**For ERP, SCM, and HCM there is NO Oracle-published "Classic removed in release X" statement.** The widely-circulated dates (HCM mandatory ~25C, SCM/SSP ~26D, "full Redwood coverage by end of 2026") come from Oracle roadmap decks and community threads, **not** a durable readiness EOL page. In a deliverable:
- **Do not assert a global "Classic dies in 27A"** — that is CX-only. Many consulting blogs make this error; do not repeat it.
- State cutover status **per module**, cite the specific readiness/roadmap source, and date-stamp it as directional.
- Note the recurring pattern that **admin/setup functions are excluded** from deprecation pushes.
- SCM uses a rough **"N+2"** pattern (Classic stays ~2 releases after Redwood reaches parity before Oracle may default to Redwood) — version-dependent, verify per module.

> The SCP gold-standard example says SCP tiles are "removed with Classic decommission (27A)." Treat pillar-specific decommission claims like that with caution and re-verify — do not generalize a 27A sunset to other modules.

## Verification workflow (per deliverable)

1. Fix the client's **target release**.
2. Open the pillar **Redwood adoption tracker** (+ spreadsheet); filter to the module and target release.
3. For each functional area, read the relevant **What's New** docs across the releases in scope (filter on the "Redwood:" prefix).
4. For each surface, capture **three things**: parity category, enablement status, and the release — and the source URL.
5. Cross-check parity (not just existence) against the **Help Center** "Using" guide — a Redwood page can exist but lack a Classic action/field.
6. Check **Opt-In Expiration** to flag features about to become mandatory.
7. List every source consulted in §4.4 Verification Sources of the document.
