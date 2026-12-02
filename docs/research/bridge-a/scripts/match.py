"""Apply the bridge-A protocol (ticket 362) to the extracted rows. Writes results.json, l1_links.tsv, l2_l3 summaries."""
import csv, glob, gzip, json, re, sys, unicodedata, collections, datetime, random, os
csv.field_size_limit(10**8)
W = '/tmp/grivei.ai-bridge-a'
VARIANT = os.environ.get('VARIANT', '')
SUF = ('-' + VARIANT) if VARIANT else ''
WIN0, WIN1 = '2021-01-01', '2026-09-30'
def norm(s): return ''.join(c for c in unicodedata.normalize('NFKD', s or '') if not unicodedata.combining(c)).lower()
def pdate(z):  # '2023-01-25T22:00:00Z' is local midnight of the 26th
    return (datetime.datetime.fromisoformat(z.replace('Z', '+00:00')) + datetime.timedelta(hours=3)).date().isoformat()
FLAG_YES = {'da', 'yes', 'true', '1', 'x', 'y'}
PNRR = re.compile(r'pnrr|p\.\s?n\.\s?r\.\s?r|planul?\s+national\s+de\s+redresare|mecanismul?\s+de\s+redresare')
PAIR = re.compile(r'(?<![a-z0-9])c\s?(\d{1,2})\s*[-_.,/:]?\s*(?:-\s*)?i\s?(\d{1,2})(?![0-9])')
COMP = re.compile(r'component(?:a|ei|ul|ta)?\s*(?:nr\.?\s*)?(?:c\s*)?(\d{1,2})(?![0-9])')
INV = re.compile(r'investiti(?:a|ei|e|ia)\s*(?:nr\.?\s*)?(?:i\s*)?(\d{1,2})(?![0-9])')
SMIS = re.compile(r'(?:my\s?)?smis[^0-9]{0,20}(\d{5,6})(?![0-9])')
# --- PNRR population
P = json.load(gzip.open(f'{W}/data/20261015-progres_tehnic_proiecte.json.gz'))
AUTH = {l.strip() for l in open(f'{W}/data/seap_authorities.txt')}
proj = []
for p in P:
    cui = re.sub(r'\D', '', str(p.get('cui') or ''))
    if cui not in AUTH: continue
    if not (WIN0 <= pdate(p['data_angajament']) <= WIN1): continue
    proj.append(dict(cui=cui, comp=(p['cod_componenta'] or '').upper().lstrip('C'), inv=(p['cod_masura'] or '').upper(), nr=str(p['nr_contract'] or ''),
                     start=pdate(p['data_inceput']), end=pdate(p['data_finalizare']), value=p['valoare_total'] or 0, title=p['titlu_contract'],
                     uat=p.get('tip_beneficiar') == 'UAT', name=p['denumire_beneficiar'], measure=f"{p['cod_componenta']}-{p['cod_masura']}{p.get('cod_submasura') or ''}"))
by_buyer = collections.defaultdict(list)
for i, p in enumerate(proj): by_buyer[p['cui']].append(i)
def nr_regex(nr):
    runs = re.findall(r'[a-z0-9]+', norm(nr))
    digits = sum(len(r) for r in runs if r.isdigit())
    if not runs or digits < 3: return None
    return re.compile(r'(?<![a-z0-9])' + r'[\s\-/._]*'.join(map(re.escape, runs)) + r'(?![a-z0-9])')
nr_rx = [nr_regex(p['nr']) for p in proj]
nr_count = collections.Counter((p['cui'], norm(p['nr'])) for p in proj)
# --- SEAP rows: pick one file per (kind, quarter): the one with the EU flag, else the latest
files = json.load(open(f'{W}/out/files.json'))
chosen = {}
for rel, info in files.items():
    if 'error' in info and info.get('error'): continue
    kind, unit, day = rel.split('/')[:3]
    key = (kind, unit); score = (info['has_flag'], day)
    if key not in chosen or score > chosen[key][0]: chosen[key] = (score, rel)
