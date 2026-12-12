#!/usr/bin/env python3
"""888 884十段跌停构成:逐段跌停家数逐日分布与首3日集中度(纸面,只描述不立规则不扫参).
口径与884一致:终表A原口径合并(名次1-6,9=872 data-3y不复权,跌停=收益<=-9.5%且close<=low*1.001,
收益=close/prev_close-1,volume>0,|收益|<=25%;名次7,8,10=878面板复权,跌停=traded&R<=-9.5%&Cf<=Lf*1.001,
R=Cf/Cf前日-1,Cf停牌前向填充);终表B面板统一口径十段同法(878)作对账.
市场量不剔ST(884同).分箱0/1-9/10-29/30-49/50-99/100+为固定描述分箱,非参数搜索.试次=0.
"""
import os, hashlib, warnings
warnings.filterwarnings('ignore')
import numpy as np
import pandas as pd

CSV = os.environ.get('DATA3Y_CSV', os.path.expanduser(
    '~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz'))
BASE = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
for label, path in [('data3y', CSV), ('panel', f'{BASE}/data/cache_full5_v2.npz')]:
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    print(f'MANIFEST888 {label} {os.path.basename(path)} sha256={h.hexdigest()}')

# 884 SEG884A: rank,spell,start,end,len,src,dn_mean,dn_r(同年基线比,rank8主列2022)
SEG = [
    (1,43,'2024-04-10','2024-04-26',13,'872',84.23,2.9359),
    (2,58,'2025-03-27','2025-04-21',17,'872',155.94,7.9558),
    (3,77,'2026-09-24','2026-11-09',27,'872',22.33,1.0966),
    (4,75,'2026-05-20','2026-07-30',51,'872',35.22,1.7292),
    (5,50,'2024-09-06','2024-09-18',7,'872',10.00,0.3486),
    (6,44,'2024-05-23','2024-07-30',48,'872',8.12,0.2832),
    (7,16,'2022-07-15','2022-07-15',1,'878',36.00,2.1187),
    (8,23,'2022-12-16','2023-01-03',12,'878',9.08,0.5346),
    (9,72,'2026-03-13','2026-04-07',17,'872',13.18,0.6470),
    (10,14,'2022-04-08','2022-05-12',22,'878',64.91,3.8200),
]
# 884 SEG884B dn_mean(面板统一)
DN_B = {1:84.23,2:156.06,3:22.44,4:35.33,5:10.00,6:8.17,7:36.00,8:9.08,9:13.29,10:64.91}

# --- 872源:data-3y逐日跌停 ---
df = pd.read_csv(CSV, usecols=['date','close','low','volume','prev_close'], dtype={'date':str})
df = df[(df.volume>0)&(df.prev_close>0)&df.close.notna()].copy()
df['ret'] = df.close/df.prev_close-1
df = df[df.ret.abs()<=0.25]
df['dn'] = (df.ret<=-0.095)&(df.close<=df.low*1.001)
day872 = df.groupby('date')['dn'].sum()
print(f'DATA888_872 rows={len(df)} dates={df.date.min()}..{df.date.max()} trading_days={df.date.nunique()}')

# --- 878源:面板逐日跌停(878逐字) ---
d = np.load(f'{BASE}/data/cache_full5_v2.npz')
O,C,H,L,V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]
T,N = C.shape
Cf = C.copy()
for t in range(1,T):
    m = ~np.isfinite(Cf[t]); Cf[t,m] = Cf[t-1,m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0]=0
traded = np.isfinite(C)&(np.nan_to_num(V)>0)
Lf = np.where(np.isfinite(L), L, Cf)
dn_panel = (traded&(R<=-0.095)&(Cf<=Lf*1.001)).sum(1).astype(float)
didx = {x:i for i,x in enumerate(days)}
print(f'PANEL888 {T}x{N} {days[0]}..{days[-1]}')

def seg_dn(s,e,src):
    if src=='872':
        sub = day872[(day872.index>=s)&(day872.index<=e)]
        return list(sub.index), sub.values.astype(float)
    a,b = didx[s],didx[e]
    return days[a:b+1], dn_panel[a:b+1].copy()

BINS = [(0,0),(1,9),(10,29),(30,49),(50,99),(100,10**9)]
def stats(dates, dn):
    ln=len(dn); tot=dn.sum(); f3=dn[:3]; rest=dn[3:]
    srt=np.sort(dn)[::-1]
    return dict(ln=ln,tot=tot,mean=dn.mean(),med=float(np.median(dn)),
        p25=float(np.percentile(dn,25)),p75=float(np.percentile(dn,75)),
        mn=dn.min(),mx=dn.max(),mx_date=dates[int(np.argmax(dn))],mx_pos=int(np.argmax(dn))+1,
        f3_sum=f3.sum(),f3_share=f3.sum()/tot if tot else float('nan'),
        f3_mean=f3.mean(),rest_mean=rest.mean() if len(rest) else float('nan'),
        top1_share=srt[0]/tot if tot else float('nan'),
        top3_share=srt[:3].sum()/tot if tot else float('nan'),
        bins=[int(((dn>=a)&(dn<=b)).sum()) for a,b in BINS],
        ge50=int((dn>=50).sum()),ge100=int((dn>=100).sum()))

