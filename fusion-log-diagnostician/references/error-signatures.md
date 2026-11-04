# Error-Signature Catalog & Research Escalation

This is what makes the skill robust across **every** Fusion "Load Entity" collection log, not just the entities we've seen before.

## Core idea: classify by MESSAGE, not by entity

Fusion reuses the same **error-message vocabulary** across entities. "The item isn't collected" appears on PURCHASE_ORDERS and UOM_CONVERSIONS; "combination … invalid" on TRANSFER_ORDERS; "you must provide a valid value for the {ATTR} attribute" on WIP_COMP_DEMANDS, ASSIGNMENTS, and UOM_CONVERSIONS. So the reusable unit of knowledge is the **error message signature**, keyed on the normalized `ERROR TEXT` — not the entity. A brand-new entity (SUPPLIES, DEMANDS, ON_HAND, SAFETY_STOCK, SUPPLIER_CAPACITY, …) will mostly throw messages already in the catalog.

The catalog lives in **`scripts/error_signatures.json`** and is applied by **`scripts/diagnose.py`**.

## The pipeline

```
parse_collection_log.py --log LOG.log [--csv SRC.csv]   -> errors.json + meta.json
diagnose.py --indir .                                    -> diagnosis.json + summary
```

`diagnose.py` normalizes each ERROR_REC message (lowercase, strip non-alphanumerics), matches it against catalog `match_norm` substrings (longest match wins so specific beats generic), captures any parametric variable (e.g. the attribute name), groups by signature with counts and the distinct key-column values, and assigns a **confidence tier**.

## Confidence tiers — the escalation ladder

**Tier 1 — Catalog hit (instant).** Message matches a catalog signature → return meaning / root cause / fix / fixable object immediately. No search.

**Tier 2 — Uncertain → deep research.** Message is `UNRECOGNIZED` (or a catalog entry you have specific reason to doubt for this entity). **Do NOT guess.** Escalate:
1. Take the `message_template` from `needs_research` in `diagnosis.json` (item/order numbers already stripped to `{N}`/`{n}`).
2. Run the **deep-research** skill (full multi-source fan-out — this is the chosen depth for novel signatures) on the exact message. Prime it with Oracle-authoritative sources first:
   - `docs.oracle.com` — SCM Cloud *Implementing/Using Supply Chain Planning*, *Collect Planning Data*, and the FBDI/collection references.
   - My Oracle Support (support.oracle.com) knowledge notes for the message text / entity.
   - Oracle Cloud Customer Connect discussions.
   - Fusion error-message references.
3. Resolve: what the message means, the documented root cause(s), and the fix — plus which object/attribute the user must change.

**Tier 3 — Verify before returning.** A researched answer is only trustworthy if checked:
- Does the proposed cause fit **this** log's evidence — the entity, the key columns present, the valid/error counts?
- Is it corroborated by a **second** independent source (not one blog)?
- If two signals agree → return it **with the citation** (URL + what it said), tier `researched+verified`.
- If they conflict or the evidence is thin → return the structured breakdown and say plainly *"researched but inconclusive — here's what I found and where I'd look next."* Never fabricate a clean answer to look finished. (Same honesty rule as reconciling numbers out loud.)

**Tier 4 — Cache back (auto).** When a new signature is `researched+verified`, append it to `scripts/error_signatures.json` so next time it's a Tier-1 hit — on any entity. Auto-cache is enabled: write it without asking, but only after Tier-3 verification passed.

### Catalog entry shape (also the write-back format)

```json
{
  "id": "kebab-case-id",
  "template": "Human-readable message with {VARIABLE} placeholders.",
  "match_norm": "lowercasednonalphanumericstrippedcoreofthemessage",
  "capture": "optional regex on the original message to grab a variable (e.g. attribute name)",
  "meaning": "One-sentence plain-English meaning.",
  "root_causes": ["ranked", "causes"],
  "fix": ["ordered", "resolution", "steps"],
  "fixable_object": "the specific object/attribute + key columns to change",
  "confidence": "researched+verified",
  "source": "https://… (what the source said, in short)",
  "date_added": "YYYY-MM-DD",
  "seen_on": ["ENTITY_NAME"],
  "benign": false
}
```

- `match_norm` must be the **stable core** of the message — exclude the variable tail (item numbers, org codes, the specific attribute) so it matches every instance. Test it: `re.sub(r"[^a-z0-9]","",message.lower())` must contain your `match_norm`.
- Set `benign: true` for informational WARNING_REC-style messages the user should ignore.
- Keep `match_norm` specific enough not to collide with a broader signature; `diagnose.py` picks the **longest** matching `match_norm`, so a specific one wins over a generic one automatically.

## Signature families currently in the catalog (all `confidence: catalog`, `source: observed`)

| id | Message core | Means | Seen on |
|---|---|---|---|
| `item-not-collected` | "…item ID derivation… item isn't collected" | Item not collected/enabled in that org | PURCHASE_ORDERS, UOM_CONVERSIONS |
| `itemname-org-invalid` | "…ITEM_NAME and ORGANIZATION_CODE is invalid" | Item invalid in the **receiving** org | TRANSFER_ORDERS |
| `itemname-fromorg-invalid` | "…ITEM_NAME and FROM_ORGANIZATION_CODE is invalid" | Item invalid in the **source** org (not shown in log) | TRANSFER_ORDERS |
| `missing-attribute-value` | "…valid value for the {ATTR} attribute" | Attribute {ATTR} missing/invalid (parametric) | WIP_COMP_DEMANDS, ASSIGNMENTS, UOM_CONVERSIONS |
| `catset-item-dup-category` | "…already exists in ODS for a different Category" | Item already in a different category in a single-assign set | ITEM_CATSET_CAT_ASSIGNMENT |
| `dup-key-record` | "A record already exists with the same combination… key attributes {KEYS}" | Duplicate key / overlapping definition (parametric) | BOMS |
| `sourceorg-selfref` | "…ORGANIZATION_CODE and SOURCE_ORGANIZATION_CODE cannot be the same" | Transfer sourcing rule points an org to itself | SOURCE_ORGS |
| `warn-shipment-na-9400` | "…isn't applicable if… FG_ORDER_TYPE… is 9400" | **Benign** — record loaded; ignore | TRANSFER_ORDERS |

The `missing-attribute-value` entry lists the attribute-specific nuances we've confirmed (UOM case-sensitivity, SOURCING_RULE_NAME tie to a broken sourcing rule, WIP supply parent-didn't-collect). Extend that entry's `root_causes` when a new `{ATTR}` behaves differently rather than adding a whole new signature.

## Robustness guarantee

- **Parsing** already generalizes to any entity (key columns derived from the header).
- **Known messages** → instant, grounded diagnosis.
- **Novel messages** → researched, verified, cited — never "I don't know," never a hallucinated guess.
- **The unknown set shrinks over time** because every verified research hit is cached back.