keep = {rel for _, rel in chosen.values()}
seen = set(); recs = []
for f in sorted(glob.glob(f'{W}/out/rows-*.tsv')):
    for r in csv.reader(open(f), delimiter='\t'):
        kind, unit, code, cn, acui, pub, aw, val, flag, fund, prog, title, desc, scui, sname, rel = r
        if rel not in keep: continue
        if not (WIN0 <= pub <= WIN1): continue
        k = (kind, code, cn, scui, val)
        if k in seen: continue
        seen.add(k)
        recs.append((kind, code, acui, pub, int(val) if val else 0, flag.strip().lower() in FLAG_YES, flag.strip() != '', norm(' '.join([title, prog, fund, desc])), title, prog, scui, sname, unit))
print('records of PNRR buyers in window', len(recs), file=sys.stderr)
CH = {'DA': 'direct', 'DAN': 'direct', 'CONTRACT': 'contract', 'AWARD_NOTICE': 'contract'}
# --- classify
links = []  # (level, rule, proj_idx, rec_idx)
cnt = collections.Counter()
for ri, (kind, code, acui, pub, val, flagged, has_col, text, *_rest) in enumerate(recs):
    cands = by_buyer.get(acui)
    if not cands: continue
    allc = cands
    if VARIANT == 'span': cands = [i for i in cands if proj[i]['start'] <= pub <= proj[i]['end']] or cands
    ch = CH[kind]
    pn = bool(PNRR.search(text))
    cnt[(ch, 'records')] += 1; cnt[(ch, 'flag_col')] += has_col; cnt[(ch, 'flagged')] += flagged; cnt[(ch, 'pnrr_text')] += pn
    cnt[(ch, 'pnrr_text_unflagged')] += pn and has_col and not flagged
    l1 = None
    # rule: financing-contract number cited (buyer is the beneficiary)
    hits = [i for i in cands if nr_rx[i] and nr_rx[i].search(text)]
    if len({norm(proj[i]['nr']) for i in hits}) == 1: l1 = ('contract_no', hits)
    elif pn:
        pairs = {(a, 'I' + b) for a, b in PAIR.findall(text)}
        comps, invs = set(COMP.findall(text)), {'I' + x for x in INV.findall(text)}
        if not pairs and comps and invs: pairs = {(c, i) for c in comps for i in invs}
        if pairs:
            m = [i for i in cands if (proj[i]['comp'], proj[i]['inv']) in pairs]
            if len(m) == 1: l1 = ('measure', m)
        elif comps:
            m = [i for i in cands if proj[i]['comp'] in comps]
            if len(m) == 1: l1 = ('component', m)
        elif len(cands) == 1: l1 = ('only_project', cands)
    if l1 and not pn and l1[0] == 'contract_no': cnt[(ch, 'contract_no_without_pnrr_word')] += 1
    if l1:
        rule, m = l1
        in_dates = [i for i in m if VARIANT == 'nodates' or proj[i]['start'] <= pub <= proj[i]['end']]
        if flagged and in_dates:
            for i in in_dates: links.append(('L1', rule, i, ri))
            cnt[(ch, 'L1_' + rule)] += 1
            continue
        cnt[(ch, 'L1_lost_' + ('flag' if not flagged else 'dates'))] += 1
        if not flagged and in_dates: links.append(('L1x', rule, in_dates[0], ri))  # would be L1 but for the flag (reported)
    span = [i for i in allc if proj[i]['start'] <= pub <= proj[i]['end']]
    if flagged and pn:
        for i in span: links.append(('L2', '', i, ri))
    elif not flagged:
        for i in span: links.append(('L3', '', i, ri))
# --- coverage
def share(sel, level_set, channel=None):
    idx = [i for i in range(len(proj)) if sel(proj[i])]
    tot_v = sum(proj[i]['value'] for i in idx); covered = set()
    for lv, _, i, ri in links:
        if lv in level_set and (channel is None or CH[recs[ri][0]] == channel): covered.add(i)
    cv = sum(proj[i]['value'] for i in idx if i in covered); cc = sum(1 for i in idx if i in covered)
    return dict(value_share=round(cv / tot_v, 4) if tot_v else None, project_share=round(cc / len(idx), 4) if idx else None, projects=len(idx), covered=cc, value_bn=round(tot_v / 1e9, 2))
