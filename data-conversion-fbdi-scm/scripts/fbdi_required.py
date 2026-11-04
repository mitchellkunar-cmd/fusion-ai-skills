"""Extract REQUIRED columns from an Oracle FBDI XLSM template — the source of truth.

FBDI convention: every interface-table worksheet has a header row whose REQUIRED
column labels are prefixed with '*' (row 3 carries a "* Required" legend). This
reads those markers directly, so the required set is authoritative for the exact
template version you point it at — no guessing, no doc scraping.

Each header cell's comment usually carries the DB/API column name (UPPER_SNAKE),
which is emitted in [brackets] when found.

Usage:
    python fbdi_required.py <template.xlsm> [--comments]

To fetch a template first (browser UA required or Oracle returns 403):
    see download_templates.ps1 in this folder, or:
    Invoke-WebRequest -Uri https://www.oracle.com/webfolder/technetwork/docs/fbdi-26b/fbdi/xlsm/<File>.xlsm \
      -OutFile <File>.xlsm -UserAgent "Mozilla/5.0 ... Chrome/120 Safari/537.36"
(Replace fbdi-26b with the release you need; the XLSM filename matches the name in object-catalog.md.)
"""
import sys, re, openpyxl

def find_header_row(ws):
    best, best_score = None, 0
    for r in range(1, 12):
        strs = stars = 0
        for c in range(1, min(ws.max_column, 250) + 1):
            v = ws.cell(row=r, column=c).value
            if isinstance(v, str) and v.strip():
                if v.strip() == '* Required':
                    strs = -999; break
                strs += 1
                if v.strip().startswith('*'):
                    stars += 1
        score = strs + stars * 3
        if score > best_score:
            best_score, best = score, r
    return best

def main():
    path = sys.argv[1]
    show_comments = "--comments" in sys.argv
    wb_v = openpyxl.load_workbook(path, data_only=True)
    wb_c = openpyxl.load_workbook(path) if show_comments else None
    print(f"# {path.split(chr(92))[-1].split('/')[-1]}")
    for name in wb_v.sheetnames:
        if name.lower().startswith('instr'):
            continue
        ws = wb_v[name]; wsc = wb_c[name] if wb_c else None
        hr = find_header_row(ws)
        if not hr:
            print(f"\n## {name}: (no header row found)"); continue
        req, total = [], 0
        for c in range(1, min(ws.max_column, 250) + 1):
            v = ws.cell(row=hr, column=c).value
            if not (isinstance(v, str) and v.strip()):
                continue
            total += 1
            label = v.strip()
            if not label.startswith('*'):
                continue
            dbname = ""
            if wsc is not None:
                cm = wsc.cell(row=hr, column=c).comment
                if cm and cm.text:
                    for m in re.finditer(r'\b([A-Z][A-Z0-9]+(?:_[A-Z0-9]+)+)\b', cm.text):
                        cand = m.group(1)
                        if cand != name:            # skip the sheet/table name itself
                            dbname = cand; break
            req.append(label.lstrip('*').strip() + (f"  [{dbname}]" if dbname else ""))
        print(f"\n## {name}  (required {len(req)} / total {total})")
        print("REQUIRED:", "; ".join(req) if req else "(none marked)")

if __name__ == "__main__":
    main()
