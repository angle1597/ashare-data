#!/usr/bin/env python3
"""244: slippage sensitivity, single-side cost curve for 62 (cold pool) and W4.
COST CONVENTION (aligned): both original engines subtract ONE roundtrip cost c_rt
from each trade gross return: factor=(1+r-c_rt) [62, 8 slots] / 1+f*(r-c_rt) [W4].
Original headline 0.5% = 0.5% ROUNTRIP total, NOT per side.
This item: single-side s in {0.25,0.5,1,1.5,2}% -> c_rt = 2*s (additive, so that
s=0.25% reproduces the original 0.5%-roundtrip anchor exactly).
Exact multiplicative (1-s)^2 would give c_rt=2s-s^2 (diff <=0.04pp at s=2%); not used,
to keep anchor alignment. Breakeven: uniform c_rt with 30-seed median terminal=1
(bisection, trades repriced; selection is cost-independent), reported also as s=c_rt/2.
Engines copied from helper-236 run.py (62 baseline only) and 116_deep run.py
(W4 fixed params; repo source research/helper/116_w4_exec/run.py, same口径).
Data: ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz (1500x3446).
Trials: 2 strategies x 5 single-side costs (+3 original roundtrip anchors); no search.
"""
import os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
from collections import Counter

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
T, N = C.shape
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]}")
print(f"prefix counter: {dict(Counter(s[:5] for s in syms))}")
for f in ["data/cache_full5_v2.npz","bs_aligned_v2.npz","data/daily_bs.parquet","data/fin_bs.parquet","data/meta.csv"]:
    print(f"dep {f}: exists={os.path.exists(os.path.join(W,f))}")

main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"main-board syms {int(main.sum())}/{N}")
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
base_common = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)


def make_mask(elig):
    def pct(x):
        P = np.full_like(x, np.nan)
        for t in range(T):
            idx = np.where(elig[t])[0]
            if len(idx) < 300: continue
            o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
        return P
    return elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)

P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:,None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

def run(mask_, elig, allow_lu=False, K=8, Hd=10, lag=1, costs=(0.0025,0.005,0.01),
        start="2021-01-04", end="2026-11-30", nsim=30, curve=False):
    s = days.index(next(x for x in days if x >= start)); e = max(i for i,x in enumerate(days) if x <= end)
    cands = [None]*T
    for t in range(s, e):
        if not above[t]: continue
        mm = mask_[t-lag] & traded[t] & elig[t] & (True if allow_lu else ~luS[t])
        idx = np.where(mm)[0]
        if len(idx): cands[t] = idx
    nc = len(costs); fin_ = np.zeros((nsim,nc)); mdd = np.zeros((nsim,nc)); ntr = np.zeros(nsim); curves=[]; all_trades=[]
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K,nc), 1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
        eq = np.zeros((e-s+1,nc)); ntl=0; seed_trades=[]
        for t in range(s, e+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t,i] and not dnS[t,i] or t == e):
                    r = P[t,i]/P[ent[j],i]-1; seed_trades.append((j,float(r),days[ent[j]])); cap[j] *= (1+r-np.array(costs)); hold[j]=-1; ntl+=1
            if t < e and cands[t] is not None:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0); cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            v=cap.copy()
            for j in range(K):
                i=hold[j]
                if i>=0: v[j]=cap[j]*P[t,i]/P[ent[j],i]
            eq[t-s]=v.sum(0)
        fin_[k]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[k]=(eq/pk-1).min(0); ntr[k]=ntl
        all_trades.append(seed_trades)
        if curve: curves.append(eq)
    out=dict(fin=fin_,mdd=mdd,ntr=ntr,yrs=(e-s)/243,s=s,e=e,trades=all_trades)
    if curve: out["curves"]=np.array(curves)
    return out

def summ(o, ci):
    f=o["fin"][:,ci]; md=o["mdd"][:,ci]; med=np.median(f)
    return dict(med=round(float(med),3),p10=round(float(np.percentile(f,10)),3),
                p90=round(float(np.percentile(f,90)),3),mdd_med=round(float(np.median(md)),3),
                ntr=int(np.median(o["ntr"])))


import json, math, os, sys
from collections import defaultdict
import numpy as np
from datetime import date

WORK='/home/hatch/workspace/18w-work'; CAPITAL=10000.0

