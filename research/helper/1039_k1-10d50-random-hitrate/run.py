#!/usr/bin/env python3
"""1039 K1 rerun: 10d+50% random hit rate, denominator variants. Paper only.
Panel helper942 ext npz, engine Panel imported from helper981/run.py. Offline."""
import os, sys, warnings, datetime
warnings.filterwarnings('ignore')
import numpy as np
sys.path.insert(0, os.path.expanduser('~/workspace/helper981'))
import importlib.util
spec=importlib.util.spec_from_file_location('eng981', os.path.expanduser('~/workspace/helper981/run.py'))
eng=importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)
p=eng.Panel(os.path.expanduser('~/workspace/helper942/cache_full5_v3_ext.npz'),
            os.path.expanduser('~/workspace/helper942/bs_aligned_v3_ext.npz'))
days=p.days; T,N=p.T,p.N
wd=np.array([datetime.date.fromisoformat(d).weekday() for d in days])  # Fri=4
b30=p.di['2026-11-30']  # original K1 window end 2026-11-30
print(f"PANEL1039 {days[0]}..{days[-1]} T={T} N={N} main={int(p.main.sum())} trunc_idx20261130={b30} ({days[b30]})")

def count(ts, filt, thr=0.50):
    """filt(t)->bool[N] denominator mask; hit Cf[t+10]/Cf[t]-1>=thr"""
    den=num=0; wk=[]
    for t in ts:
        m=filt(t); d=int(m.sum()); hit=m&(p.Cf[t+10]/p.Cf[t]-1>=thr); n=int(hit.sum())
        den+=d; num+=n; wk.append((t,d,n))
    return den,num,(100*num/den if den else float('nan')),wk

def f_all(t): return p.main & np.isfinite(p.C[t]) & np.isfinite(p.C[t+10])
def f_trad(t): return f_all(t) & p.traded[t] & (p.C[t]>=3) & (~p.ISST[t])
def f_k1(t): return f_trad(t) & (p.R[t]<0.095)
def f_noprice(t): return f_all(t) & p.traded[t] & (~p.ISST[t]) & (p.R[t]<0.095)
def f_nost(t): return f_all(t) & p.traded[t] & (p.C[t]>=3) & (p.R[t]<0.095)
def f_notraded(t): return f_all(t) & (p.C[t]>=3) & (~p.ISST[t]) & (p.R[t]<0.095)
FILTS=[('ALL_all-stock',f_all),('TRAD_traded+price>=3+nonST',f_trad),('K1plusTRADED_trad+excl-limitup',f_k1),
       ('NOPRICE_drop-price>=3',f_noprice),('NOST_drop-nonST',f_nost),('K1exact_finiteC+price>=3+nonST+excl-limitup',f_notraded)]

# Friday panels, truncated to original window (t+20<=b30 i.e. t+20<T_v2 equiv approx; also t+10<=b30)
for label,ts in [
  ('FRI_K1panel_t>=250_t+20<=2026-11-30',[t for t in range(250,b30-19) if wd[t]==4]),
  ('FRI_oldpanel_t>=60_t+10<=2026-11-30',[t for t in range(60,b30-9) if wd[t]==4]),
  ('FRI_oldexact_t>=60_t<=2026-11-20',[t for t in range(60,p.di['2026-11-20']+1) if wd[t]==4]),
  ('FRI_t>=250_t+10<=2026-11-30',[t for t in range(250,b30-9) if wd[t]==4]),
  ('FRI_t>=60_t+20<=2026-11-30',[t for t in range(60,b30-19) if wd[t]==4]),
  ('FRI_K1exact_t>=250_t<=2026-11-06',[t for t in range(250,p.di['2026-11-06']+1) if wd[t]==4]),
  ('FRI_K1panel_ext_t>=250_t+20<T',[t for t in range(250,T-20) if wd[t]==4]),
  ('DAILY_t>=250_t+10<=2026-11-30',list(range(250,b30-9))),
  ('DAILY_t>=60_t+10<=2026-11-30',list(range(60,b30-9))),
]:
    print(f"PANELDEF1039 {label} entries={len(ts)} first={days[ts[0]]} last={days[ts[-1]]} exit_last={days[ts[-1]+10]}")
    for name,f in FILTS:
        den,num,rate,wk=count(ts,f)
        wm=np.mean([100*n/d for _,d,n in wk if d]) if label.startswith('FRI') else float('nan')
        print(f"RATE1039 {label} {name} den={den} num={num} pooled_pct={rate:.4f} weekly_mean_pct={wm:.4f} inv={den/num if num else float('nan'):.1f}")

