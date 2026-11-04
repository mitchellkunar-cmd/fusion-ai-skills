"""Durable cycle archive: keep parsed runs, look up the previous one, diff two.

The parsed output of a collection cycle used to live in the session scratchpad,
which is cleaned between sessions - one cycle had to be re-parsed from scratch
mid-session because of it. Worse, comparing against "the previous TEST load"
meant re-reading every log again and holding the whole history in context,
which is the expensive way to answer a cheap question.

Archived cycles live under ~/scp-cycles/<ENV>/<label>/ and hold the parsed
meta.json + errors.json per log, plus the cycle config. Everything needed for a
differential is already there, so a comparison costs two file reads.

    python cycles.py archive --indir run/ --env TEST --label 2026-10-09_10-10
    python cycles.py list [--env TEST]
    python cycles.py compare --env TEST                 # two most recent
    python cycles.py compare --a <label> --b <label> --env TEST
"""
import argparse
import json
import os
import shutil
import sys
from collections import Counter

ARCHIVE = os.path.expanduser(os.environ.get("SCP_CYCLE_ARCHIVE", "~/scp-cycles"))

# An entity disappearing is normally a fix, but never assume it for an absence
# worth this many records or more - that is too large a claim to rest on an
# absence alone. Some entities fail intermittently, so a failing-streak test on
# its own misses them.
MATERIAL_RECORDS = 5

# Natural key per entity, used to decide whether a record is "the same record"
# across two runs. Keys are the identifying columns, never the error message.
KEYS = {
    "TRANSFER_ORDERS":     ("ORGANIZATION_CODE", "TO_LINE_NUMBER", "ORDER_NUMBER"),
    "PURCHASE_ORDERS":     ("ORDER_NUMBER", "PURCH_LINE_NUM", "ORGANIZATION_CODE"),
    "ITEM_COST":           ("ITEM_NAME", "ORGANIZATION_CODE"),
    "ASSIGNMENTS":         ("ORGANIZATION_CODE", "ASSIGNMENT_SET_NAME", "ITEM_NAME"),
    "SOURCE_ORGS":         ("ORGANIZATION_CODE", "SOURCE_ORGANIZATION_CODE", "SOURCING_RULE_NAME"),
    "UOM_CONVERSIONS":     ("ITEM_NAME", "UOM_CODE", "UNIT_OF_MEASURE"),
    "OPERATION_RESOURCES": ("ORGANIZATION_CODE", "ASSEMBLY_NAME", "ALTERNATE_ROUTING_DESIGNATOR"),
    "WIP_COMP_DEMANDS":    ("ORGANIZATION_CODE", "WIP_ENTITY_NAME", "OPERATION_SEQ_NUM"),
    "WIP_OP_RESOURCE":     ("ORGANIZATION_CODE", "WIP_ENTITY_NAME", "OPERATION_SEQ_NUM",
                            "RESOURCE_SEQ_NUM"),
    "SUPPLIER_SITES":      ("TP_SITE_CODE",),
    "ITEM_CATSET_CAT_ASSIGNMENT": ("CATEGORY_SET_NAME", "CATEGORY_NAME", "ITEM_NAME"),
}


def env_dir(env):
    return os.path.join(ARCHIVE, "PROD" if env.upper().startswith("PR") else "TEST")


def load_cycle_dir(path):
    """Return {entity: {"id","meta","errors"}} for one archived or live run."""
    out = {}
    for name in sorted(os.listdir(path)):
        d = os.path.join(path, name)
        mp, ep = os.path.join(d, "meta.json"), os.path.join(d, "errors.json")
        if os.path.exists(mp) and os.path.exists(ep):
            meta = json.load(open(mp))
            out[meta["entity"]] = {"id": name, "meta": meta,
                                   "errors": json.load(open(ep))}
    return out


def cmd_archive(args):
    dest = os.path.join(env_dir(args.env), args.label)
    src = os.path.expanduser(args.indir)
    runs = load_cycle_dir(src)
    if not runs:
        sys.exit("no parsed logs under %s" % src)
    os.makedirs(dest, exist_ok=True)
    for ent, r in runs.items():
        d = os.path.join(dest, r["id"])
        os.makedirs(d, exist_ok=True)
        for f in ("meta.json", "errors.json"):
            shutil.copy2(os.path.join(src, r["id"], f), os.path.join(d, f))
    for extra in ("cycle.json", "manifest.json"):
        p = os.path.join(src, extra)
        if os.path.exists(p):
            shutil.copy2(p, os.path.join(dest, extra))
    summary = {
        "env": "PROD" if args.env.upper().startswith("PR") else "TEST",
        "label": args.label,
        "records": sum(r["meta"]["error"] for r in runs.values()),
        "considered": sum(r["meta"]["considered"] for r in runs.values()),
        "entities": {e: r["meta"]["error"] for e, r in sorted(runs.items())},
        "refresh": [min(r["meta"]["refresh"] for r in runs.values()),
                    max(r["meta"]["refresh"] for r in runs.values())],
        "partial": bool(getattr(args, "partial", False)),
    }
    json.dump(summary, open(os.path.join(dest, "summary.json"), "w"), indent=2)
    print("archived %d entities, %d records -> %s"
          % (len(runs), summary["records"], dest))


