"""Reported, not gating: 2014-20 projects with a SEAP Record citing their SMIS code (flagged, dated within the project)."""
import csv, glob, json, re, unicodedata, collections, sys
csv.field_size_limit(10**8)
W = '/tmp/grivei.ai-bridge-a'
def norm(s): return ''.join(c for c in unicodedata.normalize('NFKD', s or '') if not unicodedata.combining(c)).lower()
SMIS = re.compile(r'smis[^0-9]{0,25}(\d{5,6})(?![0-9])')
coh = {}
for r in csv.reader(open(f'{W}/data/cohesion.tsv'), delimiter='\t'):
    coh[r[1]] = dict(prog=r[0], title=r[2], ben=r[3], start=r[4] or '0000', end=r[5] or '9999', value=float(r[6] or 0), tip=norm(r[9]))
files = json.load(open(f'{W}/out_smis/files.json'))
chosen = {}
for rel, info in files.items():
    if info.get('error'): continue
    kind, unit, day = rel.split('/')[:3]
    if (kind, unit) not in chosen or (info['has_flag'], day) > chosen[(kind, unit)][0]: chosen[(kind, unit)] = ((info['has_flag'], day), rel)
keep = {rel for _, rel in chosen.values()}
CH = {'DA': 'direct', 'DAN': 'direct', 'CONTRACT': 'contract', 'AWARD_NOTICE': 'contract'}
seen = set(); c = collections.Counter(); cov = collections.defaultdict(set); sample = []
for f in sorted(glob.glob(f'{W}/out_smis/rows-*.tsv')):
    for r in csv.reader(open(f), delimiter='\t'):
        kind, unit, code, cn, acui, pub, aw, val, flag, fund, prog, title, desc, scui, sname, rel = r
        if rel not in keep or not ('2021-01-01' <= pub <= '2026-09-30'): continue
        k = (kind, code, cn, scui, val)
        if k in seen: continue
        seen.add(k)
        ch = CH[kind]; text = norm(' '.join([title, prog, fund, desc]))
        codes = {m for m in SMIS.findall(text)}
        c[(ch, 'smis_word')] += 1
        if not codes: continue
        c[(ch, 'smis_code')] += 1
        known = [s for s in codes if s in coh]
        if not known: c[(ch, 'code_unknown_2014_20')] += 1; continue
        flagged = flag.strip().lower() in {'da', 'yes', 'true', '1'}
        for s in known:
            p = coh[s]
            if flagged and p['start'] <= pub <= p['end']:
                cov[ch].add(s); c[(ch, 'L1')] += 1
                if len(sample) < 4000: sample.append([ch, kind, code, pub, int(val or 0) / 100, title[:300], s, p['prog'], p['ben'][:80], p['title'][:200]])
            else:
                c[(ch, 'lost_' + ('flag' if not flagged else 'dates'))] += 1
allcov = cov['direct'] | cov['contract']
def share(sel, s):
    idx = [k for k, p in coh.items() if sel(p)]; tv = sum(coh[k]['value'] for k in idx)
    return dict(projects=len(idx), value_bn=round(tv / 1e9, 2), covered=sum(k in s for k in idx), value_share=round(sum(coh[k]['value'] for k in idx if k in s) / tv, 4) if tv else None)
PUBLIC = re.compile(r'public|uat|administrati|autoritat|institut|unitat|universit|spital|scoal|liceu|primar|consiliu|judet|comuna|oras|municip|regie|companie nation|ministe|agenti')
res = {'counts': {f'{a}:{b}': v for (a, b), v in sorted(c.items())}}
for nm, sel in [('all', lambda p: True), ('public_by_tip', lambda p: bool(PUBLIC.search(p['tip'])))]:
    for chn, s in [('both', allcov), ('contract', cov['contract']), ('direct', cov['direct'])]:
        res[f'{nm}|{chn}'] = share(sel, s)
res['by_prog'] = {pg: share(lambda p, pg=pg: p['prog'] == pg, allcov) for pg in sorted({p['prog'] for p in coh.values()})}
json.dump(res, open(f'{W}/cohesion_results.json', 'w'), indent=1)
csv.writer(open(f'{W}/cohesion_links.tsv', 'w'), delimiter='\t', lineterminator='\n').writerows(sample)
print(json.dumps(res, indent=1))
