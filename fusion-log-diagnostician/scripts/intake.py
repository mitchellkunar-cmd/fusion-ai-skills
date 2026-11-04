"""One-command batch intake for a collection cycle.

Replaces the hand-run sequence of: parse each log, print its meta, eyeball the
refresh numbers, spot duplicate downloads, find the right source CSV for the
order-based entities, re-parse with --csv, check the join rate.

    python intake.py --logs 820531 820553 820554 820632 820650 820709 \
                     --logdir ~/Downloads --csvdir ~/Downloads --outdir run/

    python intake.py --logs ~/Downloads/8205*.log --outdir run/

What it guarantees, which the manual version did not:

  * Byte-identical duplicate downloads are detected by MD5 and counted once.
    Supplying the same log three times used to double-report its records.

  * Logs are grouped by REFRESH NUMBER, not by file timestamp. File mtimes are
    worthless here - logs downloaded together all carry the same mtime. Any log
    whose refresh sits outside the main cluster is flagged LOUDLY as probably
    belonging to a different night's batch. This exact mistake (a previous
    night's OPERATION_RESOURCES log pulled into the current batch) cost a
    correction to a delivered report.

  * Source CSVs are matched to entities by filename, and the join rate is
    reported. Anything short of 100% is flagged.
"""
import argparse
import glob
import hashlib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from entity_presets import csv_basename  # noqa: E402

PARSER = os.path.join(HERE, "parse_collection_log.py")

# Batches are separated by a GAP in the refresh sequence, not by a fixed
# distance. Entities inside one nightly collection step by a handful at a time;
# the jump to the previous night is several times larger. A fixed threshold
# fails because the size of that jump varies with how busy the pod was - the
# real case that caused a corrected report was a gap of only 47.
MIN_SPLIT_GAP = 25        # absolute floor, so tight batches never split
SPLIT_GAP_RATIO = 3.0     # and the gap must dwarf the typical in-batch step


