#!/usr/bin/env python3
"""W4 shared engine, verbatim口径 from 116 (44_w4_executability.py):
signal t-1 limit-up (>=9.5%), t-2 not, rp60<=thr, main-board, point-in-time
non-ST, price>=3, valid; entry t open with open/prevclose in [lo,hi];
exit close at en+hold (hold=1 => en+1, T+1 executable), defer on missing/
limit-down close. Two-pass run_single (amendment A), 1万, 100股 lot, 30 seeds.
Cost = roundtrip fraction subtracted from gross trade return, lot fraction f."""
import json, math, os, sys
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

# ===== 116-deep W4: breakeven cost / amt-tier slippage / capacity / concentration /
# rolling OOS summary / 2018-2020 pre-sample / failure regimes =====
# Fixed W4 params only (rp60<=0.5, open/prevclose in [0.96,0.97], hold=1 exit en+1 close).
# Selection (seed choice among same-day signals) is cost-independent, so trades are
# selected once per seed and re-priced under each cost/slippage/capacity scenario.
# amt = baostock amount (yuan) from bs_aligned_*.npz aligned to cache days/syms.
# Slippage tier (GUIDE): entry/exit day amt < 1e8 yuan => +0.5% that side, on top of base.
# Capacity: buy amount <= 1% of entry-day amt (ex-post full-day amt, disclosed);
# shares lot-rounded down to 100; uninvested part stays cash (factor 1).
import csv
from collections import defaultdict

def enrich(D, amt, runs):
    for r in runs:
        for t in r['trades']:
            t['amt_en'] = float(amt[t['en'], t['i']]); t['amt_ex'] = float(amt[t['ex'], t['i']])
            t['open'] = float(D.O[t['en'], t['i']])
    return runs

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

# ---------- Part A: v2 2021-2026 fixed W4 ----------
D = Data(f'{WORK}/data/cache_full5_v2.npz', f'{WORK}/bs_aligned_v2.npz')
amt = np.load(f'{WORK}/bs_aligned_v2.npz', allow_pickle=False)['amt'].astype(float)
t0 = D.didx['2021-01-04']; t1 = D.didx['2026-11-30']
sig, pool = D.signals(0.5, 0.96, 0.97, t0, t1)
print('SIGNALS', sum(len(v) for v in sig.values()), 'days', len(sig), flush=True)
print('EVENT', json.dumps(D.event_stats(sig, 1)), flush=True)
runs = enrich(D, amt, D.run_single(sig, 1, 0.005, t0, t1))
for c in (0.0025, 0.005, 0.01):
    print(f'COST {c}', json.dumps(eval_scen(runs, lambda t, c=c: c)), flush=True)
print('BREAKEVEN full', breakeven(runs), 'seg21-23', breakeven(runs, {2021,2022,2023}),
      'seg24-26', breakeven(runs, {2024,2025,2026}), flush=True)
for y in range(2021, 2027):
    print(f'BREAKEVEN {y}', breakeven(runs, {y}), flush=True)
# cost curve
for c in (0, 0.0025, 0.005, 0.0075, 0.01, 0.0125, 0.015, 0.02):
    e = eval_scen(runs, lambda t, c=c: c)
    print(f'COSTCURVE {c} median {e["median"]} seg24_26 {e["seg24_26"]}', flush=True)

def extra_slip(t):
    return 0.005*(1 if t['amt_en'] < 1e8 else 0) + 0.005*(1 if t['amt_ex'] < 1e8 else 0)
alltr = [t for r in runs for t in r['trades']]
print('AMT entry-day median yuan', float(np.median([t['amt_en'] for t in alltr])),
      'frac trades amt_en<1e8', round(float(np.mean([t['amt_en'] < 1e8 for t in alltr])), 4),
      'frac amt_ex<1e8', round(float(np.mean([t['amt_ex'] < 1e8 for t in alltr])), 4),
      'mean extra slip', round(float(np.mean([extra_slip(t) for t in alltr])), 5), flush=True)
for base in (0.0025, 0.005, 0.01):
    print(f'SLIP_TIER base {base} (+0.5%/side if amt<1e8)',
          json.dumps(eval_scen(runs, lambda t, b=base: b + extra_slip(t))), flush=True)

