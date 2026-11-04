"""Generate a cycle config from a parsed run directory.

Everything mechanical in a cycle config - the log list, record counts, the
error_types rows, primary_cause, and the per-entity appendix blocks - is
derivable from the parsed logs. Hand-writing it was the single largest cost in
building a report, and retyping the same appendix `columns` blocks every cycle
was pure waste.

    python scaffold_cycle.py --indir run/ --date 2026-10-09 --env TEST \
        [--label "TEST"] [--dest ~/Downloads/NAME.docx] [--out cycle.json]

The narrative fields are emitted as TODO_ placeholders. Fill those in, then:

    python build_full_report.py --cycle cycle.json --indir run/

The audit gate in build_full_report.py still applies, so a scaffold that has
drifted from the parsed logs will refuse to save rather than ship wrong totals.
"""
import argparse
import json
import os
import re
import sys
from collections import Counter, OrderedDict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from entity_presets import columns_for, preset, type_label  # noqa: E402

TODO = "TODO_"


def load_run(indir):
    runs = []
    for name in sorted(os.listdir(indir)):
        d = os.path.join(indir, name)
        meta_p, err_p = os.path.join(d, "meta.json"), os.path.join(d, "errors.json")
        if os.path.exists(meta_p) and os.path.exists(err_p):
            runs.append({"id": name,
                         "meta": json.load(open(meta_p)),
                         "errors": json.load(open(err_p))})
    if not runs:
        sys.exit("no parsed logs found under %s" % indir)
    return sorted(runs, key=lambda r: -r["meta"]["error"])


TAIL_MAX = 2   # an item with this many records or fewer belongs in the tail


