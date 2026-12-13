#!/usr/bin/env python3
"""HELPER_TODO 1556: cold-pool gate-closed opportunity cost in 2026.
Counterfactual ONLY (diagnostic, gate NOT changed): BASE = item62 D+gate lag1
exactly as 1534/1551 (main board, price>=3, PIT isST excl, no |ret|>25% in 60d,
>=60 traded days, finite turn20; cand = r20 top40% & amt20 lowest20% & off60
deepest20%; 8 slots, signal T close, buy T+1 close, hold 10d close, defer
limit-down/suspended, gate = entry-day EW level > 20d MA).
FORCED26 = identical except gate ignored on 2026 entry days only (forced open
on 2026 gate-closed days; pre-2026 still gated). Same seeds 0..29, same
rng.choice slot-filling mechanism, so BASE must replicate 2.2559 @0.5%.
Costs 0.25/0.5/1% x 30 seeds x 2 configs; no new parameters searched.
Event layer: 2026 entry candidates split gate-open vs gate-closed, 10d fwd.
Data: local 3y daily 2023-12-12..2026-12-11 unadjusted; isST missing last
3 days -> ineligible at entry (as 1534/1551). Base rule from ~15,000 sets.
"""
import os, json, datetime
import numpy as np, pandas as pd

F = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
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

COSTS = np.array([0.0025,0.005,0.01]); Hd = 10; S = 61; E = T-1
yr = np.array([int(d[:4]) for d in days])
print(f"ENTRY window {days[S]}..{days[E]} gate_open={int(above[S:E].sum())}/{E-S}")
print(f"FUNNEL elig/day median={np.median(elig[S-1:E].sum(1)):.0f} "
      f"cand_stockdays={int(base_mask[S-1:E-1].sum())} cand/day med={np.median(base_mask[S-1:E-1].sum(1)):.1f} "
      f"zero_days={int((base_mask[S-1:E-1].sum(1)==0).sum())}/{E-S}")

entry_cand = [None]*T
for t in range(S,E):
    entry_cand[t] = np.where(base_mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]

