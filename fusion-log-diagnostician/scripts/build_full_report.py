#!/usr/bin/env python3
"""
Build the FULL_DETAIL collection-error Word report for one cycle.

Every number in the report is computed from the parsed logs: record totals,
records considered, load rate, refresh range, run count, the per-run table, the
appendix tables and their counts. Nothing numeric is authored, because hand-typed
totals go stale the moment a report is cloned from the previous cycle - which is
exactly how "222 records" and "refresh 35028-35069" survived into a later cycle's
draft.

What IS authored, in cycle.json, is the judgment: which findings matter, what the
root cause and fix are per error type, the cycle-over-cycle story, and the
recommendations. Those need a human reading the data.

Usage:
  python build_full_report.py --cycle cycle.json --indir parsed/ [--dest OUT.docx]

  --indir holds one directory per log id, each with errors.json + meta.json as
  written by parse_collection_log.py (and diagnosis.json from diagnose.py, used
  to fill in a per-record root cause when cycle.json does not give one).

The build refuses to save if the appendix does not reconcile: every log's
appendix row count must equal its footer error count, and the error-type table
must sum to the batch total. Use --force to save anyway (it still prints the
failures).
"""
import argparse
import json
import os
import re
import sys
from collections import OrderedDict

from diagnose import load_catalog, match_signature, CATALOG

from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

NAVY = RGBColor(0x1F, 0x3B, 0x5B)
GREY = RGBColor(0x55, 0x55, 0x55)
RED = RGBColor(0xB0, 0x00, 0x00)
MAROON = RGBColor(0x8A, 0x1C, 0x1C)
DASH = "—"
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]

# Column headers for fields that would otherwise read as raw database names.
PRETTY = {
    "ORGANIZATION_CODE": "Org", "ITEM_NAME": "Item", "CATEGORY_NAME": "Category",
    "CATEGORY_SET_NAME": "Category Set", "ORDER_NUMBER": "Order #",
    "TO_LINE_NUMBER": "TO Line", "FG_ORDER_TYPE": "Ord Type", "ORDER_TYPE": "Ord Type",
    "PURCH_LINE_NUM": "Purch Ln", "SCHEDULE_LINE_NUM": "Sched Ln",
    "UNIT_OF_MEASURE": "Unit of Measure", "UOM_CODE": "UOM Code", "UOM_CLASS": "UOM Class",
    "CONVERSION_RATE": "Conversion Rate", "DEFAULT_CONVERSION_FLAG": "Default Flag",
    "PARTNER_NAME": "Partner Name", "TP_SITE_CODE": "TP Site Code", "LOCATION": "Location",
    "VENDOR_NAME": "Vendor", "VENDOR_SITE_CODE": "Vendor Site", "EFFECTIVE_DATE": "Effective Date",
    "SOURCE_ORGANIZATION_CODE": "Source Org Code", "SOURCING_RULE_NAME": "Sourcing Rule",
    "SOURCE_TYPE": "Src Type", "QUANTITY_UOM": "Qty UOM",
    "ASSIGNMENT_TYPE": "Assign Type", "ASSIGNMENT_SET_NAME": "Assignment Set",
    "REGION_CODE": "Region Code", "REGION_TYPE": "Region Type", "CUSTOMER_NAME": "Customer Name",
    "OPERATION_SEQ_NUM": "Op Seq", "RESOURCE_SEQ_NUM": "Res Seq", "RESOURCE_CODE": "Resource Code",
    "ALTERNATE_NUMBER": "Alt #", "ASSEMBLY_NAME": "Assembly",
    "ALTERNATE_ROUTING_DESIGNATOR": "Routing Desig.", "DEPARTMENT_CODE": "Dept",
    "PRINCIPAL_FLAG": "Prin", "WIP_ENTITY_NAME": "Work Order",
    "F_ITEM_NAME": "Item Number", "F_FROM_ORGANIZATION_CODE": "From Org",
    "F_SUPPLIER_NAME": "Supplier", "F_NEW_ORDER_QUANTITY": "Qty",
    "F_NEED_BY_DATE": "Need-By", "F_REQUESTED_DELIVERY_DATE": "Req. Delivery",
}
OWNER_FROM_SIGNATURE = {"client-data": "CLIENT", "consultant-config": "CONSULTANT"}
WORDS = {1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six", 7: "Seven",
         8: "Eight", 9: "Nine", 10: "Ten", 11: "Eleven", 12: "Twelve"}


