# Research & Verification Protocol

Adapted from the deep-research harness (fan-out → extract falsifiable claims → adversarially verify → synthesize with citations). A Redwood gap analysis **is** a research task: every status claim must be verified against Oracle's own sources, skeptically, with source-quality tiering and confidence ratings. Don't trust a single search or a plausible memory — extract claims with quotes, then try to *refute* each before asserting it.

## Source-quality ladder (rank every source before you trust it)

- **Primary** — Oracle Cloud Applications Readiness: the Redwood adoption tracker, the per-release **What's New** (Redwood features carry a "Redwood:" title prefix), the Opt-In Expiration list, and Oracle Help Center product docs. **Only a primary source can support an asserted status.**
- **Secondary** — Oracle blogs, Oracle roadmap decks. Usable *with attribution and a date stamp*; not sufficient alone for "Available."
- **Forum / community** — Cloud Customer Connect, My Oracle Support threads. **Roadmap signal only** — never a firm status or date.
- **Blog / unreliable** — third-party SI/consulting blogs. **Do not assert status from these.** They frequently conflate facts (the canonical error: generalizing the CX-only 26D/27A Classic sunset to all modules). Use them only to find leads to confirm against primary.

Rule: an asserted "Available as of 26x" needs a **primary** citation. Anything backed only by secondary/forum/blog is **"verify" / "directional,"** not "Available."

## Claim structure (capture this per status finding)

Like a research claim — falsifiable, quoted, sourced, dated:
- **claim** — e.g. "Manage Sourcing Rules is available in Redwood SCP"
- **status + release** — Available | 26A
- **enablement** — Ready to Use / Opt-In (name the profile option) / Opt-In Expiring in <release>
- **quote** — the exact line from the Oracle source
- **source URL** + **source quality** (primary / secondary / …)
- **publish or release date**

## Fan-out verification (the deep-research shape)

For a full module analysis:
1. **Decompose** into angles = functional areas (or feature clusters) × the target release.
2. **Search in parallel** — one pass per angle against the adoption tracker + that release's What's New (filter on "Redwood:").
3. **Extract falsifiable claims** — each with quote, source URL, source quality, release.
4. **Adversarially verify each claim** (below) before it earns an asserted status.
5. **Synthesize** into the gap tables, with confidence, listing unverified items transparently.

For a large or high-stakes module, this is a natural **fan-out → verify → synthesize workflow** (the same architecture as deep-research: one searcher per functional area → extract status claims → multi-vote adversarial verify → compile). Use a workflow for that scale when the user opts into multi-agent orchestration; otherwise run the same steps inline.

## Adversarial verification checklist (per claim — try to REFUTE it)

**Default to "not confirmed → verify / Classic-only" if uncertain.** Mirror the deep-research rule: be skeptical, and only let a claim through if it survives all of these:

1. **Quote actually supports it?** Page EXISTS ≠ feature PARITY. A Redwood page can ship without a Classic action/field — an "exists" quote does not prove "does everything Classic did."
2. **Primary source?** A blog/forum claim is never sufficient for an asserted status.
3. **Right release?** "Available in 26B" ≠ available in the client's 26A target. Gate to the target.
4. **Current?** Superseded or corrected by a later release note? Fast-moving; old claims are suspect.
5. **Shipped vs. roadmap/marketing?** "Coming in a future update" / "planned" ≠ Available.
6. **Enablement gate?** Ready to Use, or Opt-In requiring a profile option/setup? An Opt-In feature that isn't enabled isn't yet available to the user — say so.

If a claim fails any check, it does not get "Available." Downgrade to Partial, Not Available, or "verify against [source]" as the evidence warrants.

## Confidence tiering (how firmly to assert)

- **High** — primary Oracle source, explicit, correct release, parity confirmed. Assert it.
- **Medium** — primary source but parity uncertain, or secondary source, or release-adjacent. Assert with a caveat in Notes.
- **Low** — single/weak source, roadmap or blog signal. **Do not assert** — write "verify against [source]" in the doc.

## Transparency (report what you could not confirm)

Like the research report surfaces refuted and unverified claims, the deliverable must not bury uncertainty:
- Anything not confirmed to a primary source stays in **"verify against [source]"** language, never a silent "Available."
- The **§4.4 Verification Sources** section lists every source consulted, with the release each claim was checked against.
- If a whole area couldn't be verified (e.g., the tracker didn't cover it for that release), say so explicitly rather than guessing.
