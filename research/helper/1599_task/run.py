#!/usr/bin/env python3
"""1599 W4 half-year time robustness. Frozen rule per P1_frozen_rules/report.md.
Data: ~/workspace/18w-work/data/daily_bs.parquet (main board only).
Window entry 2021-01-04..2026-11-30 (frozen FULL21-26 comparability; data to 2026-12-09).
W4: LU[en-1] & ~LU[en-2] & valid & ~isST & Cf>=3 & rp60<=0.5 at en-1;
O[en]/Cf[en-1] in [0.96,0.97] buy open; exit en+1 close, defer if suspended/limit-down;
single slot, 10k lot fraction, seeds 0..29 random pick among same-day signals;
factor = 1 + f*(r - cost). Diagnostic only, no rule change.
"""
import json, math
import numpy as np, pandas as pd
from datetime import date

DATA = '/home/hatch/workspace/18w-work/data/daily_bs.parquet'
CAP = 10000.0
MAIN = ('600','601','603','605','000','001','002','003')

df = pd.read_parquet(DATA, columns=['date','code','open','high','low','close','volume','tradestatus','isST'])
df = df[df.code.str[3:6].isin(MAIN)].copy()
days = sorted(df.date.unique()); syms = sorted(df.code.unique())
T, N = len(days), len(syms)
di = {d:i for i,d in enumerate(days)}; si = {s:i for i,s in enumerate(syms)}
ti = df.date.map(di).to_numpy(); ni = df.code.map(si).to_numpy()
def mat(col):
    m = np.full((T,N), np.nan, dtype=np.float32); m[ti,ni] = df[col].to_numpy(dtype=np.float32); return m
O,C,H,L,V = mat('open'),mat('close'),mat('high'),mat('low'),mat('volume')
ISST = np.zeros((T,N),bool); ISST[ti,ni] = df.isST.to_numpy().astype(bool)
TS = np.zeros((T,N),dtype=np.float32); TS[ti,ni] = df.tradestatus.to_numpy(dtype=np.float32)
NROWS=len(df); del df, ti, ni
susp = (TS==0) | ~(V>0)
for m in (O,C,H,L): m[susp] = np.nan
Cf = C.copy()
for t in range(1,T):
    m = ~np.isfinite(Cf[t]); Cf[t,m] = Cf[t-1,m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; del TS, V
valid = np.isfinite(C) & (np.abs(R)<=0.25)
LU = valid & (R>=0.095)
rp60 = np.full_like(C,np.nan)
from numpy.lib.stride_tricks import sliding_window_view
for a in range(0,N,256):
    b=min(N,a+256)
    hw = sliding_window_view(H[:,a:b],60,axis=0); lw = sliding_window_view(L[:,a:b],60,axis=0)
    with np.errstate(invalid='ignore'):
        h60 = np.nanmax(hw,axis=2); l60 = np.nanmin(lw,axis=2)
    rp60[59:,a:b] = (Cf[59:,a:b]-l60)/(h60-l60)
    del hw,lw,h60,l60
del H,L
s, e = di['2021-01-04'], di['2026-11-30']
yrs = np.array([int(d[:4]) for d in days]); mos = np.array([int(d[5:7]) for d in days])
half = np.array([f"{d[:4]}H{1 if int(d[5:7])<=6 else 2}" for d in days])
iso = [date(int(d[:4]),int(d[5:7]),int(d[8:10])).isocalendar() for d in days]
week = np.array([f"{y}W{w:02d}" for y,w,_ in iso])

def build(strict=False):
    sig, pool = {}, {}
    funnel = dict(cand_days=0, cand=0, kept=0)
    for en in range(s, e+1):
        t = en-1
        cand = np.where(LU[t] & ~LU[t-1] & valid[t] & ~ISST[t] & (Cf[t]>=3)
                        & np.isfinite(rp60[t]) & (rp60[t]<=0.5)
                        & (~LU[t-2] if strict else True))[0]
        if len(cand):
            funnel['cand_days'] += 1; funnel['cand'] += len(cand)
            op = O[en,cand]/Cf[t,cand]
            keep = cand[np.isfinite(op) & (op>=0.96) & (op<=0.97)]
            if len(keep):
                sig[en] = [int(i) for i in keep]; funnel['kept'] += len(keep)
        pool[en] = valid[t] & ~ISST[t] & (Cf[t]>=3)
    return sig, pool, funnel

def exit_defer(en,i):
    x = en+1
    while x < T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x,i]) else None

