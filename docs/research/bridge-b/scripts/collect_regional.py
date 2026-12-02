"""Normalise regional PR 2021-2027 lists of operations into norm/<PROG>.tsv.

Run: python -I normalize.py
"""
import csv
import glob
import html
import json
import os
import re
from html.parser import HTMLParser

from python_calamine import CalamineWorkbook

BASE = "/tmp/grivei.ai-bridge-b"
LISTS = f"{BASE}/lists"
NORM = f"{BASE}/norm"
COLS = ["prog", "list_date", "smis", "project_title", "beneficiary_raw", "ben_county",
        "ben_locality", "project_total_value", "contractor_raw", "contractor_extra",
        "contract_value", "source_file", "source_ref", "beneficiary_cui", "contractor_cui"]

# Cells that mean "no contractor yet"; written as empty contractor_raw.
PLACEHOLDER = re.compile(r"^\s*(n/?a|na|-+|—|0|nu este cazul|nu e cazul|nu|in curs.*|în curs.*|nespecificat)\s*\.?\s*$", re.I)
CUI_RE = re.compile(r"\b(?:CUI|CIF|C\.U\.I\.|C\.I\.F\.|cod fiscal)\s*[:.]?\s*(?:RO)?\s*(\d{2,10})", re.I)

STATS = {}


def s(v):
    if v is None:
        return ""
    if isinstance(v, float):
        if v.is_integer():
            return str(int(v))
        return repr(v)
    return str(v)


def num(v):
    """Plain number string; accepts floats or RO/EN formatted strings."""
    if v is None or v == "":
        return ""
    if isinstance(v, (int, float)):
        return s(float(v)) if isinstance(v, float) else str(v)
    t = str(v).strip().replace(" ", "").replace(" ", "")
    if not t:
        return ""
    if re.fullmatch(r"-?\d{1,3}(\.\d{3})+(,\d+)?", t):
        t = t.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"-?\d{1,3}(,\d{3})+(\.\d+)?", t):
        t = t.replace(",", "")
    elif re.fullmatch(r"-?\d+,\d+", t):
        t = t.replace(",", ".")
    try:
        f = float(t)
        return s(f)
    except ValueError:
        return str(v).strip()


def smis_of(v):
    t = s(v).strip()
    m = re.fullmatch(r"(\d{5,7})(\.0)?", t)
    return m.group(1) if m else ""


def clean_contractor(v):
    t = s(v)
    if PLACEHOLDER.match(t) or not t.strip():
        return "", t.strip()
    return t, ""


def cuis(text):
    found = CUI_RE.findall(text or "")
    return ";".join(dict.fromkeys(found))


def write(prog, rows):
    os.makedirs(NORM, exist_ok=True)
    path = f"{NORM}/{prog}.tsv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_MINIMAL)
        w.writerow(COLS)
        for r in rows:
            r = dict(r)
            r.setdefault("prog", prog)
            for k in ("contractor_raw", "contractor_extra"):
                r.setdefault(k, "")
            r.setdefault("contractor_cui", cuis(r.get("contractor_raw", "") + " " + r.get("contractor_extra", "")))
            w.writerow([s(r.get(c, "")) for c in COLS])
    ops = len({r.get("smis") or r.get("source_ref") for r in rows})
    ne = sum(1 for r in rows if r.get("contractor_raw", "").strip())
    STATS[prog] = dict(operations=ops, rows=len(rows), nonempty=ne,
                       ben_cui=sum(1 for r in rows if r.get("beneficiary_cui")),
                       con_cui=sum(1 for r in rows if r.get("contractor_cui")))
    print(prog, STATS[prog])


def sheet_rows(path, sheet=None):
    wb = CalamineWorkbook.from_path(path)
    name = sheet or wb.sheet_names[0]
    return name, wb.get_sheet_by_name(name).to_python()