rows=[]
for rank,spell,s,e,ln,src,dn884,dn_r in SEG:
    dates,dn = seg_dn(s,e,src); st=stats(dates,dn); rows.append((rank,spell,s,e,src,dn_r,st,dates,dn))
    assert st['ln']==ln, (rank,st['ln'],ln)
    print(f"SEG888A rank={rank} spell={spell} {s}..{e} len={ln} src={src} dn_r884={dn_r:.4f} "
          f"dn_tot={st['tot']:.0f} dn_mean={st['mean']:.2f} dn_mean884={dn884:.2f} diff={st['mean']-dn884:+.2f} "
          f"dn_med={st['med']:.1f} p25={st['p25']:.1f} p75={st['p75']:.1f} min={st['mn']:.0f} max={st['mx']:.0f} "
          f"max_date={st['mx_date']} max_pos={st['mx_pos']}/{ln} "
          f"f3_sum={st['f3_sum']:.0f} f3_share={st['f3_share']:.4f} f3_mean={st['f3_mean']:.2f} "
          f"rest_mean={st['rest_mean']:.2f} top1_share={st['top1_share']:.4f} top3_share={st['top3_share']:.4f} "
          f"bins0/1-9/10-29/30-49/50-99/100+={'/'.join(map(str,st['bins']))} ge50={st['ge50']} ge100={st['ge100']}")
    print(f"DAILY888A rank={rank} spell={spell} dn=" + ",".join(f"{int(x)}" for x in dn))

# 逐段等权汇总(A)
def summ(key, rows=rows):
    v=np.array([r[6][key] for r in rows],dtype=float); v=v[np.isfinite(v)]
    print(f"STAT888A {key} n={len(v)} mean={v.mean():.4f} med={np.median(v):.4f} min={v.min():.4f} max={v.max():.4f}")
for k in ('mean','med','mx','f3_share','top1_share','top3_share','f3_mean','rest_mean'):
    summ(k)
# 首3日集中度 vs 均匀基准(3/len):仅长>3段
exc=[r[6]['f3_share']-3/r[6]['ln'] for r in rows if r[6]['ln']>3]
print(f"STAT888A f3_share_minus_uniform3/len n={len(exc)} mean={np.mean(exc):.4f} med={np.median(exc):.4f} "
      f"min={np.min(exc):.4f} max={np.max(exc):.4f} n_pos={sum(x>0 for x in exc)}/{len(exc)}")
print("F3EXC888 " + " ".join(f"rank{r[0]}:{r[6]['f3_share']-3/r[6]['ln']:+.4f}" for r in rows if r[6]['ln']>3))
# 池化十段全部215日(A口径拼接,只描述)
alldn=np.concatenate([r[8] for r in rows])
print(f"POOL888A days={len(alldn)} dn_tot={alldn.sum():.0f} dn_mean={alldn.mean():.2f} dn_med={np.median(alldn):.1f} "
      f"p75={np.percentile(alldn,75):.1f} p90={np.percentile(alldn,90):.1f} max={alldn.max():.0f} "
      f"bins0/1-9/10-29/30-49/50-99/100+={'/'.join(str(int(((alldn>=a)&(alldn<=b)).sum())) for a,b in BINS)} "
      f"ge50={int((alldn>=50).sum())}({(alldn>=50).mean():.4f}) ge100={int((alldn>=100).sum())}({(alldn>=100).mean():.4f})")
f3all=np.concatenate([r[8][:3] for r in rows]); restall=np.concatenate([r[8][3:] for r in rows if len(r[8])>3])
print(f"POOL888A_F3 f3_days={len(f3all)} f3_dn_mean={f3all.mean():.2f} f3_dn_med={np.median(f3all):.1f} "
      f"rest_days={len(restall)} rest_dn_mean={restall.mean():.2f} rest_dn_med={np.median(restall):.1f} "
      f"f3_share_of_total={f3all.sum()/alldn.sum():.4f} f3_day_share={len(f3all)/len(alldn):.4f}")
# 按dn_r884分组(>1 vs <=1,只描述构成差)
for label,sel in [('dn_r>1',[r for r in rows if r[5]>1]),('dn_r<=1',[r for r in rows if r[5]<=1])]:
    v=np.concatenate([r[8] for r in sel]); f=np.concatenate([r[8][:3] for r in sel])
    print(f"GROUP888 {label} segs={len(sel)} ranks={[r[0] for r in sel]} days={len(v)} dn_mean={v.mean():.2f} "
          f"dn_med={np.median(v):.1f} ge50_share={(v>=50).mean():.4f} f3_share_segmed={np.median([r[6]['f3_share'] for r in sel]):.4f} "
          f"top3_share_segmed={np.median([r[6]['top3_share'] for r in sel]):.4f}")
# 终表B对账:面板统一逐段dn_mean vs 884B
for rank,spell,s,e,ln,src,dn884,dn_r in SEG:
    dates,dn = seg_dn(s,e,'878'); st=stats(dates,dn)
    print(f"SEG888B rank={rank} spell={spell} len={ln} dn_tot={st['tot']:.0f} dn_mean={st['mean']:.2f} "
          f"dn_mean884B={DN_B[rank]:.2f} diff={st['mean']-DN_B[rank]:+.2f} dn_med={st['med']:.1f} max={st['mx']:.0f} "
          f"f3_share={st['f3_share']:.4f} top3_share={st['top3_share']:.4f}")
print('NOTE888 分箱为固定描述分箱非参数搜索;段内日非独立不做t检验;只描述不立规则')
print('TRIALS888 零新参零参数搜索;段清单/dn_r源884,逐日跌停按872/878口径复算')
print('NOTE888 paper only;未核实:面板复权方式/停牌前向填充与872 prev_close逐日差/除权除息日差异/退市最后崩跌完整性')
print('DONE888')
