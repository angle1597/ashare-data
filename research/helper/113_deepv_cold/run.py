#!/usr/bin/env python3
"""HELPER_TODO #113 deep-V + cold (B*) concentration / relaxation / 2018 extension.

Origin (located): research/18w/slice/report.md (r18w2_slice), B* definition:
 drop120to60 = 1 - minLow60/maxHigh120 >= 55%; close <= 75% of 120d high;
 rebound = close/minLow20 - 1 >= 8%; amt20 in lowest 30% same day.
 Original: main board, close>=3, signal-day gain<9.5%, no |day|>25% in prior
 120d; t close signal -> t+1 close buy (t+1 limit-up >=9.5% cannot buy, slot
 retries next day), hold H trading days, limit-down/suspended exit deferred,
 random pick within signals, K slots each 1/K, cash 0 when no signal.
 Original ST handling was a 5%-band proxy only. Here primary adds REAL
 point-in-time isST exclusion (stricter, modern universe); a no-ST-filter arm
 is reported as replication sensitivity. Earnings filter not in original: not
 added (未核实). High/low windows use H/L; original feat code not re-read, so
 exact H-vs-C window choice is 未核实 (noted in report).
Mechanism: after a small-cap crash, forced/neglect selling overshoots in
 illiquid names; once price already rebounds >=8% off the low, remaining
 forced supply is thinner and neglected names re-rate slowly. Money from
 forced sellers + absent coverage. Fails when the crash is fundamental
 (delisting/ST spiral) or when rebound is a dead-cat bounce in a continuing
 bear leg; also mostly absent outside crash-repair windows (timing, not
 stock-picking, may dominate).
Arms (pre-declared, all counted as trials):
 BASE K3 H10 2021-26; drop-top5-signal-months; drop-named5 (2022-05,
 2024-02..05); drop-top3-signal-months; leave-one-cluster-out (signal
 clusters separated by >60 trading days with zero signals);
 RELAX drop45/50, rebound5, amt40, drop50+amt40, drop45+rebound5+amt40;
 EXT 2018-20 base + relax45; controls EW / random-main / random-cold-on-
 signal-days; K1/K5, H5 sensitivities; rolling prior-3y pick among
 drop{45,55,65}xamt{20,30,40} (rebound8) test next year.
Costs 0.25/0.5/1% roundtrip (+ breakeven grid). 30 seeds. Weekly t on
 median-seed daily equity resampled weekly vs EW weekly.
Data: cache_full5_9y.npz + bs_aligned_9y.npz (2018-01-02..2026-12-08).
 2018-20 survivorship: 3446-name panel built later, names delisted before
 construction absent -> extension optimistic, magnitude 未核实.
"""
import json, os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))
d = np.load(f"{W}/data/cache_full5_9y.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_9y.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
print(f"DATA 9y T={T} N={N} {days[0]}..{days[-1]}")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
P = np.cumprod(1+Rc, axis=0)
lu = traded & (R >= 0.095); dn = traded & (R <= -0.095)

def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
def roll_ext(x, w, fn):
    out = np.full_like(x, np.nan)
    with np.errstate(all="ignore"): out[w-1:] = fn(sw(x, w, axis=0), axis=2)
    return out
hi120 = roll_ext(Hf, 120, np.nanmax); lo60 = roll_ext(Lf, 60, np.nanmin); lo20 = roll_ext(Lf, 20, np.nanmin)
drop = 1 - lo60/hi120; offhi = Cf/hi120 - 1; reb = Cf/lo20 - 1
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
bad120 = rsum(bad.astype(float), 120)
nhist = np.cumsum(traded, 0)
elig = main & traded & (Cf >= 3) & (~ISST) & (R < 0.095) & (bad120 == 0) & (nhist >= 120) & np.isfinite(drop) & (amt20 > 0)
elig_nost = main & traded & (Cf >= 3) & (R < 0.095) & (bad120 == 0) & (nhist >= 120) & np.isfinite(drop) & (amt20 > 0)
def pct(x, el):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
amtp = pct(amt20, elig)
amtp_nost = pct(amt20, elig_nost)
def make_mask(drop_thr=0.55, reb_thr=0.08, amt_thr=0.30, el=None):
    ap = amtp if el is None else amtp_nost
    el = elig if el is None else el
    return el & (drop >= drop_thr) & (offhi <= -0.25) & (reb >= reb_thr) & (ap <= amt_thr)
BASE = make_mask()
# EW bench daily
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
ew_ret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])

