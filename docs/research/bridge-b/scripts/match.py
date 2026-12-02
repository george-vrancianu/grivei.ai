"""THROWAWAY (#364). Bridge B: match 2021-27 art. 49 contractor names to a CUI under ADR 0013.
Reads norm/*.tsv (collector output) and base/index.duckdb. Writes out/contractors.tsv, out/beneficiaries.tsv, out/summary.json.

Contractor keys (ADR 0013):
  cui_text    a CUI written in the cell / extra text, check digit valid and known to ONRC
  onrc_nc     name + seat county (form compared when the source writes one), unique across all ONRC registrations
  onrc_exact  exact name with legal form, only when the source gives no contractor county
  seap_*      the same two keys against SEAP spellings with ANAF-confirmed CUIs
  confirmed only if every route that finds candidates agrees on exactly one CUI
Person-shaped names never match; PFA/II/IF only when the form is written; foreign forms stay unattached.
"""
import sys, os, re, glob, json, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import duckdb, pandas as pd
from norm import norm, strip_form, county, locality, fold, FORMS

W = '/tmp/grivei.ai-bridge-b'
PERSON_FORMS = {'PF', 'PFA', 'II', 'IF', 'AF'}
FOREIGN = {'GMBH', 'LTD', 'LIMITED', 'SPA', 'SL', 'SAS', 'SARL', 'KFT', 'BV', 'AG', 'INC', 'LLC', 'SPZOO', 'ZOO', 'OOD', 'EOOD', 'DOO', 'AB', 'OY', 'NV', 'SRO', 'AS', 'APS', 'PLC', 'KG', 'SE', 'SPOLKA'}
ORGWORDS = {'ASOCIATIA', 'FUNDATIA', 'FEDERATIA', 'UNIUNEA', 'COOPERATIVA', 'COMPANIA', 'SOCIETATEA', 'UNIVERSITATEA', 'INSTITUTUL', 'INSTITUTIA',
            'PRIMARIA', 'COMUNA', 'ORASUL', 'MUNICIPIUL', 'JUDETUL', 'CONSILIUL', 'CENTRUL', 'AGENTIA', 'DIRECTIA', 'SPITALUL', 'SCOALA', 'LICEUL',
            'COLEGIUL', 'GRADINITA', 'CABINET', 'CABINETUL', 'BIROU', 'BIROUL', 'SOCIETATE', 'CAMERA', 'ORDINUL', 'COLEGIU', 'ACADEMIA', 'MINISTERUL',
            'AUTORITATEA', 'REGIA', 'SERVICIUL', 'INSPECTORATUL', 'OFICIUL', 'CASA', 'PAROHIA', 'MANASTIREA', 'GRUP', 'GROUP', 'CONSTRUCT', 'CONSULTING',
            'CONSULT', 'IMPEX', 'COM', 'PROD', 'TRADE', 'SERV', 'INVEST', 'MEDIA', 'DESIGN', 'PROIECT', 'SISTEM', 'SYSTEMS', 'TECH', 'EXPERT', 'ROMANIA'}
PUBLIC = re.compile(r'\b(COMUNA|ORASUL|ORAS|MUNICIPIUL|JUDETUL|PRIMARIA|CONSILIUL|UNITATEA ADMINISTRATIV|UAT|MINISTERUL|AGENTIA|AUTORITATEA|INSPECTORATUL|DIRECTIA|SPITALUL|SCOALA|LICEUL|COLEGIUL|GRADINITA|UNIVERSITATEA|INSTITUTUL NATIONAL|CENTRUL SCOLAR|CASA NATIONALA|COMPANIA NATIONALA|SERVICIUL PUBLIC)\b')
CUI_RX = re.compile(r'(?:C\.?U\.?I\.?|C\.?I\.?F\.?|COD FISCAL|COD UNIC DE INREGISTRARE)\s*[:.]?\s*(?:RO)?\s*(\d{2,10})|\bRO\s?(\d{4,10})\b')


def cui_ok(s):
    s = s.lstrip('0')
    if not s.isdigit() or not 2 <= len(s) <= 10: return False
    d = [int(x) for x in s.zfill(10)]
    k = [7, 5, 3, 2, 1, 7, 5, 3, 2]
    c = sum(a * b for a, b in zip(d[:9], k)) * 10 % 11 % 10
    return c == d[9]


ROLE = re.compile(r'\((?:LIDER|ASOCIAT|PARTENER|SUBCONTRACTANT|TERT SUSTINATOR)[^)]*\)|\b(?:LIDER(?: DE ASOCIERE)?|ASOCIAT(?: \d+)?|PARTENER|ASOCIEREA|ASOCIERE|IN ASOCIERE CU|IMPREUNA CU)\b\s*:?', re.I)
PERSONREP = re.compile(r'\bPRIN\b.*$', re.I)
NUMLEAD = re.compile(r'^\s*\(?\d{1,3}[.)]\s*')