def spell(n, cap=True):
    """Small counts read better spelled out in prose than as digits."""
    w = WORDS.get(n)
    if not w:
        return str(n)
    return w if cap else w.lower()


# ---------------------------------------------------------------- docx helpers

def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    x = OxmlElement("w:shd")
    x.set(qn("w:val"), "clear")
    x.set(qn("w:fill"), hexcolor)
    tcPr.append(x)


def scell(cell, text, bold=False, color=None, size=8.5, white=False):
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.space_before = Pt(0)
    r = p.add_run("" if text is None else str(text))
    r.font.size = Pt(size)
    r.font.bold = bold
    if white:
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    elif color:
        r.font.color.rgb = color


class Report:
    def __init__(self):
        self.doc = Document()
        st = self.doc.styles["Normal"]
        st.font.name = "Calibri"
        st.font.size = Pt(10)

    def head(self, text, size=14, color=NAVY, before=14, after=4):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(before)
        p.paragraph_format.space_after = Pt(after)
        r = p.add_run(text)
        r.font.bold = True
        r.font.size = Pt(size)
        r.font.color.rgb = color
        return p

    def rule(self):
        p = self.doc.add_paragraph()
        ppr = p._p.get_or_add_pPr()
        pbdr = OxmlElement("w:pBdr")
        bottom = OxmlElement("w:bottom")
        for k, v in (("val", "single"), ("sz", "8"), ("space", "1"), ("color", "1F3B5B")):
            bottom.set(qn("w:" + k), v)
        pbdr.append(bottom)
        ppr.append(pbdr)
        p.paragraph_format.space_after = Pt(6)

    def note(self, text, size=9, color=GREY, italic=True, before=0):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(before)
        r = p.add_run(text)
        r.font.size = Pt(size)
        r.font.italic = italic
        r.font.color.rgb = color

    def table(self, title, headers, widths, rows, note=None, header_size=8, body_size=8):
        if title:
            self.head(title, 11, before=10, after=2)
        t = self.doc.add_table(rows=1, cols=len(headers))
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.style = "Table Grid"
        for i, h in enumerate(headers):
            scell(t.rows[0].cells[i], h, bold=True, white=True, size=header_size)
            shade(t.rows[0].cells[i], "1F3B5B")
        for ri, row in enumerate(rows):
            cells = t.add_row().cells
            for i, v in enumerate(row):
                scell(cells[i], v, size=body_size)
            if ri % 2 == 1:
                for c in cells:
                    shade(c, "F2F5F9")
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = w
        if note:
            self.note(note, size=8.5, color=MAROON)
        return t


# ------------------------------------------------------------------ data model

