#!/usr/bin/env python3
"""1528 R1 pool-split (43_pool_split S9) parameter neighbourhood +-20% heatmap.
Base (frozen, from 18w-work/43_pool_split_tradable_prereg.md):
  Friday pool: limit-ups in prior 40d >=6 AND ret20>=0, price>=3, non-ST(point-in-time),
  Friday not limit-up; split: t+1 limit-up; buy t+2 open (skip sealed +-9.5% open);
  sell entry+5 close (defer on missing/limit-down close, max +20d). T+1 satisfied (hold>=4).
Neighbourhood (+-20%, predeclared, no peak picking):
  heatmap 3x3: lu_count {5,6,7} (=round(6*0.8),6,round(6*1.2)) x lu_lookback {32,40,48}
  one-at-a-time at base: ret_window {16,24} (thr 0 fixed), hold {4,6}
  => 13 distinct configs; x3 costs (0.25/0.5/1%) = 39 evaluations. Trials counted = 13.
Data: local 3y mainboard daily (2023-12-12..2026-12-11) ONLY, shorter than original
2021-2026 v2 window => 2021-23 segment & 3y-train rolling OOS not computable (labelled).
Basket: 1 stock, 10k, 100-share lots, non-overlapping, seeds 0-29 random among candidates.
Paper only. No network.
"""
import numpy as np, pandas as pd, itertools, os
DATA = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
OUTDIR = os.path.dirname(os.path.abspath(__file__))
CAP = 10000.0

df = pd.read_csv(DATA, usecols=["date","code","open","close","prev_close","isST"])
df["code"] = df["code"].astype(str).str.zfill(6)
days = sorted(df["date"].unique()); syms = sorted(df["code"].unique())
di = {d:i for i,d in enumerate(days)}; si = {s:i for i,s in enumerate(syms)}
T, N = len(days), len(syms)
def mat(col):
    m = np.full((T,N), np.nan); m[df["date"].map(di), df["code"].map(si)] = df[col].astype(float); return m
O, C = mat("open"), mat("close")
isST = np.zeros((T,N), bool); v = df["isST"].fillna(0).astype(float).values
isST[df["date"].map(di), df["code"].map(si)] = v > 0
has = np.isfinite(C)
# daily return vs prev close (prev_close col = prior close per manifest; use matrix shift)
Cf = C.copy()
for t in range(1,T):
    m = ~np.isfinite(Cf[t]); Cf[t,m] = Cf[t-1,m]
R = np.zeros((T,N)); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
LU = (R >= np.where(isST, 0.048, 0.095)) & has
yrs = np.array([int(d[:4]) for d in days])
wd = pd.to_datetime(days).weekday.values
print(f"data {days[0]}..{days[-1]} T={T} N={N} rows={len(df)}")

# cumulative LU for any lookback
LUcum = np.vstack([np.zeros((1,N),int), np.cumsum(LU,axis=0)])
def lu_count(t, lb):  # prior lb days excl t: [t-lb, t)
    return LUcum[t]-LUcum[t-lb]

fridays = [t for t in range(T) if wd[t]==4 and t>=48 and t+2+6+20 < T]
print(f"fridays usable={len(fridays)} {days[fridays[0]]}..{days[fridays[-1]]} (warmup48+exit buffer)")