# main K1 panel detail
ts=[t for t in range(250,p.di['2026-11-06']+1) if wd[t]==4]
den,num,rate,wk=count(ts,f_notraded)
wr=np.array([100*n/d for _,d,n in wk]); 
print(f"MAIN1039 den={den} num={num} pooled_pct={rate:.4f} weekly_mean_pct={wr.mean():.4f} weekly_sd_pct={wr.std(ddof=1):.4f} weekly_median_pct={np.median(wr):.4f} t_vs0={wr.mean()/(wr.std(ddof=1)/np.sqrt(len(wr))):.2f} weeks={len(ts)} weeks_with_hit={int((wr>0).sum())} avg_hits_per_week={num/len(ts):.2f}")
for c in (0.0025,0.005,0.01):
    d2,n2,r2,_=count(ts,f_notraded,0.50+c); print(f"COST1039 cost={c:.4f} thr={0.50+c:.4f} den={d2} num={n2} pooled_pct={r2:.4f}")
# segments / yearly by entry year
for lab,sel in [('2021-23',lambda y:y<=2023),('2024-26',lambda y:y>=2024)]+[(str(y),lambda yy,y=y:yy==y) for y in range(2021,2027)]:
    sub=[t for t in ts if sel(int(days[t][:4]))]
    if sub:
        d2,n2,r2,_=count(sub,f_notraded); print(f"SEG1039 {lab} weeks={len(sub)} den={d2} num={n2} pooled_pct={r2:.4f}")
# non-overlap every 2nd Friday
d2,n2,r2,_=count(ts[::2],f_notraded); print(f"NONOVERLAP1039 weeks={len(ts[::2])} den={d2} num={n2} pooled_pct={r2:.4f}")
# T+1 open sensitivity
den2=num2=lu=miss=0
for t in ts:
    m=f_notraded(t); o=p.O[t+1]
    miss+=int((m&~np.isfinite(o)).sum()); lu+=int((m&np.isfinite(o)&(o/p.Cf[t]-1>=0.095)).sum())
    mm=m&np.isfinite(o)&(o>0); den2+=int(mm.sum()); num2+=int((mm&(p.Cf[t+10]/o-1>=0.50)).sum())
print(f"T1OPEN1039 den={den2} num={num2} pooled_pct={100*num2/den2:.4f} open_limitup={lu} missing_open={miss}")
# equal-weight benchmark (981 mret: main traded non-bad daily mean Rc)
for lab,bb in [('to2026-11-30',b30),('to2026-12-11',T-1)]:
    eq=np.cumprod(1+p.mret[:bb+1]); print(f"EW1039 {lab} final={eq[-1]:.4f} mdd={float((eq/np.maximum.accumulate(eq)-1).min()):.4f}")
# denominator-gap arithmetic: what denom change moves 0.2217->0.2166 at fixed num etc (illustrative, labelled)
print(f"ARITH1039 fixed_num1762: den_for_0.2217pct={1762/0.002217:.0f} den_for_0.2166pct={1762/0.002166:.0f} ratio={0.002217/0.002166:.4f}")
print("ORIG1039 old: den=766751 num=1661 pooled_pct=0.2166 weekly_mean_pct=0.2172 (15轮csv求和, K1原报告); v2main: den=687993 num=1519 pooled_pct=0.2208 weekly_mean_pct=0.2220")
print("TRIALS1039 trials=1 rerun of K1 (9 panel defs x 6 denominator filts = 54 descriptive cells, 0 search/0 tuning, thresholds inherited); hist ~15000 param sets selection bias not removed")
print("NOTE1039 paper only, no orders; 2026-12-09..11 isST placeholder False unverified (942, ext panel only); Cf dividend adjustment unverified; delisted final-crash completeness unverified; Friday-close entry not executable, T+1-open sensitivity reported; overlapping 10d windows (5d step) hits not independent")
print("DONE1039")