for cap in (100000, 500000, 2000000):
    def f_cap(t, cap=cap):
        budget = min(cap, 0.01*t['amt_en'])
        sh = int(budget//(t['open']*100))*100
        return sh*t['open']/cap if sh > 0 else 0.0
    capped = [t for t in alltr if 0.01*t['amt_en'] < cap]
    print(f'CAPACITY {cap} frac_trades_capped {round(len(capped)/len(alltr),4)} '
          f'mean_f {round(float(np.mean([f_cap(t) for t in alltr])),4)}',
          json.dumps(eval_scen(runs, lambda t: 0.005 + extra_slip(t), f_cap)), flush=True)
    print(f'CAPACITY {cap} base0.5 only',
          json.dumps(eval_scen(runs, lambda t: 0.005, f_cap)), flush=True)

# median seed (0.5% base) concentration / months / streaks / best-worst
base_eval = eval_scen(runs, lambda t: 0.005)
mrun = [r for r in runs if r['seed'] == base_eval['median_seed']][0]
mtr = mrun['trades']
month_log = defaultdict(float)
for t in mtr:
    month_log[t['entry_date'][:7]] += math.log(1 + t['f']*(t['r']-0.005))
total_log = sum(month_log.values())
top3 = sorted(month_log.items(), key=lambda kv: -kv[1])[:3]
print('MEDIAN_SEED', base_eval['median_seed'], 'trades', len(mtr),
      'terminal', round(float(np.prod([1+t['f']*(t['r']-0.005) for t in mtr])), 4), flush=True)
print('TOP3_MONTHS', json.dumps([(m, round(v,4), round(float(math.exp(v)),4)) for m, v in top3]),
      'share_of_total_log', round(sum(v for _, v in top3)/total_log, 4),
      'terminal_ex_top3_months', round(float(math.exp(total_log - sum(v for _, v in top3))), 4),
      'n_months_with_trades', len(month_log), flush=True)
worst_m = sorted(month_log.items(), key=lambda kv: kv[1])[:5]
print('WORST_MONTHS', json.dumps([(m, round(float(math.exp(v)),4)) for m, v in worst_m]), flush=True)
streak = mx = 0
for t in mtr:
    streak = streak+1 if t['r']-0.005 < 0 else 0; mx = max(mx, streak)
print('MAX_CONSEC_LOSS_TRADES median seed net0.5', mx, flush=True)
bw_best, bw_worst = best_worst(mtr)
print('BEST10', json.dumps(bw_best), flush=True)
print('WORST10', json.dumps(bw_worst), flush=True)
# failure regimes, event level (all signals) + median seed
ev = []
for en, idxs in sig.items():
    for i in idxs:
        x = D.exit_day(en, i, 1)
        if x and x > en:
            ev.append(dict(en=en, i=i, r=float(D.C[x,i]/D.O[en,i]-1),
                           amt_en=float(amt[en,i]), yr=D.yrs[en]))
def grp(rows, keyfn):
    g = defaultdict(list)
    for r in rows: g[keyfn(r)].append(r['r'])
    return {k: dict(n=len(v), mean=round(float(np.mean(v)),4),
                    win=round(float(np.mean(np.array(v)>0)),3)) for k, v in sorted(g.items(), key=lambda kv: str(kv[0]))}
print('EVENT_BY_AMT', json.dumps(grp(ev, lambda r: '<1e8' if r['amt_en']<1e8 else ('1-3e8' if r['amt_en']<3e8 else '>=3e8'))), flush=True)
print('EVENT_BY_YEAR', json.dumps(grp(ev, lambda r: int(r['yr']))), flush=True)
ewf, ewd = D.ew(t0, t1)
print('EW 2021-2026-11-30 no cost', round(ewf,4), flush=True)
# market regime: EW cum return prior 20 trading days before entry
ew_days = sorted(ewd); ew_cum = {}
acc = 1.0
for d in ew_days: acc *= 1+ewd[d]; ew_cum[d] = acc
def mkt20(en):
    ds = [d for d in ew_days if d < en]
    if len(ds) < 21: return None
    return ew_cum[ds[-1]]/ew_cum[ds[-21]] - 1
ev_m = [dict(r, m=mkt20(r['en'])) for r in ev]; ev_m = [r for r in ev_m if r['m'] is not None]
print('EVENT_BY_MKT20', json.dumps(grp(ev_m, lambda r: 'mkt20<-3%' if r['m']<-0.03 else ('mkt20>3%' if r['m']>0.03 else 'mkt20 -3..3%'))), flush=True)
rr = D.random_runs(sig, pool, 1, 0.005, t0, t1)
print('RANDOM 0.5', json.dumps(summarize(rr)), flush=True)
print('WEEKLY_T', json.dumps(weekly_t(D, runs, rr, ewd)), flush=True)
here = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(here, 'trades.csv'), 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['sym','entry_date','exit_date','r_gross','f_lot_1w','amt_entry_yuan','amt_exit_yuan',
                'extra_slip_tier','net_r_base0.5_plus_slip','hold_days','yr'])
    for t in mtr:
        w.writerow([t['sym'], t['entry_date'], t['exit_date'], round(t['r'],6), round(t['f'],4),
                    int(t['amt_en']), int(t['amt_ex']), extra_slip(t),
                    round(t['r']-0.005-extra_slip(t),6), t['hold'], t['yr']])
print('WROTE trades.csv median-seed rows', len(mtr), flush=True)