def split_cell(raw):
    """Split a contractor cell into organisation names (joint ventures, lists)."""
    s = (raw or '').replace('\r', '\n')
    parts = re.split(r'\n|;|\|', s)
    out = []
    for p in parts:
        p = PERSONREP.sub('', p)
        p = ROLE.sub(' ', fold(p))
        p = NUMLEAD.sub('', p).strip(' ,-–')
        if not p or p.strip().upper() in {'CHINA','N/A','NA','-'}: continue
        # ' - ', ',', ' SI ' between two names that each carry a legal form
        sub = re.split(r'\s[-–]\s|,\s*(?=\S)|\sSI\s(?=.*\b(?:SRL|SA|S\.R\.L|S\.A)\b)', p)
        if len(sub) > 1 and sum(1 for x in sub if set(norm(x).split()) & ((FORMS - PERSON_FORMS) | FOREIGN)) >= 2:
            out += [x.strip(' ,-–') for x in sub if x.strip(' ,-–')]
        else:
            out.append(p)
    return out


def classify(n):
    toks = n.split()
    st = set(toks)
    if not toks: return 'empty'
    if st & FOREIGN and not st & FORMS: return 'foreign'
    if PUBLIC.search(n): return 'public'
    if st & PERSON_FORMS: return 'person_form'
    if st & FORMS or st & ORGWORDS: return 'org'
    if 2 <= len(toks) <= 4 and all(t.isalpha() for t in toks): return 'person_shaped'
    return 'org'


