"""THROWAWAY (#364). Build ADR 0013 name indexes from the graph exports in base/.
Output: base/index.duckdb with tables
  onrc_k(cui, name, bare, form, county, person)   one row per registration with a CUI
  seap_k(cui, name, bare, county)                 SEAP spellings attached to ANAF-confirmed CUIs
  pub_k(cui, name, county, loc)                   MF public entities
"""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import duckdb, pandas as pd
from norm import norm, strip_form, county, locality

B = '/tmp/grivei.ai-bridge-b/base'
PERSON_FORMS = {'PF', 'PFA', 'II', 'IF', 'AF'}
iso = dict(l.rstrip('\n').split('\t') for l in open(f'{B}/county.tsv'))

rows = []
with open(f'{B}/onrc.tsv', encoding='utf-8') as f:
    for line in f:
        p = line.rstrip('\n').split('\t')
        if len(p) < 8: continue
        reg, cui, name, form, cname, ciso, loc, prim = p[:8]
        if not cui.isdigit() or int(cui) == 0: continue
        n = norm(name)
        rows.append((int(cui), n, strip_form(n), form.strip(), county(cname), form.strip() in PERSON_FORMS))
onrc = pd.DataFrame(rows, columns=['cui', 'name', 'bare', 'form', 'county', 'person'])
print('onrc', len(onrc), file=sys.stderr)

rows = []
with open(f'{B}/seap_spellings.tsv', encoding='utf-8') as f:
    for line in f:
        p = line.rstrip('\n').split('\t')
        if len(p) < 4 or not p[0].isdigit(): continue
        n = norm(p[1])
        rows.append((int(p[0]), n, strip_form(n), county(iso.get(p[3], ''))))
seap = pd.DataFrame(rows, columns=['cui', 'name', 'bare', 'county'])
print('seap', len(seap), file=sys.stderr)

rows = []
with open(f'{B}/mf_public.tsv', encoding='utf-8') as f:
    for line in f:
        p = line.rstrip('\n').split('\t')
        if len(p) < 4 or not p[0].isdigit(): continue
        rows.append((int(p[0]), norm(p[1]), county(iso.get(p[2], '')), locality(p[3])))
pub = pd.DataFrame(rows, columns=['cui', 'name', 'county', 'loc'])

c = duckdb.connect(f'{B}/index.duckdb')
for t, df in [('onrc_k', onrc), ('seap_k', seap), ('pub_k', pub)]:
    c.execute(f'CREATE OR REPLACE TABLE {t} AS SELECT DISTINCT * FROM df')
    print(t, c.execute(f'SELECT count(*) FROM {t}').fetchone()[0], file=sys.stderr)
