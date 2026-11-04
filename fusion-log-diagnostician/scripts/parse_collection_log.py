#!/usr/bin/env python3
"""
Parse an Oracle Fusion SCP "Load Entity process" collection log and (optionally)
enrich it against the source FBDI CSV.

The log is a fixed-width table. The dashed rule line under the header encodes the
exact column widths, so this parser reconstructs every record by walking each
physical line left to right against those widths rather than by splitting on
whitespace. That is what makes values containing spaces ("9 Liter", "Josh
Cellars", "Caroline O'Connell Law, LLC - 109915") and blank columns parse
correctly.

Three layout behaviors the walk handles:

  * Overflow marker. When a value is too wide for its column, Oracle truncates it
    and INSERTS a "-" immediately after the column, shifting every column to its
    right by one character. Naive offset slicing desynchronizes here; the walk
    consumes the marker and stays aligned.
  * Continuation lines. The overflow remainder appears on the following line(s)
    in the same column. A continuation line is identified by having both its
    ERROR CODE and ERROR TEXT columns blank.
  * Multiple records per physical line. Some logs emit every record on one line
    with no newlines at all, so the walk loops until the line is consumed.

Usage:
  python parse_collection_log.py --log LOG.log [--csv SOURCE.csv] [--outdir .]

Emits errors.json + meta.json in --outdir and prints a summary.

When --csv is given, every CSV column is joined onto the matching record with an
"F_" prefix (F_ITEM_NAME, F_SUPPLIER_NAME, ...) so the caller can show real item
numbers. Join keys are known for TRANSFER_ORDERS and PURCHASE_ORDERS; for any
other entity the parser infers them from the column names the log and the CSV
share. "F_" marks a field as coming from the file rather than the log, which
matters because only log-backed fields may be reported as what the log said.
"""
import argparse
import csv
import json
import os
import re
from collections import Counter, defaultdict

RULE_RE = re.compile(r"^[- ]+$")
HEADER_RE = re.compile(r"^[A-Z0-9_ ]+$")
REC_CODES = ("ERROR_REC", "WARNING_REC")

# Join keys per entity: (log columns, csv columns). Order must correspond.
JOIN_KEYS = {
    "TRANSFER_ORDERS": (
        ["ORGANIZATION_CODE", "TO_LINE_NUMBER", "ORDER_NUMBER"],
        ["ORGANIZATION_CODE", "TO_LINE_NUMBER", "ORDER_NUMBER"],
    ),
    "PURCHASE_ORDERS": (
        ["ORGANIZATION_CODE", "ORDER_NUMBER", "PURCH_LINE_NUM", "SCHEDULE_LINE_NUM"],
        ["ORGANIZATION_CODE", "ORDER_NUMBER", "PURCH_LINE_NUM", "SCHEDULE_LINE_NUM"],
    ),
}


