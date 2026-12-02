"""THROWAWAY (#364). Summarise out/contractors.tsv and out/beneficiaries.tsv against the bridge-B bar."""
import sys, json, collections
import pandas as pd

W = '/tmp/grivei.ai-bridge-b'
C = pd.read_csv(f'{W}/out/contractors.tsv', sep='\t', dtype={'cui': 'Int64', 'smis': str}, keep_default_na=False, na_values=[''])
B = pd.read_csv(f'{W}/out/beneficiaries.tsv', sep='\t', dtype={'cui': 'Int64', 'smis': str}, keep_default_na=False, na_values=[''])
R = {}

# distinct contractors: one per normalised name (a name confirmed anywhere counts as confirmed once; conflicting outcomes -> best status)
rank = {'confirmed': 0, 'ambiguous': 1, 'none': 2, 'no_key': 3, 'person': 4, 'foreign': 5}
C['rank'] = C.status.map(rank).fillna(9)
D = C.sort_values('rank').drop_duplicates('name')
R['contractor_rows'] = len(C)
R['distinct_contractors'] = len(D)
R['distinct_by_status'] = D.status.value_counts().to_dict()
R['distinct_by_class'] = D.cls.value_counts().to_dict()
R['headline_confirmed_share'] = round((D.status == 'confirmed').mean() * 100, 1)
dom = D[~D.status.isin(['person', 'foreign'])]
R['confirmed_share_excl_person_foreign'] = round((dom.status == 'confirmed').mean() * 100, 1)
R['basis_of_confirmed'] = D[D.status == 'confirmed'].basis.value_counts().to_dict()

per = []
for prog, g in C.groupby('prog'):
    d = g.sort_values('rank').drop_duplicates('name')
    v = g[g.contract_value.notna()] if 'contract_value' in g else g.iloc[0:0]
    vshare = (v[v.status == 'confirmed'].contract_value.sum() / v.contract_value.sum() * 100) if len(v) and v.contract_value.sum() else None
    per.append(dict(prog=prog, rows=len(g), distinct=len(d), confirmed=int((d.status == 'confirmed').sum()),
                    share=round((d.status == 'confirmed').mean() * 100, 1),
                    ambiguous=int((d.status == 'ambiguous').sum()), none=int((d.status == 'none').sum()), no_key=int((d.status == 'no_key').sum()),
                    person=int((d.status == 'person').sum()), foreign=int((d.status == 'foreign').sum()),
                    value_share=None if vshare is None else round(vshare, 1)))
R['per_prog'] = per
v = C[C.contract_value.notna() & (C.contract_value > 0)]
# split cells share the value evenly among members
v = v.assign(w=v.contract_value / v.n_in_cell)
R['value_weighted_share'] = round(v[v.status == 'confirmed'].w.sum() / v.w.sum() * 100, 1) if len(v) else None
R['value_rows'] = len(v)

# beneficiaries
Bd = B.drop_duplicates(['prog', 'beneficiary_raw'])
R['beneficiaries_distinct'] = len(Bd)
R['beneficiaries_by_status'] = Bd.status.value_counts().to_dict()
R['beneficiaries_confirmed_share'] = round((Bd.status == 'confirmed').mean() * 100, 1)
R['beneficiaries_by_class_confirmed'] = {k: f"{int((g.status == 'confirmed').sum())}/{len(g)}" for k, g in Bd.groupby('cls')}

# already a SEAP supplier of the same beneficiary
bs = collections.defaultdict(set)
for l in open(f'{W}/base/buyer_supplier.tsv'):
    p = l.split('\t')
    if p[0].isdigit() and p[1].isdigit(): bs[int(p[0])].add(int(p[1]))
bmap = {(r.prog, r.smis, r.beneficiary_raw): r.cui for r in B.itertuples() if r.status == 'confirmed'}
pairs = C[C.status == 'confirmed'][['prog', 'smis', 'beneficiary_raw', 'cui']].drop_duplicates()
pairs['ben_cui'] = [bmap.get((a, b, c)) for a, b, c in zip(pairs.prog, pairs.smis, pairs.beneficiary_raw)]
pp = pairs[pairs.ben_cui.notna()]
pp = pp.assign(in_seap=[int(c) in bs.get(int(b), ()) for b, c in zip(pp.ben_cui, pp.cui)])
pd_ = pp.drop_duplicates(['ben_cui', 'cui'])
R['confirmed_pairs_with_confirmed_beneficiary'] = len(pd_)
R['pairs_already_seap_supplier_of_beneficiary'] = int(pd_.in_seap.sum())
R['pairs_already_seap_share'] = round(pd_.in_seap.mean() * 100, 1) if len(pd_) else None
anyseap = set().union(*bs.values()) if bs else set()
dc = D[D.status == 'confirmed']
R['confirmed_contractors_any_seap_supplier_share'] = round(dc.cui.astype(int).isin(anyseap).mean() * 100, 1) if len(dc) else None

json.dump(R, open(f'{W}/out/summary.json', 'w'), indent=1, ensure_ascii=False, default=str)
print(json.dumps(R, indent=1, ensure_ascii=False, default=str))