def widx(start, end):
    return days.index(next(x for x in days if x >= start)), max(i for i, x in enumerate(days) if x <= end)

def run(mask, start, end, K=3, Hd=10, costs=(0.0025,0.005,0.01), nsim=30,
        exclude_months=(), signal_days_only=None, collect=False):
    """signal t in [start,end); entry t+1 close; exit entry+Hd close (defer dn/susp)."""
    s0, e0 = widx(start, end)
    excl = set(exclude_months)
    cands = {}
    for t in range(s0, min(e0, T-1)):
        if days[t][:7] in excl: continue
        if signal_days_only is not None and t not in signal_days_only: continue
        idx = np.where(mask[t])[0]
        if len(idx): cands[t] = idx
    nc = len(costs); fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc))
    ntr = np.zeros(nsim); curves = []; alltr = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K; sig = [0]*K
        eq = np.ones((e0-s0+1, nc)); tl = []
        for t in range(s0, e0+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dn[t, i]) or t == e0):
                    r = P[t, i]/P[ent[j], i]-1
                    cap[j] *= (1 + (r - np.array(costs)))
                    tl.append(dict(seed=k, sig=sig[j], ent=ent[j], ex=t, sym=syms[i], r=float(r)))
                    hold[j] = -1
            # entry today = signal yesterday
            if t-1 in cands and t <= e0:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cands[t-1] if i not in held and traded[t, i] and not lu[t, i]]
                    if cl:
                        pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                        for j, i in zip(free, pick):
                            hold[j] = int(i); ent[j] = t; exd[j] = min(t+Hd, e0); sig[j] = t-1
            eq[t-s0] = cap.sum(axis=0)
        fin[k] = eq[-1]; ntr[k] = len(tl); curves.append(eq[:, list(costs).index(0.005)] if 0.005 in costs else eq[:,0])
        for c in range(nc):
            peak = np.maximum.accumulate(eq[:, c]); mdd[k, c] = np.min(eq[:, c]/peak - 1)
        if collect: alltr += tl
    med = np.median(fin, axis=0)
    medseed = int(np.argsort(np.abs(fin[:, list(costs).index(0.005)]-med[list(costs).index(0.005)]))[0]) if 0.005 in costs else 0
    res = dict(nsig=int(sum(len(v) for v in cands.values())), nsigdays=len(cands),
               trades_med=float(np.median(ntr)), fin_med=[float(x) for x in med],
               p10=float(np.percentile(fin[:,1],10)) if nc>1 else None,
               p90=float(np.percentile(fin[:,1],90)) if nc>1 else None,
               mdd_med=float(np.median(mdd[:,1])) if nc>1 else float(np.median(mdd[:,0])),
               medseed=medseed, curve=curves[medseed], s0=s0, e0=e0)
    if collect: res["trades"] = [t for t in alltr if t["seed"] == medseed]
    return res

def weekly_t(curve, s0):
    """weekly returns of curve vs EW over same span; paired t of difference."""
    idx = list(range(s0, s0+len(curve)))
    wk = {}
    for pos, t in enumerate(idx):
        y, w, _ = dt.date.fromisoformat(days[t]).isocalendar(); wk.setdefault((y,w), []).append(pos)
    keys = sorted(wk); sr, er = [], []
    prev = 1.0
    for k in keys:
        pos = wk[k][-1]; sr.append(curve[pos]/prev-1); prev = curve[pos]
        er.append(np.prod(1+ew_ret[[idx[p] for p in wk[k]]])-1)
    sr, er = np.array(sr), np.array(er); diff = sr-er
    tval = float(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff)))) if len(diff)>2 and diff.std(ddof=1)>0 else float("nan")
    tself = float(sr.mean()/(sr.std(ddof=1)/np.sqrt(len(sr)))) if len(sr)>2 and sr.std(ddof=1)>0 else float("nan")
    return dict(nweeks=len(keys), wk_mean=float(sr.mean()), ew_wk_mean=float(er.mean()),
                t_vs_ew=tval, t_self=tself, ew_fin=float(np.prod(1+er)))

