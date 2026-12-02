import sys, glob, os
sys.path.insert(0, '/home/giu/projects/grivei.ai/watchdog')
from pipeline.bulk.readers import read_file
from concurrent.futures import ProcessPoolExecutor
def h(p):
    try:
        header, rows = read_file(__import__('pathlib').Path(p))
        return p, [str(x) for x in header]
    except Exception as e:
        return p, ['ERR '+repr(e)[:200]]
files = sorted(f for f in glob.glob(os.path.expanduser('~/grivei-data/raw/seap/bulk/*/*/*/*')) if not f.endswith('.json'))
with ProcessPoolExecutor(16) as ex:
    for p, hd in ex.map(h, files):
        print(p.split('/bulk/')[1], '\t', ' | '.join(hd))