def cluster_by_refresh(refs):
    """Return the set of refresh numbers belonging to the main batch.

    Sorts the refresh numbers, finds the largest step between neighbours, and
    splits there when that step is both absolutely large and much larger than
    the typical step. The bigger side is the batch; the smaller side is from
    another run."""
    uniq = sorted(set(refs))
    if len(uniq) < 3:
        return set(uniq)
    steps = [b - a for a, b in zip(uniq, uniq[1:])]
    widest = max(steps)
    typical = sorted(steps)[len(steps) // 2] or 1
    if widest < MIN_SPLIT_GAP or widest < typical * SPLIT_GAP_RATIO:
        return set(uniq)
    i = steps.index(widest)
    low, high = uniq[:i + 1], uniq[i + 1:]
    return set(high if len(high) >= len(low) else low)


def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def resolve_logs(tokens, logdir):
    """Accept bare request ids, globs, or full paths. Bare ids tolerate the
    "820531 (1).log" form Windows produces on a repeat download."""
    out = []
    for t in tokens:
        t = os.path.expanduser(t)
        if os.path.isfile(t):
            out.append(t)
            continue
        hits = sorted(glob.glob(t))
        if not hits and logdir:
            hits = sorted(glob.glob(os.path.join(os.path.expanduser(logdir), t + "*.log")))
        if not hits:
            print("  !! no file found for %r" % t)
            continue
        out.extend(hits)
    return out


MAX_CSV_CANDIDATES = 8


def find_csvs(entity, csvdir):
    """Every extract that could enrich this entity, newest first.

    There are usually several - "Transfer Orders (17)", "(18)" and so on, one
    per download, some from PROD and some from TEST. Picking the newest is
    wrong: it silently joined a TEST extract onto a PROD batch and produced a
    27-of-43 match. The caller tries each and keeps whichever matches best."""
    want = csv_basename(entity)
    if not want or not csvdir:
        return []
    hits = [p for p in glob.glob(os.path.join(os.path.expanduser(csvdir), "**", "*.csv"),
                                 recursive=True)
            if os.path.basename(p).lower() == want]
    hits.sort(key=os.path.getmtime, reverse=True)
    return hits[:MAX_CSV_CANDIDATES]


def run_parser(log, outdir, csv=None):
    cmd = [sys.executable, PARSER, "--log", log, "--outdir", outdir]
    if csv:
        cmd += ["--csv", csv]
    r = subprocess.run(cmd, capture_output=True, text=True)
    meta_path = os.path.join(outdir, "meta.json")
    if r.returncode != 0 or not os.path.exists(meta_path):
        return None, (r.stderr or r.stdout or "").strip()[-400:]
    return json.load(open(meta_path)), None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--logs", nargs="+", required=True,
                    help="request ids, globs or paths")
    ap.add_argument("--logdir", default="~/Downloads")
    ap.add_argument("--csvdir", default="~/Downloads",
                    help="searched recursively for the source extracts; '' to skip joining")
    ap.add_argument("--outdir", required=True, help="run directory to write parsed output into")
    ap.add_argument("--keep-outliers", action="store_true",
                    help="keep refresh-number outliers in the batch instead of excluding them")
    args = ap.parse_args()

    paths = resolve_logs(args.logs, args.logdir)
    if not paths:
        sys.exit("no logs resolved")
    outroot = os.path.expanduser(args.outdir)
    os.makedirs(outroot, exist_ok=True)

    # --- duplicate downloads -------------------------------------------------
    seen, entries, dupes = {}, [], []
    for p in paths:
        digest = md5(p)
        if digest in seen:
            dupes.append((p, seen[digest]))
            continue
        seen[digest] = p
        entries.append((p, digest))

    # --- parse ---------------------------------------------------------------
    parsed, failed = [], []
    for path, digest in entries:
        rid = os.path.basename(path).split(".")[0].split(" ")[0]
        outdir = os.path.join(outroot, rid)
        meta, err = run_parser(path, outdir)
        if meta is None:
            failed.append((rid, err))
            continue
        parsed.append({"id": rid, "path": path, "md5": digest[:12],
                       "outdir": outdir, "meta": meta})

    if not parsed:
        sys.exit("nothing parsed successfully")

    # --- refresh clustering --------------------------------------------------
    refs = [int(p["meta"]["refresh"]) for p in parsed]
    main = cluster_by_refresh(refs)
    span = "%d-%d" % (min(main), max(main))
    for p in parsed:
        p["outlier"] = int(p["meta"]["refresh"]) not in main
    outliers = [p for p in parsed if p["outlier"]]
    batch = parsed if args.keep_outliers else [p for p in parsed if not p["outlier"]]

    # --- join source extracts ------------------------------------------------
    for p in batch:
        candidates = find_csvs(p["meta"]["entity"], args.csvdir) if args.csvdir else []
        if not candidates:
            continue
        best = None
        for csv in candidates:
            meta, _ = run_parser(p["path"], p["outdir"], csv)
            if not meta:
                continue
            if best is None or (meta.get("matched") or 0) > (best[0].get("matched") or 0):
                best = (meta, csv)
            if (meta.get("matched") or 0) >= meta["error"]:
                break           # a full join cannot be beaten; stop looking
        if best:
            p["meta"], p["csv"] = best
            # The winning CSV must be the one left on disk, since the last
            # parse to run is what wrote errors.json.
            if best[1] != csv:
                run_parser(p["path"], p["outdir"], best[1])
            if len(candidates) > 1:
                p["csv_note"] = "chose %s from %d candidates" % (
                    os.path.basename(os.path.dirname(best[1])) or os.path.basename(best[1]),
                    len(candidates))

    # --- report --------------------------------------------------------------
    print("=" * 78)
    print("BATCH INTAKE  ->  %s" % outroot)
    print("=" * 78)
    if dupes:
        print("\nDUPLICATE DOWNLOADS (byte-identical, counted once):")
        for d, orig in dupes:
            print("   %-34s == %s" % (os.path.basename(d), os.path.basename(orig)))
    if failed:
        print("\nFAILED TO PARSE:")
        for rid, err in failed:
            print("   %s  %s" % (rid, err))

    print("\n%-9s %-26s %-8s %7s %11s  %-7s %s"
          % ("Log", "Entity", "Refresh", "Errors", "Considered", "Footer", "Join"))
    for p in sorted(batch, key=lambda x: int(x["meta"]["refresh"])):
        m = p["meta"]
        if m.get("has_enrichment"):
            join = "%d/%d" % (m.get("matched") or 0, m["error"])
            if (m.get("matched") or 0) < m["error"]:
                join += "  << INCOMPLETE"
        else:
            join = "-"
        print("%-9s %-26s %-8s %7d %11s  %-7s %s"
              % (p["id"], m["entity"], m["refresh"], m["error"],
                 format(m["considered"], ","),
                 "ok" if m.get("reconciles_to_footer") else "MISMATCH", join))

    for p in batch:
        if p.get("csv"):
            print("   joined %-18s <- %s" % (p["meta"]["entity"], p["csv"]))

    total = sum(p["meta"]["error"] for p in batch)
    considered = sum(p["meta"]["considered"] for p in batch)
    rate = 100.0 * (considered - total) / considered if considered else 0.0
    print("\n%d logs in batch   %d records   %s considered   load rate %.2f%%"
          % (len(batch), total, format(considered, ","), rate))
    print("refresh range %s - %s"
          % (min(p["meta"]["refresh"] for p in batch), max(p["meta"]["refresh"] for p in batch)))

    if outliers:
        print("\n" + "!" * 78)
        print("REFRESH-NUMBER OUTLIER%s - probably from a DIFFERENT night's batch"
              % ("S" if len(outliers) > 1 else ""))
        for p in outliers:
            print("   %s  %-24s refresh %s   (batch spans %s)"
                  % (p["id"], p["meta"]["entity"], p["meta"]["refresh"], span))
        print("   %s. File timestamps prove nothing here - logs downloaded"
              % ("EXCLUDED from the totals above" if not args.keep_outliers else "KEPT (--keep-outliers)"))
        print("   together all share an mtime. Confirm with the user before including.")
        print("!" * 78)

    if any(p["meta"]["entity"] in ("TRANSFER_ORDERS", "PURCHASE_ORDERS")
           and not p["meta"].get("has_enrichment") for p in batch):
        print("\nNOTE: an order-based entity was not joined to a source extract. "
              "The appendix will be missing item, supplier and quantity detail.")

    manifest = {
        "outdir": outroot,
        "logs": [p["id"] for p in sorted(batch, key=lambda x: -x["meta"]["error"])],
        "records": total,
        "considered": considered,
        "refresh_range": [min(p["meta"]["refresh"] for p in batch),
                          max(p["meta"]["refresh"] for p in batch)],
        "duplicates": [os.path.basename(d) for d, _ in dupes],
        "outliers": [{"id": p["id"], "entity": p["meta"]["entity"],
                      "refresh": p["meta"]["refresh"]} for p in outliers],
    }
    with open(os.path.join(outroot, "manifest.json"), "w") as fh:
        json.dump(manifest, fh, indent=2)
    print("\nmanifest: %s" % os.path.join(outroot, "manifest.json"))
    print("next:  python scaffold_cycle.py --indir %s --date YYYY-MM-DD --env PROD|TEST" % outroot)


if __name__ == "__main__":
    main()