def read_text(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def walk_one(text, widths, pos=0):
    """Read one row of raw (unstripped) column slices starting at pos.

    Consumes the inserted "-" overflow marker after a column and the two-space
    separator between columns. Returns (row, next_pos).
    """
    row = []
    last = len(widths) - 1
    for i, w in enumerate(widths):
        row.append(text[pos:pos + w])
        pos += w
        if text[pos:pos + 1] == "-":       # overflow marker, not data
            pos += 1
        if i < last:
            pos += 2                       # column separator
    return row, pos


def walk(line, widths):
    """Split one physical line into as many rows as it holds.

    The first row is taken even if the line was trimmed short of a full row
    width - slicing past the end simply yields shorter trailing columns, which
    is what lets a value cut off mid-word rejoin with its tail on the next line
    without picking up padding that was never in the log.
    """
    rows, pos = [], 0
    row_width = sum(widths) + 2 * (len(widths) - 1)
    while line[pos:].strip() and (not rows or len(line) - pos >= row_width):
        row, pos = walk_one(line, widths, pos)
        rows.append(row)
    return rows


def find_layout(raw):
    """Return (rule_index, widths, header_lines, columns) or (None, ...)."""
    lines = raw.split("\n")
    # Anchor on the ERROR CODE header, not on the first dashed line in the file.
    # Measure loads (CUSTOM_MEASURES_LOAD / SHIPHIST_LOAD) print "----" separators
    # and banner rules long before the error table, and taking the first of those
    # reads a completely wrong layout.
    rule_i = None
    for i, ln in enumerate(lines):
        if "ERROR CODE" not in ln or not HEADER_RE.match(ln):
            continue
        for j in range(i + 1, min(i + 4, len(lines))):
            if not lines[j].strip():
                continue
            if RULE_RE.match(lines[j]) and len(re.findall(r"-+", lines[j])) >= 2:
                rule_i = j
            break
        if rule_i is not None:
            break
    if rule_i is None:
        return None, None, None, None, lines

    widths = [m.end() - m.start() for m in re.finditer(r"-+", lines[rule_i])]

    # The header block is the run of non-blank, all-uppercase lines immediately
    # above the rule. Stopping at the first line that is not uppercase keeps the
    # interleaved diagnostic chatter some logs emit out of the column names.
    header_lines = []
    k = rule_i - 1
    while k >= 0:
        ln = lines[k]
        if not ln.strip():
            k -= 1
            continue
        if not HEADER_RE.match(ln):
            break
        # Some entities print the staging table name on its own line just above
        # the header block (MSC_BOMS, MSC_ITEM_STRUCTURES). It is uppercase, so
        # it passes HEADER_RE, and because it starts at column 0 it gets glued
        # onto the first column name, yielding "MSC_BOMS   ASSEMBLY_NAME".
        # It is a table name, not a header fragment: stop here.
        if re.fullmatch(r"\s*MSC_[A-Z0-9_]+\s*", ln):
            break
        header_lines.insert(0, ln)
        k -= 1

    # A column name can be split across several header lines
    # (DEFAULT_CONVERSION_F / LAG), so concatenate top to bottom.
    cols = [""] * len(widths)
    for ln in header_lines:
        parts = walk(ln, widths)
        if parts:
            for i, c in enumerate(parts[0]):
                cols[i] += c
    cols = [c.strip() for c in cols]
    return rule_i, widths, header_lines, cols, lines


def parse_header(raw):
    m = re.search(r"Load Entity process started for entity\s+(\S+)\s+with refresh number\s+(\d+)", raw)
    if m:
        return m.group(1), m.group(2)
    # Measure loads announce the entity and the refresh separately: the entity on
    # a "Load Entity Started for X" line, the refresh only inside the SQL they
    # print for reviewing the rejected rows.
    entity = refresh = None
    m = re.search(r"Load Entity Started for\s+(\S+)", raw)
    if m:
        entity = m.group(1)
    m = re.search(r"refresh_number\s*=\s*(\d+)", raw)
    if m:
        refresh = m.group(1)
    return entity, refresh


def parse_footer(raw):
    d = {"considered": None, "valid": None, "error": None, "deleted": None, "truncated": False, "cap": 1000}
    m = re.search(r"records considered by the Load Entity process:\s*(\d+).*?"
                  r"valid, error, and deleted records:\s*(\d+),\s*(\d+),\s*and\s*(\d+)", raw, re.S)
    if m:
        d["considered"], d["valid"], d["error"], d["deleted"] = (int(m.group(i)) for i in range(1, 5))
    else:
        # Measure loads report the same totals as four separate labelled lines
        # instead of one sentence.
        lab = {"considered": r"records considered for Load Entity process\s*:\s*(\d+)",
               "valid": r"records processed successfully\s*:\s*(\d+)",
               "error": r"number of Error records\s*:\s*(\d+)",
               "deleted": r"Number of deleted records\s*:\s*(\d+)"}
        for k, pat in lab.items():
            mm = re.search(pat, raw, re.I)
            if mm:
                d[k] = int(mm.group(1))
    if re.search(r"Only \d+ (errors|records) (were|are) reported", raw):
        d["truncated"] = True
    # Measure loads cap the printed sample far lower and word it differently.
    m = re.search(r"Log files can include a maximum of (\d+) records", raw)
    if m:
        d["truncated"] = True
        d["cap"] = int(m.group(1))
    return d


def extract_records(lines, rule_i, widths, header_lines, cols):
    """Walk the data region and assemble records, folding continuation lines in."""
    code_i = cols.index("ERROR CODE")
    text_i = cols.index("ERROR TEXT") if "ERROR TEXT" in cols else len(cols) - 1
    skip = set(header_lines) | {lines[rule_i]}

    row_width = sum(widths) + 2 * (len(widths) - 1)
    code_off = sum(widths[:code_i]) + 2 * code_i

    # Anything from the closing note onwards is prose and SQL, not table rows.
    # Without this the explanatory paragraph after the table gets folded into the
    # last record as a continuation, corrupting its final columns.
    enders = ("number of records considered by", "Log files can include a maximum",
              "total number of error records placed", "Exiting Load Entity process",
              "SELECT a.error_code")
    # A row can be split across a newline right inside its leading padding, which
    # leaves a whitespace-only fragment followed by the rest of the row. Those
    # fragments are not blank separator lines (which are zero length) and
    # discarding them desynchronizes everything that follows.
    # A row is occasionally split across a newline inside its own leading padding,
    # leaving a whitespace-only fragment followed by the rest of the row. Those
    # are not separator lines, and dropping them desynchronizes everything after.
    # They are only distinguishable by arithmetic: a genuine fragment plus the
    # line after it adds up to exactly one row width. Whitespace that does not
    # add up is an ordinary separator and is discarded.
    candidates = []
    pend = ""
    for ln in lines[rule_i + 1:]:
        if any(e in ln for e in enders):
            break
        if ln in skip:
            continue
        if "number of records considered" in ln or "errors were reported" in ln:
            continue
        if len(ln) == 0:
            continue                      # true separator, never a fragment
        if pend:
            if row_width <= len(pend) + len(ln) <= row_width + len(widths):
                ln = pend + ln
            pend = ""
        if not ln.strip():
            if 0 < len(ln) < row_width:
                pend = ln
            continue
        candidates.append(ln)

    # Each physical line is normally one row, but trailing padding is trimmed at
    # arbitrary points and rows are sometimes broken across a hard newline. A
    # line too short to reach the ERROR CODE column is therefore one of two
    # things, told apart by whether the row before it was itself cut short:
    # the tail of that truncated row, or the head of a row whose remainder is on
    # the following line.
    records = []          # list of list-of-raw-slices, one per record

    def add_continuation(text):
        # Slices are never padded artificially, so raw concatenation rejoins a
        # value correctly whether it was cut mid-word ("ORGANIZATION_" +
        # "CODE is invalid.") or at a space ("for source type " + "1.").
        if records:
            for i, c in enumerate(walk_one(text, widths)[0]):
                records[-1][i] += c

    def is_row_head(text):
        return len(text) > code_off and walk_one(text, widths)[0][code_i].strip() in REC_CODES

    prev_truncated = False
    pending = ""
    for ln in candidates:
        if pending:
            # A buffered fragment belongs to this line only if joining them lands
            # a real record code in the ERROR CODE column. If it does not, the
            # fragment was a trimmed continuation row of its own.
            if is_row_head(pending + ln):
                ln = pending + ln
            else:
                add_continuation(pending)
            pending = ""

        if len(ln) <= code_off:
            if prev_truncated and records:
                # tail of the previous row: append raw so a word split across the
                # break rejoins without a space ("ORGANIZATION_" + "CODE is ...")
                records[-1][-1] += ln
                prev_truncated = len(ln) >= row_width
            else:
                pending = ln          # head of a row, or a trimmed continuation
            continue

        for row in walk(ln, widths):
            code = row[code_i].strip()
            if code in REC_CODES:
                records.append(list(row))
            elif not code and records:
                # Continuation row: a blank ERROR CODE column is the marker. The
                # remainder can land in a key column ("ly" completing "Master
                # Planning Fami-") or in ERROR TEXT ("t Category." completing a
                # wrapped message), so append raw slices across every column and
                # let the trailing strip tidy up.
                for i, c in enumerate(row):
                    records[-1][i] += c
            # anything else is interleaved chatter - ignore it
        prev_truncated = len(ln) < row_width
    if pending:
        add_continuation(pending)

    out = []
    for row in records:
        rec = {"code": row[code_i].strip()}
        for i, name in enumerate(cols):
            if i == code_i or not name:
                continue
            v = row[i].strip()
            if i == text_i:
                rec["message"] = re.sub(r"\s+", " ", v)
            else:
                rec[name] = v
        out.append(rec)
    return out


def load_csv(path):
    """Read the source CSV. FBDI extracts often carry leading spaces in the
    header row (" ORGANIZATION_CODE"), so normalize the column names."""
    with open(path, encoding="utf-8", errors="replace") as f:
        r = csv.reader(f)
        header = next(r, None)
        if not header:
            return []
        cols = [(c or "").strip() for c in header]
        return [dict(zip(cols, row)) for row in r if any(x.strip() for x in row)]


def enrich(records, csv_path, entity, log_cols):
    """Join CSV columns onto records as F_<COLUMN>. Returns (matched, keys)."""
    rows = load_csv(csv_path)
    if not rows:
        return 0, None
    csv_cols = list(rows[0].keys())

    if entity in JOIN_KEYS:
        log_keys, csv_keys = JOIN_KEYS[entity]
    else:
        shared = [c for c in log_cols if c in csv_cols]
        log_keys = csv_keys = shared
    if not log_keys or any(k not in csv_cols for k in csv_keys):
        return 0, None

    lookup = {}
    for r in rows:
        k = tuple((r.get(c) or "").strip() for c in csv_keys)
        if any(k):
            lookup.setdefault(k, r)

    matched = 0
    for e in records:
        k = tuple((e.get(c) or "").strip() for c in log_keys)
        hit = lookup.get(k)
        if hit:
            matched += 1
            for c, v in hit.items():
                if c and c not in e:
                    e["F_" + c] = (v or "").strip()
    return matched, log_keys


def transfer_variant(message):
    """FROM_ORGANIZATION_CODE (source) vs ORGANIZATION_CODE (receiving). The log
    prints only the receiving org, so which one the message names decides which
    org actually has to be fixed."""
    condensed = message.replace(" ", "")
    if "FROM_ORGANIZATION_CODE" in condensed:
        return "FROM_ORGANIZATION_CODE"
    return "ORGANIZATION_CODE"


def add_transfer_order_fields(errors):
    """Derive the transfer-order culprit-org fields the report builders expect."""
    for e in errors:
        e["item"] = e.get("F_ITEM_NAME", "(not in CSV)")
        e["from_org"] = e.get("F_FROM_ORGANIZATION_CODE", "?")
        e["recv_org"] = e.get("ORGANIZATION_CODE", "")
        e["variant"] = transfer_variant(e.get("message", ""))
        if e["variant"] == "FROM_ORGANIZATION_CODE":
            e["missing_in"], e["culprit_org"] = "Source org", e["from_org"]
        else:
            e["missing_in"], e["culprit_org"] = "Receiving org", e["recv_org"]


def transfer_order_sort_key(e):
    org = e.get("culprit_org", "")
    return (0 if e.get("missing_in") == "Source org" else 1,
            int(org) if str(org).isdigit() else 9999,
            e.get("ORDER_NUMBER", ""),
            int(e.get("TO_LINE_NUMBER", 0)) if str(e.get("TO_LINE_NUMBER", "")).isdigit() else 0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--log", required=True)
    ap.add_argument("--csv", default=None)
    ap.add_argument("--outdir", default=".")
    args = ap.parse_args()

    raw = read_text(args.log)
    entity, refresh = parse_header(raw)
    footer = parse_footer(raw)
    rule_i, widths, header_lines, cols, lines = find_layout(raw)
    if rule_i is None or not cols or "ERROR CODE" not in cols:
        raise SystemExit("Could not locate the fixed-width header rule and 'ERROR CODE' column "
                         "- is this a Load Entity collection log?")

    records = extract_records(lines, rule_i, widths, header_lines, cols)
    errors = [r for r in records if r["code"] == "ERROR_REC"]
    warnings = [r for r in records if r["code"] == "WARNING_REC"]

    code_i = cols.index("ERROR CODE")
    key_cols = [c for c in cols[:code_i] if c]

    matched, join_keys = 0, None
    if args.csv:
        matched, join_keys = enrich(errors, args.csv, entity, key_cols)
        if entity == "TRANSFER_ORDERS":
            add_transfer_order_fields(errors)
            errors.sort(key=transfer_order_sort_key)

    # The footer is authoritative for how many records Oracle rejected, but it is
    # not always one per printed line: a few entities (INTERORG_SHIPMETHODS) count
    # a rejection once per direction while printing it once. And when the log is
    # truncated at the 1,000-line cap the footer is expected to exceed what is
    # printed. Report both numbers so neither case is mistaken for a parse loss.
    markers = sum(raw.count(c) for c in REC_CODES)
    if footer["error"] is None:
        reconciles = None
    elif footer["truncated"]:
        # A truncated log is read correctly when it yields the whole printed
        # sample. The cap is 1,000 rows on entity loads and as few as 5 on
        # measure loads, so compare against the cap the log itself states.
        reconciles = len(records) >= footer.get("cap", 1000)
    else:
        reconciles = len(errors) == footer["error"] or len(errors) == markers
    meta = {
        "entity": entity, "refresh": refresh,
        "considered": footer["considered"], "valid": footer["valid"],
        "error": footer["error"], "deleted": footer["deleted"],
        "truncated": footer["truncated"],
        "key_columns": key_cols, "primary_column": key_cols[0] if key_cols else None,
        "errors_in_log": len(errors), "warnings_in_log": len(warnings),
        "reconciles_to_footer": reconciles,
        "record_markers_in_log": markers,
        "source_csv": args.csv, "join_keys": join_keys,
        "matched": matched if args.csv else None,
        "has_enrichment": bool(args.csv and matched),
    }

    os.makedirs(args.outdir, exist_ok=True)
    with open(os.path.join(args.outdir, "errors.json"), "w") as f:
        json.dump(errors, f, indent=1)
    with open(os.path.join(args.outdir, "meta.json"), "w") as f:
        json.dump(meta, f, indent=1)

    print(f"Entity: {entity}  refresh {refresh}")
    print(f"Columns: {', '.join(key_cols)}")
    print(f"Footer -> considered {footer['considered']}, valid {footer['valid']}, "
          f"error {footer['error']}, deleted {footer['deleted']}"
          f"{('  [TRUNCATED - log prints only %d of %s rejections]' % (footer.get('cap', 1000), footer['error'])) if footer['truncated'] else ''}")
    verdict = ("RECONCILES" if reconciles else
               "no footer" if reconciles is None else
               "*** DOES NOT RECONCILE TO FOOTER ***")
    print(f"Parsed: {len(errors)} ERROR_REC, {len(warnings)} WARNING_REC   {verdict}")
    if reconciles and footer["error"] is not None and len(errors) != footer["error"]:
        if footer["truncated"]:
            print(f"  Log truncated: {footer['error']} rejections occurred, {len(records)} are printed "
                  f"(cap {footer.get('cap', 1000)}). Findings are a sample, not the full set. "
                  f"Query MSC_ST_MEASURE_DATA / the interface table at refresh {refresh} for the rest.")
        else:
            print(f"  Footer counts {footer['error']} but the log prints {markers} record(s). "
                  f"This entity counts a rejection more than once; all printed records were parsed.")
    if args.csv:
        pct = (100.0 * matched / len(errors)) if errors else 0.0
        print(f"Enrichment: {matched}/{len(errors)} matched ({pct:.0f}%) on {join_keys}")
        if pct < 100:
            print("  WARNING: partial match - the CSV is probably from a different refresh. "
                  "Do not report item numbers from a partial join.")
    tmpl = Counter(e["message"][:80] for e in errors)
    print("Top error messages:")
    for msg, c in tmpl.most_common(5):
        print(f"  {c:>4}  {msg}")
    primary = meta["primary_column"]
    if primary:
        by = Counter(e.get(primary, "?") for e in errors)
        print(f"By {primary}:")
        for k, c in by.most_common(12):
            print(f"  {k:>8}: {c}")


if __name__ == "__main__":
    main()
