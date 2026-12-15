#!/usr/bin/env python3
"""4158 K1随机命中率复核:10日+50%随机率0.22%对冷门池口径再算。独立复跑。
K1主面板:周五t,t>=250,t+20<T,分母=有限C[t],C[t+10]&C[t]>=3&非ST&R[t]<0.095,命中=Cf[t+10]/Cf[t]-1>=50%。
冷门池(62定稿定义):合格=主板&非ST&Cf>=3&上市>=120&近60日无|R|>25%&r20/off60有限&amt20>0,合格<300跳过;
候选=r20截面分位>=0.60 & amt20分位<=0.20 & off60分位<=0.20 ((rank+0.5)/n)。
冷门命中两版:周五信号t收盘->t+10收盘(与K1同窗可比);周五信号T+1收盘买->买+10收盘(lag1可执行)。
另报每日冷门信号版。formal_pass=0"""
import hashlib, warnings, numpy as np
warnings.filterwarnings('ignore')
from datetime import datetime
W="/home/hatch/workspace/18w-work"
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
print("sha cache",sha(f"{W}/data/cache_full5_v2.npz")[:8],"bs",sha(f"{W}/bs_aligned_v2.npz")[:8])
d=np.load(f"{W}/data/cache_full5_v2.npz"); b=np.load(f"{W}/bs_aligned_v2.npz")
C=d['C'].astype(float); days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
ISST=b['isST'].astype(bool); AMT=b['amt'].astype(float); assert b['days'].tolist()==days
T,N=C.shape; yrs=np.array([int(x[:4]) for x in days])
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
fri=[t for t in range(T) if datetime.strptime(days[t],'%Y-%m-%d').weekday()==4]
def stats(name,ts,den_mask_fn,entry_off=0):
 # entry = t+entry_off close, exit entry+10
 rows=[]
 for t in ts:
  en=t+entry_off
  if en+10>=T: continue
  den=den_mask_fn(t,en); hit=den&(Cf[en+10]/Cf[en]-1>=0.50)
  rows.append((t,int(den.sum()),int(hit.sum())))
 n=sum(r[1] for r in rows); h=sum(r[2] for r in rows)
 wk=np.array([r[2]/r[1]*100 if r[1] else np.nan for r in rows]); wk=wk[np.isfinite(wk)]
 wt=float(wk.mean()/(wk.std(ddof=1)/np.sqrt(len(wk)))) if len(wk)>1 and wk.std(ddof=1)>0 else float('nan')
 seg={}
 for lab,cond in [('2021-23',lambda y:y<=2023),('2024-26',lambda y:y>=2024)]:
  nn=sum(r[1] for r in rows if cond(yrs[r[0]])); hh=sum(r[2] for r in rows if cond(yrs[r[0]]))
  seg[lab]=(nn,hh,hh/nn*100 if nn else float('nan'))
 by={}
 for y in range(2021,2027):
  nn=sum(r[1] for r in rows if yrs[r[0]]==y); hh=sum(r[2] for r in rows if yrs[r[0]]==y)
  if nn: by[y]=(nn,hh,hh/nn*100)
 print(f"{name}: periods={len(rows)} entries {days[rows[0][0]]}..{days[rows[-1][0]]} n={n} hit={h} pooled={h/n*100:.4f}% weekly_mean={wk.mean():.4f}% weekly_t_vs0={wt:.2f}")
 print(f"  seg "+" | ".join(f"{k} {v[1]}/{v[0]}={v[2]:.3f}%" for k,v in seg.items()))
 print(f"  by_year "+" ".join(f"{y}:{v[2]:.3f}%({v[1]}/{v[0]})" for y,v in by.items()))
 return n,h,h/n*100
# K1 main
main_ts=[t for t in fri if t>=250 and t+20<T]
def k1den(t,en): return np.isfinite(C[en])&np.isfinite(C[en+10])&(C[en]>=3)&~ISST[en]&(R[en]<0.095)
n1,h1,p1=stats("K1_MAIN_Friday_t250_t20",main_ts,k1den)
print(f"REF3039/K1: n=687993 hit=1519 pooled=0.2208% diff_n={n1-687993:+d} diff_hit={h1-1519:+d} diff_pp={p1-0.2208:+.4f}")
for cost in (0.0025,0.005,0.01):
 hh=sum(int((k1den(t,t)&(Cf[t+10]/Cf[t]-1>=0.50+cost)).sum()) for t in main_ts)
 print(f"  K1 after_cost {cost*100:g}%: hit={hh} {hh/n1*100:.4f}%")
# cold pool
listed=np.cumsum(np.isfinite(C),axis=0)
def cold_mask(t):
 if t<120: return np.zeros(N,bool)
 r20=Cf[t]/Cf[t-20]-1; amt20=np.nanmean(np.where(np.isfinite(AMT[t-19:t+1]),AMT[t-19:t+1],np.nan),axis=0)
 off60=Cf[t]/np.nanmax(np.where(np.isfinite(Cf[t-59:t+1]),Cf[t-59:t+1],np.nan),axis=0)-1
 bad60=(np.abs(R[t-59:t+1])>0.25).any(axis=0)
 elig=(~ISST[t])&(Cf[t]>=3)&(listed[t]>=120)&~bad60&np.isfinite(r20)&np.isfinite(off60)&np.isfinite(amt20)&(amt20>0)&np.isfinite(C[t])
 if elig.sum()<300: return np.zeros(N,bool)
 def pct(x):
  idx=np.where(elig)[0]; order=idx[np.argsort(x[idx],kind='stable')]; p=np.full(N,np.nan)
  p[order]=(np.arange(len(idx))+0.5)/len(idx); return p
 return elig&(pct(r20)>=0.60)&(pct(amt20)<=0.20)&(pct(off60)<=0.20)
cold_cache={}
def coldden(t,en):
 if t not in cold_cache: cold_cache[t]=cold_mask(t)
 m=cold_cache[t].copy()
 # entry-day tradability: finite entry/exit close, entry not sealed limit-up approx R<0.095, nonST at entry
 return m&np.isfinite(C[en])&np.isfinite(C[en+10])&~ISST[en]&(R[en]<0.095)
nc,hc,pc=stats("COLD_Friday_signal_close_to_+10",main_ts,coldden,0)
print(f"  COLD_vs_K1 ratio={pc/p1:.3f} diff_pp={pc-p1:+.4f}")
nc1,hc1,pc1=stats("COLD_Friday_signal_lag1_T+1close_to_+10",main_ts,coldden,1)
print(f"  COLD_lag1_vs_K1 ratio={pc1/p1:.3f} diff_pp={pc1-p1:+.4f}")
daily_ts=[t for t in range(250,T-20)]
nd,hd,pd=stats("COLD_daily_signal_close_to_+10",daily_ts,coldden,0)
print(f"  COLD_daily_vs_K1 ratio={pd/p1:.3f} diff_pp={pd-p1:+.4f} (daily overlapping windows, not independent)")
cand_counts=[int(cold_cache[t].sum()) for t in main_ts]
print(f"cold candidates per Friday: mean={np.mean(cand_counts):.2f} median={np.median(cand_counts):.0f} min={min(cand_counts)} max={max(cand_counts)} zero_days={sum(c==0 for c in cand_counts)}/{len(cand_counts)}")
print("formal_pass=0")