def show(name, res):
    wt = weekly_t(res["curve"], res["s0"])
    print(f"ARM {name}: nsig={res['nsig']} sigdays={res['nsigdays']} trades_med={res['trades_med']:.0f} "
          f"fin025/05/1={[round(x,4) for x in res['fin_med']]} p10={res['p10']:.4f} p90={res['p90']:.4f} "
          f"mdd={res['mdd_med']:.4f} weeks={wt['nweeks']} wk_mean={wt['wk_mean']:.5f} t_self={wt['t_self']:.3f} "
          f"t_vsEW={wt['t_vs_ew']:.3f} EWfin={wt['ew_fin']:.4f}")
    return wt

results = {}
# signal concentration (2021-26)
s0, e0 = widx("2021-01-01", "2026-11-30")
sig_by_month = {}
for t in range(s0, e0):
    n = int(BASE[t].sum())
    if n: sig_by_month[days[t][:7]] = sig_by_month.get(days[t][:7], 0) + n
tot = sum(sig_by_month.values())
top_months = sorted(sig_by_month.items(), key=lambda x: -x[1])
print(f"SIGNALS 2021-26 total={tot} months_with={len(sig_by_month)}")
for mo, n in top_months[:12]: print(f"  SIGMONTH {mo} n={n} share={n/tot:.4f}")
print(f"TOP5 share={sum(n for _,n in top_months[:5])/tot:.4f} months={[m for m,_ in top_months[:5]]}")
print(f"TOP3 share={sum(n for _,n in top_months[:3])/tot:.4f}")
named5 = ["2022-05","2024-02","2024-03","2024-04","2024-05"]
print(f"NAMED5 share={sum(sig_by_month.get(m,0) for m in named5)/tot:.4f} counts={[sig_by_month.get(m,0) for m in named5]}")
# clusters: signal days separated by >60 trading days gap
sigdays = [t for t in range(s0, e0) if BASE[t].any()]
clusters = []
for t in sigdays:
    if clusters and t - clusters[-1][-1] <= 60: clusters[-1].append(t)
    else: clusters.append([t])
print(f"CLUSTERS gap60 n={len(clusters)}")
for ci, cl in enumerate(clusters):
    print(f"  CLUSTER {ci} {days[cl[0]]}..{days[cl[-1]]} sigdays={len(cl)} nsig={int(BASE[cl].sum())}")

arms = []
def add(name, mask, start, end, **kw):
    r = run(mask, start, end, collect=(name=="BASE"), **kw); wt = show(name, r)
    results[name] = {k: v for k, v in r.items() if k not in ("curve","trades")}
    results[name]["weekly"] = wt; arms.append(name); return r

base = add("BASE", BASE, "2021-01-01", "2026-11-30")
add("BASE_nostfilter", make_mask(el=elig_nost), "2021-01-01", "2026-11-30")
add("SEG_2021_23", BASE, "2021-01-01", "2023-12-31")
add("SEG_2024_26", BASE, "2024-01-01", "2026-11-30")
for y in range(2021, 2027):
    add(f"YEAR_{y}", BASE, f"{y}-01-01", f"{y}-12-31" if y<2026 else "2026-11-30")
add("DROP_TOP5SIGMO", BASE, "2021-01-01", "2026-11-30", exclude_months=[m for m,_ in top_months[:5]])
add("DROP_NAMED5", BASE, "2021-01-01", "2026-11-30", exclude_months=named5)
add("DROP_TOP3SIGMO", BASE, "2021-01-01", "2026-11-30", exclude_months=[m for m,_ in top_months[:3]])
# leave-one-cluster-out via excluding cluster months (approx: exclude its signal days by mask copy)
for ci, cl in enumerate(clusters):
    if int(BASE[cl].sum()) < 50: continue
    m2 = BASE.copy(); m2[cl] = False
    add(f"LOCO_{ci}_{days[cl[0]][:7]}", m2, "2021-01-01", "2026-11-30")
