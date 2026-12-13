#!/usr/bin/env python3
"""HELPER_TODO 1539: financial-loss exclusion on/off, 2 cells only, no scan.
Base = cold-pool candidate identical to item1534 baseline cell (cap inf, hold10):
 main board, price>=3, point-in-time isST excluded, no |daily ret|>25% in 60d,
 >=60 traded days in panel, 20d turnover observed >=15d (1534 eligibility);
 candidate = r20 cross-section top40% & amt20(close*vol proxy) lowest20% &
 drawdown-from-60d-high deepest20%; 8 slots equal weight, no TP/SL;
 market gate = entry-day main-board EW level > 20d MA; signal T close,
 buy T+1 close, sell after 10 trading days at close, defer if limit-down/
 suspended, force-close last day. Costs {0.25,0.5,1}%, 30 seeds, same seeds
 both cells. Controls: main-board EW + random-elig same-shape.
Loss field (point-in-time): repo research/data/cache_fin_bs.parquet
 (baostock query_profit_data via fetch_fin.py: code,pubDate,statDate,
 netProfit cumulative YTD). Local copy ~/workspace/ashare-data/research/data/
 cache_fin_bs.parquet, size identical to repo file (4296161 bytes, checked
 2026-12-13 via PAT get-file metadata; content empty >1MB so bytes unverified).
Cell A: no loss exclusion. Cell B: exclude candidate if, at signal day T,
 latest report with pubDate<=T (tie: max statDate) has netProfit<0.
 Unknown (no report yet / netProfit blank) kept in B, share printed.
 No future reports, no current-name ST deletion. Only 2 cells pre-fixed.
Data: local 3y daily 2023-12-12..2026-12-11, unadjusted (1534 deviations).
Needs pyarrow for parquet: pip install pyarrow (this run: /tmp/pylibs1539).
Trials: 2 cells x 3 costs x 30 seeds; base rule prior ~15,000 sets (62/1525).
"""
import os, sys, json
if os.path.isdir("/tmp/pylibs1539"):
    sys.path.insert(0, "/tmp/pylibs1539")
import numpy as np, pandas as pd

F = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
FIN = os.path.expanduser("~/workspace/ashare-data/research/data/cache_fin_bs.parquet")
df = pd.read_csv(F, usecols=["date","symbol","open","high","low","close","volume","isST","turnover"])
days = sorted(df.date.unique()); syms = sorted(df.symbol.unique())
T, N = len(days), len(syms)
di = {d:i for i,d in enumerate(days)}; si = {s:i for i,s in enumerate(syms)}
def mat(col):
    m = np.full((T,N), np.nan)
    m[df.date.map(di).values, df.symbol.map(si).values] = df[col].values
    return m
O,H,L,C,V,TURN = mat("open"),mat("high"),mat("low"),mat("close"),mat("volume"),mat("turnover")
ISST = mat("isST")
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]} rows={len(df)}")

# --- point-in-time loss mask from fin parquet ---
import pyarrow.parquet as pq
fin = pq.read_table(FIN, columns=["code","pubDate","statDate","netProfit"]).to_pylist()
print(f"FIN rows={len(fin)} codes={len(set(r['code'] for r in fin))} "
      f"pubDate {min(r['pubDate'] for r in fin)}..{max(r['pubDate'] for r in fin)} "
      f"statDate {min(r['statDate'] for r in fin)}..{max(r['statDate'] for r in fin)} "
      f"size={os.path.getsize(FIN)}")
by_code = {}
for r in fin:
    by_code.setdefault(r["code"], []).append(r)
LOSS = np.zeros((T,N), bool); KNOWN = np.zeros((T,N), bool)
days_arr = np.array(days)
n_matched = 0
for s in syms:
    code = s[:2] + "." + s[2:]
    rows = by_code.get(code)
    if not rows:
        continue
    n_matched += 1
    rows = sorted(rows, key=lambda r: (r["pubDate"], r["statDate"]))
    pubs = np.array([r["pubDate"] for r in rows])
    vals = []
    for r in rows:
        try: vals.append(float(r["netProfit"]))
        except (TypeError, ValueError): vals.append(np.nan)
    vals = np.array(vals)
    idx = np.searchsorted(pubs, days_arr, side="right") - 1  # latest pubDate<=T
    ok = idx >= 0
    v = np.where(ok, vals[np.maximum(idx,0)], np.nan)
    KNOWN[:, si[s]] = ok & np.isfinite(v)
    LOSS[:, si[s]] = KNOWN[:, si[s]] & (v < 0)
print(f"FIN matched symbols={n_matched}/{N} loss_stockdays_all={int(LOSS.sum())} "
      f"known_stockdays_all={int(KNOWN.sum())}/{T*N}")

