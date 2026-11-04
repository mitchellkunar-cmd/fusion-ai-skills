#!/usr/bin/env python3
"""
Build a Redwood Classic-to-Redwood UI Gap Analysis Word document from a
structured JSON input, matching the template in references/document-template.md.

Usage:
    python build_gap_analysis_docx.py --input gap.json --dest "Gap_Analysis.docx"
    python build_gap_analysis_docx.py --sample gap_sample.json   # write a sample input to fill in

Requires: python-docx  (pip install python-docx)

The JSON schema (see --sample for a filled example):
{
  "title": "Oracle Redwood <Module> Gap Analysis",
  "subtitle": "Classic UI vs. Redwood Experience through Release 26A",
  "prepared_for": "<Partner> and <Client> Management",
  "scripts_analyzed": 94,
  "area_counts": "DP: 22 | SP: 43 | AD: 10 | S&OP: 19",
  "date_line": "February 2026 | Verified against Oracle Readiness 25A / 25B / 25C / 26A",
  "author": "<name>",
  "exec_summary_intro": "This analysis evaluates ...",
  "script_readiness": [ {"area","available","partial","not_available","na_external","total","ready_pct"} ],
  "screen_readiness": [ {"area","available","not_available","new","total","ready_pct"} ],
  "key_findings": ["...", ...],
  "screen_mapping": [ {"ui_area": "...", "rows": [ {"classic","redwood","status","since"} ]} ],
  "detailed":       [ {"area": "3.1 ...", "rows": [ {"id","name","classic","status","notes"} ]} ],
  "migration": {
     "immediate_actions": ["..."], "classic_only": ["..."],
     "limitations": ["..."], "verification_sources": ["..."]
  }
}
"""
import argparse, json, sys

try:
    from docx import Document
    from docx.shared import Pt, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
except ImportError:
    sys.exit("python-docx is required:  pip install python-docx")

# Light status shading (hex fill) — subtle, print-safe
STATUS_FILL = {
    "available":   "E8F3E8",  # pale green
    "new":         "E8F0FB",  # pale blue
    "partial":     "FCF3E0",  # pale amber
    "not available":"FBEAEA", # pale red
    "n/a - external":"EFEFEF", # grey
    "n/a external":"EFEFEF",
}

def shade_cell(cell, hexfill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), hexfill)
    tcPr.append(shd)

def status_key(v):
    return (v or "").strip().lower()

def add_table(doc, headers, rows, status_col=None):
    """rows: list of lists (cell strings). status_col: index to shade by status."""
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Light Grid Accent 1"
    hdr = t.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = str(h)
        for p in hdr[i].paragraphs:
            for r in p.runs: r.font.bold = True; r.font.size = Pt(9)
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = "" if val is None else str(val)
            for p in cells[i].paragraphs:
                for r in p.runs: r.font.size = Pt(9)
            if status_col is not None and i == status_col:
                fill = STATUS_FILL.get(status_key(val))
                if fill: shade_cell(cells[i], fill)
    doc.add_paragraph()
    return t

def bullets(doc, items):
    for it in items or []:
        doc.add_paragraph(str(it), style="List Bullet")

def build(data, dest):
    doc = Document()

    # --- Title block ---
    def centered(text, bold=False, size=None, color=None):
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(text)
        r.font.bold = bold
        if size: r.font.size = Pt(size)
        if color: r.font.color.rgb = RGBColor(*color)
        return p
    centered(data.get("title", "Oracle Redwood Gap Analysis"), bold=True, size=18, color=(0x8A,0x1C,0x1C))
    for line in [data.get("subtitle"), data.get("prepared_for"),
                 (f'{data["scripts_analyzed"]} Test Scripts Analyzed' if data.get("scripts_analyzed") else None),
                 data.get("area_counts"), data.get("date_line"),
                 (f'Author: {data["author"]}' if data.get("author") else None)]:
        if line: centered(line, size=11)
    doc.add_paragraph()

    # --- 1. Executive Summary ---
    doc.add_heading("1. Executive Summary", level=1)
    if data.get("exec_summary_intro"):
        doc.add_paragraph(data["exec_summary_intro"])

    if data.get("script_readiness"):
        doc.add_heading("Test Script Readiness (Gap Analysis)", level=2)
        rows = [[a.get("area"), a.get("available"), a.get("partial"), a.get("not_available"),
                 a.get("na_external"), a.get("total"), a.get("ready_pct")] for a in data["script_readiness"]]
        add_table(doc, ["Functional Area","Available","Partial","Not Available","N/A External","Total","Ready %"], rows)

    if data.get("screen_readiness"):
        doc.add_heading("Screen-Level Readiness (Classic to Redwood Mapping)", level=2)
        rows = [[a.get("area"), a.get("available"), a.get("not_available"),
                 a.get("new"), a.get("total"), a.get("ready_pct")] for a in data["screen_readiness"]]
        add_table(doc, ["UI Area","Available","Not Available","New","Total","Ready %"], rows)

    if data.get("key_findings"):
        doc.add_heading("Key Findings", level=2)
        bullets(doc, data["key_findings"])

    if data.get("legend", True):
        doc.add_heading("Status Legend", level=2)
        doc.add_paragraph("Gap Analysis (Test Scripts):")
        bullets(doc, [
            "Available — Test script can be executed in Redwood through the target release.",
            "Partial — Core steps available; some functions still require Classic.",
            "Not Available — Primary function requires Classic UI as of the target release.",
            "N/A - External — Operates outside this Oracle module (JDE, OIC, security, FBDI, etc.).",
        ])
        doc.add_paragraph("Screen Mapping:")
        bullets(doc, [
            "Available — Redwood equivalent exists.",
            "Not Available — Must continue using Classic UI.",
            "New — New capability in Redwood not present in Classic.",
        ])

    # --- 2. Screen-Level Mapping ---
    if data.get("screen_mapping"):
        doc.add_heading("2. Screen-Level Classic to Redwood Mapping", level=1)
        for area in data["screen_mapping"]:
            doc.add_heading(area.get("ui_area",""), level=2)
            rows = [[r.get("classic"), r.get("redwood"), r.get("status"), r.get("since")] for r in area.get("rows",[])]
            add_table(doc, ["Classic UI","Redwood Equivalent","Status","Since"], rows, status_col=2)

    # --- 3. Detailed Gap Analysis ---
    if data.get("detailed"):
        doc.add_heading("3. Detailed Gap Analysis", level=1)
        for area in data["detailed"]:
            doc.add_heading(area.get("area",""), level=2)
            rows = [[r.get("id"), r.get("name"), r.get("classic"), r.get("status"), r.get("notes")] for r in area.get("rows",[])]
            add_table(doc, ["Script ID","Test Script Name","Classic UI Screen/Area","Redwood Status","Notes"], rows, status_col=3)

    # --- 4. Migration Recommendations ---
    mig = data.get("migration") or {}
    if mig:
        doc.add_heading("4. Migration Recommendations", level=1)
        if mig.get("immediate_actions"):
            doc.add_heading("4.1 Immediate Actions", level=2); bullets(doc, mig["immediate_actions"])
        if mig.get("classic_only"):
            doc.add_heading("4.2 Confirmed Classic-Only Functions", level=2); bullets(doc, mig["classic_only"])
        if mig.get("limitations"):
            doc.add_heading("4.3 Known Redwood Limitations", level=2); bullets(doc, mig["limitations"])
        if mig.get("verification_sources"):
            doc.add_heading("4.4 Verification Sources", level=2); bullets(doc, mig["verification_sources"])

    doc.save(dest)
    print("Wrote", dest)