def find_header(rows, must):
    for i, r in enumerate(rows[:20]):
        cells = [s(c).strip().lower() for c in r]
        if any(must in c for c in cells):
            return i
    raise ValueError("header not found: " + must)


def col(header, *needles):
    h = [re.sub(r"\s+", " ", s(c)).strip().lower() for c in header]
    for n in needles:
        for i, c in enumerate(h):
            if n in c:
                return i
    raise KeyError(needles)


# ---------------- PR-SVO ----------------
def svo():
    path = f"{LISTS}/PR-SVO/situatie-analitica-2026-11-09.xlsx"
    name, rows = sheet_rows(path)
    hi = find_header(rows, "cod smis")
    H = rows[hi]
    c = dict(smis=col(H, "cod smis"), ben=col(H, "beneficiar"), title=col(H, "titlu proiect"),
             loc=col(H, "localitate"), county=col(H, "judet"), tot=col(H, "valoare totala"),
             con=col(H, "denumire contractant"), addr=col(H, "localizare"))
    out = []
    for i in range(hi + 1, len(rows)):
        r = rows[i]
        sm = smis_of(r[c["smis"]])
        if not sm:
            continue
        con, ph = clean_contractor(r[c["con"]])
        out.append(dict(list_date="2026-11-09", smis=sm, project_title=s(r[c["title"]]),
                        beneficiary_raw=s(r[c["ben"]]), ben_county=s(r[c["county"]]),
                        ben_locality=s(r[c["loc"]]), project_total_value=num(r[c["tot"]]),
                        contractor_raw=con, contractor_extra="", contract_value="",
                        source_file=os.path.basename(path), source_ref=f"{name}!{i + 1}"))
    write("PR-SVO", out)


# ---------------- PR-NE ----------------
class TableParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows, self.row, self.cell, self.in_cell = [], None, [], False

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.row = []
        elif tag in ("td", "th") and self.row is not None:
            self.in_cell, self.cell = True, []
        elif tag == "br" and self.in_cell:
            self.cell.append("\n")

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.row is not None and self.in_cell:
            self.row.append("".join(self.cell).strip())
            self.in_cell = False
        elif tag == "tr" and self.row is not None:
            self.rows.append(self.row)
            self.row = None

    def handle_data(self, data):
        if self.in_cell:
            self.cell.append(data)


def ne():
    path = f"{LISTS}/PR-NE/export_custom_projects_2026-12-02.html"
    d = json.load(open(path, encoding="utf-8"))
    p = TableParser()
    p.feed(d["html"])
    hi = next(i for i, r in enumerate(p.rows) if "Cod SMIS" in r)
    H = p.rows[hi]
    c = dict(smis=col(H, "cod smis"), ben=col(H, "beneficiar"), title=col(H, "titlul proiect"),
             loc=col(H, "localitate"), county=col(H, "jude"), tot=col(H, "valoare total"),
             con=col(H, "contractant"))
    out = []
    for i, r in enumerate(p.rows[hi + 1:], start=hi + 2):
        if len(r) < len(H):
            continue
        sm = smis_of(r[c["smis"]])
        if not sm:
            continue
        con, ph = clean_contractor(r[c["con"]])
        out.append(dict(list_date="2026-12-02", smis=sm, project_title=r[c["title"]],
                        beneficiary_raw=r[c["ben"]], ben_county=r[c["county"]],
                        ben_locality=r[c["loc"]], project_total_value=num(r[c["tot"]]),
                        contractor_raw=con, source_file=os.path.basename(path),
                        source_ref=f"tr{i}"))
    write("PR-NE", out)