# relaxations
for name, kw in [("RELAX_drop50", dict(drop_thr=0.50)), ("RELAX_drop45", dict(drop_thr=0.45)),
                 ("RELAX_reb5", dict(reb_thr=0.05)), ("RELAX_amt40", dict(amt_thr=0.40)),
                 ("RELAX_drop50_amt40", dict(drop_thr=0.50, amt_thr=0.40)),
                 ("RELAX_all45_5_40", dict(drop_thr=0.45, reb_thr=0.05, amt_thr=0.40)),
                 ("TIGHT_drop65", dict(drop_thr=0.65)), ("TIGHT_reb12", dict(reb_thr=0.12)),
                 ("TIGHT_amt20", dict(amt_thr=0.20))]:
    add(name, make_mask(**kw), "2021-01-01", "2026-11-30")
# extension 2018-20
add("EXT_2018_20", BASE, "2018-01-01", "2020-12-31")
for y in range(2018, 2021):
    add(f"EXT_YEAR_{y}", BASE, f"{y}-01-01", f"{y}-12-31")
add("EXT_relax45", make_mask(drop_thr=0.45), "2018-01-01", "2020-12-31")
add("EXT_relax_all", make_mask(drop_thr=0.45, reb_thr=0.05, amt_thr=0.40), "2018-01-01", "2020-12-31")
add("FULL_2018_26", BASE, "2018-01-01", "2026-11-30")
# sensitivities
add("K1", BASE, "2021-01-01", "2026-11-30", K=1)
add("K5", BASE, "2021-01-01", "2026-11-30", K=5)
add("H5", BASE, "2021-01-01", "2026-11-30", Hd=5)
add("H20", BASE, "2021-01-01", "2026-11-30", Hd=20)
# controls: random main elig; random cold (amt<=30) only on BASE signal days
add("CTRL_random_main", elig, "2021-01-01", "2026-11-30")
cold = elig & (amtp <= 0.30)
add("CTRL_random_cold_sigdays", cold, "2021-01-01", "2026-11-30", signal_days_only=set(sigdays))
add("CTRL_random_cold_alldays", cold, "2021-01-01", "2026-11-30")
# breakeven grid (median fin vs cost)
be_costs = [0.0,0.0025,0.005,0.0075,0.01,0.015,0.02,0.03]
r = run(BASE, "2021-01-01", "2026-11-30", costs=tuple(be_costs))
print("BREAKEVEN_GRID " + " ".join(f"{c}:{v:.4f}" for c,v in zip(be_costs, r["fin_med"])))
results["breakeven"] = dict(costs=be_costs, fin_med=r["fin_med"])
# drop best 5% trades (median seed, event layer)
tr = base.get("trades", [])
if tr:
    rs = np.array([x["r"] for x in tr])
    print(f"TRADES medseed n={len(tr)} mean={rs.mean():.4f} med={np.median(rs):.4f} win={np.mean(rs>0.005):.4f} "
          f"mean_ex_best5pct={np.sort(rs)[:int(len(rs)*0.95)].mean():.4f}")
    srt = sorted(tr, key=lambda x: x["r"])
    for tag, sel in [("WORST10", srt[:10]), ("BEST10", srt[-10:][::-1])]:
        for x in sel: print(f"  {tag} {x['sym']} sig={days[x['sig']]} ent={days[x['ent']]} ex={days[x['ex']]} r={x['r']:.4f}")
    pd.DataFrame([dict(sym=x["sym"], sig=days[x["sig"]], ent=days[x["ent"]], ex=days[x["ex"]], r=x["r"]) for x in tr]).to_csv(f"{OUT}/trades_base_medseed.csv", index=False)
# signal-day basket f10b excess (event layer, clustered caveat)
rows = []
for t in range(s0, min(e0, T-12)):
    idx = np.where(BASE[t])[0]
    if len(idx)==0: continue
    ent, ex = t+1, t+11
    ok = traded[ent, idx] & ~lu[ent, idx]
    if ok.sum()==0: continue
    rr = P[ex, idx[ok]]/P[ent, idx[ok]]-1
    ew10 = np.prod(1+ew_ret[ent+1:ex+1])-1
    rows.append(dict(day=days[t], n=int(ok.sum()), basket=float(rr.mean()), ew=float(ew10), excess=float(rr.mean()-ew10)))
