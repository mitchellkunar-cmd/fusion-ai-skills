#!/usr/bin/env python3
"""
Build a Word write-up from errors.json + meta.json (produced by
parse_collection_log.py).

Usage:
  python build_report_docx.py --outdir . --dest "C:\\path\\Report.docx"
"""
import argparse
import json
import os
from collections import defaultdict, Counter
from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

NAVY = RGBColor(0x1F, 0x38, 0x64)
GREY = RGBColor(0x55, 0x55, 0x55)
RED = RGBColor(0xB0, 0x00, 0x00)
CENTER = WD_ALIGN_PARAGRAPH.CENTER


def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear")
    sh.set(qn("w:fill"), hexcolor)
    tcPr.append(sh)


def setcell(cell, text, bold=False, color=None, size=9, align=None):
    cell.text = ""
    p = cell.paragraphs[0]
    if align:
        p.alignment = align
    r = p.add_run("" if text is None else str(text))
    r.bold = bold
    r.font.size = Pt(size)
    if color:
        r.font.color.rgb = color


def hdrrow(row):
    for c in row.cells:
        shade(c, "1F3864")
        for p in c.paragraphs:
            for r in p.runs:
                r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                r.bold = True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", default=".")
    ap.add_argument("--dest", required=True)
    args = ap.parse_args()
    errors = json.load(open(os.path.join(args.outdir, "errors.json")))
    meta = json.load(open(os.path.join(args.outdir, "meta.json")))
    enr = meta.get("has_enrichment")

    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = "Calibri"
    st.font.size = Pt(10.5)

    t = doc.add_paragraph()
    r = t.add_run(f"{meta.get('entity','Collection')} Collection — Error Analysis")
    r.bold = True
    r.font.size = Pt(20)
    r.font.color.rgb = NAVY
    sub = doc.add_paragraph()
    r = sub.add_run("Supply Chain Planning · Load Planning Data · Entity: " + str(meta.get("entity")))
    r.font.size = Pt(11)
    r.font.color.rgb = GREY
    m = doc.add_paragraph()
    stats = (f"Refresh {meta.get('refresh')}   ·   Considered: {meta.get('considered')}   ·   "
             f"Valid: {meta.get('valid')}   ·   Rejected: {meta.get('error')}   ·   Deleted: {meta.get('deleted')}")
    if meta.get("truncated"):
        stats += "\nNote: log truncated at 1000 lines — detail below is a sample; totals are from the process footer."
    r = m.add_run(stats)
    r.font.size = Pt(9.5)
    r.font.color.rgb = GREY

    doc.add_heading("What this report covers", level=1)
    doc.add_paragraph(
        f"The planning collection loaded {meta.get('entity')} records. Of {meta.get('considered')} considered, "
        f"{meta.get('valid')} loaded and {meta.get('error')} were rejected. This report lists the rejected "
        "records, explains why each failed, and identifies the specific organization where the item is not set up.")
    if enr:
        p = doc.add_paragraph()
        r = p.add_run("Important: the org shown in the raw log is always the RECEIVING org. ")
        r.bold = True
        p.add_run("Many errors are actually about the SOURCE (shipping) org, which the log never displays. "
                  "This report resolves each error to its true culprit org using the source data file.")

    if enr:
        srcN = sum(1 for e in errors if e.get("missing_in") == "Source org")
        recvN = sum(1 for e in errors if e.get("missing_in") == "Receiving org")
        doc.add_heading("The two error types", level=1)
        doc.add_heading(f"Type 1 — Item not valid in the SOURCE org  ({srcN} errors)", level=2)
        p = doc.add_paragraph()
        r = p.add_run("Log message: ")
        r.bold = True
        r = p.add_run("“…ITEM_NAME and FROM_ORGANIZATION_CODE is invalid.”")
        r.italic = True
        doc.add_paragraph("The item is not a valid, collected, planning-enabled item in the org the material ships "
                          "FROM. Fix at the SOURCE org.")
        doc.add_heading(f"Type 2 — Item not valid in the RECEIVING org  ({recvN} errors)", level=2)
        p = doc.add_paragraph()
        r = p.add_run("Log message: ")
        r.bold = True
        r = p.add_run("“…ITEM_NAME and ORGANIZATION_CODE is invalid.”")
        r.italic = True
        doc.add_paragraph("The item is not a valid, collected, planning-enabled item in the org the material is "
                          "transferred TO. Fix at the RECEIVING org.")
        p = doc.add_paragraph()
        r = p.add_run("Common root causes: ")
        r.bold = True
        p.add_run("(1) item not assigned to that org in Product Information Management; (2) assigned but not "
                  "planning-enabled; (3) org not in the collection scope. A large, stable cluster on one org points to a scope gap.")

    # Summary table
    doc.add_heading("Summary — where the fixes are needed", level=1)
    if enr:
        by = defaultdict(lambda: {"Source org": 0, "Receiving org": 0})
        for e in errors:
            by[e["culprit_org"]][e["missing_in"]] += 1
        rows = sorted(((o, d["Source org"], d["Receiving org"], d["Source org"] + d["Receiving org"])
                       for o, d in by.items()), key=lambda z: -z[3])
        tb = doc.add_table(rows=1, cols=4)
        tb.style = "Light Grid Accent 1"
        for j, h in enumerate(["Org (item not set up here)", "As Source org", "As Receiving org", "Total errors"]):
            setcell(tb.rows[0].cells[j], h)
        hdrrow(tb.rows[0])
        for org, s, rc, tot in rows:
            c = tb.add_row().cells
            setcell(c[0], org, bold=(tot >= 5))
            setcell(c[1], s or "", align=CENTER)
            setcell(c[2], rc or "", align=CENTER)
            setcell(c[3], tot, bold=(tot >= 5), color=(RED if tot >= 5 else None), align=CENTER)
        for w, col in zip((2.4, 1.5, 1.6, 1.3), tb.columns):
            for cell in col.cells:
                cell.width = Inches(w)
    else:
        pc = meta.get("primary_column") or "Key"
        by = Counter(e.get(pc, "?") for e in errors)
        tb = doc.add_table(rows=1, cols=2)
        tb.style = "Light Grid Accent 1"
        setcell(tb.rows[0].cells[0], pc)
        setcell(tb.rows[0].cells[1], "Errors")
        hdrrow(tb.rows[0])
        for org, c in by.most_common():
            cells = tb.add_row().cells
            setcell(cells[0], org)
            setcell(cells[1], c, align=CENTER)

    # Detail table
    doc.add_heading(f"Full error detail — {len(errors)} rejected records", level=1)
    if enr:
        cols = ["#", "Order Number", "Line", "Item Name", "Source Org (from)", "Receiving Org (to)",
                "Attribute Flagged", "Item Not Set Up In"]
        tb = doc.add_table(rows=1, cols=len(cols))
        tb.style = "Light Grid Accent 1"
        for i, cn in enumerate(cols):
            setcell(tb.rows[0].cells[i], cn, size=8)
        hdrrow(tb.rows[0])
        for i, e in enumerate(errors, 1):
            c = tb.add_row().cells
            setcell(c[0], i, size=8, align=CENTER)
            setcell(c[1], e.get("ORDER_NUMBER"), size=8)
            setcell(c[2], e.get("TO_LINE_NUMBER"), size=8, align=CENTER)
            setcell(c[3], e.get("item"), size=8)
            setcell(c[4], e.get("from_org"), size=8, align=CENTER, bold=(e["missing_in"] == "Source org"))
            setcell(c[5], e.get("recv_org"), size=8, align=CENTER, bold=(e["missing_in"] == "Receiving org"))
            setcell(c[6], "FROM_ORGANIZATION_CODE" if e["variant"].startswith("FROM") else "ORGANIZATION_CODE", size=7.5)
            lbl = ("Source" if e["missing_in"] == "Source org" else "Receiving") + " org " + str(e["culprit_org"])
            setcell(c[7], lbl, size=8, bold=True, color=RED)
        for w, col in zip([0.35, 1.15, 0.4, 1.5, 0.95, 0.95, 1.75, 1.2], tb.columns):
            for cell in col.cells:
                cell.width = Inches(w)
    else:
        kc = meta.get("key_columns") or []
        cols = ["#"] + kc + ["Message"]
        tb = doc.add_table(rows=1, cols=len(cols))
        tb.style = "Light Grid Accent 1"
        for i, cn in enumerate(cols):
            setcell(tb.rows[0].cells[i], cn, size=8)
        hdrrow(tb.rows[0])
        for i, e in enumerate(errors, 1):
            c = tb.add_row().cells
            setcell(c[0], i, size=8, align=CENTER)
            for j, k in enumerate(kc, 1):
                setcell(c[j], e.get(k, ""), size=8)
            setcell(c[len(kc) + 1], e.get("message", ""), size=8)

    doc.add_heading("How to fix", level=1)
    steps = [
        ("Work the summary top-down.", "Start with the biggest clusters — those give the most relief per fix."),
        ("Set up / enable each item in the flagged org.", "Confirm the item is assigned to that organization in Product Information Management and enabled for planning."),
        ("Check collection scope.", "Confirm each flagged org is in the Collect Planning Data scope and that the Items and Organizations entities are collected for it."),
        ("Re-run collection in order.", "Targeted collection of Organizations and Items first, then this entity (or a net-change run). Rejections clear as gaps close."),
    ]
    for title, body in steps:
        p = doc.add_paragraph(style="List Number")
        r = p.add_run(title + "  ")
        r.bold = True
        p.add_run(body)

    os.makedirs(os.path.dirname(args.dest) or ".", exist_ok=True)
    doc.save(args.dest)
    print("Saved:", args.dest, "| detail rows:", len(errors))


if __name__ == "__main__":
    main()