def list_labels(env):
    """Archived cycles in CHRONOLOGICAL order, by refresh number.

    Not alphabetical: a label like FRI_10_16_Nightly sorts after 2026-10-20 but
    is four days older, so "the two most recent" would have compared the wrong
    pair. The refresh number is the only reliable clock here.
    """
    d = env_dir(env)
    if not os.path.isdir(d):
        return []
    out = []
    for x in os.listdir(d):
        if not os.path.isdir(os.path.join(d, x)):
            continue
        sp = os.path.join(d, x, "summary.json")
        try:
            key = int(json.load(open(sp))["refresh"][1])
        except Exception:
            key = -1
        out.append((key, x))
    return [x for _, x in sorted(out)]


def failing_streak(env, label, entity):
    """How many consecutive archived cycles up to and including `label` had
    this entity rejecting. A long streak that suddenly ends is far more likely
    to be a log the user forgot to send than an overnight fix."""
    labels = list_labels(env)
    if label not in labels:
        return 0
    streak = 0
    for lab in reversed(labels[:labels.index(label) + 1]):
        sp = os.path.join(env_dir(env), lab, "summary.json")
        try:
            ents = json.load(open(sp))["entities"]
        except Exception:
            break
        if entity in ents:
            streak += 1
        else:
            break
    return streak


def cmd_list(args):
    envs = [args.env] if args.env else ["TEST", "PROD"]
    for env in envs:
        labels = list_labels(env)
        print("\n%s  (%d archived)" % (env_dir(env), len(labels)))
        for lab in labels:
            sp = os.path.join(env_dir(env), lab, "summary.json")
            if os.path.exists(sp):
                s = json.load(open(sp))
                print("   %-22s %4d records  %2d entities  refresh %s-%s"
                      % (lab, s["records"], len(s["entities"]),
                         s["refresh"][0], s["refresh"][1]))
            else:
                print("   %-22s (no summary)" % lab)


def resolve(env, label):
    """A label, or a path to a live run directory."""
    p = os.path.expanduser(label)
    if os.path.isdir(p) and load_cycle_dir(p):
        return p
    return os.path.join(env_dir(env), label)


