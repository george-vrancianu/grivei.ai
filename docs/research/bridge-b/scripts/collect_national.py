"""Normalise national 2021-2027 lists of operations into norm/<PROG>.tsv.

None of the national lists carry a contractor column, so contractor fields stay empty.
Run: python -I normalise.py
"""
import csv, glob, os, re, json
import openpyxl

L = '/tmp/grivei.ai-bridge-b/lists'
OUT = '/tmp/grivei.ai-bridge-b/norm'
COLS = ['prog', 'list_date', 'smis', 'project_title', 'beneficiary_raw', 'ben_county',
        'ben_locality', 'project_total_value', 'contractor_raw', 'contractor_extra',
        'contract_value', 'source_file', 'source_ref', 'beneficiary_cui', 'contractor_cui']


def s(v):
    if v is None:
        return ''
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v).strip() if isinstance(v, str) else str(v)


def raw(v):
    # keep raw strings exactly, but tabs/newlines would break the TSV
    if v is None:
        return ''
    t = s(v) if not isinstance(v, str) else v
    return t.replace('\r\n', '\n').replace('\t', ' ').replace('\n', '\\n')


def num(v):
    if v is None or v == '':
        return ''
    if isinstance(v, (int, float)):
        return repr(round(float(v), 2)).rstrip('0').rstrip('.') if not float(v).is_integer() else str(int(v))
    t = str(v).strip().replace(' ', '')
    if re.fullmatch(r'[\d.]+,\d+', t):
        t = t.replace('.', '').replace(',', '.')
    try:
        return num(float(t))
    except ValueError:
        return ''


def digits(v):
    return re.sub(r'\D', '', s(v))


def smis_of(v):
    d = s(v)
    return d if re.fullmatch(r'\d{5,7}', d) else ''


def split_loc(v):
    t = s(v)
    if ',' in t:
        loc, county = t.rsplit(',', 1)
        return county.strip(), loc.strip()
    return '', t


# prog -> list of (path, source_file label, sheet or None, first data row (1-based), colmap, list_date)
# colmap keys: smis, title, ben, cui, county, locality, loc_split, total
CFG = {
    'PEO': [(f'{L}/PEO/peo_20261031.xlsx', 'peo_20261031.xlsx', None, 8,
             dict(smis=6, title=7, cui=8, ben=9, county=15, total=22), '2026-10-31')],
    'PIDS': [(f'{L}/PIDS/pids_20261031.xlsx', 'pids_20261031.xlsx', None, 9,
              dict(smis=6, title=7, cui=8, ben=9, county=15, total=32), '2026-10-31')],
    'PS': [(f'{L}/PS/ps_20260831.xlsx', 'ps_20260831.xlsx', None, 6,
            dict(smis=6, title=7, cui=8, ben=9, county=16, locality=17, total=24), '2026-08-31')],
    'PAT': [(f'{L}/PAT/pat_20260331.xlsx', 'pat_20260331.xlsx', None, 10,
             dict(smis=2, title=3, ben=4, total=20), '2026-03-31')],
    'PT': [(f'{L}/PT/pt_20261105.xlsx', 'pt_20261105.xlsx', 'proiecte-depuse', 2,
            dict(smis=5, title=4, ben=7, total=8), '2026-11-05')],
}
for prog, pat, date in [('PDD', 'PDD/x/*.xlsx', '2026-06-30'), ('PTJ', 'PTJ/x/*.xlsx', '2026-06-30')]:
    f = glob.glob(f'{L}/{pat}')[0]
    arc = os.path.basename(glob.glob(f'{L}/{prog}/*.zip')[0])
    sheet = 'IUNIE 2026' if prog == 'PDD' else 'contractate martie 2026'
    CFG[prog] = [(f, f'{arc}!{os.path.basename(f)}', sheet, 6,
                  dict(smis=6, title=7, ben=8, loc_split=16, total=22), date)]
CFG['POCIDIF'] = []
for f in sorted(glob.glob(f'{L}/POCIDIF/x/*.xlsx')):
    CFG['POCIDIF'].append((f, f'pocidif_20260915.7z!{os.path.basename(f)}', None, 1,
                           dict(smis=3, title=4, ben=5, county=7, total=15), '2026-09-15'))

stats = {}
for prog, parts in CFG.items():
    out_rows = []
    for path, label, sheet, first, c, date in parts:
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        ws = wb[sheet] if sheet else wb.worksheets[0]
        for i, r in enumerate(ws.iter_rows(min_row=first, values_only=True), start=first):
            r = list(r) + [None] * 40
            smis = smis_of(r[c['smis']])
            if not smis:
                continue
            county, loc = '', ''
            if 'loc_split' in c:
                county, loc = split_loc(r[c['loc_split']])
            else:
                county = raw(r[c['county']]) if 'county' in c else ''
                loc = raw(r[c['locality']]) if 'locality' in c else ''
            out_rows.append([prog, date, smis, raw(r[c['title']]), raw(r[c['ben']]), county, loc,
                             num(r[c['total']]), '', '', '', label, f'{ws.title}!{i}',
                             digits(r[c['cui']]) if 'cui' in c else '', ''])
    with open(f'{OUT}/{prog}.tsv', 'w', newline='', encoding='utf-8') as fh:
        # no quoting: raw strings are kept verbatim (tabs/newlines already escaped)
        for row in [COLS] + out_rows:
            assert all('\t' not in x and '\n' not in x for x in row)
            fh.write('\t'.join(row) + '\n')
    stats[prog] = dict(rows=len(out_rows), ops=len({r[2] for r in out_rows}),
                       ben_cui=sum(1 for r in out_rows if r[13]),
                       no_total=sum(1 for r in out_rows if not r[7]))
print(json.dumps(stats, indent=1))
