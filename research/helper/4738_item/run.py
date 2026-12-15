#!/usr/bin/env python3
"""4738 cold-pool stop-loss sensitivity: none/-8/-12/-15%, pre-fixed 4 arms.
Mechanism hypothesis: low-attention low-position names with firm 20d trend may
re-rate abruptly when attention returns (10d +50% possible); stop may cut
left tail but also shake out before re-rating. Diagnostic only, formal_pass=0.
Basket model: signal T close -> T+1 open buy, hold to entry+10 close (62 Hd=10),
11 overlapping sub-baskets, each new basket invests min(cash, NAV_prev/11),
equal weight within basket; burst cand>20 skip; open gap>=9.5% excluded.
Stop: close/entry_open-1 <= line on E..expiry-1 -> sell next sellable open
(traded and open gap >-9.5% vs prev close), defer otherwise; proceeds to cash
pool immediately (new basket still capped 1/11 NAV). Expiry close sell deferred
if untraded/sealed limit-down. Round-trip cost factor (1-c) at exit.
Prices raw O/C (Cf ffill); ex-div/split distortion not adjusted (unverified).
"""
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw
from collections import defaultdict

d=np.load('/home/hatch/workspace/18w-work/data/cache_full5_v2.npz',allow_pickle=True)
O,C,H,L,V=(d[k].astype(float) for k in 'OCHLV'); days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
bs=np.load('/home/hatch/workspace/18w-work/bs_aligned_v2.npz',allow_pickle=True)
ISST=bs['isST'].astype(float)
assert list(bs['days'].astype(str))==days and list(bs['syms'].astype(str))==syms
T,N=C.shape
main=np.array([s[-6:][:3] in ('600','601','603','605','000','001','002','003') for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)  # 4716/4001 frozen (04_cold lineage)
AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(ISST<0.5)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
    P=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(elig[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P[t,idx]=(o+0.5)/len(idx)
    return P
cand=elig&(pct(r20)>0.6)&(pct(amt20)<=0.2)&(pct(off60)<=0.2)
ai=days.index('2026-12-08')
print(f"panel {days[0]}..{days[-1]} T={T} N={N} main={int(main.sum())}")
print(f"ANCHOR 2026-12-08 elig={int(elig[ai].sum())} cand={int(cand[ai].sum())} codes={[syms[i] for i in np.where(cand[ai])[0]]}")
assert int(elig[ai].sum())==2822 and int(cand[ai].sum())==3, "ANCHOR MISMATCH STOP"
print("anchor_ok=1")

dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
s=next(i for i,x in enumerate(days) if x>='2021-01-04')  # first entry day
e=T-1
# signal days: entry E in [s, e-10] so expiry E+10<=e (deferrals may pass e: then force last close)
signals=[]
for E in range(s,e-9):
    cs=np.where(cand[E-1])[0]
    if len(cs)==0 or len(cs)>20: continue
    buy=[i for i in cs if traded[E,i] and np.isfinite(O[E,i]) and O[E,i]/Cf[E-1,i]-1<0.095]
    if buy: signals.append((E,buy,len(cs)))
print(f"entry_window {days[s]}..{days[e]} baskets={len(signals)} cand_stock_days={sum(x[2] for x in signals)} bought_stock_days={sum(len(x[1]) for x in signals)} burst_skipped_days={sum(1 for E in range(s,e-9) if cand[E-1].sum()>20)}")

def simulate(stop,cost):
    cash=1.0; pos=[]  # dict i,shares,entry_px,E,expiry,state
    nav=np.ones(T); stats=dict(trades=0,stop_trig=0,stop_defer_pos=0,stop_defer_days=0,exp_defer_pos=0,exp_defer_days=0,sell_rets=[],stop_sell_rets=[])
    sig={E:b for E,b,_ in signals}
    for t in range(s,T):
        # sells at open (stop pending)
        for p in list(pos):
            if p.get('sell_open_from') is not None and t>=p['sell_open_from']:
                gap=O[t,p['i']]/Cf[t-1,p['i']]-1 if np.isfinite(O[t,p['i']]) else np.nan
                sellable=traded[t,p['i']] and np.isfinite(gap) and gap>-0.095
                if sellable or t==T-1:
                    px=O[t,p['i']] if sellable else Cf[t,p['i']]
                    cash+=p['shares']*px*(1-cost); stats['trades']+=1
                    r=px/p['entry_px']-1; stats['sell_rets'].append(r); stats['stop_sell_rets'].append(r)
                    if t>p['sell_open_from']: stats['stop_defer_pos']+=1; stats['stop_defer_days']+=t-p['sell_open_from']
                    pos.remove(p)
        # new basket at open
        if t in sig:
            nav_prev=cash+sum(p['shares']*Cf[t-1,p['i']] for p in pos)
            invest=min(cash,nav_prev/11)
            if invest>0:
                per=invest/len(sig[t]); cash-=invest
                for i in sig[t]:
                    pos.append(dict(i=int(i),shares=per/O[t,i],entry_px=O[t,i],E=t,expiry=t+10,sell_open_from=None))
        # close: expiry sells / stop checks
        for p in list(pos):
            i=p['i']
            if p['sell_open_from'] is not None: continue
            if t>=p['expiry']:
                if (traded[t,i] and not dnS[t,i]) or t==T-1:
                    cash+=p['shares']*Cf[t,i]*(1-cost); stats['trades']+=1
                    stats['sell_rets'].append(Cf[t,i]/p['entry_px']-1)
                    if t>p['expiry']: stats['exp_defer_pos']+=1; stats['exp_defer_days']+=t-p['expiry']
                    pos.remove(p)
            elif stop is not None and t>=p['E'] and Cf[t,i]/p['entry_px']-1<=stop:
                p['sell_open_from']=t+1; stats['stop_trig']+=1
        nav[t]=cash+sum(p['shares']*Cf[t,p['i']] for p in pos)
    nav[:s]=1.0
    return nav,stats

def wk_t(nav):
    wk={}
    import datetime
    for t in range(s,T):
        y,w,_=datetime.date.fromisoformat(days[t]).isocalendar(); wk[(y,w)]=nav[t]
    vals=np.array(list(wk.values())); rets=vals[1:]/vals[:-1]-1
    tt=rets.mean()/(rets.std(ddof=1)/np.sqrt(len(rets))) if len(rets)>1 and rets.std(ddof=1)>0 else np.nan
    return rets,tt
def mdd(nav):
    x=nav[s:]; return float(np.min(x/np.maximum.accumulate(x)-1))
def seg(nav,a,b):
    ia=next(i for i,x in enumerate(days) if x>=a); ib=max(i for i,x in enumerate(days) if x<=b)
    base=nav[ia-1] if ia>s else 1.0
    return float(nav[ib]/base)
# control: elig equal-weight daily close-close (Rc zero >25% as 62), no cost
Rc=np.where(bad,0.0,R)
ctrl=np.ones(T)
for t in range(s,T):
    idx=np.where(elig[t-1]&traded[t])[0]
    ctrl[t]=ctrl[t-1]*(1+Rc[t,idx].mean()) if len(idx) else ctrl[t-1]
cre,ct=wk_t(ctrl)
print(f"CONTROL elig_EW terminal={ctrl[-1]:.4f} mdd={mdd(ctrl):.4f} weekly_t={ct:.3f} weeks={len(cre)} seg21_23={seg(ctrl,'2021-01-04','2023-12-31'):.4f} seg24_26={seg(ctrl,'2024-01-01','2026-12-08'):.4f}")
for stop in [None,-0.08,-0.12,-0.15]:
    for cost in [0.0025,0.005,0.01]:
        nav,st=simulate(stop,cost); re,tt=wk_t(nav)
        diff=re-cre; dt=diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff)))
        yrs={y:round(seg(nav,f'{y}-01-01',f'{y}-12-31'),4) for y in range(2021,2027)}
        sr=np.array(st['stop_sell_rets'])
        print(f"STOP {stop} cost={cost:.4f} terminal={nav[-1]:.4f} mdd={mdd(nav):.4f} weekly_t={tt:.3f} diff_t_vs_ctrl={dt:.3f} "
              f"seg21_23={seg(nav,'2021-01-04','2023-12-31'):.4f} seg24_26={seg(nav,'2024-01-01','2026-12-08'):.4f} years={yrs} "
              f"trades={st['trades']} stop_trig={st['stop_trig']} stop_defer_pos={st['stop_defer_pos']} stop_defer_days={st['stop_defer_days']} "
              f"exp_defer_pos={st['exp_defer_pos']} exp_defer_days={st['exp_defer_days']} "
              f"stop_sell_ret_mean={sr.mean() if len(sr) else float('nan'):.4f} stop_sell_ret_min={sr.min() if len(sr) else float('nan'):.4f}")
print("trials=4 pre-fixed stop arms x 3 costs; no optimal-stop selection; formal_pass=0; split_half=not_run")
print("rolling_OOS=not_applicable_diagnostic_no_parameter_fitting")