def main():
    c = duckdb.connect(f'{W}/base/index.duckdb', read_only=True)
    onrc = c.execute('SELECT cui, name, bare, form, county, person FROM onrc_k').fetchdf()
    seap = c.execute('SELECT cui, name, bare, county FROM seap_k').fetchdf()
    pub = c.execute('SELECT cui, name, county, loc FROM pub_k').fetchdf()
    onrc_cuis = set(onrc.cui)

    def idx(df, cols):
        d = collections.defaultdict(set)
        for row in df[cols + ['cui']].itertuples(index=False):
            d[tuple(row[:-1])].add(row[-1])
        return d
    nonp = onrc[~onrc.person]
    I = {
        'onrc_nc_form': idx(onrc, ['name', 'county']),
        'onrc_nc_bare': idx(nonp, ['bare', 'county']),
        'onrc_exact': idx(onrc, ['name']),
        'seap_nc_form': idx(seap, ['name', 'county']),
        'seap_nc_bare': idx(seap, ['bare', 'county']),
        'seap_exact': idx(seap, ['name']),
        'pub_nc': idx(pub, ['name', 'county']),
        'pub_ncl': idx(pub, ['name', 'county', 'loc']),
    }
    # SEAP authorities by name + county
    iso = dict(l.rstrip('\n').split('\t') for l in open(f'{W}/base/county.tsv'))
    auth = collections.defaultdict(set)
    for l in open(f'{W}/base/authorities.tsv', encoding='utf-8'):
        p = l.rstrip('\n').split('\t')
        if len(p) >= 3 and p[0].isdigit():
            auth[(norm(p[1]), county(iso.get(p[2], '')))].add(int(p[0]))
    print('indexes built', file=sys.stderr)

    counties = sorted({county(v) for v in iso.values()}, key=len, reverse=True)

    def county_in(text):
        t = ' ' + re.sub(r'[^A-Z ]', ' ', fold(text)) + ' '
        for cn in counties:
            if f' {cn} ' in t or f' JUD {cn} ' in t:
                return cn
        return ''

    def match_org(n, cty):
        """returns (status, cui, basis, ncand)"""
        toks = set(n.split())
        has_form = bool(toks & FORMS)
        found = {}
        if cty:
            if has_form:
                found['onrc'] = I['onrc_nc_form'].get((n, cty), set())
                found['seap'] = I['seap_nc_form'].get((n, cty), set())
            else:
                found['onrc'] = I['onrc_nc_bare'].get((strip_form(n), cty), set())
                found['seap'] = I['seap_nc_bare'].get((strip_form(n), cty), set())
            basis = 'name+county'
        elif has_form:
            found['onrc'] = I['onrc_exact'].get((n,), set())
            found['seap'] = I['seap_exact'].get((n,), set())
            basis = 'exact name+form'
        else:
            return 'no_key', None, 'no form, no county', 0
        allc = set().union(*found.values())
        if not allc: return 'none', None, basis, 0
        for k, v in found.items():
            if len(v) > 1: return 'ambiguous', None, f'{basis} ({k} >1)', len(allc)
        if len(allc) > 1: return 'ambiguous', None, f'{basis} (routes disagree)', len(allc)
        via = '+'.join(k for k, v in found.items() if v)
        return 'confirmed', next(iter(allc)), f'{basis} via {via}', 1

    def match_public(n, cty, loc):
        if not cty: return 'no_key', None, 'public, no county', 0
        cand = I['pub_ncl'].get((n, cty, loc), set()) if loc else set()
        if not cand: cand = I['pub_nc'].get((n, cty), set()) | auth.get((n, cty), set())
        if len(cand) == 1: return 'confirmed', next(iter(cand)), 'public name+county', 1
        return ('ambiguous' if cand else 'none'), None, 'public name+county', len(cand)

    frames = []
    for f in sorted(glob.glob(f'{W}/norm/*.tsv')):
        if 'manifest' in f: continue
        df = pd.read_csv(f, sep='\t', dtype=str, keep_default_na=False)
        frames.append(df)
    L = pd.concat(frames, ignore_index=True)
    L['project_total_value'] = pd.to_numeric(L.project_total_value.str.replace(',', '.', regex=False), errors='coerce')
    L['contract_value'] = pd.to_numeric(L.contract_value.str.replace(',', '.', regex=False), errors='coerce')
    print('list rows', len(L), file=sys.stderr)

    out = []
    for r in L.itertuples(index=False):
        raw = r.contractor_raw.strip()
        if not raw: continue
        extra = r.contractor_extra or ''
        cuis_txt = [a or b for a, b in CUI_RX.findall(fold(raw + ' ' + extra))]
        ccol = re.sub(r'\D', '', getattr(r, 'contractor_cui', '') or '')
        if ccol: cuis_txt = [ccol] + cuis_txt
        names = split_cell(raw)
        for nm in names:
            n = norm(nm)
            cls = classify(n)
            cty = county_in(extra) if extra else ''
            st, cui, basis, nc = 'none', None, '', 0
            given = [x for x in cuis_txt if cui_ok(x) and int(x) in onrc_cuis]
            if len(names) == 1 and len(set(given)) == 1:
                st, cui, basis, nc = 'confirmed', int(given[0]), 'cui in text', 1
            elif cls in ('person_shaped',):
                st, basis = 'person', 'person-shaped name'
            elif cls == 'foreign':
                st, basis = 'foreign', 'foreign form'
            elif cls == 'public':
                st, cui, basis, nc = match_public(n, cty, '')
            else:
                st, cui, basis, nc = match_org(n, cty)
            out.append((r.prog, r.smis, r.beneficiary_raw, r.ben_county, r.ben_locality, raw, nm, n, cls, cty, st, cui, basis, nc,
                        r.contract_value, len(names), r.source_ref))
    C = pd.DataFrame(out, columns=['prog', 'smis', 'beneficiary_raw', 'ben_county', 'ben_locality', 'cell', 'name_raw', 'name', 'cls', 'cty',
                                   'status', 'cui', 'basis', 'ncand', 'contract_value', 'n_in_cell', 'source_ref'])
    os.makedirs(f'{W}/out', exist_ok=True)
    C.to_csv(f'{W}/out/contractors.tsv', sep='\t', index=False)

    # beneficiaries: public by name+county(+loc), else org keys with the beneficiary county
    if 'contractor_cui' not in L: L['contractor_cui'] = ''
    if 'beneficiary_cui' not in L: L['beneficiary_cui'] = ''
    L['beneficiary_cui'] = L.beneficiary_cui.fillna('')
    B = L[['prog', 'smis', 'beneficiary_raw', 'ben_county', 'ben_locality', 'beneficiary_cui']].drop_duplicates()
    bo = []
    for r in B.itertuples(index=False):
        n = norm(r.beneficiary_raw); cty = county(r.ben_county) if r.ben_county else ''
        if len(cty) <= 2 and cty: cty = county(iso.get(cty, cty))
        cls = classify(n)
        bc = re.sub(r'\D', '', r.beneficiary_cui or '').lstrip('0')
        if bc and cui_ok(bc):
            st, cui, basis, nc = 'confirmed', int(bc), 'cui given', 1
        elif cls == 'public':
            st, cui, basis, nc = match_public(n, cty, locality(r.ben_locality))
        elif cls == 'person_shaped':
            st, cui, basis, nc = 'person', None, 'person-shaped', 0
        else:
            st, cui, basis, nc = match_org(n, cty)
        bo.append((r.prog, r.smis, r.beneficiary_raw, n, cls, cty, st, cui, basis))
    BB = pd.DataFrame(bo, columns=['prog', 'smis', 'beneficiary_raw', 'name', 'cls', 'cty', 'status', 'cui', 'basis'])
    BB.to_csv(f'{W}/out/beneficiaries.tsv', sep='\t', index=False)
    print('done', len(C), len(BB), file=sys.stderr)


if __name__ == '__main__':
    main()
