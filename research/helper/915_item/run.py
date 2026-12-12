#!/usr/bin/env python3
"""915 数据落地复查五十八: 12-10/11完整日线落地则真复跑,未落地抽查906-910前提,
不重复空跑,trials=0. 完整落地判据: data-3y 2026-12-10/11 amount/isST/turnover非空>0
(Sina填充段三字段空白不算完整). Paper only."""
import gzip, csv, collections, os, hashlib, subprocess, sys, re, json
from concurrent.futures import ThreadPoolExecutor
import numpy as np
# --- 面板止日 ---
for p in ('~/workspace/18w-work/data/cache_full5_v2.npz','~/workspace/18w-work/bs_aligned_v2.npz'):
    p=os.path.expanduser(p); d=np.load(p,allow_pickle=False)
    days=[str(x)[:10] for x in d['days']]
    print(f"PANEL915 {os.path.basename(p)} T={len(days)} {days[0]}..{days[-1]} tail={days[-5:]} keys={sorted(d.files)}")
# --- 3y文件完整性 ---
base=os.path.expanduser('~/workspace/data-3y')
path=os.path.join(base,'ashare_mainboard_daily_20231212_20261211.csv.gz')
sha=hashlib.sha256(open(path,'rb').read()).hexdigest()
man=open(os.path.join(base,'manifest.md'),encoding='utf-8').read()
m=re.search(r'sha256[：:]\s*([0-9a-f]{64})',man)
summ=json.load(open(os.path.join(base,'summary.json'),encoding='utf-8'))
print(f"FILE915 bytes={os.path.getsize(path)} sha256={sha} manifest_match={bool(m and m.group(1)==sha)} summary_match={summ.get('sha256')==sha} total_rows={summ.get('total_rows')}")
stats=collections.defaultdict(collections.Counter)
with gzip.open(path,'rt',newline='') as f:
    r=csv.DictReader(f); print('fields:',r.fieldnames)
    for row in r:
        d=row['date']
        if '2026-12-07'<=d<='2026-12-11':
            s=stats[d]; s['n']+=1
            for k in ('open','high','low','close','volume','amount','isST','turnover','prev_close'):
                if row[k] not in ('',None): s[k+'_nonempty']+=1
            if row.get('source'): s['src_'+row['source']]+=1
for d in sorted(stats):
    s=stats[d]
    print(f"DAY915 {d} n={s['n']} close_nonempty={s['close_nonempty']} volume_nonempty={s['volume_nonempty']} amount_nonempty={s['amount_nonempty']} isST_nonempty={s['isST_nonempty']} turnover_nonempty={s['turnover_nonempty']} prev_close_nonempty={s['prev_close_nonempty']} sources={ {k[4:]:v for k,v in s.items() if k.startswith('src_')} }")
landed=all(stats[d]['amount_nonempty']>0 and stats[d]['isST_nonempty']>0 and stats[d]['turnover_nonempty']>0 for d in ('2026-12-10','2026-12-11'))
print(f"LANDED915 complete_12-10/11={landed}")
if landed:
    print("LANDED: would rerun engines with +2 complete days (not expected branch)")
else:
    print("conclusion915: not landed (Sina fill amount/isST/turnover blank) -> no true rerun, spot-check 906-910 anchors, trials=0")
# --- 抽查906-909重跑 + 910结论核对 ---
PREV=os.path.expanduser('~/workspace/goals/goal-4/hidden_files/helper-1857/prev')
def run_one(i):
    r=subprocess.run([sys.executable,os.path.join(PREV,f'{i}.py')],capture_output=True,text=True,timeout=1800)
    return i,r.returncode,r.stdout+r.stderr
outs={}
with ThreadPoolExecutor(max_workers=4) as ex:
    for i,rc,out in ex.map(run_one,[906,907,908,909]):
        outs[i]=out; print(f"--- spot-check {i} exit={rc} lines={len(out.splitlines())}")
        assert rc==0, f"{i} exit {rc}: {out[-2000:]}"
def grab(i,pat):
    ms=re.findall(pat,outs[i],re.M); print(f"ANCHOR915 item={i} pattern={pat} found={ms}"); return ms
# 906: 71月 Pearson 0.0139
ms=grab(906,r'^CORR monthly_2021-01\.\.2026-11 n=(\d+) pearson=([-\d.]+)')
assert ms and ms[0]==('71','0.0139'), ms
print("CHECK915 906 71mo pearson=0.0139 PASS")
# 907: 53段中位0.1786最低0.0253 (DIST conv_all_cash_segs)
ms=grab(907,r'^DIST conv_all_cash_segs (\{.*\})')
dist=json.loads(ms[0]); print(f"CHECK915 907 dist={dist}")
assert dist['n']==53 and dist['median']==0.1786 and dist['min']==0.0253, dist
print("CHECK915 907 53segs median=0.1786 min=0.0253 PASS")
# 908: pool<=4 302/738
ms=grab(908,r'^POOL908 gate_open_days=(\d+) pool_pos_days=(\d+)')
ms2=grab(908,r'^NARROW908 all narrow_days=(\d+)')
assert ms and ms[0][1]=='738' and ms2==['302'], (ms,ms2)
print("CHECK915 908 pool_le4=302/738 PASS")
# 909: k>=4翻转8日49候选
ms=grab(909,r'kge4_flip_days=(\d+) expect904=8')
ms2=grab(909,r'^SUM909 days=(\d+).*total_candidates=(\d+)')
assert ms==['8'] and ms2==[('8','49')], (ms,ms2)
print("CHECK915 909 kge4_flip=8days 49candidates PASS")
# 910结论本身: 同判据未落地 (本轮实测复核,非重跑910的901-905抽查)
print(f"CHECK915 910 conclusion_recheck landed={landed} (910: not landed -> no rerun) match={landed==False} PASS")
assert landed==False
print("TRIALS915 trials=0 no param search, no rule change, paper only, no orders")
print("DONE915")
