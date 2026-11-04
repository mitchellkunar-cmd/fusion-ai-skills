#!/usr/bin/env python3
"""
Build an Excel worklist from errors.json + meta.json (produced by
parse_collection_log.py).

Usage:
  python build_report_xlsx.py --outdir . --dest "C:\\path\\Report.xlsx"
"""
import argparse
import json
import os
from collections import defaultdict, Counter
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

NAVY = "1F3864"
LGREY = "F2F2F2"
REDF = "C00000"
AMBER = "FFF2CC"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", default=".")
    ap.add_argument("--dest", required=True)
    args = ap.parse_args()
    errors = json.load(open(os.path.join(args.outdir, "errors.json")))
    meta = json.load(open(os.path.join(args.outdir, "meta.json")))
    enr = meta.get("has_enrichment")

    hdr_font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
    hdr_fill = PatternFill("solid", fgColor=NAVY)
    bold = Font(name="Calibri", size=10, bold=True)
    red_bold = Font(name="Calibri", size=10, bold=True, color=REDF)
    normal = Font(name="Calibri", size=10)
    center = Alignment(horizontal="center", vertical="center")
    left = Alignment(horizontal="left", vertical="center")
    thin = Side(style="thin", color="D9D9D9")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Summary by Org"
    ws["A1"] = f"{meta.get('entity')} Collection — Error Summary"
    ws["A1"].font = Font(name="Calibri", size=14, bold=True, color=NAVY)
    ws["A2"] = (f"Refresh {meta.get('refresh')} · considered {meta.get('considered')} · "
                f"valid {meta.get('valid')} · rejected {meta.get('error')}"
                + (" · LOG TRUNCATED (sample)" if meta.get("truncated") else ""))
    ws["A2"].font = Font(name="Calibri", size=9, italic=True, color="555555")

    r0 = 4
    if enr:
        by = defaultdict(lambda: {"Source org": 0, "Receiving org": 0})
        for e in errors:
            by[e["culprit_org"]][e["missing_in"]] += 1
        rows = sorted(((o, d["Source org"], d["Receiving org"], d["Source org"] + d["Receiving org"])
                       for o, d in by.items()), key=lambda z: -z[3])
        heads = ["Org (item not set up here)", "Errors as Source org", "Errors as Receiving org", "Total errors"]
    else:
        pc = meta.get("primary_column") or "Key"
        cnt = Counter(e.get(pc, "?") for e in errors)
        rows = [(o, "", "", c) for o, c in cnt.most_common()]
        heads = [pc, "", "", "Errors"]

    for j, h in enumerate(heads, 1):
        c = ws.cell(row=r0, column=j, value=h)
        c.font = hdr_font
        c.fill = hdr_fill
        c.alignment = center if j > 1 else left
        c.border = border
    for i, (org, s, rc, tot) in enumerate(rows, 1):
        rr = r0 + i
        vals = [int(org) if str(org).isdigit() else org, s or None, rc or None, tot]
        for j, v in enumerate(vals, 1):
            c = ws.cell(row=rr, column=j, value=v)
            c.border = border
            c.alignment = center if j > 1 else left
            c.font = normal
        if isinstance(tot, int) and tot >= 5:
            ws.cell(row=rr, column=1).font = bold
            ws.cell(row=rr, column=4).font = red_bold
            for j in range(1, 5):
                ws.cell(row=rr, column=j).fill = PatternFill("solid", fgColor=AMBER)
    tr = r0 + len(rows) + 1
    ws.cell(row=tr, column=1, value="TOTAL").font = bold
    ws.cell(row=tr, column=4, value=sum(x[3] for x in rows)).font = bold
    for j, w in enumerate([28, 20, 22, 14], 1):
        ws.column_dimensions[get_column_letter(j)].width = w
    ws.freeze_panes = f"A{r0+1}"

    ws2 = wb.create_sheet("Error Detail")
    if enr:
        cols = ["#", "Order Number", "Line", "Item Name", "Source Org (from)", "Receiving Org (to)",
                "Error Type", "Attribute Flagged", "Item Not Set Up In", "Org to Fix", "Fixed? (Y/N)", "Notes"]
    else:
        kc = meta.get("key_columns") or []
        cols = ["#"] + kc + ["Error Code", "Message", "Fixed? (Y/N)", "Notes"]
    for j, h in enumerate(cols, 1):
        c = ws2.cell(row=1, column=j, value=h)
        c.font = hdr_font
        c.fill = hdr_fill
        c.alignment = center
        c.border = border

    for i, e in enumerate(errors, 1):
        rr = i + 1
        if enr:
            src = e["missing_in"] == "Source org"
            etype = "Item invalid in SOURCE org" if src else "Item invalid in RECEIVING org"
            attr = "FROM_ORGANIZATION_CODE" if e["variant"].startswith("FROM") else "ORGANIZATION_CODE"
            missing = ("Source" if src else "Receiving") + " org " + str(e["culprit_org"])
            fixorg = int(e["culprit_org"]) if str(e["culprit_org"]).isdigit() else e["culprit_org"]
            row = [i, e.get("ORDER_NUMBER"),
                   int(e["TO_LINE_NUMBER"]) if str(e.get("TO_LINE_NUMBER", "")).isdigit() else e.get("TO_LINE_NUMBER"),
                   str(e.get("item")),
                   int(e["from_org"]) if str(e.get("from_org", "")).isdigit() else e.get("from_org"),
                   int(e["recv_org"]) if str(e.get("recv_org", "")).isdigit() else e.get("recv_org"),
                   etype, attr, missing, fixorg, "", ""]
            item_col = 4
            red_cols = (9, 10)
        else:
            kc = meta.get("key_columns") or []
            row = [i] + [e.get(k, "") for k in kc] + [e.get("code", ""), e.get("message", ""), "", ""]
            item_col = None
            red_cols = ()
        for j, v in enumerate(row, 1):
            c = ws2.cell(row=rr, column=j, value=v)
            c.border = border
            c.font = normal
            c.alignment = center if (j == 1) else left
        if item_col:
            ws2.cell(row=rr, column=item_col).number_format = "@"
        for rcx in red_cols:
            ws2.cell(row=rr, column=rcx).font = red_bold
        if rr % 2 == 0:
            for j in range(1, len(cols) + 1):
                cell = ws2.cell(row=rr, column=j)
                if cell.fill.fgColor.rgb in (None, "00000000"):
                    cell.fill = PatternFill("solid", fgColor=LGREY)

    if enr:
        widths = [5, 15, 6, 20, 16, 17, 26, 24, 18, 12, 12, 24]
    else:
        widths = [5] + [16] * len(meta.get("key_columns") or []) + [12, 60, 12, 24]
    for j, w in enumerate(widths, 1):
        ws2.column_dimensions[get_column_letter(j)].width = w
    ws2.freeze_panes = "A2"
    ws2.auto_filter.ref = f"A1:{get_column_letter(len(cols))}{len(errors)+1}"

    os.makedirs(os.path.dirname(args.dest) or ".", exist_ok=True)
    wb.save(args.dest)
    print("Saved:", args.dest, "| detail rows:", len(errors))


if __name__ == "__main__":
    main()
