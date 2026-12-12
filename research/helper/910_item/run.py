#!/usr/bin/env python3
"""910 数据落地复查五十七: 12-10/11完整日线落地则真复跑901-905引擎并标注新增天数,
未落地抽查901-905前提锚点,不重复空跑新回测,trials=0.
落地判据(照905): 本地data-3y文件 2026-12-10/11 amount/isST/turnover非空>0.
sha与manifest.md/summary.json比对. Paper only, no orders."""
import gzip, csv, collections, os, hashlib, subprocess, sys, re, json
from concurrent.futures import ThreadPoolExecutor
base = os.path.expanduser('~/workspace/data-3y')
path = os.path.join(base, 'ashare_mainboard_daily_20231212_20261211.csv.gz')
print('file:', path, 'bytes=', os.path.getsize(path))
sha = hashlib.sha256(open(path,'rb').read()).hexdigest()
print('sha256=', sha)
man = open(os.path.join(base,'manifest.md'),encoding='utf-8').read()
m = re.search(r'sha256[：:]\s*([0-9a-f]{64})', man)
print('manifest_sha256=', m.group(1) if m else 'unverified', 'match=', bool(m and m.group(1)==sha))
summ = json.load(open(os.path.join(base,'summary.json'),encoding='utf-8'))
print('summary_sha256=', summ.get('sha256'), 'match=', summ.get('sha256')==sha,
      'total_rows=', summ.get('total_rows'))
stats = collections.defaultdict(lambda: collections.Counter())
with gzip.open(path, 'rt', newline='') as f:
    r = csv.DictReader(f); print('fields:', r.fieldnames)
    for row in r:
        d = row['date']
        if '2026-12-07' <= d <= '2026-12-11':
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
    print('LANDED: new_complete_days=2 (2026-12-10,2026-12-11); rerun 901-905 engines below')
else:
    print('conclusion: not landed -> no new strategy rerun (no empty run); spot-check 901-905 anchors')
try:
    import numpy as np
    d = np.load(os.path.expanduser('~/workspace/18w-work/data/cache_full5_v2.npz'), allow_pickle=False)
    days=[str(x)[:10] for x in d['days']]
    print(f"PANEL T={len(days)} {days[0]}..{days[-1]}")
except Exception as e:
    print('PANEL check unverified:', e)
PATS = {901:[r'^PANEL ',r'^FUNNEL ',r'^ANCHOR',r'^DONE'],
        902:[r'^PANEL902',r'^ANCHOR902',r'^GATE902',r'^ANCHOR9_902 n_extreme',r'^TRIALS902',r'^DONE902'],
        903:[r'^SHA GATE',r'^SIGNAL ANCHOR',r'^ANCHOR898 cash',r'^898 ANCHORS',r'^FUNNEL_TOT seg15',r'^DONE'],
        904:[r'^PANEL ',r'^ANCHOR',r'^ANCHOR904',r'^GATE ALL',r'^DONE'],
        905:[r'^sha256=',r'^2026-12-1[01] ',r'complete landed',r'^PANEL ',r'^DONE905']}
def run_one(i):
    p=os.path.expanduser(f'~/workspace/helper{i}/run.py')
    if not os.path.exists(p): return i, None, ['missing -> unverified']
    orig_path=os.path.expanduser(f'~/workspace/helper{i}/output.txt')
    orig=open(orig_path,encoding='utf-8',errors='replace').read() if os.path.exists(orig_path) else ''
    r=subprocess.run([sys.executable,p],capture_output=True,text=True,timeout=1800)
    lines=[]
    for ln in (r.stdout+r.stderr).splitlines():
        if any(re.search(pat,ln) for pat in PATS[i]):
            lines.append(ln[:400] + (' |match_orig=True' if ln[:400] in orig or ln in orig else ' |match_orig=False'))
    return i, r.returncode, lines
with ThreadPoolExecutor(max_workers=5) as ex:
    for i, rc, lines in ex.map(run_one, [901,902,903,904,905]):
        print(f'--- spot-check {i} exit={rc}')
        for ln in lines: print(ln)
print('TRIALS trials=0 no param search, no rule change, paper only')
print('DONE910')