def make_bucketer(entity, records):
    """Build the classifier that splits one entity's records into error_types
    rows. Transfer orders need three kinds of group: each item that fails in
    bulk (one row of its own, because that is the headline defect), negative
    quantities, and a single combined tail for the long list of items with only
    a record or two each. Splitting the tail per item produces four identical
    'other receiving orgs' rows, which is noise in the summary table."""
    big = set()
    if entity == "TRANSFER_ORDERS":
        counts = Counter(r.get("F_ITEM_NAME") for r in records
                         if "ITEM_NAME and ORGANIZATION" in r.get("message", ""))
        big = {item for item, n in counts.items() if item and n > TAIL_MAX}

    def bucket(rec):
        msg = rec.get("message", "")
        if entity == "TRANSFER_ORDERS":
            if rec.get("F_NEW_ORDER_QUANTITY", "").startswith("-"):
                return "negative"
            if "ITEM_NAME and ORGANIZATION" in msg:
                item = rec.get("F_ITEM_NAME")
                return "item:" + item if item in big else "tail"
        # Some messages embed the offending key values, e.g. BOMS emits
        # "...key attributes ASSEMBLY_NAME 255125242024100: ORGANIZATION_CODE
        # 700." Bucketing on the raw text then gives one row per record. Mask
        # the digits so those collapse into a single error type.
        return re.sub(r"\d+", "#", msg)

    return bucket


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--indir", required=True)
    ap.add_argument("--date", required=True, help="ISO date, e.g. 2026-10-09")
    ap.add_argument("--env", required=True, choices=["PROD", "PRD", "PRODUCTION", "TEST"])
    ap.add_argument("--label", help="environment label shown in the header")
    ap.add_argument("--dest", help="output .docx path")
    ap.add_argument("--out", help="where to write the cycle config (default <indir>/cycle.json)")
    args = ap.parse_args()

    indir = os.path.expanduser(args.indir)
    runs = load_run(indir)
    env = "PRODUCTION" if args.env in ("PROD", "PRD", "PRODUCTION") else "TEST"
    short = "PRD" if env == "PRODUCTION" else "TEST"
    label = args.label or ("PRODUCTION (pre-go-live)" if env == "PRODUCTION" else "TEST")
    dest = args.dest or "~/Downloads/SCP_Collection_Error_Analysis_%s_%s_FULL_DETAIL.docx" % (short, args.date)

    total = sum(r["meta"]["error"] for r in runs)

    # ---- error_types, largest group first ----------------------------------
    rows = []
    for r in runs:
        ent = r["meta"]["entity"]
        bucket = make_bucketer(ent, r["errors"])
        groups = Counter(bucket(rec) for rec in r["errors"])
        for key, count in groups.most_common():
            members = [rec for rec in r["errors"] if bucket(rec) == key]
            orgs = sorted({rec.get("ORGANIZATION_CODE") for rec in members} - {None})
            hint = ""
            if key == "negative":
                label_txt = "TO: negative order quantity"
                hint = " Orders: %s." % ", ".join(sorted(
                    "%s (qty %s)" % (m["ORDER_NUMBER"], m["F_NEW_ORDER_QUANTITY"])
                    for m in members))
            elif key == "tail":
                label_txt = "TO: other receiving orgs"
                items = sorted({m.get("F_ITEM_NAME") for m in members} - {None})
                hint = " %d items across receiving orgs %s: %s." % (
                    len(items), ", ".join(orgs), ", ".join(items))
            elif key.startswith("item:"):
                item = key.split(":", 1)[1]
                label_txt = "TO: item %s not set up" % item
                hint = " Ships from org %s, fails in %d receiving orgs." % (
                    ", ".join(sorted({m.get("F_FROM_ORGANIZATION_CODE") for m in members} - {None})),
                    len(orgs))
            else:
                label_txt = type_label(ent, key)
                if ent == "ITEM_COST":
                    per = Counter((m["ITEM_NAME"], m["ORGANIZATION_CODE"]) for m in members)
                    hint = " %d item/org combinations, each sent %s times." % (
                        len(per), "-".join(str(n) for n in sorted({n for n in per.values()})))
                elif orgs:
                    hint = " Organizations: %s." % ", ".join(orgs)
            rows.append({"type": label_txt, "log": r["id"], "count": count,
                         "root_cause": TODO + "root cause." + hint
                                       + " Oracle message: " + members[0].get("message", "")[:140],
                         "fix": TODO + "fix"})
    rows.sort(key=lambda x: -x["count"])

    # ---- appendix ----------------------------------------------------------
    appendix = OrderedDict()
    for r in runs:
        ent, p = r["meta"]["entity"], preset(r["meta"]["entity"])
        joined = bool(r["meta"].get("has_enrichment"))
        block = {"owner": "CLIENT"}
        if joined and p.get("via"):
            block["via"] = p["via"] + " (%d of %d matched)" % (r["meta"].get("matched") or 0,
                                                               r["meta"]["error"])
        if p.get("sort"):
            block["sort"] = list(p["sort"]) if joined or "_bucket" not in p["sort"] \
                else [s for s in p["sort"] if s != "_bucket"]
        cols = columns_for(ent, joined)
        if cols:
            block["columns"] = cols
        for k in ("label", "note"):
            if p.get(k):
                block[k] = p[k]
        rules = []
        if ent == "TRANSFER_ORDERS":
            items = Counter(rec.get("F_ITEM_NAME") for rec in r["errors"]
                            if "ITEM_NAME and ORGANIZATION" in rec.get("message", ""))
            for item, n in items.most_common(1):
                if item and n > 2:
                    rules.append({"when": {"F_ITEM_NAME": item},
                                  "text": "Item %s not set up for planning anywhere" % item})
            for q in sorted({rec.get("F_NEW_ORDER_QUANTITY") for rec in r["errors"]
                             if rec.get("F_NEW_ORDER_QUANTITY", "").startswith("-")}):
                rules.append({"when": {"F_NEW_ORDER_QUANTITY": q},
                              "text": "NEW_ORDER_QUANTITY of %s is not a valid transfer quantity" % q})
        if ent == "UOM_CONVERSIONS":
            for item in sorted({rec["ITEM_NAME"] for rec in r["errors"]
                                if "isn't collected" in rec.get("message", "")}):
                rules.append({"when": {"ITEM_NAME": item},
                              "text": "Item %s is not collected, so this conversion "
                                      "has no item to attach to" % item})
        if p.get("fallback_rule"):
            rules.append({"text": p["fallback_rule"]})
        if rules:
            block["root_cause_rules"] = rules
        appendix[r["id"]] = block

    cycle = OrderedDict([
        ("date", args.date),
        ("environment", env),
        ("environment_label", label),
        ("environment_note", "pre-go-live conversion / validation"),
        ("dest", dest),
        ("logs", [r["id"] for r in runs]),
        ("closing_note", "These are conversion items to close out before cutover, not live incidents."),
        ("concentration", TODO + "two-sentence statement of where the records concentrate"),
        ("ownership_note", TODO + "record-level ownership, plus any non-record-level follow-ups"),
        ("executive_points", [TODO + "executive point"]),
        ("primary_cause", OrderedDict(
            (r["id"], TODO + "one-line cause") for r in runs)),
        ("error_types", rows),
        ("recommendations", [TODO + "recommendation  [CLIENT]"]),
        ("ownership_key", "Ownership key:  CLIENT — client master data / JDE source-feed correction.   "
                          "CONSULTANT — Fusion configuration and collection scope."),
        ("appendix", appendix),
    ])

    out = os.path.expanduser(args.out or os.path.join(indir, "cycle.json"))
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(cycle, fh, indent=2)

    print("scaffolded %s" % out)
    print("  %d logs, %d records, error_types rows sum to %d"
          % (len(runs), total, sum(x["count"] for x in rows)))
    if sum(x["count"] for x in rows) != total:
        print("  !! error_types do not sum to the batch total - check bucket()")
    print("\nlargest groups:")
    for x in rows[:6]:
        print("   %4d  %-46s (%s)" % (x["count"], x["type"], x["log"]))
    todos = json.dumps(cycle).count(TODO)
    print("\n%d TODO_ placeholders to fill, then:" % todos)
    print("  python build_full_report.py --cycle %s --indir %s" % (out, indir))


if __name__ == "__main__":
    main()