main = np.array([s[2:5] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1,T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x,w):
    cs = np.cumsum(x,0,dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad,61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT,20)/20
turn_ok = np.isfinite(TURN)
turn20 = rsum(np.where(turn_ok,TURN,0.0),20)/np.maximum(rsum(turn_ok,20),1)
turn20[rsum(turn_ok,20) < 15] = np.nan
r20 = np.full_like(C,np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C,np.nan); hi60[59:] = np.nanmax(sw(Hf,60,axis=0),axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded,0)
elig = main & traded & (nhist>=60) & (Cf>=3) & (ISST==0) & (bad60==0) \
       & np.isfinite(r20) & np.isfinite(off60) & (amt20>0) & np.isfinite(turn20)
def pct(x):
    P = np.full_like(x,np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t,idx])); P[t,idx] = (o+0.5)/len(idx)
    return P
r20p, amtp, offp = pct(r20), pct(amt20), pct(off60)
base_mask = elig & (r20p>0.6) & (amtp<=0.2) & (offp<=0.2)
P = np.cumprod(1+Rc,axis=0)
m = main & traded & ~bad & (np.arange(T)[:,None]>0) & (ISST==0)
mret = np.array([Rc[t,m[t]].mean() if m[t].any() else 0.0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl>ma

COSTS = np.array([0.0025,0.005,0.01]); HOLD = 10
S = 61; E = T-1
print(f"ENTRY window {days[S]}..{days[E]} ({E-S+1} days) gate_open_days={int(above[S:E].sum())}/{E-S}")
elig_cnt = elig[S-1:E].sum(1)
print(f"FUNNEL elig/day median={np.median(elig_cnt):.0f} mean={elig_cnt.mean():.1f}")
# funnel for loss filter on signal days
sig = slice(S-1, E-1)
b = base_mask[sig]
print(f"FUNNEL base cand_stockdays={int(b.sum())} cand/day median={np.median(b.sum(1)):.1f} "
      f"zero_days={int((b.sum(1)==0).sum())}/{b.shape[0]}")
print(f"FUNNEL base&loss={int((b&LOSS[sig]).sum())} share={float((b&LOSS[sig]).sum()/b.sum()):.4f} "
      f"base&unknown={int((b&~KNOWN[sig]).sum())} share={float((b&~KNOWN[sig]).sum()/b.sum()):.4f} "
      f"base&known_profit={int((b&KNOWN[sig]&~LOSS[sig]).sum())}")
bB = b & ~LOSS[sig]
print(f"FUNNEL cellB cand_stockdays={int(bB.sum())} cand/day median={np.median(bB.sum(1)):.1f} "
      f"zero_days={int((bB.sum(1)==0).sum())}/{bB.shape[0]}")
e_ = elig[sig]
print(f"FUNNEL elig&loss share={float((e_&LOSS[sig]).sum()/e_.sum()):.4f} "
      f"elig&unknown share={float((e_&~KNOWN[sig]).sum()/e_.sum()):.4f}")

def run(mask_, nsim=30, seed0=0):
    cands = [None]*T
    for t in range(S,E):
        if not above[t]: continue
        idx = np.where(mask_[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx): cands[t] = idx
    nc = len(COSTS); curves = np.zeros((nsim,E-S+1,nc)); ntr = np.zeros(nsim)
    for k in range(nsim):
        rng = np.random.default_rng(seed0+k)
        cap = np.full((8,nc),1.0/8); hold=[-1]*8; ent=[0]*8; exd=[0]*8; ntl=0
        for t in range(S,E+1):
            for j in range(8):
                i = hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==E):
                    r = P[t,i]/P[ent[j],i]-1; cap[j] *= (1+r-COSTS); hold[j]=-1; ntl+=1
            if t<E and cands[t] is not None:
                free=[j for j in range(8) if hold[j]<0]
                if free:
                    held={h for h in hold if h>=0}
                    cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+HOLD
            eq = cap.sum(0).copy()
            for j in range(8):
                if hold[j]>=0: eq += cap[j]*(P[t,hold[j]]/P[ent[j],hold[j]]-1)
            curves[k,t-S] = eq
        ntr[k]=ntl
    return curves, ntr

def summ(curves):
    fin = curves[:,-1,:]; out = {}
    for ci,c in enumerate(COSTS):
        v = fin[:,ci]
        out[str(c)] = dict(med=round(float(np.median(v)),4), p10=round(float(np.percentile(v,10)),4),
                           p90=round(float(np.percentile(v,90)),4))
    med_curve = np.median(curves[:,:,1],axis=0)
    peak = np.maximum.accumulate(med_curve)
    out["mdd_medcurve_05"] = round(float((med_curve/peak-1).min()),4)
    mdds=[(curves[k,:,1]/np.maximum.accumulate(curves[k,:,1])-1).min() for k in range(curves.shape[0])]
    out["mdd_seedmed_05"] = round(float(np.median(mdds)),4)
    def ratio(d0,d1):
        i0 = max(i for i,d in enumerate(days) if d<=d0)-S
        i1 = max(i for i,d in enumerate(days) if d<=d1)-S
        base = np.ones(curves.shape[0]) if i0<0 else curves[:,i0,1]
        return round(float(np.median(curves[:,i1,1]/base)),4)
    out["seg_2024_2025_05"] = round(float(np.median(
        curves[:,max(i for i,d in enumerate(days) if d<="2025-12-31")-S,1])),4)
    out["seg_2026_05"] = ratio("2025-12-31",days[E])
    out["year_05"] = {y: ratio(f"{y-1}-12-31", f"{y}-12-31") for y in (2025,2026)}
    out["year_2024_partial_05"] = round(float(np.median(
        curves[:,max(i for i,d in enumerate(days) if d<="2024-12-31")-S,1])),4)
    wk = pd.Series(med_curve,index=pd.to_datetime(days[S:E+1])).resample("W-FRI").last().dropna()
    ew = pd.Series(lvl[S:E+1],index=pd.to_datetime(days[S:E+1])).resample("W-FRI").last().dropna()
    d = (wk.pct_change()-ew.pct_change()).dropna()
    out["weekly_t_vs_ew"] = round(float(d.mean()/(d.std(ddof=1)/np.sqrt(len(d)))),3)
    out["weeks"] = int(len(d)); out["wk_excess_mean"] = round(float(d.mean()),5)
    return out

ew_fin = float(lvl[E]/lvl[S-1]); ew_curve = lvl[S:E+1]/lvl[S-1]
ew_mdd = float((ew_curve/np.maximum.accumulate(ew_curve)-1).min())
print(f"CONTROL equal_weight fin={ew_fin:.4f} mdd={ew_mdd:.4f} window {days[S]}..{days[E]} (gross, no cost)")

results = {}; curves_by = {}
for name, mask_ in [("A_no_exclusion", base_mask), ("B_exclude_loss", base_mask & ~LOSS)]:
    curves, ntr = run(mask_)
    curves_by[name] = curves
    s = summ(curves); s["ntr_med"]=float(np.median(ntr)); s["ntr_min"]=int(ntr.min()); s["ntr_max"]=int(ntr.max())
    results[name] = s
    print(f"CELL {name}: ntr_med={s['ntr_med']:.0f} fin_med 0.25/0.5/1% = "
          f"{s['0.0025']['med']}/{s['0.005']['med']}/{s['0.01']['med']} "
          f"p10_05={s['0.005']['p10']} p90_05={s['0.005']['p90']} mdd05={s['mdd_seedmed_05']} "
          f"seg24-25={s['seg_2024_2025_05']} seg26={s['seg_2026_05']} wk_t={s['weekly_t_vs_ew']}")

# paired-seed final-value diff B-A (same seeds) + weekly diff t of median curves
for ci,c in enumerate(COSTS):
    d = curves_by["B_exclude_loss"][:,-1,ci] - curves_by["A_no_exclusion"][:,-1,ci]
    print(f"DIFF B-A cost={c}: median={np.median(d):.4f} mean={d.mean():.4f} "
          f"p10={np.percentile(d,10):.4f} p90={np.percentile(d,90):.4f} B>A seeds={int((d>0).sum())}/30")
medA = np.median(curves_by["A_no_exclusion"][:,:,1],axis=0)
medB = np.median(curves_by["B_exclude_loss"][:,:,1],axis=0)
idx = pd.to_datetime(days[S:E+1])
wkA = pd.Series(medA,index=idx).resample("W-FRI").last().dropna()
wkB = pd.Series(medB,index=idx).resample("W-FRI").last().dropna()
dd = (wkB.pct_change()-wkA.pct_change()).dropna()
print(f"DIFF weekly B-A (median curves,0.5%): weeks={len(dd)} mean={dd.mean():.5f} "
      f"t={dd.mean()/(dd.std(ddof=1)/np.sqrt(len(dd))):.3f}")

curves_r, ntr_r = run(elig)
sr = summ(curves_r)
print(f"CONTROL random_elig_H10_gate ntr_med={np.median(ntr_r):.0f} fin_med "
      f"{sr['0.0025']['med']}/{sr['0.005']['med']}/{sr['0.01']['med']} p10_05={sr['0.005']['p10']} mdd05={sr['mdd_seedmed_05']}")
print("\nJSON "+json.dumps({"ew_fin":round(ew_fin,4),"ew_mdd":round(ew_mdd,4),
      "random_H10":sr,"cells":results},ensure_ascii=False))
print("TRIALS cells=2 (A no-exclusion, B exclude-loss) x 3 costs x 30 seeds; "
      "base rule prior ~15000 sets (item62/1525); no parameter scan")