def trades_for(lu_n, lb, ret_w, hold):
    """returns list per friday of (en,ex,i,r_entry,f) + funnel counts"""
    by_day, fun = {}, dict(pool=0, split_t1lu=0, entry_skip=0, exit_void=0, lot0=0, events=0)
    for t in fridays:
        base = has[t] & (C[t]>=3) & (~isST[t]) & (R[t]<0.095)
        pool = base & (lu_count(t,lb)>=lu_n) & (Cf[t]/Cf[t-ret_w]-1>=0)
        fun["pool"] += int(pool.sum())
        sig = np.where(pool & LU[t+1])[0]
        fun["split_t1lu"] += len(sig)
        en = t+2; lst=[]
        for i in sig:
            o = O[en,i]
            if not np.isfinite(o) or o<=0 or abs(o/C[t+1,i]-1)>=0.095:
                fun["entry_skip"]+=1; continue
            ex = en+hold
            while ex < min(en+hold+20,T) and (not np.isfinite(C[ex,i]) or R[ex,i]<=-0.095):
                ex+=1
            if ex>=T or not np.isfinite(C[ex,i]) or R[ex,i]<=-0.095:
                fun["exit_void"]+=1; continue
            sh = int(CAP//(o*100))*100
            if sh<=0: fun["lot0"]+=1; continue
            lst.append((en,ex,int(i),float(C[ex,i]/o-1),float(sh*o/CAP),int(yrs[t]),days[t]))
        fun["events"]+=len(lst); by_day[t]=lst
    return by_day, fun

def basket(by_day, cost, seeds=range(30)):
    terms, dds, seg, yr_f, ntr = [],[],{2023:[],2024:[]},{},[]
    for sd in seeds:
        rng=np.random.default_rng(sd); cap=1.0; peak=1.0; dd=0.0; free=-1; taken=[]
        for t in fridays:
            if t+2<free or not by_day.get(t): continue
            tr = by_day[t][int(rng.integers(len(by_day[t])))]
            taken.append(tr); free=tr[1]+1
            cap *= 1+tr[4]*(tr[3]-cost); peak=max(peak,cap); dd=min(dd,cap/peak-1)
        terms.append(cap); dds.append(dd); ntr.append(len(taken))
        for name,key in (("seg_le2023",lambda y:y<=2023),("seg_ge2024",lambda y:y>=2024)):
            pass
        seg[2023].append(np.prod([1+tr[4]*(tr[3]-cost) for tr in taken if tr[5]<=2023]) if any(tr[5]<=2023 for tr in taken) else np.nan)
        seg[2024].append(np.prod([1+tr[4]*(tr[3]-cost) for tr in taken if tr[5]>=2024]) if any(tr[5]>=2024 for tr in taken) else np.nan)
        for y in (2024,2025,2026):
            yr_f.setdefault(y,[]).append(np.prod([1+tr[4]*(tr[3]-cost) for tr in taken if tr[5]==y]) if any(tr[5]==y for tr in taken) else np.nan)
    q=lambda a,p: float(np.nanpercentile(a,p)) if np.isfinite(a).any() else float('nan')
    return dict(term_med=q(terms,50),term_p10=q(terms,10),term_p90=q(terms,90),
                dd_med=float(np.median(dds)),n_med=float(np.median(ntr)),
                seg_le2023=q(seg[2023],50),seg_ge2024=q(seg[2024],50),
                yr={y:q(yr_f[y],50) for y in yr_f})

def weekly_stats(by_day, cost=0.005):
    wk=[np.mean([tr[3]-cost for tr in by_day[t]]) for t in fridays if by_day.get(t)]
    wk=np.array(wk); tstat=float(wk.mean()/(wk.std(ddof=1)/np.sqrt(len(wk)))) if len(wk)>1 else float('nan')
    ev=[tr[3]-cost for t in fridays for tr in by_day[t]]
    return dict(weeks=len(wk),wk_mean=float(wk.mean()) if len(wk) else float('nan'),wk_t=tstat,
                ev_n=len(ev),ev_mean=float(np.mean(ev)) if ev else float('nan'),
                ev_med=float(np.median(ev)) if ev else float('nan'),
                ev_win=float(np.mean(np.array(ev)>0)) if ev else float('nan'))

configs=[]
for lu_n,lb in itertools.product((5,6,7),(32,40,48)):
    configs.append((f"lu{lu_n}_lb{lb}",lu_n,lb,20,5))
configs += [("retw16",6,40,16,5),("retw24",6,40,24,5),("hold4",6,40,20,4),("hold6",6,40,20,6)]
print(f"TRIALS distinct_configs={len(configs)} cost_evaluations={len(configs)*3}")
results={}
for name,lu_n,lb,rw,hold in configs:
    by,fun = trades_for(lu_n,lb,rw,hold)
    b={c:basket(by,c) for c in (0.0025,0.005,0.01)}; w=weekly_stats(by)
    results[name]=dict(by=by,fun=fun,b=b,w=w,params=(lu_n,lb,rw,hold))
    print(f"{name}: funnel pool={fun['pool']} t1lu={fun['split_t1lu']} entry_skip={fun['entry_skip']} "
          f"exit_void={fun['exit_void']} lot0={fun['lot0']} events={fun['events']} weeks={w['weeks']} "
          f"term@.25/.5/1%={b[0.0025]['term_med']:.4f}/{b[0.005]['term_med']:.4f}/{b[0.01]['term_med']:.4f} "
          f"p10={b[0.005]['term_p10']:.4f} p90={b[0.005]['term_p90']:.4f} dd={b[0.005]['dd_med']:.4f} "
          f"n_med={b[0.005]['n_med']:.0f} seg24-26={b[0.005]['seg_ge2024']:.4f} "
          f"yr24/25/26={b[0.005]['yr'][2024]:.4f}/{b[0.005]['yr'][2025]:.4f}/{b[0.005]['yr'][2026]:.4f} "
          f"ev_mean_net={w['ev_mean']:.4f} ev_med_net={w['ev_med']:.4f} win={w['ev_win']:.3f} wk_t={w['wk_t']:.2f}")

# heatmap csv (term median @0.5%)
rows=[]
for lu_n in (5,6,7):
    row={"lu_count":lu_n}
    for lb in (32,40,48):
        r=results[f"lu{lu_n}_lb{lb}"]; row[f"lb{lb}_term05"]=round(r['b'][0.005]['term_med'],4)
        row[f"lb{lb}_events"]=r['fun']['events']; row[f"lb{lb}_evmean"]=round(r['w']['ev_mean'],4)
    rows.append(row)
pd.DataFrame(rows).to_csv(os.path.join(OUTDIR,"heatmap.csv"),index=False)
print("HEATMAP term_med@0.5% rows=lu_count cols=lookback")
for lu_n in (5,6,7):
    print(lu_n, [round(results[f"lu{lu_n}_lb{lb}"]['b'][0.005]['term_med'],4) for lb in (32,40,48)],
          "events",[results[f"lu{lu_n}_lb{lb}"]['fun']['events'] for lb in (32,40,48)])

# plateau judgement (predeclared thresholds, descriptive)
cells=np.array([results[f"lu{a}_lb{b}"]['b'][0.005]['term_med'] for a in (5,6,7) for b in (32,40,48)])
center=results["lu6_lb40"]['b'][0.005]['term_med']
neigh=np.delete(cells,4)
print(f"PLATEAU center={center:.4f} cells_med={np.median(cells):.4f} cells_min={cells.min():.4f} cells_max={cells.max():.4f} "
      f"neigh_med={np.median(neigh):.4f} neigh_med/center={np.median(neigh)/center:.4f} "
      f"cells>1:{int((cells>1).sum())}/9 cells>=0.8*center:{int((cells>=0.8*center).sum())}/9 center_is_max={bool(center==cells.max())}")
oat=[results[k]['b'][0.005]['term_med'] for k in ("retw16","retw24","hold4","hold6")]
print(f"OAT retw16/retw24/hold4/hold6 term05={[round(x,4) for x in oat]} vs center={center:.4f}")

# controls: equal-weight daily rebal (non-ST, price>=3, has close) over friday window; random from base pool
t0,t1=fridays[0],fridays[-1]+7
elig = has & (~isST) & (Cf>=3)
ew=[]
for t in range(t0+1,min(t1,T)):
    m=elig[t-1]&has[t]; ew.append(np.mean(R[t,m]))
print(f"CONTROL equal_weight {days[t0]}..{days[min(t1,T)-1]} term_gross={np.prod(1+np.array(ew)):.4f} days={len(ew)}")
# random control: base pool (no lu/ret filter, no t+1 split), same t+2 open -> +5 close
rand_by={}
for t in fridays:
    base=np.where(has[t]&(C[t]>=3)&(~isST[t])&(R[t]<0.095))[0]; en=t+2; lst=[]
    for i in base:
        o=O[en,i]
        if not np.isfinite(o) or o<=0 or abs(o/C[t+1,i]-1)>=0.095: continue
        ex=en+5
        while ex<min(en+25,T) and (not np.isfinite(C[ex,i]) or R[ex,i]<=-0.095): ex+=1
        if ex>=T or not np.isfinite(C[ex,i]): continue
        sh=int(CAP//(o*100))*100
        if sh<=0: continue
        lst.append((en,ex,int(i),float(C[ex,i]/o-1),float(sh*o/CAP),int(yrs[t]),days[t]))
    rand_by[t]=lst
rb=basket(rand_by,0.005,seeds=range(1000,1030)); rw_=weekly_stats(rand_by)
print(f"CONTROL random_base term05_med={rb['term_med']:.4f} p10={rb['term_p10']:.4f} p90={rb['term_p90']:.4f} n_med={rb['n_med']:.0f} wk_t={rw_['wk_t']:.2f} ev_mean_net={rw_['ev_mean']:.4f}")
# paired weekly diff: center weekly mean minus random-pool weekly mean
cen=results["lu6_lb40"]['by']
diff=np.array([np.mean([tr[3] for tr in cen[t]])-np.mean([tr[3] for tr in rand_by[t]])
               for t in fridays if cen.get(t) and rand_by.get(t)])
print(f"CONTROL paired_weekly_diff center-random mean={diff.mean():.4f} t={diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))):.2f} weeks={len(diff)}")
print("SEGMENT 2021-23: no usable entries in 3y data (warmup) => nan/未核实; rolling OOS 3y-train: not computable in 3y window => 未核实")
print("DONE 1528")