res = {'population': dict(projects=len(proj), buyers=len(by_buyer), value_bn=round(sum(p['value'] for p in proj) / 1e9, 2), records=len(recs)), 'counts': {f'{a}:{b}': v for (a, b), v in sorted(cnt.items())}}
for name, sel in [('all', lambda p: True), ('uat', lambda p: p['uat']), ('non_uat', lambda p: not p['uat'])]:
    for lvname, lv in [('L1', {'L1'}), ('L1+L2', {'L1', 'L2'}), ('L1+L2+L3', {'L1', 'L2', 'L3'}), ('L1_if_unflagged_allowed', {'L1', 'L1x'})]:
        for chn in [None, 'contract', 'direct']:
            res[f'{name}|{lvname}|{chn or "both"}'] = share(sel, lv, chn)
# by measure
mv = collections.defaultdict(lambda: [0, 0, 0, 0]); cov = {i for lv, _, i, _ in links if lv == 'L1'}
for i, p in enumerate(proj):
    m = mv[p['measure'][:6].rstrip('abcdefghijklmnopqrstuvwxyz') if False else p['measure'].split('-')[0] + '-' + re.match(r'[A-Z]+\d+', p['measure'].split('-')[1] or 'X0').group(0) if re.match(r'[A-Z]+\d+', p['measure'].split('-')[1] or '') else p['measure']]
    m[0] += p['value']; m[1] += 1
    if i in cov: m[2] += p['value']; m[3] += 1
res['by_measure'] = {k: dict(value_bn=round(v[0] / 1e9, 2), projects=v[1], l1_value_share=round(v[2] / v[0], 3) if v[0] else None, l1_projects=v[3]) for k, v in sorted(mv.items(), key=lambda kv: -kv[1][0])}
# by year of contracting
yv = collections.defaultdict(lambda: [0, 0])
for i, p in enumerate(proj):
    y = p['start'][:4]; yv[y][0] += p['value']; yv[y][1] += p['value'] if i in cov else 0
res['by_start_year'] = {k: round(v[1] / v[0], 3) for k, v in sorted(yv.items())}
json.dump(res, open(f'{W}/results{SUF}.json', 'w'), indent=1)
with open(f'{W}/l1_links{SUF}.tsv', 'w') as fh:
    w = csv.writer(fh, delimiter='\t', lineterminator='\n')
    for lv, rule, i, ri in links:
        if lv != 'L1': continue
        r = recs[ri]; p = proj[i]
        w.writerow([CH[r[0]], rule, r[0], r[1], r[2], r[3], r[4] / 100, r[8][:400], r[9][:120], r[11][:80], p['nr'], p['measure'], p['start'], p['end'], p['name'][:80], p['title'][:300], len(by_buyer[p['cui']])])
with open(f'{W}/l1x_links{SUF}.tsv', 'w') as fh:
    w = csv.writer(fh, delimiter='\t', lineterminator='\n')
    for lv, rule, i, ri in links:
        if lv != 'L1x': continue
        r = recs[ri]; p = proj[i]
        w.writerow([CH[r[0]], rule, r[0], r[1], r[2], r[3], r[4] / 100, r[8][:400], p['nr'], p['measure'], p['title'][:300]])
# --- cohesion 2014-20: SMIS citations (any buyer), flag + dates
coh = {}
for r in csv.reader(open(f'{W}/data/cohesion.tsv'), delimiter='\t'):
    coh[r[1]] = dict(prog=r[0], title=r[2], ben=r[3], start=r[4], end=r[5], value=float(r[6] or 0), tip=r[9])
cc = collections.Counter(); ccov = set(); csamp = []
for ri, rec in enumerate(recs): pass  # recs only hold PNRR buyers; cohesion needs all buyers -> separate pass below
json.dump({'n_cohesion_projects': len(coh)}, open(f'{W}/cohesion_meta.json', 'w'))
print(json.dumps(res, indent=1)[:6000])