def run(forced26=False, nsim=30):
    nc = len(COSTS); curves = np.zeros((nsim,E-S+1,nc))
    occ = np.zeros((nsim,E-S+1)); trades = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((8,nc),1.0/8); hold=[-1]*8; ent=[0]*8; exd=[0]*8; ent_gate=[True]*8
        for t in range(S,E+1):
            for j in range(8):
                i = hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==E):
                    r = P[t,i]/P[ent[j],i]-1; cap[j] *= (1+r-COSTS)
                    trades.append((k,ent[j],t,r,bool(ent_gate[j]))); hold[j]=-1
            allow = above[t] or (forced26 and yr[t]==2026)
            if t<E and allow and len(entry_cand[t]):
                free=[j for j in range(8) if hold[j]<0]
                if free:
                    held={h for h in hold if h>=0}
                    cl=[i for i in entry_cand[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick):
                        hold[j]=int(i); ent[j]=t; exd[j]=t+Hd; ent_gate[j]=bool(above[t])
            occ[k,t-S] = sum(1 for h in hold if h>=0)/8
            eq = cap.sum(0).copy()
            for j in range(8):
                if hold[j]>=0: eq += cap[j]*(P[t,hold[j]]/P[ent[j],hold[j]]-1)
            curves[k,t-S] = eq
    return curves, occ, pd.DataFrame(trades, columns=["seed","ent","ext","r","gate_open"])

res = {}
for name, f26 in [("BASE",False),("FORCED26",True)]:
    curves, occ, tr = run(f26)
    tr["ent_yr"] = yr[tr.ent.values]; tr["hold_d"] = tr.ext-tr.ent
    res[name] = dict(curves=curves, occ=occ, tr=tr)

def idx_le(d): return max(i for i,x in enumerate(days) if x<=d)
bounds = {"2024":(S-1, idx_le("2024-12-31")), "2025":(idx_le("2024-12-31"), idx_le("2025-12-31")),
          "2026":(idx_le("2025-12-31"), E), "2024-2025":(S-1, idx_le("2025-12-31")),
          "FULL":(S-1, E)}
def seg_ratio(curves, ci, a, b):
    base = np.ones(curves.shape[0]) if a<S else curves[:,a-S,ci]
    return curves[:,b-S,ci]/base

out = {}
for name in res:
    curves = res[name]["curves"]; out[name] = {}
    for bname,(a,b) in bounds.items():
        seg = {f"c{c}": round(float(np.median(seg_ratio(curves,ci,a,b))),4) for ci,c in enumerate(COSTS)}
        nd = b-a
        out[name][bname] = dict(days=int(nd), seg=seg,
            ann05=round(float(np.median(seg_ratio(curves,1,a,b)))**(242/nd),4),
            p10_05=round(float(np.percentile(seg_ratio(curves,1,a,b),10)),4),
            p90_05=round(float(np.percentile(seg_ratio(curves,1,a,b),90)),4),
            ew=round(float(lvl[b]/lvl[a]),4))
        print(f"SEG {name} {bname} days={nd} 0.25/0.5/1%={seg['c0.0025']}/{seg['c0.005']}/{seg['c0.01']} "
              f"ann05={out[name][bname]['ann05']} p10/p90_05={out[name][bname]['p10_05']}/{out[name][bname]['p90_05']} EW={out[name][bname]['ew']}")
    mdd = [(curves[k,:,1]/np.maximum.accumulate(curves[k,:,1])-1).min() for k in range(30)]
    out[name]["mdd05_med"] = round(float(np.median(mdd)),4)
    print(f"FIN {name} med05={out[name]['FULL']['seg']['c0.005']} MDD05_seedmed={out[name]['mdd05_med']}")
print("REPLICATION BASE 0.25/0.5/1% expect 2.4993/2.2559/1.8370, seg24-25@0.5=1.9409 seg26@0.5=1.1574")

# paired forced-base diffs per seed (same seed)
for bname,(a,b) in bounds.items():
    for ci,c in enumerate(COSTS):
        d = seg_ratio(res["FORCED26"]["curves"],ci,a,b) - seg_ratio(res["BASE"]["curves"],ci,a,b)
        ratio = seg_ratio(res["FORCED26"]["curves"],ci,a,b)/seg_ratio(res["BASE"]["curves"],ci,a,b)
        print(f"DIFF {bname} cost={c}: forced-base seg med={np.median(d):+.4f} p10={np.percentile(d,10):+.4f} p90={np.percentile(d,90):+.4f} "
              f"ratio_med={np.median(ratio):.4f} seeds_forced_better={int((d>0).sum())}/30")

# weekly t: week-end log returns, per-seed t vs EW and forced-base paired diff
wk_key = []
for t in range(S,E+1):
    iso = datetime.date.fromisoformat(days[t]).isocalendar()
    wk_key.append((iso[0],iso[1]))
wk_ends = [i for i in range(len(wk_key)) if i==len(wk_key)-1 or wk_key[i+1]!=wk_key[i]]
wk_t_idx = [S+i for i in wk_ends]
def weekly_log(curve_1d):  # curve over S..E
    v = np.log(curve_1d[wk_ends]); return np.diff(v)
ew_wk = np.diff(np.log(lvl[wk_t_idx]))
wk_yr = np.array([yr[t] for t in wk_t_idx[1:]])
def tstat(x):
    x = np.asarray(x); return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>2 and x.std(ddof=1)>0 else float('nan')
for label, mask in [("FULL", np.ones(len(wk_yr),bool)), ("2026", wk_yr==2026)]:
    for name in res:
        ts = [tstat(weekly_log(res[name]["curves"][k,:,1])[mask]-ew_wk[mask]) for k in range(30)]
        print(f"WEEKLY_T {label} {name} vsEW @0.5%: weeks={int(mask.sum())} t_seedmed={np.median(ts):.3f} t_p10={np.percentile(ts,10):.3f} t_p90={np.percentile(ts,90):.3f}")
    dts = [tstat(weekly_log(res["FORCED26"]["curves"][k,:,1])[mask]-weekly_log(res["BASE"]["curves"][k,:,1])[mask]) for k in range(30)]
    dwk_mean = [float((weekly_log(res["FORCED26"]["curves"][k,:,1])[mask]-weekly_log(res["BASE"]["curves"][k,:,1])[mask]).mean()) for k in range(30)]
    print(f"WEEKLY_T {label} FORCED26-BASE paired @0.5%: weeks={int(mask.sum())} t_seedmed={np.median(dts):.3f} "
          f"mean_wk_logdiff_med={np.median(dwk_mean):+.5f}")

# 2026 funnel + occupancy + trades
et26 = [t for t in range(S,E) if yr[t]==2026]
open26 = [t for t in et26 if above[t]]; closed26 = [t for t in et26 if not above[t]]
for label, tt in [("open",open26),("closed",closed26)]:
    cand = np.array([len(entry_cand[t]) for t in tt])
    print(f"FUNNEL2026 gate_{label}: days={len(tt)} cand_stockdays={int(cand.sum())} cand/day mean={cand.mean():.2f} med={np.median(cand):.0f} zero_cand_days={int((cand==0).sum())}")
for name in res:
    occ26 = res[name]["occ"][:,[t-S for t in range(S,E+1) if yr[t]==2026]]
    tr = res[name]["tr"]; sub = tr[tr.ent_yr==2026]
    per_seed = sub.groupby("seed").size().reindex(range(30),fill_value=0)
    print(f"OCC2026 {name}: occ_mean={occ26.mean():.4f} occ_med={np.median(occ26):.4f} full_share={(occ26>=0.999).mean():.4f} "
          f"trades2026/seed_med={np.median(per_seed):.0f} hold_d_mean={sub.hold_d.mean():.2f} last_entry={days[sub.ent.max()]}")
    for glabel, gval in [("gate_open_entry",True),("gate_closed_entry",False)]:
        s2 = sub[sub.gate_open==gval]
        if len(s2):
            ps = s2.groupby("seed").size().reindex(range(30),fill_value=0)
            print(f"TRADES2026 {name} {glabel}: n/seed_med={np.median(ps):.0f} pooled={len(s2)} gross mean={s2.r.mean():+.4f} med={s2.r.median():+.4f} "
                  f"win_gross={(s2.r>0).mean():.4f} net05mean={s2.r.mean()-0.005:+.4f} win_net05={(s2.r>0.005).mean():.4f} p10={s2.r.quantile(.1):+.4f} p90={s2.r.quantile(.9):+.4f}")

# event layer 2026: all entry candidates, gate open vs closed, 10d fwd (defer dn/susp)
for label, tt in [("open",open26),("closed",closed26)]:
    ev, ev_wk = [], {}
    for t in tt:
        iso = datetime.date.fromisoformat(days[t]).isocalendar(); wk=(iso[0],iso[1])
        for i in entry_cand[t]:
            x = min(t+Hd,E)
            while x<E and not (traded[x,i] and not dnS[x,i]): x += 1
            r = P[x,i]/P[t,i]-1; ev.append(r); ev_wk.setdefault(wk,[]).append(r-0.005)
    ev = np.array(ev); wk_means = np.array([np.mean(v) for v in ev_wk.values()])
    ew10 = np.array([lvl[min(t+Hd,E)]/lvl[t]-1 for t in tt if len(entry_cand[t])])
    print(f"EVENT2026 gate_{label}: n={len(ev)} gross mean={ev.mean():+.4f} med={np.median(ev):+.4f} win={(ev>0).mean():.4f} "
          f"net05mean={ev.mean()-0.005:+.4f} net025mean={ev.mean()-0.0025:+.4f} net1mean={ev.mean()-0.01:+.4f} "
          f"p10={np.quantile(ev,.1):+.4f} p90={np.quantile(ev,.9):+.4f} | week_cluster_net05 weeks={len(wk_means)} t={tstat(wk_means):.3f} "
          f"| EW10d_on_cand_days n_days={len(ew10)} mean={ew10.mean():+.4f} med={np.median(ew10):+.4f}")
    # monthly closed/open event means
    bym = {}
    for t in tt:
        for i in entry_cand[t]:
            x = min(t+Hd,E)
            while x<E and not (traded[x,i] and not dnS[x,i]): x += 1
            bym.setdefault(days[t][:7],[]).append(P[x,i]/P[t,i]-1)
    print(f"EVENT2026 gate_{label} monthly: " + " ".join(
        f"{ym}:n{len(v)},mean{np.mean(v):+.4f}" for ym,v in sorted(bym.items())))

print("\nJSON " + json.dumps(out, ensure_ascii=False))
print("TRIALS configs=2 (BASE gated + FORCED26 diagnostic counterfactual, no new params searched) "
      "x 3 costs x 30 seeds; base rule from ~15,000 prior sets (item62/1525); gate NOT changed")