def cmd_compare(args):
    if args.a and args.b:
        a_lab, b_lab = args.a, args.b
    else:
        labels = list_labels(args.env)
        if len(labels) < 2:
            sys.exit("need two archived cycles in %s; have %d" % (env_dir(args.env), len(labels)))
        a_lab, b_lab = labels[-2], labels[-1]
    partial = []
    for lab in (a_lab, b_lab):
        sp = os.path.join(env_dir(args.env), lab, "summary.json")
        try:
            if json.load(open(sp)).get("partial"):
                partial.append(lab)
        except Exception:
            pass
    # A cycle archived with --partial did not collect every entity, so an
    # entity missing from it was never assessed. Reading that as "fixed", or
    # reading its return as "newly failing", would both be wrong.
    partial = []
    for lab in (a_lab, b_lab):
        sp = os.path.join(env_dir(args.env), lab, "summary.json")
        try:
            if json.load(open(sp)).get("partial"):
                partial.append(lab)
        except Exception:
            pass

    A, B = load_cycle_dir(resolve(args.env, a_lab)), load_cycle_dir(resolve(args.env, b_lab))
    if not A or not B:
        sys.exit("could not load both cycles")

    print("=" * 78)
    print("CYCLE DIFFERENTIAL  %s   %s  ->  %s" % (args.env.upper(), a_lab, b_lab))
    print("=" * 78)
    # Labels share a prefix ("2026-10-09" vs "2026-10-09_10-10"), so a left
    # truncation makes both columns read the same. Trim the common prefix.
    common = 0
    while common < min(len(a_lab), len(b_lab)) and a_lab[common] == b_lab[common]:
        common += 1
    ha, hb = (a_lab[max(0, common - 2):][:9], b_lab[max(0, common - 2):][:9]) \
        if common >= 4 else (a_lab[:9], b_lab[:9])

    if partial:
        print("\n" + "*" * 78)
        print("PARTIAL COLLECTION IN THIS COMPARISON: %s" % ", ".join(partial))
        print("Not every entity was collected in that cycle, so an entity missing from it")
        print("was NOT assessed. Do not read an absence as fixed, or a return as newly")
        print("failing. Compare only the entities present on both sides.")
        print("*" * 78)

    print("\n%-22s %9s %9s %7s  %s" % ("Entity", ha, hb, "delta", "movement"))
    ta = tb = ca_cmp = cb_cmp = 0
    skipped = []
    for ent in sorted(set(A) | set(B)):
        ra, rb = A.get(ent), B.get(ent)
        na = ra["meta"]["error"] if ra else None
        nb = rb["meta"]["error"] if rb else None
        ta += na or 0
        tb += nb or 0
        if ra is None or rb is None:
            which = b_lab if ra is None else a_lab
            skipped.append((ent, which, na if na is not None else nb))
            if ra is None:
                tag = "NEWLY FAILING - was clean in %s" % a_lab
            else:
                # An absent entity completed with zero rejections, so it is
                # fixed. Report it that way. Mitch filters on Warning and
                # raises the rare case where an entity was absent from the
                # nightly integration itself; without that, this is a fix.
                tag = "CLEARED - clean in %s" % b_lab
            print("%-22s %9s %9s %7s  %s"
                  % (ent, "-" if na is None else na, "-" if nb is None else nb, "", tag))
            continue
        ca_cmp += na
        cb_cmp += nb
        k = KEYS.get(ent)
        if k:
            # Counter, not set: for ITEM_COST the defect IS the duplication, so
            # the same five item/org keys rejecting 11 times each and 12 times
            # each are not the same result. A set comparison called that
            # "identical" while the count had risen.
            sa = Counter(tuple(x.get(c, "") for c in k) for x in ra["errors"])
            sb = Counter(tuple(x.get(c, "") for c in k) for x in rb["errors"])
            if sa == sb:
                mv = "identical"
            else:
                gone, new = len(set(sa) - set(sb)), len(set(sb) - set(sa))
                if not gone and not new:
                    shifted = sum(1 for key in sa if sa[key] != sb.get(key))
                    mv = "same %d keys, %d changed count" % (len(sa), shifted)
                else:
                    mv = "%d gone, %d new" % (gone, new)
        else:
            mv = "no key defined"
        print("%-22s %9d %9d %+7d  %s" % (ent, na, nb, nb - na, mv))
    print("%-22s %9d %9d %+7d   batch totals as reported" % ("TOTAL", ta, tb, tb - ta))
    if skipped:
        print("%-22s %9d %9d %+7d   <- entities failing in BOTH cycles"
              % ("COMPARABLE", ca_cmp, cb_cmp, cb_cmp - ca_cmp))

    # Transfer orders carry the narrative, so break them out.
    if "TRANSFER_ORDERS" in A and "TRANSFER_ORDERS" in B:
        ea, eb = A["TRANSFER_ORDERS"]["errors"], B["TRANSFER_ORDERS"]["errors"]
        ca = Counter(x.get("F_ITEM_NAME") for x in ea)
        cb = Counter(x.get("F_ITEM_NAME") for x in eb)
        print("\nTRANSFER ORDERS by item")
        for i in sorted(set(ca) | set(cb), key=lambda v: (v is None, v)):
            x, y = ca.get(i, 0), cb.get(i, 0)
            tag = "" if x == y else ("NEW" if not x else ("GONE" if not y else "%+d" % (y - x)))
            print("   %-18s %3d -> %3d  %s" % (i, x, y, tag))
        top = (ca.most_common(1) or [(None, 0)])[0][0]
        if top:
            oa = {x["ORGANIZATION_CODE"] for x in ea if x.get("F_ITEM_NAME") == top}
            ob = {x["ORGANIZATION_CODE"] for x in eb if x.get("F_ITEM_NAME") == top}
            print("   item %s receiving orgs %d -> %d   gone=%s  new=%s"
                  % (top, len(oa), len(ob),
                     ",".join(sorted(oa - ob)) or "none", ",".join(sorted(ob - oa)) or "none"))
        for lab, e in ((a_lab, ea), (b_lab, eb)):
            neg = sorted((x["ORDER_NUMBER"], x.get("F_NEW_ORDER_QUANTITY"))
                         for x in e if str(x.get("F_NEW_ORDER_QUANTITY", "")).startswith("-"))
            print("   negative qty %-14s %s" % (lab, neg or "none"))

    print("\nRecords considered: %s -> %s"
          % (format(sum(r["meta"]["considered"] for r in A.values()), ","),
             format(sum(r["meta"]["considered"] for r in B.values()), ",")))
    print("\nMitch supplies only the Load Entity logs that show as WARNING in Fusion, so an"
          "\nentity missing from a cycle completed with ZERO rejections that run - it is clean,"
          "\nnot uncollected. NEW therefore means newly failing; CLEARED means fixed."
          "\nConfirm with him before reading an absence any other way.")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("archive")
    p.add_argument("--indir", required=True)
    p.add_argument("--env", required=True)
    p.add_argument("--label", required=True, help="e.g. 2026-10-09_10-10")
    p.add_argument("--partial", action="store_true",
                   help="not every entity was collected in this run; comparisons "
                        "against it must not read an absence as fixed or a return as new")
    p.set_defaults(func=cmd_archive)

    p = sub.add_parser("list")
    p.add_argument("--env")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("compare")
    p.add_argument("--env", required=True)
    p.add_argument("--a", help="older label or run dir (default: second-newest archived)")
    p.add_argument("--b", help="newer label or run dir (default: newest archived)")
    p.set_defaults(func=cmd_compare)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
