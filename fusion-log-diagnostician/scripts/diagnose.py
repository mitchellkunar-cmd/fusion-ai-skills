#!/usr/bin/env python3
"""
Diagnose a parsed Fusion "Load Entity" collection log against the error-signature
catalog. Entity-agnostic: works for ANY collection entity.

Pipeline:
  1) parse_collection_log.py --log LOG.log [--csv SRC.csv]   -> errors.json + meta.json
  2) diagnose.py --indir .                                    -> diagnosis.json + summary

For each ERROR_REC, its message is normalized (lowercased, non-alphanumerics
stripped) and matched against catalog 'match_norm' substrings. Parametric
signatures capture a variable (e.g. the attribute name) from the original message.

Output groups errors by signature with counts, the resolved fixable object, and a
confidence tier:
  - catalog / researched+verified : known -> full meaning + root cause + fix
  - UNRECOGNIZED                   : unknown -> needs Tier-2 research escalation

UNRECOGNIZED groups are the trigger for the research ladder in SKILL.md. When a
new signature has been researched and verified, append it to error_signatures.json
(auto-cache) so it becomes a catalog hit next time — on any entity.
"""
import argparse
import json
import os
import re
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
CATALOG = os.path.join(HERE, "error_signatures.json")


def norm(msg):
    return re.sub(r"[^a-z0-9]", "", (msg or "").lower())


def load_catalog(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f).get("signatures", [])


def match_signature(message, catalog):
    """Return (signature, captured_value) or (None, None). Longest match_norm wins
    so specific signatures beat generic ones."""
    n = norm(message)
    best = None
    for sig in catalog:
        mn = sig.get("match_norm", "")
        if mn and mn in n:
            if best is None or len(mn) > len(best.get("match_norm", "")):
                best = sig
    if not best:
        return None, None
    captured = None
    cap = best.get("capture")
    if cap:
        m = re.search(cap, message)
        if m:
            captured = m.group(1).strip()
    return best, captured


def unknown_template(message):
    """Collapse a novel message to a stable shape for grouping: drop long numeric
    tokens (item/order numbers) and standalone numbers so distinct-but-same
    messages group together."""
    t = re.sub(r"\b\d{4,}\b", "{N}", message or "")
    t = re.sub(r"\b\d+\b", "{n}", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t[:200]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--indir", default=".", help="dir holding errors.json + meta.json")
    ap.add_argument("--catalog", default=CATALOG)
    args = ap.parse_args()

    with open(os.path.join(args.indir, "errors.json"), encoding="utf-8") as f:
        errors = json.load(f)
    with open(os.path.join(args.indir, "meta.json"), encoding="utf-8") as f:
        meta = json.load(f)
    catalog = load_catalog(args.catalog)

    groups = defaultdict(lambda: {"count": 0, "captured": set(), "samples": [], "keys": defaultdict(set)})
    unknown = defaultdict(lambda: {"count": 0, "samples": [], "keys": defaultdict(set)})
    key_cols = meta.get("key_columns", []) or []

    for e in errors:
        if e.get("code") != "ERROR_REC":
            continue
        sig, captured = match_signature(e.get("message", ""), catalog)
        if sig:
            g = groups[sig["id"]]
            g["count"] += 1
            if captured:
                g["captured"].add(captured)
            if len(g["samples"]) < 3:
                g["samples"].append({k: e.get(k, "") for k in key_cols})
            for k in key_cols:
                if e.get(k):
                    g["keys"][k].add(e[k])
        else:
            ut = unknown_template(e.get("message", ""))
            u = unknown[ut]
            u["count"] += 1
            if len(u["samples"]) < 3:
                u["samples"].append({k: e.get(k, "") for k in key_cols})
            for k in key_cols:
                if e.get(k):
                    u["keys"][k].add(e[k])

    by_id = {s["id"]: s for s in catalog}
    diagnoses = []
    for sid, g in groups.items():
        sig = by_id[sid]
        diagnoses.append({
            "signature_id": sid,
            "confidence": sig.get("confidence", "catalog"),
            "benign": sig.get("benign", False),
            "count": g["count"],
            "captured": sorted(g["captured"]),
            "template": sig.get("template"),
            "meaning": sig.get("meaning"),
            "root_causes": sig.get("root_causes"),
            "fix": sig.get("fix"),
            "fixable_object": sig.get("fixable_object"),
            "source": sig.get("source"),
            "distinct_keys": {k: sorted(v) for k, v in g["keys"].items()},
        })
    diagnoses.sort(key=lambda d: (d["benign"], -d["count"]))

    needs_research = []
    for ut, u in sorted(unknown.items(), key=lambda kv: -kv[1]["count"]):
        needs_research.append({
            "confidence": "UNRECOGNIZED",
            "count": u["count"],
            "message_template": ut,
            "samples": u["samples"],
            "distinct_keys": {k: sorted(v) for k, v in u["keys"].items()},
        })

    out = {
        "entity": meta.get("entity"),
        "refresh": meta.get("refresh"),
        "footer": {k: meta.get(k) for k in ("considered", "valid", "error", "deleted", "truncated")},
        "errors_classified": sum(d["count"] for d in diagnoses),
        "errors_unrecognized": sum(u["count"] for u in needs_research),
        "diagnoses": diagnoses,
        "needs_research": needs_research,
    }
    with open(os.path.join(args.indir, "diagnosis.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)

    # ---- printed summary ----
    print(f"Entity: {out['entity']}  refresh {out['refresh']}")
    ft = out["footer"]
    print(f"Footer: considered {ft['considered']}, valid {ft['valid']}, error {ft['error']}, deleted {ft['deleted']}"
          + ("  [TRUNCATED]" if ft.get("truncated") else ""))
    print(f"Classified {out['errors_classified']} / unrecognized {out['errors_unrecognized']}\n")
    for d in diagnoses:
        tag = "BENIGN" if d["benign"] else d["confidence"]
        cap = f"  [{', '.join(d['captured'])}]" if d["captured"] else ""
        print(f"  [{tag}] {d['count']:>4}x  {d['signature_id']}{cap}")
        print(f"          {d['meaning']}")
        print(f"          Fix -> {d['fix'][0] if d['fix'] else ''}")
    if needs_research:
        print("\n  *** NEEDS RESEARCH (Tier-2 escalation) ***")
        for u in needs_research:
            print(f"  [UNRECOGNIZED] {u['count']:>4}x  {u['message_template']}")
        print("\n  -> Research each via Oracle-authoritative sources, verify, then append")
        print("     the confirmed signature to error_signatures.json (auto-cache).")


if __name__ == "__main__":
    main()