# ---------------- PR-SE ----------------
def se():
    files = sorted(glob.glob(f"{LISTS}/PR-SE/*.xlsx"))
    files = [f for f in files if not f.endswith("_copy.xlsx")]
    # current call lists first, then the 2024 phased-projects list
    files.sort(key=lambda f: ("etapizate" in f, f))
    out, seen = [], set()
    for path in files:
        try:
            name, rows = sheet_rows(path)
        except Exception as e:  # broken download (HTML instead of xlsx)
            print("SKIP", path, e)
            continue
        hi = find_header(rows, "smis")
        H = rows[hi]
        c = dict(smis=col(H, "cod smis", "smis"), ben=col(H, "beneficiar"),
                 title=col(H, "titlu proiect", "denumirea operat", "titlu"),
                 tot=col(H, "total valoare", "valoare total"), loc=col(H, "localizare"))
        date = re.search(r"(\d{2})\.(\d{2})\.(\d{4})", os.path.basename(path))
        ld = f"{date.group(3)}-{date.group(2)}-{date.group(1)}" if date else ""
        for i in range(hi + 1, len(rows)):
            r = rows[i]
            sm = smis_of(r[c["smis"]])
            if not sm or sm in seen:
                continue
            seen.add(sm)
            loc = s(r[c["loc"]])
            m = re.search(r"Jude[țţt]ul\s+([^,]+)", loc)
            out.append(dict(list_date=ld, smis=sm, project_title=s(r[c["title"]]),
                            beneficiary_raw=s(r[c["ben"]]),
                            ben_county=m.group(1).strip() if m else "",
                            ben_locality="", project_total_value=num(r[c["tot"]]),
                            source_file=os.path.basename(path), source_ref=f"{name}!{i + 1}"))
    write("PR-SE", out)


# ---------------- PR-SM ----------------
def sm():
    path = f"{LISTS}/PR-SM/contracte-semnate-export_2026-12-02.xlsx"
    name, rows = sheet_rows(path)
    H = rows[0]
    c = dict(smis=col(H, "cod smis"), ben=col(H, "beneficiar"), title=col(H, "titlu opera"),
             tot=col(H, "costul total"), county=col(H, "județ"), loc=col(H, "uat"),
             con=col(H, "contractan"))
    out = []
    for i in range(1, len(rows)):
        r = rows[i]
        smis = smis_of(r[c["smis"]])
        if not smis:
            continue
        con, ph = clean_contractor(r[c["con"]])
        out.append(dict(list_date="2026-12-02", smis=smis, project_title=s(r[c["title"]]),
                        beneficiary_raw=s(r[c["ben"]]), ben_county=s(r[c["county"]]),
                        ben_locality=s(r[c["loc"]]), project_total_value=num(r[c["tot"]]),
                        contractor_raw=con, source_file=os.path.basename(path),
                        source_ref=f"{name}!{i + 1}"))
    write("PR-SM", out)


# ---------------- PR-BI ----------------
def bi():
    path = f"{LISTS}/PR-BI/proiecte-export_2026-12-02.xlsx"
    name, rows = sheet_rows(path)
    H = rows[0]
    c = dict(smis=col(H, "cod smis"), ben=col(H, "beneficiar"), title=col(H, "titlul proiect"),
             tot=col(H, "valoarea total"), county=col(H, "județ", "judet"),
             loc=col(H, "indicatorul de localizare"), con=col(H, "contractant"))
    out = []
    for i in range(1, len(rows)):
        r = rows[i]
        smis = smis_of(r[c["smis"]])
        if not smis:
            continue
        con, ph = clean_contractor(r[c["con"]])
        out.append(dict(list_date="2026-11-09", smis=smis, project_title=s(r[c["title"]]),
                        beneficiary_raw=s(r[c["ben"]]), ben_county=s(r[c["county"]]),
                        ben_locality=s(r[c["loc"]]), project_total_value=num(r[c["tot"]]),
                        contractor_raw=con, source_file=os.path.basename(path),
                        source_ref=f"{name}!{i + 1}"))
    write("PR-BI", out)


if __name__ == "__main__":
    for fn in (svo, ne, se, sm, bi):
        fn()
    json.dump(STATS, open(f"{BASE}/collect-regional/stats.json", "w"), indent=1)
