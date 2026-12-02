"""Parse the 2014-20 'lista proiectelor contractate' files into cohesion.tsv: prog, smis, title, beneficiary, start, end, total_value, county, locality, tip."""
import openpyxl, glob, re, csv, unicodedata, datetime, sys
def n(s): return ''.join(c for c in unicodedata.normalize('NFKD', str(s or '')) if not unicodedata.combining(c)).lower().strip()
def d(v):
    if isinstance(v, datetime.datetime): return v.date().isoformat()
    m = re.search(r'(\d{1,2})[./](\d{1,2})[./](\d{4})', str(v or ''))
    return f'{m[3]}-{int(m[2]):02d}-{int(m[1]):02d}' if m else ''
out = csv.writer(open('/tmp/grivei.ai-bridge-a/data/cohesion.tsv', 'w'), delimiter='\t', lineterminator='\n')
for f in sorted(glob.glob('/tmp/grivei.ai-bridge-a/data/cohesion/*.xlsx')):
    prog = f.split('/')[-1].split('-')[0].upper()
    ws = openpyxl.load_workbook(f, read_only=True, data_only=True).worksheets[0]
    rows = list(ws.iter_rows(values_only=True))
    hi = next(i for i, r in enumerate(rows) if any('titlu proiect' in n(c) for c in r))
    h = [n(c) for c in rows[hi]]
    def col(*keys, last=False):
        idx = [i for i, c in enumerate(h) if any(k in c for k in keys)]
        return (idx[-1] if last else idx[0]) if idx else None
    c_smis = col('smis', last=True); c_t = col('titlu proiect'); c_b = col('beneficiar', 'nume beneficiar')
    c_s = col('data de incepere'); c_e = col('data de finalizare'); c_tot = col('total valoare proiect'); c_el = col('valoarea eligibila')
    c_j = col('judet'); c_l = col('localitate'); c_tip = col('tip beneficiar')
    k = 0
    for r in rows[hi + 1:]:
        sm = str(r[c_smis] or '').strip().split('.')[0]
        if not re.fullmatch(r'\d{4,6}', sm): continue
        if c_tot is not None: tot = r[c_tot]
        else:
            end = c_el + 6
            tot = sum(x for x in r[c_el:end] if isinstance(x, (int, float)))
        try: tot = float(tot)
        except Exception: tot = 0.0
        out.writerow([prog, sm, str(r[c_t] or '').replace('\n', ' ')[:500], str(r[c_b] or '').replace('\n', ' ')[:500], d(r[c_s]), d(r[c_e]), round(tot, 2),
                      r[c_j] if c_j is not None else '', r[c_l] if c_l is not None else '', r[c_tip] if c_tip is not None else ''])
        k += 1
    print(prog, k, file=sys.stderr)
