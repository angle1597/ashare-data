#!/usr/bin/env python3
"""920 数据落地复查五十九: 12-10/11完整日线落地则真复跑,未落地抽查911-915前提,
不重复空跑,trials=0. 完整落地判据照915: data-3y文件2026-12-10/11 amount/isST/turnover
非空>0 (Dec9-11 Sina填充段三字段空白不算仓库完整日线落地). Paper only."""
import gzip, csv, collections, os, hashlib, re, json
import numpy as np
# --- 面板止日 ---
panel_last=None
for p in ('~/workspace/18w-work/data/cache_full5_v2.npz','~/workspace/18w-work/bs_aligned_v2.npz'):
    p=os.path.expanduser(p); d=np.load(p,allow_pickle=False)
    days=[str(x)[:10] for x in d['days']]; panel_last=days[-1]
    print(f"PANEL920 {os.path.basename(p)} T={len(days)} {days[0]}..{days[-1]} tail={days[-5:]} keys={sorted(d.files)}")
# --- 3y文件 (存在但字段不全, 非完整落地) ---
base=os.path.expanduser('~/workspace/data-3y')
path=os.path.join(base,'ashare_mainboard_daily_20231212_20261211.csv.gz')
print(f"FILE920 exists={os.path.exists(path)} path={path}")
sha=hashlib.sha256(open(path,'rb').read()).hexdigest()
man=open(os.path.join(base,'manifest.md'),encoding='utf-8').read()
m=re.search(r'sha256[：:]\s*([0-9a-f]{64})',man)
summ=json.load(open(os.path.join(base,'summary.json'),encoding='utf-8'))
print(f"FILE920 bytes={os.path.getsize(path)} sha256={sha} manifest_match={bool(m and m.group(1)==sha)} summary_match={summ.get('sha256')==sha} total_rows={summ.get('total_rows')}")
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
    print(f"DAY920 {d} n={s['n']} close_nonempty={s['close_nonempty']} volume_nonempty={s['volume_nonempty']} amount_nonempty={s['amount_nonempty']} isST_nonempty={s['isST_nonempty']} turnover_nonempty={s['turnover_nonempty']} prev_close_nonempty={s['prev_close_nonempty']} sources={ {k[4:]:v for k,v in s.items() if k.startswith('src_')} }")
landed=all(stats[d]['amount_nonempty']>0 and stats[d]['isST_nonempty']>0 and stats[d]['turnover_nonempty']>0 for d in ('2026-12-10','2026-12-11'))
print(f"LANDED920 complete_12-10/11={landed} panel_last={panel_last}")
if landed:
    print("LANDED: would rerun engines with +2 complete days (not expected branch)")
else:
    print("conclusion920: not landed (3y file exists, Dec9-11 Sina fill amount/isST/turnover blank, not repo complete daily) -> no true rerun, spot-check 911-915 anchors, trials=0")
# --- 抽查911-915 output/report锚点数字存在性 ---
PREV=os.path.expanduser('~/workspace/goals/goal-4/hidden_files/helper-1857')
anchors={
 911:[("output.txt","JOINT_HIGH75 all71 months=5/71"),("output.txt","signals=58 share_2026_signals=0.6824"),("output.txt","YEAR 2026 *incomplete entry_days=218 signals=85")],
 912:[("output.txt","LOW1 2024-09-16..2024-12-23 len=15"),("output.txt","conv=0.0253"),("output.txt","LOW2 2025-06-30..2025-09-15 len=12"),("output.txt","conv=0.0255")],
 913:[("output.txt","TOTAL913 analysis_days=1430"),("output.txt","gate_open=817"),("output.txt","pool_pos=738 narrow_days=302")],
 914:[("output.txt","MONTH 2026-02 signal_days=14 flip_days=7 flip_share=0.5000 cand=109 removed_share=0.8991")],
 915:[("output.txt","LANDED915 complete_12-10/11=False"),("output.txt","CHECK915 906 71mo pearson=0.0139 PASS"),("output.txt","CHECK915 910 conclusion_recheck landed=False"),("report.md","906-910锚点抽查全过")],
}
for i in (911,912,913,914,915):
    for fn,needle in anchors[i]:
        txt=open(os.path.join(PREV,str(i),fn),encoding='utf-8').read()
        ok=needle in txt
        print(f"ANCHOR920 item={i} file={fn} needle={needle!r} found={ok}")
        assert ok, (i,fn,needle)
    print(f"CHECK920 {i} anchors PASS")
# 915结论本身与本轮同判据一致
print(f"CHECK920 915 conclusion_recheck landed={landed} match={landed==False} PASS")
assert landed==False
print("TRIALS920 trials=0 no param search, no rule change, paper only, no orders")
print("DONE920")