SAMPLE = {
    "title": "Oracle Redwood Procurement Gap Analysis",
    "subtitle": "Classic UI vs. Redwood Experience through Release 26C",
    "prepared_for": "<Partner> and <Client> Management",
    "scripts_analyzed": 3,
    "area_counts": "SSP: 1 | Sourcing: 1 | Supplier Qual: 1",
    "date_line": "July 2026 | Verified against Oracle Readiness 26A / 26B / 26C",
    "author": "<name>",
    "exec_summary_intro": "This analysis evaluates Procurement SIT scripts against the Redwood experience through 26C. Every classification is verified against the Oracle SCM/Procurement Redwood adoption tracker and per-release What's New.",
    "script_readiness": [
        {"area":"Self-Service Procurement","available":1,"partial":0,"not_available":0,"na_external":0,"total":1,"ready_pct":"100%"},
        {"area":"Sourcing","available":1,"partial":0,"not_available":0,"na_external":0,"total":1,"ready_pct":"100%"},
        {"area":"Supplier Qualification","available":1,"partial":0,"not_available":0,"na_external":0,"total":1,"ready_pct":"100%"}
    ],
    "screen_readiness": [
        {"area":"Requisitions","available":3,"not_available":0,"new":0,"total":3,"ready_pct":"100%"}
    ],
    "key_findings": [
        "Self-Service Procurement requisition flows have substantial Redwood coverage (part of the SSP adoption push) — verify exact pages against the 26C tracker.",
        "Sourcing adds a single-page Seller Negotiations workbench in 26C, replacing the Classic Overview/Lines/Bidders tabs.",
        "Supplier Qualification + Qualification Initiatives Redwood pages enabled in 26B."
    ],
    "screen_mapping": [
        {"ui_area":"Requisitions","rows":[
            {"classic":"Navigator > Purchasing > Purchase Requisitions","redwood":"Redwood Self-Service Procurement","status":"Available","since":"26B"}
        ]}
    ],
    "detailed": [
        {"area":"3.1 Sourcing","rows":[
            {"id":"SRC.01","name":"Create Negotiation","classic":"Negotiations > Create","status":"Available","notes":"Redwood Seller Negotiations single-page workbench (26C). Verify parity vs Classic bid controls."}
        ]}
    ],
    "migration": {
        "immediate_actions": ["Confirm target release and pull the SCM Redwood adoption spreadsheet for Procurement.","Identify Opt-In features expiring before the target release."],
        "classic_only": ["Verify each per the 26C tracker — do not assert without a source."],
        "limitations": ["A Redwood page may exist without full Classic parity — confirm actions/fields."],
        "verification_sources": [
            "Oracle Redwood adoption (SCM/Procurement): https://docs.oracle.com/en/cloud/saas/readiness/redwood-adoption/raoac/rw-scm.html",
            "Procurement What's New 26C: https://docs.oracle.com/en/cloud/saas/readiness/scm/26c/proc26c/",
            "Features with Opt-In Expiration: https://docs.oracle.com/en/cloud/saas/readiness/common/opt-in-features/index.html"
        ]
    }
}

def main():
    ap = argparse.ArgumentParser(description="Build a Redwood UI Gap Analysis .docx from JSON.")
    ap.add_argument("--input", help="Path to the gap-analysis JSON.")
    ap.add_argument("--dest", help="Output .docx path.")
    ap.add_argument("--sample", help="Write a sample JSON to this path and exit.")
    a = ap.parse_args()
    if a.sample:
        json.dump(SAMPLE, open(a.sample,"w",encoding="utf-8"), indent=2)
        print("Wrote sample", a.sample); return
    if not a.input or not a.dest:
        ap.error("--input and --dest are required (or use --sample to scaffold an input).")
    data = json.load(open(a.input, encoding="utf-8"))
    build(data, a.dest)

if __name__ == "__main__":
    main()