# ---------- Part B: 9y data, 2018-2020 pre-sample + rolling OOS summary ----------
D9 = Data(f'{WORK}/data/cache_full5_9y.npz', f'{WORK}/bs_aligned_9y.npz')
amt9 = np.load(f'{WORK}/bs_aligned_9y.npz', allow_pickle=False)['amt'].astype(float)
def yb(y):
    idx = [i for i, d in enumerate(D9.days) if int(d[:4]) == y]; return idx[0], idx[-1]+1
CAP = D9.didx['2026-11-30']
a0, _ = yb(2018); _, a1 = yb(2020)
sig_pre, _ = D9.signals(0.5, 0.96, 0.97, a0, a1)
print('PRESAMPLE 2018-2020 signals', sum(len(v) for v in sig_pre.values()),
      'days', len(sig_pre), 'event', json.dumps(D9.event_stats(sig_pre, 1)), flush=True)
runs_pre = enrich(D9, amt9, D9.run_single(sig_pre, 1, 0.005, a0, a1))
for c in (0.0025, 0.005, 0.01):
    print(f'PRESAMPLE COST {c}', json.dumps(eval_scen(runs_pre, lambda t, c=c: c)), flush=True)
print('PRESAMPLE BREAKEVEN', breakeven(runs_pre), flush=True)
print('PRESAMPLE SLIP_TIER base0.005',
      json.dumps(eval_scen(runs_pre, lambda t: 0.005 + extra_slip(t))), flush=True)
for y in (2018, 2019, 2020):
    s0, s1 = yb(y); s_y, _ = D9.signals(0.5, 0.96, 0.97, s0, s1)
    r_y = D9.run_single(s_y, 1, 0.005, s0, s1)
    print(f'PRESAMPLE {y} signals {sum(len(v) for v in s_y.values())} event',
          json.dumps(D9.event_stats(s_y, 1)), 'cost0.005',
          json.dumps(eval_scen(r_y, lambda t: 0.005)), flush=True)
ew_pre, _ = D9.ew(a0, a1)
print('EW 2018-2020 no cost', round(ew_pre,4), flush=True)

bands = [(lo,hi) for lo in (0.95,0.96,0.97) for hi in (0.96,0.97,0.98) if lo < hi]
combos = [(rp,lo,hi) for rp in (0.4,0.5,0.6) for lo,hi in bands]
sig_cache = {}
def get_sig9(combo, s0, s1):
    k = (combo, s0, s1)
    if k not in sig_cache: sig_cache[k] = D9.signals(combo[0], combo[1], combo[2], s0, s1)
    return sig_cache[k]
yearly_terms = {'fitted': defaultdict(list), 'fixed': defaultdict(list)}
trials = 0
for test_y in range(2021, 2027):
    tr0, _ = yb(test_y-3); _, tr1 = yb(test_y-1)
    te0, te1 = yb(test_y); te1 = min(te1, CAP)
    train = []
    for combo in combos:
        s_tr, _ = get_sig9(combo, tr0, tr1)
        sm = summarize(D9.run_single(s_tr, 1, 0.005, tr0, tr1)); trials += 1
        train.append((combo, sm['terminal_median']))
    train.sort(key=lambda kv: (-kv[1], abs(kv[0][0]-0.5)+abs(kv[0][1]-0.96)+abs(kv[0][2]-0.97), kv[0]))
    chosen = train[0][0]; base = (0.5, 0.96, 0.97)
    base_rank = [c for c, _ in train].index(base) + 1
    line = dict(test_year=test_y, chosen=chosen, train_median=train[0][1], base_rank=base_rank)
    for label, combo in (('fitted', chosen), ('fixed', base)):
        s_te, _ = get_sig9(combo, te0, te1)
        for c in (0.0025, 0.005, 0.01):
            r_te = D9.run_single(s_te, 1, c, te0, te1); trials += 1
            yearly_terms[label][c].append([r['terminal'] for r in r_te])
            if c == 0.005: line[label+'_med05'] = summarize(r_te)['terminal_median']
        line[label+'_signals'] = sum(len(v) for v in s_te.values())
    print('ROLLING', json.dumps(line), flush=True)
for label in ('fitted', 'fixed'):
    for c in (0.0025, 0.005, 0.01):
        per_seed = [float(np.prod([yearly_terms[label][c][y][sd] for y in range(6)])) for sd in range(30)]
        print(f'ROLLING_STITCHED {label} cost {c} median {round(float(np.median(per_seed)),4)} '
              f'p10 {round(float(np.percentile(per_seed,10)),4)} p90 {round(float(np.percentile(per_seed,90)),4)}', flush=True)
print('TRIALS rolling train+test evals', trials, '(108 train + 36 test, same grid as 117)', flush=True)
print('DONE 116_deep', flush=True)