def load_cycle(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_logs(indir, log_ids):
    """Read the parser output for each log id, newest-first ordering preserved."""
    logs = OrderedDict()
    for lid in log_ids:
        d = os.path.join(indir, str(lid))
        with open(os.path.join(d, "errors.json"), encoding="utf-8") as f:
            errors = json.load(f)
        with open(os.path.join(d, "meta.json"), encoding="utf-8") as f:
            meta = json.load(f)
        diag = None
        dp = os.path.join(d, "diagnosis.json")
        if os.path.exists(dp):
            with open(dp, encoding="utf-8") as f:
                diag = json.load(f)
        logs[str(lid)] = {"errors": errors, "meta": meta, "diagnosis": diag}
    return logs


_CATALOG = None


def signature_for(message, _diag=None):
    """Match a record's message to its catalog signature, so a per-record root
    cause and owner can be filled in when the cycle file does not author one.
    Uses the same matcher diagnose.py does, keyed on the message, not the entity."""
    global _CATALOG
    if _CATALOG is None:
        _CATALOG = load_catalog(CATALOG)
    sig, captured = match_signature(message or "", _CATALOG)
    if not sig:
        return None
    out = dict(sig)
    if captured:
        for k in ("meaning", "template", "fixable_object"):
            if isinstance(out.get(k), str):
                out[k] = out[k].replace("{ATTR}", captured)
    return out


def rule_index(record, rules):
    """Which authored rule a record falls under. Used as the "_bucket" sort key so
    the appendix groups records by finding - the headline item first, then the
    org-specific family, then the tail - rather than by raw order number."""
    for i, rule in enumerate(rules or []):
        if match_cond(record, rule.get("when")):
            return i
    return len(rules or [])


def match_cond(record, cond):
    if not cond:
        return True
    for field, want in cond.items():
        have = str(record.get(field, "")).strip()
        wants = [str(w) for w in want] if isinstance(want, list) else [str(want)]
        if have not in wants:
            return False
    return True


def sort_key(record, fields, rules):
    """Sort naturally: numeric columns compare as numbers, not as text, so org 9
    does not sort after org 80."""
    key = []
    for f in fields:
        if f == "_bucket":
            key.append((rule_index(record, rules), ""))
            continue
        v = str(record.get(f, "")).strip()
        key.append((0, int(v)) if v.isdigit() else (1, v))
    return key


def resolve_rule(record, rules, diag):
    """Pick the root-cause text for one record.

    cycle.json rules win, in order, so the cycle's specific findings ("this item
    is not set up anywhere") beat the catalog's generic wording. Falling back to
    the signature keeps every record explained even when nothing was authored.
    """
    for rule in rules or []:
        if match_cond(record, rule.get("when")):
            # "{ORGANIZATION_CODE}" in the text resolves to this record's value, so
            # one rule can still name the specific org / item it applies to.
            return re.sub(r"\{([A-Z_]+)\}",
                          lambda m: str(record.get(m.group(1), m.group(0))), rule.get("text", ""))
    g = signature_for(record.get("message", ""))
    if g:
        rc = g.get("root_causes")
        if isinstance(rc, list) and rc:
            return rc[0]
        return g.get("meaning") or record.get("message", "")
    return record.get("message", "")


def resolve_owner(record, spec, diag):
    if spec.get("owner"):
        return spec["owner"]
    g = signature_for(record.get("message", ""))
    if g and g.get("owner"):
        return OWNER_FROM_SIGNATURE.get(g["owner"], g["owner"])
    return "CLIENT"


def auto_columns(errors, spec):
    """Choose appendix columns: whatever the entity actually emits, plus any
    enriched source columns, dropping columns that are blank on every record so
    the table has no dead space."""
    if spec.get("columns"):
        return [(c["header"], c["field"]) for c in spec["columns"]]
    fields = []
    for e in errors:
        for k in e:
            if k in ("code", "message") or k.startswith("_"):
                continue
            if k in ("item", "from_org", "recv_org", "variant", "missing_in", "culprit_org"):
                continue          # transfer-order derived duplicates of F_ fields
            if k not in fields:
                fields.append(k)
    if spec.get("keep_blank_columns"):
        keep = fields
    else:
        keep = [f for f in fields if any(str(e.get(f, "")).strip() for e in errors)]
    return [(PRETTY.get(f, f.replace("F_", "").replace("_", " ").title()), f) for f in keep]


def column_widths(headers, rows, total_inches=10.3, rc_min=2.6):
    """Size columns to their widest content, then give the root-cause column the
    slack. Landscape usable width is about 10.3 inches."""
    n = len(headers)
    raw = []
    for i in range(n):
        longest = max([len(str(headers[i]))] + [len(str(r[i])) for r in rows]) if rows else len(str(headers[i]))
        raw.append(min(longest, 34))
    # last column is always Root Cause; size the rest first
    body = sum(raw[:-1]) or 1
    avail = total_inches - rc_min
    scale = avail / (body * 0.082) if body * 0.082 > avail else 1.0
    widths = [Inches(max(0.34, r * 0.082 * scale)) for r in raw[:-1]]
    used = sum(w.inches for w in widths)
    widths.append(Inches(max(rc_min, total_inches - used)))
    return widths


# --------------------------------------------------------------------- content

def refresh_range(logs):
    nums = sorted(int(v["meta"]["refresh"]) for v in logs.values() if str(v["meta"].get("refresh", "")).isdigit())
    if not nums:
        return ""
    return str(nums[0]) if nums[0] == nums[-1] else "%d–%d" % (nums[0], nums[-1])


def pretty_date(iso):
    y, m, d = (iso.split("-") + ["1", "1"])[:3]
    return "%s %d, %s" % (MONTHS[int(m) - 1], int(d), y)


def build(cycle, logs, dest, force=False):
    rep = Report()
    doc = rep.doc

    total_records = sum(len(v["errors"]) for v in logs.values())
    considered = sum(v["meta"].get("considered") or 0 for v in logs.values())
    nruns = len(logs)
    rng = refresh_range(logs)
    rate = (100.0 * (considered - total_records) / considered) if considered else 0.0
    env = cycle.get("environment", "PRODUCTION")
    env_note = cycle.get("environment_note", "")
    truncated = [k for k, v in logs.items() if v["meta"].get("truncated")]
    unreconciled = [k for k, v in logs.items() if v["meta"].get("reconciles_to_footer") is False]

    # ---- title block
    p = doc.add_paragraph()
    r = p.add_run("Oracle Fusion SCP " + DASH + " Collection Error Analysis")
    r.font.bold = True
    r.font.size = Pt(19)
    r.font.color.rgb = NAVY
    p.paragraph_format.space_after = Pt(1)
    if env_note:
        p = doc.add_paragraph()
        r = p.add_run(env + " " + DASH + " " + env_note)
        r.font.bold = True
        r.font.size = Pt(12)
        r.font.color.rgb = MAROON
        p.paragraph_format.space_after = Pt(2)
    p = doc.add_paragraph()
    r = p.add_run('Collect Planning Data %s "Load Entity" process logs  (Detailed %s All %d Records + Root Cause)'
                  % (DASH, DASH, total_records))
    r.font.size = Pt(11)
    r.font.italic = True
    r.font.color.rgb = GREY
    p.paragraph_format.space_after = Pt(2)
    p = doc.add_paragraph()
    r = p.add_run("Prepared: %s     |     Environment: %s     |     %d collection runs (refresh %s)"
                  % (pretty_date(cycle["date"]), cycle.get("environment_label", env), nruns, rng))
    r.font.size = Pt(9)
    r.font.color.rgb = GREY
    p.paragraph_format.space_after = Pt(10)
    rep.rule()

    # ---- executive summary
    rep.head("Executive Summary", 14)
    doc.add_paragraph(
        # The considered figure covers only the entities that reported rejections,
        # because those are the only logs supplied. Entities that loaded clean are
        # not in it, so this is not a collection-wide rate and must not read as one.
        "%s Collect Planning Data runs from the %s environment%s were analyzed. Across the batch, %s records were "
        "rejected out of %s considered %s a %.2f%% load rate across the entities that reported rejections. "
        "Entities that loaded without rejections are not included in that figure, so it is not a "
        "collection-wide rate. Every rejection is a master-data, setup, or source-data "
        "condition; none indicate a process or system fault, and all %d runs completed and loaded their valid records. %s"
        % (spell(nruns), env, (" (" + env_note + ")") if env_note else "", format(total_records, ","),
           format(considered, ","), DASH, rate, nruns,
           cycle.get("closing_note", "")))

    recon = ("Parsed error counts reconcile to the footer totals in all %s logs" % spell(nruns, cap=False)) if not unreconciled else \
            ("Parsed error counts reconcile to the footer totals in %d of %d logs; %s did not and is reported as a "
             "partial read" % (nruns - len(unreconciled), nruns, ", ".join(unreconciled)))
    cap = (" No log hit the 1,000-row truncation cap, so these results are complete rather than sampled."
           if not truncated else
           " Log(s) %s hit the 1,000-row truncation cap, so their findings are a sample and the true counts are the "
           "footer totals." % ", ".join(truncated))
    doc.add_paragraph(recon + "." + cap)

    enriched = [(k, v) for k, v in logs.items() if v["meta"].get("source_csv")]
    if enriched:
        bits = []
        for k, v in enriched:
            m = v["meta"]
            bits.append("all %d %s rejections matched %s (%d/%d)"
                        % (len(v["errors"]), m.get("entity", "").replace("_", " ").lower(),
                           os.path.basename(m["source_csv"]), m.get("matched") or 0, len(v["errors"])))
        doc.add_paragraph("Source files: " + "; ".join(bits) + ".")

    if cycle.get("concentration"):
        doc.add_paragraph(cycle["concentration"])

    if cycle.get("ownership_note"):
        rep.head("Note: OWNERSHIP ASSIGNED PER RECORD IN THE FULL APPENDIX", 11, color=MAROON, before=10, after=2)
        doc.add_paragraph(cycle["ownership_note"])

    if cycle.get("executive_points"):
        rep.head("Key points:", 11, before=10, after=2)
        for pt in cycle["executive_points"]:
            doc.add_paragraph(pt, style="List Bullet").runs[0].font.size = Pt(10)

    # ---- error summary by run
    rep.head("Error Summary by Run", 13)
    causes = cycle.get("primary_cause", {})
    rows = []
    for lid, v in logs.items():
        m = v["meta"]
        rows.append((lid, m.get("entity", ""), m.get("refresh", ""),
                     format(m.get("considered") or 0, ","), str(len(v["errors"])),
                     causes.get(lid, "")))
    rows.append(("Total", "%d runs" % nruns, DASH, format(considered, ","), str(total_records), ""))
    t = doc.add_table(rows=1, cols=6)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.style = "Table Grid"
    for i, h in enumerate(["Log", "Entity", "Refresh", "Considered", "Errors", "Primary cause"]):
        scell(t.rows[0].cells[i], h, bold=True, white=True, size=9)
        shade(t.rows[0].cells[i], "1F3B5B")
    for ri, row in enumerate(rows):
        cells = t.add_row().cells
        last = row[0] == "Total"
        for i, v in enumerate(row):
            iserr = i == 4
            scell(cells[i], v, bold=(iserr or last), color=(RED if iserr else None), size=9)
            if last:
                shade(cells[i], "E8ECF2")
        if not last and ri % 2 == 1:
            for c in cells:
                shade(c, "F2F5F9")
    for row in t.rows:
        for i, w in enumerate([Inches(0.6), Inches(2.0), Inches(0.6), Inches(0.85), Inches(0.5), Inches(2.65)]):
            row.cells[i].width = w

    # ---- root cause & fix by error type
    et_sum = None
    if cycle.get("error_types"):
        rep.head("Root Cause & Fix by Error Type", 14, before=16)
        doc.add_paragraph("Every distinct error type in the batch, with its own root cause and fix."
                          ).runs[0].font.size = Pt(9)
        ets = cycle["error_types"]
        et_sum = sum(int(e["count"]) for e in ets)
        rows = [(e["type"], str(e.get("log", "")), str(e["count"]), e.get("root_cause", ""), e.get("fix", ""))
                for e in ets]
        rows.append(("TOTAL", "%d logs" % nruns, str(et_sum), "", ""))
        t = doc.add_table(rows=1, cols=5)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.style = "Table Grid"
        for i, h in enumerate(["Error Type", "Log", "Count", "Root Cause", "Fix"]):
            scell(t.rows[0].cells[i], h, bold=True, white=True, size=8.5)
            shade(t.rows[0].cells[i], "1F3B5B")
        for ri, row in enumerate(rows):
            cells = t.add_row().cells
            last = row[0] == "TOTAL"
            for i, v in enumerate(row):
                scell(cells[i], v, bold=last or i == 2, size=8)
                if last:
                    shade(cells[i], "E8ECF2")
            if not last and ri % 2 == 1:
                for c in cells:
                    shade(c, "F2F5F9")
        for row in t.rows:
            for i, w in enumerate([Inches(1.45), Inches(0.5), Inches(0.42), Inches(2.4), Inches(2.0)]):
                row.cells[i].width = w

    # ---- recommendations
    if cycle.get("recommendations"):
        rep.head("Recommended Actions (Priority Order)", 14, before=16)
        for a in cycle["recommendations"]:
            doc.add_paragraph(a, style="List Number").runs[0].font.size = Pt(10)

    # ---- appendix (landscape)
    land = doc.add_section(WD_SECTION.NEW_PAGE)
    land.orientation = WD_ORIENT.LANDSCAPE
    land.page_width, land.page_height = land.page_height, land.page_width
    for attr in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(land, attr, Inches(0.5))

    rep.head("Appendix %s Full Detail: All %d Records with Root Cause" % (DASH, total_records), 15)
    doc.add_paragraph(
        "Every rejected record from all %s logs, listed individually with its root cause and owner. Fields shown are "
        "those each entity actually emits; where an entity carries no item column and no source file was supplied, that "
        "is stated rather than inferred." % spell(nruns, cap=False)).runs[0].font.size = Pt(9)

    appendix_total = 0
    per_log = {}
    order = cycle.get("appendix_order") or list(logs)
    for n, lid in enumerate(order, 1):
        v = logs[lid]
        spec = (cycle.get("appendix") or {}).get(lid, {})
        errors = list(v["errors"])
        rules = spec.get("root_cause_rules")
        if spec.get("sort"):
            errors.sort(key=lambda e: sort_key(e, spec["sort"], rules))
        cols = auto_columns(errors, spec)
        rows = []
        for e in errors:
            row = []
            for _, f in cols:
                val = str(e.get(f, "")).strip()
                row.append(val if val else ("(blank)" if spec.get("keep_blank_columns") else ""))
            row.append(resolve_owner(e, spec, v["diagnosis"]))
            row.append(resolve_rule(e, rules, v["diagnosis"]))
            rows.append(row)
        headers = [h for h, _ in cols] + ["Owner", "Root Cause"]
        entity = v["meta"].get("entity", "")
        label = spec.get("title") or entity
        inner = spec.get("label", "")
        via = spec.get("via", "")
        title = "%d. %s %s log %s (%d record%s%s)%s" % (
            n, label, DASH, lid, len(errors), "" if len(errors) == 1 else "s",
            (" - " + inner) if inner else "",
            ("   |   " + via) if via else "")
        rep.table(title, headers, column_widths(headers, rows), rows, note=spec.get("note"))
        appendix_total += len(errors)
        per_log[lid] = (len(errors), v["meta"].get("error"))

    if cycle.get("ownership_key"):
        rep.note(cycle["ownership_key"], before=6)

    # ---- methodology, computed
    rep.rule()
    joins = []
    for lid, v in logs.items():
        m = v["meta"]
        if m.get("source_csv"):
            joins.append("%s rejections were enriched by joining %s on %s (%d/%d matched)"
                         % (m.get("entity", "").replace("_", " ").lower(), os.path.basename(m["source_csv"]),
                            " + ".join(m.get("join_keys") or []), m.get("matched") or 0, len(v["errors"])))
    meth = ("Environment: %s%s (refresh %s). Methodology: logs parsed and classified with the Fusion Log Diagnostician "
            "(signature catalog keyed on the error message). All %d logs were parsed from the fixed-width column layout "
            "declared by each log's own header rule, so values containing spaces and blank columns are read in their "
            "correct columns. Footer totals are authoritative; parsed counts reconcile to the footer in %s. "
            % (env, (", " + env_note) if env_note else "", rng, nruns,
               "every log" if not unreconciled else "%d of %d logs" % (nruns - len(unreconciled), nruns)))
    if joins:
        meth += "; ".join(j[0].upper() + j[1:] for j in joins) + "."
    rep.note(meth)
    if cycle.get("methodology_note"):
        rep.note(cycle["methodology_note"])

    # ---- audit
    problems = []
    for lid, (got, footer) in per_log.items():
        if footer is not None and got != footer and not logs[lid]["meta"].get("truncated"):
            problems.append("log %s: appendix %d vs footer %d" % (lid, got, footer))
    if appendix_total != total_records:
        problems.append("appendix total %d vs parsed total %d" % (appendix_total, total_records))
    if et_sum is not None and et_sum != total_records:
        problems.append("error-type table sums to %d but the batch is %d" % (et_sum, total_records))
    for lid in unreconciled:
        problems.append("log %s did not reconcile to its footer" % lid)

    print("Records: %d   Considered: %s   Load rate: %.2f%%   Runs: %d   Refresh %s"
          % (total_records, format(considered, ","), rate, nruns, rng))
    print("Appendix total: %d across %d tables" % (appendix_total, len(order)))
    if et_sum is not None:
        print("Error-type table: %d" % et_sum)
    if problems:
        print("\nAUDIT FAILED:")
        for p_ in problems:
            print("  - " + p_)
        if not force:
            print("\nNot saved. Fix the cycle file, or pass --force to save anyway.")
            return None
    else:
        print("Audit: OK - every log reconciles and all totals agree.")

    dest = os.path.expanduser(dest)
    os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
    doc.save(dest)
    print("SAVED: " + dest)
    return dest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cycle", required=True, help="cycle.json describing this cycle")
    ap.add_argument("--indir", required=True, help="dir holding one subdir per log id")
    ap.add_argument("--dest", default=None, help="output .docx (overrides cycle.json)")
    ap.add_argument("--force", action="store_true", help="save even if the audit fails")
    args = ap.parse_args()

    cycle = load_cycle(args.cycle)
    logs = load_logs(args.indir, cycle["logs"])
    dest = args.dest or cycle.get("dest")
    if not dest:
        dest = os.path.join("~", "Downloads", "SCP_Collection_Error_Analysis_%s_%s_FULL_DETAIL.docx"
                            % (cycle.get("environment_label", cycle.get("environment", "PROD")), cycle["date"]))
    out = build(cycle, logs, dest, force=args.force)
    sys.exit(0 if out else 1)


if __name__ == "__main__":
    main()