def lotf(p):
    if not np.isfinite(p) or p<=0: return 0.0
    sh = int(CAP//(p*100))*100
    return sh*p/CAP if sh>0 else 0.0

def run(sig, cost=0.005, seeds=range(30)):
    runs = []
    for sd in seeds:
        rng = np.random.default_rng(sd); eq=1.0; free=s; tr=[]; curve=[1.0]
        for en in sorted(sig):
            if en < free or en > e: continue
            idx = [i for i in sig[en] if np.isfinite(O[en,i])]
            if not idx: continue
            i = int(rng.choice(idx)); x = exit_defer(en,i)
            if x is None or x<=en: continue
            f = lotf(O[en,i])
            if f<=0: continue
            r = float(C[x,i]/O[en,i]-1); fac = 1+f*(r-cost); eq*=fac; curve.append(eq)
            tr.append(dict(en=int(en),ex=int(x),sym=syms[i],r=r,f=float(f),fac=float(fac),
                           net=float(r-cost),half=str(half[en]),yr=int(yrs[en]),week=str(week[en])))
            free = x+1
        runs.append(dict(seed=int(sd),terminal=float(eq),trades=tr,curve=curve))
    return runs

def seg_stats(runs, key, labels):
    out = {}
    for lab in labels:
        terms, ns, wins = [], [], []
        for run_ in runs:
            tr = [t for t in run_['trades'] if str(t[key])==str(lab)]
            terms.append(float(np.prod([t['fac'] for t in tr])) if tr else 1.0)
            ns.append(len(tr)); wins.append(np.mean([t['net']>0 for t in tr]) if tr else np.nan)
        out[str(lab)] = dict(term_med=float(np.median(terms)), term_p10=float(np.percentile(terms,10)),
                             term_p90=float(np.percentile(terms,90)), n_med=float(np.median(ns)),
                             n_min=int(min(ns)), n_max=int(max(ns)),
                             win_med=float(np.nanmedian(wins)) if np.isfinite(wins).any() else None)
    return out

def weekly_t_events(sig, cost=0.005, label_filter=None):
    """Event-level: all signals, weekly mean net return (r-cost), t over signal weeks."""
    byw = {}
    for en, idxs in sig.items():
        if label_filter and not label_filter(en): continue
        for i in idxs:
            x = exit_defer(en,i)
            if x is None: continue
            byw.setdefault(str(week[en]),[]).append(float(C[x,i]/O[en,i]-1-cost))
    wk = np.array([np.mean(v) for v in byw.values()]) if byw else np.array([])
    if len(wk)<2: return dict(nweeks=int(len(wk)), mean=None, t=None)
    return dict(nweeks=int(len(wk)), mean=float(wk.mean()),
                t=float(wk.mean()/(wk.std(ddof=1)/math.sqrt(len(wk)))))

def maxdd(curve):
    c = np.array(curve); peak = np.maximum.accumulate(c)
    return float(np.min(c/peak-1))

sig, pool, funnel = build()
sig_strict, _, funnel_strict = build(strict=True)
res = {}
for cost in (0.0025,0.005,0.01):
    runs = run(sig, cost=cost)
    terms = np.array([r['terminal'] for r in runs])
    res[f'cost_{cost}'] = dict(term_med=float(np.median(terms)), p10=float(np.percentile(terms,10)),
        p90=float(np.percentile(terms,90)), n_med=float(np.median([len(r['trades']) for r in runs])))
runs = run(sig, cost=0.005)
terms = np.array([r['terminal'] for r in runs])
med_run = runs[int(np.argsort(terms)[15])]
halves = [f"{y}H{h}" for y in range(2021,2027) for h in (1,2)]
years = list(range(2021,2027))
half_stats = seg_stats(runs,'half',halves)
for h in halves:
    half_stats[h]['weekly'] = weekly_t_events(sig, label_filter=lambda en,h=h: half[en]==h)
    half_stats[h]['signals'] = int(sum(len(v) for en,v in sig.items() if half[en]==h))
    half_stats[h]['sig_days'] = int(sum(1 for en in sig if half[en]==h))
year_stats = seg_stats(runs,'yr',years)
for y in years:
    year_stats[str(y)]['weekly'] = weekly_t_events(sig, label_filter=lambda en,y=y: yrs[en]==y)
two = {}
for lab, f in (('2021-23',lambda y:y<=2023),('2024-26',lambda y:y>=2024)):
    vals = [float(np.prod([t['fac'] for t in r['trades'] if f(t['yr'])])) if any(f(t['yr']) for t in r['trades']) else 1.0 for r in runs]
    two[lab] = dict(term_med=float(np.median(vals)), p10=float(np.percentile(vals,10)), p90=float(np.percentile(vals,90)))
# losing half runs (median terminal <1)
losing = [half_stats[h]['term_med']<1 for h in halves]
runs_len, cur = [], 0
for x in losing:
    cur = cur+1 if x else 0; runs_len.append(cur)
# event level overall
ev = []
for en, idxs in sig.items():
    for i in idxs:
        x = exit_defer(en,i)
        if x: ev.append(float(C[x,i]/O[en,i]-1))
ev = np.array(ev)
# controls: main-board equal weight daily (valid, nonST, |R|<=0.25), compounded
bench_mask = valid & ~ISST
bench_daily = (np.where(bench_mask, R, 0).sum(1) / np.maximum(bench_mask.sum(1),1)).astype(float)
def bench_term(mask_days):
    v = bench_daily[mask_days]; v = v[np.isfinite(v)]
    return float(np.prod(1+v))
bench = dict(full=bench_term(np.arange(s,e+1)),
             halves={h: bench_term(np.where((half==h)&(np.arange(T)>=s)&(np.arange(T)<=e))[0]) for h in halves},
             two={'2021-23': bench_term(np.where((yrs<=2023)&(np.arange(T)>=s)&(np.arange(T)<=e))[0]),
                  '2024-26': bench_term(np.where((yrs>=2024)&(np.arange(T)>=s)&(np.arange(T)<=e))[0])})
# random control: same signal days, random from pool, seeds 1000..1029
rand_runs = []
for sd in range(1000,1030):
    rng = np.random.default_rng(sd); eq=1.0; free=s; n=0
    for en in sorted(sig):
        if en < free or en > e: continue
        idx = np.where(pool[en] & np.isfinite(O[en]))[0].tolist()
        if not idx: continue
        i = int(rng.choice(idx)); x = exit_defer(en,i)
        if x is None or x<=en: continue
        f = lotf(O[en,i])
        if f<=0: continue
        eq *= 1+f*(float(C[x,i]/O[en,i]-1)-0.005); n+=1; free=x+1
    rand_runs.append(dict(seed=sd,terminal=float(eq),n=n))
rand_terms = np.array([r['terminal'] for r in rand_runs])
logdiff = np.log(terms)-np.log(rand_terms)
diff_t = float(logdiff.mean()/(logdiff.std(ddof=1)/math.sqrt(len(logdiff))))
strict_runs = run(sig_strict, cost=0.005)
strict_terms = np.array([r['terminal'] for r in strict_runs])

out = dict(
  data=dict(rows=int(NROWS), codes=int(N), days=[days[0],days[-1]], window=[days[s],days[e]],
            suspended_cells=int(susp.sum())),
  funnel=funnel, funnel_strict=funnel_strict,
  signal_days=len(sig), signals=int(sum(len(v) for v in sig.values())),
  costs=res, terminal_med=float(np.median(terms)), p10=float(np.percentile(terms,10)),
  p90=float(np.percentile(terms,90)), n_trades_med=float(np.median([len(r['trades']) for r in runs])),
  med_seed=int(med_run['seed']), maxdd_medseed=maxdd(med_run['curve']),
  maxdd_worst=float(min(maxdd(r['curve']) for r in runs)),
  halves=half_stats, years=year_stats, two=two,
  losing_halves=[h for h,x in zip(halves,losing) if x],
  longest_losing_run=int(max(runs_len) if runs_len else 0),
  current_losing_run=int(runs_len[-1] if runs_len else 0),
  weekly_overall=weekly_t_events(sig),
  event=dict(n=int(len(ev)), mean=float(ev.mean()), median=float(np.median(ev)),
             win=float(np.mean(ev>0)),
             t=float(ev.mean()/(ev.std(ddof=1)/math.sqrt(len(ev))))),
  bench=bench,
  random=dict(term_med=float(np.median(rand_terms)), p10=float(np.percentile(rand_terms,10)),
              p90=float(np.percentile(rand_terms,90)), logdiff_mean=float(logdiff.mean()), diff_t=diff_t),
  strict=dict(signals=int(sum(len(v) for v in sig_strict.values())),
              term_med=float(np.median(strict_terms)), p10=float(np.percentile(strict_terms,10)),
              p90=float(np.percentile(strict_terms,90))),
)
print(json.dumps(out, ensure_ascii=False, indent=1))
with open(__file__.rsplit('/',1)[0]+'/results.json','w') as fh:
    json.dump(out, fh, ensure_ascii=False, indent=1)