bdf = pd.DataFrame(rows); bdf.to_csv(f"{OUT}/signal_baskets.csv", index=False)
if len(bdf):
    ex = bdf["excess"].values
    print(f"BASKET sigdays={len(bdf)} mean_excess10={ex.mean():.4f} t_day={ex.mean()/(ex.std(ddof=1)/np.sqrt(len(ex))):.3f} "
          f"(clustered, overstated) basket_mean={bdf['basket'].mean():.4f}")
    # regime: EW 20d trend at signal
    lvl = np.cumprod(1+ew_ret); ma20 = pd.Series(lvl).rolling(20).mean().values
    bdf["regime"] = ["up" if lvl[days.index(d)]>ma20[days.index(d)] else "down" for d in bdf["day"]]
    for reg, g in bdf.groupby("regime"):
        print(f"REGIME {reg} sigdays={len(g)} mean_excess={g['excess'].mean():.4f} basket={g['basket'].mean():.4f}")
# rolling OOS: prior 3y pick drop x amt grid, test next year
grid = [(dt_, at) for dt_ in (0.45,0.55,0.65) for at in (0.20,0.30,0.40)]
print(f"ROLLING grid={grid}")
roll_fin = 1.0; roll_rows = []
for test_y in range(2021, 2027):
    tr_s, tr_e = f"{test_y-3}-01-01", f"{test_y-1}-12-31"
    te_e = f"{test_y}-12-31" if test_y<2026 else "2026-11-30"
    scores = []
    for dt_, at in grid:
        rr = run(make_mask(drop_thr=dt_, amt_thr=at), tr_s, tr_e, nsim=10)
        scores.append((rr["fin_med"][1], dt_, at))
    scores.sort(reverse=True); best = scores[0]
    te = run(make_mask(drop_thr=best[1], amt_thr=best[2]), f"{test_y}-01-01", te_e)
    fixed = run(BASE, f"{test_y}-01-01", te_e)
    roll_fin *= te["fin_med"][1]
    print(f"ROLL test={test_y} train={tr_s}..{tr_e} pick drop={best[1]} amt={best[2]} trainfin={best[0]:.4f} "
          f"testfin={te['fin_med'][1]:.4f} fixedBASE={fixed['fin_med'][1]:.4f} nsig_test={te['nsig']}")
    roll_rows.append(dict(test=test_y, pick_drop=best[1], pick_amt=best[2], trainfin=best[0],
                          testfin=te["fin_med"][1], fixed=fixed["fin_med"][1]))
print(f"ROLL compounded_2021_26={roll_fin:.4f}")
results["rolling"] = roll_rows
results["sig_months_top"] = top_months[:12]; results["sig_total"] = tot
results["clusters"] = [dict(start=days[c[0]], end=days[c[-1]], sigdays=len(c), nsig=int(BASE[c].sum())) for c in clusters]
print(f"TRIALS arms={len(arms)} rolling_grid={len(grid)}x6yr breakeven={len(be_costs)} "
      f"plus original 308 subconditions (slice report) -> multiple-testing burden large")
with open(f"{OUT}/results.json","w") as f: json.dump(results, f, indent=1, default=float)
pd.DataFrame([dict(arm=k, nsig=v.get("nsig"), sigdays=v.get("nsigdays"), trades=v.get("trades_med"),
                   fin025=v["fin_med"][0], fin05=v["fin_med"][1], fin1=v["fin_med"][2],
                   p10=v.get("p10"), p90=v.get("p90"), mdd=v.get("mdd_med"),
                   t_vsEW=v["weekly"]["t_vs_ew"], t_self=v["weekly"]["t_self"], EWfin=v["weekly"]["ew_fin"])
              for k,v in results.items() if isinstance(v,dict) and "fin_med" in v and "weekly" in v]).to_csv(f"{OUT}/summary.csv", index=False)
print("DONE")