class Data:
    def __init__(self, cache, bs):
        d=np.load(cache,allow_pickle=False)
        self.O,self.C,self.H,self.L,self.V=(d[k].astype(float) for k in 'OCHLV')
        self.days=[str(x)[:10] for x in d['days']]; self.syms=[str(s) for s in d['syms']]
        self.T,self.N=self.C.shape
        b=np.load(bs,allow_pickle=False); self.ISST=b['isST'].astype(bool)
        assert list(b['days'])==self.days and list(b['syms'])==self.syms
        self.main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in self.syms])
        assert self.main.all()
        Cf=self.C.copy()
        for t in range(1,self.T):
            m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
        self.Cf=Cf
        R=np.zeros_like(self.C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
        self.R=R; self.valid=np.isfinite(self.C)&(np.abs(R)<=0.25)
        self.LU=self.valid&(R>=0.095)
        self.yrs=np.array([int(x[:4]) for x in self.days])
        self.didx={x:i for i,x in enumerate(self.days)}
        H60=np.full_like(self.C,np.nan); L60=np.full_like(self.C,np.nan)
        for t in range(60,self.T):
            H60[t]=np.nanmax(self.H[t-59:t+1],axis=0); L60[t]=np.nanmin(self.L[t-59:t+1],axis=0)
        with np.errstate(invalid='ignore',divide='ignore'):
            self.rp60=(Cf-L60)/(H60-L60)
        print(f'data {cache} T={self.T} N={self.N} {self.days[0]}..{self.days[-1]}',flush=True)
    def _cand_cache(self,rp_thr):
        if not hasattr(self,'_cc'): self._cc={}
        if rp_thr not in self._cc:
            out={}
            for t in range(2,self.T):
                cand=np.where(self.LU[t-1]&~self.LU[t-2]&self.main&self.valid[t-1]&~self.ISST[t-1]
                              &(self.Cf[t-1]>=3)&np.isfinite(self.rp60[t-1])&(self.rp60[t-1]<=rp_thr))[0]
                if len(cand): out[t]=cand
            self._cc[rp_thr]=out
        return self._cc[rp_thr]
    def pool(self,t0,t1):
        if not hasattr(self,'_pool'):
            self._pool={}
            for t in range(1,self.T):
                U=np.where(self.main&self.valid[t-1]&~self.ISST[t-1]&(self.Cf[t-1]>=3))[0]
                self._pool[t]=[int(i) for i in U]
        return {t:self._pool[t] for t in range(max(t0,1),min(t1,self.T))}
    def signals(self,rp_thr,lo,hi,t0,t1):
        """entry day t in [t0,t1); returns dict t->[idx], allpool dict (same口径 as 116)"""
        sig={}
        for t,cand in self._cand_cache(rp_thr).items():
            if t<t0 or t>=t1: continue
            op=self.O[t,cand]/self.Cf[t-1,cand]
            keep=cand[(op>=lo)&(op<=hi)]
            if len(keep): sig[t]=[int(i) for i in keep]
        return sig,self.pool(t0,t1)
    def exit_day(self,en,i,hold):
        x=en+hold
        while x<self.T and (not np.isfinite(self.C[x,i]) or (self.valid[x,i] and self.R[x,i]<=-0.095)):
            x+=1
        return x if x<self.T and np.isfinite(self.C[x,i]) else None
    def lot_fraction(self,p):
        if not np.isfinite(p) or p<=0: return 0.0
        sh=int(CAPITAL//(p*100))*100
        return (sh*p/CAPITAL) if sh>0 else 0.0
    def run_single(self,sig,hold,cost,s_period,e_period,seeds=range(30)):
        runs=[]
        for sd in seeds:
            rng=np.random.default_rng(sd); tl=[]; free=s_period; busy=0
            for en in sorted(sig):
                if en<s_period or en>=e_period:
                    if en<e_period: busy+=1
                    continue
                if en<free: busy+=1; continue
                idx=[i for i in sig[en] if np.isfinite(self.O[en,i])]
                if not idx: continue
                i=int(rng.choice(idx)); x=self.exit_day(en,i,hold)
                if x is None or x<=en: continue
                tl.append(dict(en=en,ex=x,i=int(i))); free=x+1
            taken=[]; free2=s_period
            for tr in tl:
                en,x,i=tr['en'],tr['ex'],tr['i']
                if en<free2: continue
                f=self.lot_fraction(self.O[en,i])
                if f<=0: continue
                taken.append(dict(en=en,ex=x,i=int(i),sym=self.syms[i],entry_date=self.days[en],
                    exit_date=self.days[x],r=float(self.C[x,i]/self.O[en,i]-1),f=float(f),
                    cost=float(cost),hold=int(x-en),yr=int(self.yrs[en])))
                free2=x+1
            eq=1.0
            for tr in taken: eq*=1+tr['f']*(tr['r']-tr['cost'])
            runs.append(dict(seed=int(sd),terminal=float(eq),trades=taken,busy_skips=int(busy)))
        return runs
    def random_runs(self,sig,pool,hold,cost,s_period,e_period):
        runs=[]
        for sd in range(30):
            rng=np.random.default_rng(1000+sd); tl=[]; free=s_period
            for en in sorted(sig):
                if en<s_period or en>=e_period or en<free: continue
                idx=[i for i in pool.get(en,[]) if np.isfinite(self.O[en,i])]
                if not idx: continue
                i=int(rng.choice(idx)); x=self.exit_day(en,i,hold)
                if x is None or x<=en: continue
                tl.append(dict(en=en,ex=x,i=int(i))); free=x+1
            taken=[]; free2=s_period
            for tr in tl:
                en,x,i=tr['en'],tr['ex'],tr['i']
                if en<free2: continue
                f=self.lot_fraction(self.O[en,i])
                if f<=0: continue
                taken.append(dict(en=en,ex=x,i=int(i),sym=self.syms[i],entry_date=self.days[en],
                    exit_date=self.days[x],r=float(self.C[x,i]/self.O[en,i]-1),f=float(f),
                    cost=float(cost),hold=int(x-en),yr=int(self.yrs[en])))
                free2=x+1
            eq=1.0
            for tr in taken: eq*=1+tr['f']*(tr['r']-tr['cost'])
            runs.append(dict(seed=1000+sd,terminal=float(eq),trades=taken))
        return runs
    def ew(self,t0,t1):
        """main-board equal weight daily, eligible prev day, valid today; no cost"""
        fac=1.0; daily={}
        for t in range(max(t0,1),min(t1,self.T)):
            m=self.main&self.valid[t-1]&~self.ISST[t-1]&(self.Cf[t-1]>=3)&self.valid[t]
            r=float(np.mean(self.R[t,m])) if m.sum() else 0.0
            daily[t]=r; fac*=1+r
        return fac,daily
    def event_stats(self,sig,hold):
        ev=[]
        for en,idxs in sig.items():
            for i in idxs:
                x=self.exit_day(en,i,hold)
                if x is not None and x>en and np.isfinite(self.C[x,i]) and np.isfinite(self.O[en,i]):
                    ev.append(float(self.C[x,i]/self.O[en,i]-1))
        ev=np.array(ev)
        if len(ev)<2: return dict(n=int(len(ev)))
        return dict(n=int(len(ev)),mean=round(float(np.mean(ev)),4),median=round(float(np.median(ev)),4),
                    win=round(float(np.mean(ev>0)),3),
                    t=round(float(np.mean(ev)/(np.std(ev,ddof=1)/np.sqrt(len(ev)))),2))

def summarize(runs):
    terms=np.array([r['terminal'] for r in runs])
    med_i=int(np.argsort(terms)[len(terms)//2]); mrun=runs[med_i]
    tr=mrun['trades']; rs=np.array([t['r'] for t in tr]) if tr else np.array([])
    eq=1.0; peak=1.0; mdd=0.0
    for t in tr:
        eq*=1+t['f']*(t['r']-t['cost']); peak=max(peak,eq); mdd=min(mdd,eq/peak-1)
    def seg_prod(years):
        vals=[]
        for r in runs:
            fac=[1+t['f']*(t['r']-t['cost']) for t in r['trades'] if t['yr'] in years]
            vals.append(float(np.prod(fac)) if fac else 1.0)
        return round(float(np.median(vals)),4)
    per_year={}
    for y in sorted(set(t['yr'] for r in runs for t in r['trades'])):
        per_year[str(y)]=seg_prod({y})
    return dict(terminal_median=round(float(np.median(terms)),4),
        terminal_p10=round(float(np.percentile(terms,10)),4),
        terminal_p90=round(float(np.percentile(terms,90)),4),
        n_trades_median=int(np.median([len(r['trades']) for r in runs])),
        median_seed=int(mrun['seed']),median_seed_terminal=round(float(mrun['terminal']),4),
        median_seed_trades=len(tr),max_drawdown_median_seed=round(float(mdd),4),
        win_gross=round(float(np.mean(rs>0)),3) if len(rs) else None,
        mean_trade_gross=round(float(np.mean(rs)),4) if len(rs) else None,
        seg_21_23=seg_prod({2021,2022,2023}),seg_24_26=seg_prod({2024,2025,2026}),
        per_year_median=per_year)

def weekly_t(data,runs_a,runs_b=None,ew_daily=None):
    """median-seed trades grouped by ISO week of entry; log factor diff t"""
    def med_run(runs):
        terms=np.array([r['terminal'] for r in runs]); return runs[int(np.argsort(terms)[len(terms)//2])]
    def wk(trades):
        out={}
        for t in trades:
            y,m,d=map(int,t['entry_date'].split('-')); k=date(y,m,d).isocalendar()[:2]
            out[k]=out.get(k,0.0)+math.log(max(1e-12,1+t['f']*(t['r']-t['cost'])))
        return out
    A=wk(med_run(runs_a)['trades']); res=dict(weeks_a=len(A))
    if runs_b is not None:
        B=wk(med_run(runs_b)['trades']); ks=sorted(set(A)&set(B))
        diff=np.array([A[k]-B[k] for k in ks])
        res.update(weeks_common=len(ks),mean_diff=round(float(np.mean(diff)),4),
            t=round(float(np.mean(diff)/(np.std(diff,ddof=1)/np.sqrt(len(diff)))),2) if len(diff)>1 else None)
    if ew_daily is not None:
        E={}
        for t,r in ew_daily.items():
            y,m,d=map(int,data.days[t].split('-')); k=date(y,m,d).isocalendar()[:2]
            E[k]=E.get(k,0.0)+math.log1p(r)
        ks=sorted(set(A)&set(E)); diff=np.array([A[k]-E[k] for k in ks])
        res.update(ew_weeks_common=len(ks),ew_mean_diff=round(float(np.mean(diff)),4),
            ew_t=round(float(np.mean(diff)/(np.std(diff,ddof=1)/np.sqrt(len(diff)))),2) if len(diff)>1 else None)
    return res

def best_worst(trades,k=10):
    s=sorted(trades,key=lambda t:t['r'])
    def fmt(t): return dict(sym=t['sym'],entry=t['entry_date'],exit=t['exit_date'],
        r_gross=round(t['r'],4),hold_days=t['hold'])
    return [fmt(t) for t in s[-k:][::-1]],[fmt(t) for t in s[:k]]


def eval_scen(runs, cost_fn, f_fn=lambda t: t['f']):
    terms = []; seg = {'21-23': [], '24-26': []}; per_year = defaultdict(list)
    for r in runs:
        eq = 1.0; s1 = s2 = 1.0; yr = defaultdict(lambda: 1.0)
        for t in r['trades']:
            fac = 1 + f_fn(t) * (t['r'] - cost_fn(t)); eq *= fac; yr[t['yr']] *= fac
            if t['yr'] <= 2023: s1 *= fac
            else: s2 *= fac
        terms.append(eq); seg['21-23'].append(s1); seg['24-26'].append(s2)
        for y, v in yr.items(): per_year[y].append(v)
    terms = np.array(terms)
    med_i = int(np.argsort(terms)[len(terms)//2])
    # max drawdown + longest underwater (in trades) on median seed
    eq = peak = 1.0; mdd = 0.0; uw = uw_max = 0
    for t in runs[med_i]['trades']:
        eq *= 1 + f_fn(t) * (t['r'] - cost_fn(t))
        if eq >= peak: peak = eq; uw = 0
        else: uw += 1; uw_max = max(uw_max, uw)
        mdd = min(mdd, eq/peak - 1)
    return dict(median=round(float(np.median(terms)), 4),
                p10=round(float(np.percentile(terms, 10)), 4),
                p90=round(float(np.percentile(terms, 90)), 4),
                seg21_23=round(float(np.median(seg['21-23'])), 4),
                seg24_26=round(float(np.median(seg['24-26'])), 4),
                per_year={str(y): round(float(np.median(v)), 4) for y, v in sorted(per_year.items())},
                median_seed=int(runs[med_i]['seed']), mdd_median_seed=round(float(mdd), 4),
                longest_underwater_trades=int(uw_max))

def breakeven(runs, years=None):
    """uniform roundtrip cost c where median terminal (or segment factor) = 1"""
    def med(c):
        vals = []
        for r in runs:
            fac = [1 + t['f']*(t['r']-c) for t in r['trades'] if years is None or t['yr'] in years]
            vals.append(float(np.prod(fac)) if fac else 1.0)
        return float(np.median(vals))
    lo, hi = -0.02, 0.08
    if med(hi) > 1: return None
    for _ in range(60):
        mid = (lo+hi)/2
        if med(mid) > 1: lo = mid
        else: hi = mid
    return round((lo+hi)/2, 5)


# ================= 244 main =================
SINGLE=[0.0025,0.005,0.01,0.015,0.02]
RT=[2*s for s in SINGLE]                      # roundtrip equivalents
ANCHOR=[0.0025,0.005,0.01]                   # original P2 roundtrip columns
ALLC=sorted(set(ANCHOR+RT+[0.0]))
print("CONVENTION single_side",SINGLE,"roundtrip_equiv",RT,"anchors_rt",ANCHOR)

def breakeven62(trades_list):
    """trades_list: per-seed [(slot,r,entry_date)]; terminal=sum_slot prod(1+r-c)/8"""
    def med(c):
        vals=[]
        for tr in trades_list:
            cap=[1.0/8]*8
            for j,r,_ in tr: cap[j]*=(1+r-c)
            vals.append(sum(cap))
        return float(np.median(vals))
    lo,hi=-0.02,0.10
    if med(hi)>1: return None
    for _ in range(60):
        mid=(lo+hi)/2
        if med(mid)>1: lo=mid
        else: hi=mid
    return round((lo+hi)/2,5)

# ---- 62 ----
elig62 = base_common & main & (Cf>=3) & (~ISST)
mask62 = make_mask(elig62)
s0=days.index("2021-01-04"); e0=max(i for i,x in enumerate(days) if x<="2026-11-30")
cand=mask62[s0:e0+1].sum(1)
print(f"62 cand_mean {cand.mean():.2f} cand_median {np.median(cand):.0f} zero_days {int((cand==0).sum())} window_days {e0-s0+1}")
o62=run(mask62,elig62,costs=tuple(ALLC),curve=True)
for ci,c in enumerate(ALLC):
    print(f"62 RTcost {c} single_equiv {c/2}", summ(o62,ci), flush=True)
for s,c in zip(SINGLE,RT):
    print(f"62 SINGLE {s} RT {c}", summ(o62,ALLC.index(c)), flush=True)
seg1=run(mask62,elig62,costs=tuple(ALLC),end="2023-12-29")
seg2=run(mask62,elig62,costs=tuple(ALLC),start="2024-01-02")
for s,c in zip(SINGLE,RT):
    ci=ALLC.index(c); print(f"62 SINGLE {s} seg21_23",summ(seg1,ci),"seg24_26",summ(seg2,ci),flush=True)
be=breakeven62(o62["trades"]); be1=breakeven62(seg1["trades"]); be2=breakeven62(seg2["trades"])
print(f"62 BREAKEVEN_RT full {be} single {round(be/2,5) if be else None} seg21_23_RT {be1} single {round(be1/2,5) if be1 else None} seg24_26_RT {be2} single {round(be2/2,5) if be2 else None}")
# anchor check vs 236/62 report
print("62 ANCHOR_CHECK rt0.005 med",summ(o62,ALLC.index(0.005))["med"],"(236: 2.535) rt0.0025",summ(o62,ALLC.index(0.0025))["med"],"(3.119) rt0.01",summ(o62,ALLC.index(0.01))["med"],"(1.676)")
# yearly / weekly / bench / random / rolling at original rt0.005 (=single 0.25%)
ci=ALLC.index(0.005); cur=o62["curves"][:,:,ci]; dts=np.array(days[o62["s"]:o62["e"]+1]); yr={}
for y in range(2021,2027):
    idx=np.where([x[:4]==str(y) for x in dts])[0]; i0=max(idx[0]-1,0); i1=idx[-1]
    rr=cur[:,i1]/cur[:,i0]-1 if y>2021 else cur[:,i1]-1
    yr[y]=(round(float(np.median(rr)),3),round(float(np.percentile(rr,10)),3))
print(f"62 yearly_rt0.5% med/p10 {yr}")
lr=np.diff(np.log(np.median(cur,axis=0))); br=mret[o62["s"]+1:o62["e"]+1]; wk={}
for i,dd in enumerate(dts[1:]):
    key=dt.date.fromisoformat(dd).isocalendar()[:2]; wk.setdefault(key,[0.0,0.0]); wk[key][0]+=lr[i]; wk[key][1]+=br[i]
keys=sorted(wk); a=np.array([wk[k][0] for k in keys]); b=np.array([wk[k][1] for k in keys])
tt,pp=stats.ttest_rel(a,b)
print(f"62 weekly_t vs mainEQW n_weeks={len(keys)} mean_wk_excess={np.mean(a-b):.4f} t={tt:.2f} p={pp:.4f}")
bench=float(lvl[e0]/lvl[s0]); bpk=np.maximum.accumulate(lvl[s0:e0+1]); bmdd=float((lvl[s0:e0+1]/bpk-1).min())
print(f"BENCH mainEQW terminal lvl[e]/lvl[s]={bench:.3f} mdd={bmdd:.3f} (62 report 1.346)")
orc=run(elig62,elig62,costs=tuple(ALLC))
for s,c in zip(SINGLE,RT):
    print(f"62 RANDOM SINGLE {s} RT {c}",summ(orc,ALLC.index(c)),flush=True)
cum=1.0; parts={}
for y in range(2023,2027):
    oy=run(mask62,elig62,costs=(0.005,),start=f"{y}-01-01",end=f"{y}-12-31" if y<2026 else "2026-11-30")
    parts[y]=summ(oy,0); cum*=parts[y]["med"]
print(f"62 ROLLING fixed-param yearly standalone rt0.5% {parts} cum_product_of_medians={cum:.3f}")

# ---- W4 ----
D=Data(f'{WORK}/data/cache_full5_v2.npz',f'{WORK}/bs_aligned_v2.npz')
t0=D.didx['2021-01-04']; t1=D.didx['2026-11-30']
sig,pool=D.signals(0.5,0.96,0.97,t0,t1)
print('W4 SIGNALS',sum(len(v) for v in sig.values()),'days',len(sig),flush=True)
print('W4 EVENT',json.dumps(D.event_stats(sig,1)),flush=True)
runs=D.run_single(sig,1,0.005,t0,t1)
print('W4 ntrades_median',int(np.median([len(r['trades']) for r in runs])))
for c in ALLC:
    print(f'W4 RTcost {c} single_equiv {c/2}',json.dumps(eval_scen(runs,lambda t,c=c:c)),flush=True)
for s,c in zip(SINGLE,RT):
    print(f'W4 SINGLE {s} RT {c}',json.dumps(eval_scen(runs,lambda t,c=c:c)),flush=True)
bew=breakeven(runs); bew1=breakeven(runs,{2021,2022,2023}); bew2=breakeven(runs,{2024,2025,2026})
print(f"W4 BREAKEVEN_RT full {bew} single {round(bew/2,5)} seg21_23_RT {bew1} single {round(bew1/2,5)} seg24_26_RT {bew2} single {round(bew2/2,5)}")
for y in range(2021,2027):
    print(f"W4 BREAKEVEN {y} RT {breakeven(runs,{y})}")
print("W4 ANCHOR_CHECK rt0.005 med",eval_scen(runs,lambda t:0.005)["median"],"(116-deep: 3.7996) rt0.0025",eval_scen(runs,lambda t:0.0025)["median"],"(5.3617) rt0.01",eval_scen(runs,lambda t:0.01)["median"],"(1.9034)")
ewf,ewd=D.ew(t0,t1); print('W4 EW 2021-2026-11-30 no cost',round(ewf,4))
rruns=D.random_runs(sig,pool,1,0.005,t0,t1)
for s,c in zip(SINGLE,RT):
    print(f'W4 RANDOM SINGLE {s} RT {c}',json.dumps(eval_scen(rruns,lambda t,c=c:c)),flush=True)
print('W4 WEEKLY_T rt0.005',json.dumps(weekly_t(D,runs,rruns,ewd)))
print("TRIALS: 2 strategies x 5 single-side costs + 3 roundtrip anchors + breakeven bisection; no parameter search")
