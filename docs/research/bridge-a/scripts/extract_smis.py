"""Extract SEAP bulk rows (with the EU-fund columns the loader drops) for buyers that are PNRR beneficiaries.
Run from watchdog/ with its venv. Output: out/rows-<n>.tsv per file, out/stats.tsv."""
import sys, glob, os, gzip, json, csv, re, pathlib, collections
sys.path.insert(0, '/home/giu/projects/grivei.ai/watchdog')
from pipeline.bulk.readers import read_file
from pipeline.bulk import headers, values
from pipeline.bulk.records import KINDS
from concurrent.futures import ProcessPoolExecutor
W = '/tmp/grivei.ai-bridge-a'
proj = json.load(gzip.open(f'{W}/data/20261015-progres_tehnic_proiecte.json.gz'))
PCUI = {re.sub(r'\D', '', str(p['cui'])) for p in proj if p.get('cui')}
FLAG = {'fonduri comunitare', 'finantare prin fonduri comunitare', 'cu fonduri europene', 'cu fonduri comunitare'}
FUND = {'fond european', 'denumire fond'}
PROG = {'denumire program', 'denumire program/ proiect', 'tipul de proiect/ program', 'tip de proiect/ program', 'name'}
DESC = {'descriere', 'tip finantare', 'modalitati finantare', 'modalitate finantare'}
def norm(h): return headers.norm_header(str(h))
def first(fields, *names):
    for n in names:
        if fields.get(n) is not None: return fields[n]
def job(args):
    i, path = args
    rel = path.split('/bulk/')[1]; kind, unit = rel.split('/')[0], rel.split('/')[1]
    spec = KINDS[kind]
    stats = collections.Counter(); out = []
    try:
        header, rows = read_file(pathlib.Path(path))
        columns, era = headers.resolve_era(spec.table, spec.label, unit, header)
    except Exception as e:
        return rel, None, repr(e)[:300]
    nh = [norm(h) for h in header]
    has_flag = any(h in FLAG for h in nh)
    try:
      with values.day_first(era.day_first):
        for number, cells in rows:
            if len(cells) != len(columns) or cells == header: continue
            f = {c: cell for c, cell in zip(columns, cells) if c}
            raw = {h: cell for h, cell in zip(nh, cells)}
            try:
                acui = values.to_tax_id(f.get('authority_cui'))[0]
            except Exception: continue
            if acui is None: continue
            acui = re.sub(r'\D', '', acui)
            try: pub = values.to_date(f.get('published_on'))
            except Exception: stats[('bad',)] += 1; continue
            year = pub.year if pub else 0
            flag = next((values.text(raw[h]) for h in nh if h in FLAG and raw.get(h) is not None), '')
            prog = ' '.join(values.text(raw[h]) for h in nh if h in PROG and raw.get(h) is not None).strip()
            fund = ' '.join(values.text(raw[h]) for h in nh if h in FUND and raw.get(h) is not None).strip()
            stats[(year, flag[:20].upper(), bool(prog))] += 1
            title = values.text(f.get('title')) if f.get('title') is not None else ''
            if 'smis' not in (title + prog + fund).lower() and 'smis' not in ' '.join(values.text(raw[h]) for h in nh if h in DESC and raw.get(h) is not None).lower(): continue
            title = values.text(f.get('title')) if f.get('title') is not None else ''
            desc = ' '.join(values.text(raw[h]) for h in nh if h in DESC and raw.get(h) is not None).strip()
            try: val = values.to_bani(f.get('value'))[0]
            except Exception: val = None
            code = values.text(f.get('code') or f.get('notice_code') or '')
            cn = values.text(f.get('contract_number')) if f.get('contract_number') is not None else ''
            try: aw = values.to_date(f.get('awarded_on')) if f.get('awarded_on') is not None else None
            except Exception: aw = None
            try: scui = values.to_tax_id(f.get('supplier_cui'))[0] or ''
            except Exception: scui = ''
            out.append([spec.label, unit, code, cn, acui, pub.isoformat() if pub else '', aw.isoformat() if aw else '',
                        '' if val is None else val, flag, fund, prog, title, desc, scui, values.text(f.get('supplier_name') or '')])
    finally:
        c = getattr(rows, 'close', None)
        if c: c()
    with open(f'{W}/out_smis/rows-{i:03d}.tsv', 'w') as fh:
        w = csv.writer(fh, delimiter='\t', lineterminator='\n')
        for r in out: w.writerow([str(x).replace('\t', ' ').replace('\n', ' ').replace('\r', ' ') for x in r] + [rel])
    return rel, {'has_flag': has_flag, 'rows': sum(stats.values()), 'kept': len(out), 'stats': [[*k, v] for k, v in stats.items()]}, None
if __name__ == '__main__':
    os.makedirs(f'{W}/out_smis', exist_ok=True)
    files = sorted(f for f in glob.glob(os.path.expanduser('~/grivei-data/raw/seap/bulk/*/*/*/*')) if not f.endswith('.json'))
    res = {}
    with ProcessPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 12) as ex:
        for rel, info, err in ex.map(job, list(enumerate(files))):
            res[rel] = info or {'error': err}
            print(rel, 'ERR ' + err if err else f"rows={info['rows']} kept={info['kept']} flag={info['has_flag']}", flush=True)
    json.dump(res, open(f'{W}/out_smis/files.json', 'w'), indent=1, default=str)
