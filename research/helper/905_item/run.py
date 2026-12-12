#!/usr/bin/env python3
"""905 数据落地复查五十六: 12-10/11完整日线落地则真复跑,未落地抽查896-900前提,trials=0.
落地判据: 本地data-3y文件 2026-12-10/11 amount/isST/turnover非空>0 (完整).
未落地: 不空跑策略; 若/tmp/run896.py..run900.py存在则并行重跑并抽锚点行核对,
不存在则标未核实. Paper only, no orders."""
import gzip, csv, collections, os, hashlib, subprocess, sys, re
from concurrent.futures import ThreadPoolExecutor
path = os.path.expanduser('~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz')
print('file:', path, 'bytes=', os.path.getsize(path))
print('sha256=', hashlib.sha256(open(path,'rb').read()).hexdigest())
stats = collections.defaultdict(lambda: collections.Counter())
with gzip.open(path, 'rt', newline='') as f:
    r = csv.DictReader(f); print('fields:', r.fieldnames)
    for row in r:
        d = row['date']
        if d >= '2026-12-07':
            s = stats[d]; s['n'] += 1
            for k in ('amount','isST','turnover','close','open','volume'):
                if row[k] not in ('', None): s[k+'_nonempty'] += 1
for d in sorted(stats):
    s = stats[d]
    print(d, 'n=%d'%s['n'], 'amount_nonempty=%d'%s['amount_nonempty'],
          'isST_nonempty=%d'%s['isST_nonempty'], 'turnover_nonempty=%d'%s['turnover_nonempty'],
          'close_nonempty=%d'%s['close_nonempty'], 'volume_nonempty=%d'%s['volume_nonempty'])
landed = all(stats[d]['amount_nonempty']>0 and stats[d]['isST_nonempty']>0 and stats[d]['turnover_nonempty']>0
             for d in ('2026-12-10','2026-12-11'))
print('12-10/11 complete landed:', landed)
if landed:
    print('LANDED: would rerun strategies on extended panel (not implemented in this check; stop and report)')
    sys.exit(0)
print('conclusion: not landed -> no strategy rerun (no empty run); spot-check 896-900 anchors')
# panel end check (repo panel per task: ends 2026-12-08)
try:
    import numpy as np
    d = np.load(os.path.expanduser('~/workspace/18w-work/data/cache_full5_v2.npz'), allow_pickle=False)
    days=[str(x)[:10] for x in d['days']]
    print(f"PANEL T={len(days)} {days[0]}..{days[-1]}")
except Exception as e:
    print('PANEL check unverified:', e)
PATS = {896:[r'^ANCHOR',r'^YEAR 20',r'^FUNNEL '],
        897:[r'^ANCHOR897',r'^GATE897',r'^K897',r'^POOL897 extreme9'],
        898:[r'SIGNAL COUNT',r'^898 RESULT_JSON: \{"primary_cost".*?"n_cash": 189.*?"n_trade": 120',r'^898Y '],
        899:[r'^ANCHOR',r'^ALL days=',r'^WINDOW'],
        900:[r'^2026-12-1[01] ',r'complete landed']}
def run_one(i):
    p=f'/tmp/run{i}.py'
    if not os.path.exists(p): return i, None, 'missing -> unverified'
    r=subprocess.run([sys.executable,p],capture_output=True,text=True,timeout=900)
    lines=[]
    for ln in (r.stdout+r.stderr).splitlines():
        if any(re.search(pat,ln) for pat in PATS[i]):
            # truncate long 898 json
            lines.append(ln[:400])
    return i, r.returncode, lines
with ThreadPoolExecutor(max_workers=5) as ex:
    for i, rc, lines in ex.map(run_one, [896,897,898,899,900]):
        print(f'--- spot-check {i} exit={rc}')
        if isinstance(lines,str): print(lines)
        else:
            for ln in lines: print(ln)
print('TRIALS trials=0 no param search, no rule change, paper only')
print('DONE905')
