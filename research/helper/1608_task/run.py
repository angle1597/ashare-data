#!/usr/bin/env python3
"""1608: 62 cold D+gate lag1 candidate-list rule-by-rule self-audit.
62 rules (1596 docstring): main, real isST excl, price>=3, hist>=120,
no |r|>25% in 61d; mask r20 pct>0.6 & amt20 pct<=0.2 & off60 pct<=0.2
within eligible; gate main-EQW>MA20 on entry day; signal t-1, buy t close
(excl sealed LU), 8 slots random, hold 10d close sell, defer LD/halt.
Audit 6 discipline rules on (A) all candidates on gated entry days and
(B) actual 8-slot picks, 30 seeds (trade instances + unique entry-stock):
 1 main prefix 600/601/603/605/000/001/002/003
 2 signal-day (t-1) isST=0 (also entry day reported)
 3 price>=3 signal & entry (forward-filled close Cf as in 62; raw C entry too)
 4 latest announced netProfit>0, point-in-time pubDate<=signal date
   (fin_bs: pubDate=announcement, statDate=period end, netProfit=YTD
   cumulative within fiscal year, NOT single-quarter/TTM; same pubDate
   multiple reports -> latest statDate). Sensitivities: pubDate<signal,
   pubDate<=entry, latest announced FY (stat month=12) only.
   NOTE: 62 elig has NO profit filter, so rule 4 violations are expected
   if discipline (no loss-making) is applied on top.
 5 entry day not sealed limit-up: luS = traded & R>=9.5% & Cf>=H*0.999
 6 T+1: exit trading-day index > entry, hold>=1 (trades: actual sell day
   incl LD/halt deferral; candidates: planned exit entry+10 deferred
   past LD/halt, same rule)
Data: cache_full5_v2.npz + bs_aligned_v2.npz (~/workspace/18w-work/),
fin_bs.csv.gz (same fields as fin_bs.parquet; parquet engine unavailable
in sandbox, csv.gz used, fields printed). Window 2021-01-04..2026-11-30.
P2 stats recomputed with 1596 cold_run verbatim logic, 30 seeds."""
import os, bisect
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); T, N = C.shape
MAIN_PFX = ("600","601","603","605","000","001","002","003")
main = np.array([s[-6:][:3] in MAIN_PFX for s in syms])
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
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) \
       & (amt20 > 0) & main & (Cf >= 3) & (~ISST)
def pct(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma
s = days.index("2021-01-04"); e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} window={days[s]}..{days[e]} ndays={e-s+1}")

# ---- financials ----
fin = pd.read_csv(f"{W}/data/fin_bs.csv.gz", parse_dates=["pubDate", "statDate"])
print(f"FIN rows={len(fin)} codes={fin.code.nunique()} pubDate {fin.pubDate.min().date()}..{fin.pubDate.max().date()} "
      f"statDate {fin.statDate.min().date()}..{fin.statDate.max().date()} netProfit_nan={int(fin.netProfit.isna().sum())} "
      f"netProfit<=0={int((fin.netProfit<=0).sum())}")
fin["sym"] = fin.code.str.replace(".", "", regex=False)
fin = fin.sort_values(["sym", "pubDate", "statDate"])
fin_by = {}
for sym, g in fin.groupby("sym"):
    fin_by[sym] = (g.pubDate.dt.strftime("%Y-%m-%d").tolist(),
                   g.statDate.dt.strftime("%Y-%m-%d").tolist(),
                   g.netProfit.values.astype(float))
fin_fy_by = {}
for sym, g in fin[fin.statDate.dt.month == 12].groupby("sym"):
    fin_fy_by[sym] = (g.pubDate.dt.strftime("%Y-%m-%d").tolist(),
                      g.statDate.dt.strftime("%Y-%m-%d").tolist(),
                      g.netProfit.values.astype(float))
def latest_np(i, date_str, table=fin_by, strict=False):
    """(netProfit, pubDate, statDate) of latest report announced by date_str, or None."""
    rec = table.get(syms[i])
    if rec is None: return None
    pubs, stats_, nps = rec
    k = (bisect.bisect_left(pubs, date_str) if strict else bisect.bisect_right(pubs, date_str)) - 1
    if k < 0: return None
    return float(nps[k]), pubs[k], stats_[k]

# ---- candidates (62 cold_run cands verbatim) ----
cands = [None]*T
for t in range(s, e):
    if not above[t]: continue
    idx = np.where(mask[t-1] & traded[t] & elig[t] & ~luS[t])[0]
    if len(idx): cands[t] = idx
cand_pairs = [(t, int(i)) for t in range(s, e) if cands[t] is not None for i in cands[t]]
gate_days = sum(1 for t in range(s, e) if above[t])
cand_days = sum(1 for t in range(s, e) if cands[t] is not None)
print(f"CANDIDATES total={len(cand_pairs)} entry_days_with_cands={cand_days} gate_days={gate_days} "
      f"per_cand_day={len(cand_pairs)/max(cand_days,1):.2f} unique_syms={len(set(i for _,i in cand_pairs))}")

# ---- actual 8-slot trades, 30 seeds (cold_run verbatim + trade log) ----
def cold_run(mask_, K=8, Hd=10, costs=(0.0025, 0.005, 0.01), nsim=30, log=False):
    cs = [None]*T
    for t in range(s, e):
        if not above[t]: continue
        idx = np.where(mask_[t-1] & traded[t] & elig[t] & ~luS[t])[0]
        if len(idx): cs[t] = idx
    nc = len(costs); curves = []; ntr = np.zeros(nsim); trades = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e-s+1, nc)); ntl = 0
        for t in range(s, e+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(costs)); hold[j] = -1; ntl += 1
                    if log: trades.append((k, ent[j], t, int(i)))
            if t < e and cs[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cs[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-s] = v.sum(0)
        curves.append(eq); ntr[k] = ntl
    return dict(curves=np.array(curves), ntr=ntr, trades=trades)

cold = cold_run(mask, log=True)
trades = cold["trades"]  # (seed, entry, exit, i)
uniq_trades = sorted(set((en, i) for _, en, _, i in trades))
print(f"TRADES instances_30seeds={len(trades)} per_seed_med={int(np.median(cold['ntr']))} "
      f"unique_entry_stock={len(uniq_trades)} unique_syms={len(set(i for _,_,_,i in trades))}")

def planned_exit(en, i):
    x = en + 10
    while x < e and not (traded[x, i] and not dnS[x, i]): x += 1
    return x

def audit(pairs, label, exits=None):
    """pairs: list of (entry_t, i); exits: optional list of exit_t aligned."""
    n = len(pairs)
    print(f"\nAUDIT {label} n={n}")
    def rep(name, viol_idx, denom=None):
        dn = n if denom is None else denom
        print(f"  {name}: viol={len(viol_idx)}/{dn} ({len(viol_idx)/max(dn,1)*100:.3f}%)")
        for k in viol_idx[:10]:
            t, i = pairs[k]
            extra = ""
            if "fin" in name or "FY" in name:
                r = latest_np(i, days[t-1], fin_fy_by if "FY" in name else fin_by)
                extra = f" np={r[0]:.3g} pub={r[1]} stat={r[2]}" if r else " np=None"
            print(f"    ex {syms[i]} signal={days[t-1]} entry={days[t]}{extra}")
        return len(viol_idx)
    rep("1_main_prefix", [k for k,(t,i) in enumerate(pairs) if syms[i][-6:][:3] not in MAIN_PFX])
    rep("2_isST_signal", [k for k,(t,i) in enumerate(pairs) if ISST[t-1, i]])
    rep("2b_isST_entry", [k for k,(t,i) in enumerate(pairs) if ISST[t, i]])
    rep("3_price<3_signal_Cf", [k for k,(t,i) in enumerate(pairs) if not Cf[t-1, i] >= 3])
    rep("3b_price<3_entry_Cf", [k for k,(t,i) in enumerate(pairs) if not Cf[t, i] >= 3])
    rep("3c_price<3_entry_rawC", [k for k,(t,i) in enumerate(pairs) if not (np.isfinite(C[t, i]) and C[t, i] >= 3)])
    # rule 4 variants
    for nm, fn in [("4_fin_np<=0_pub<=signal", lambda t,i: latest_np(i, days[t-1])),
                   ("4s_fin_np<=0_pub<signal", lambda t,i: latest_np(i, days[t-1], strict=True)),
                   ("4s_fin_np<=0_pub<=entry", lambda t,i: latest_np(i, days[t])),
                   ("4s_FY_np<=0_pub<=signal", lambda t,i: latest_np(i, days[t-1], fin_fy_by))]:
        viol, covered, nan_np = [], 0, 0
        for k,(t,i) in enumerate(pairs):
            r = fn(t, i)
            if r is None: continue
            if not np.isfinite(r[0]): nan_np += 1; continue
            covered += 1
            if r[0] <= 0: viol.append(k)
        print(f"  {nm}: viol={len(viol)}/{covered} covered ({len(viol)/max(covered,1)*100:.3f}%) "
              f"coverage={covered}/{n} ({covered/max(n,1)*100:.2f}%) uncovered={n-covered-nan_np} nan_np={nan_np}")
        if nm.startswith("4_fin"):
            for k in viol[:10]:
                t, i = pairs[k]
                r = fn(t, i)
                print(f"    ex {syms[i]} signal={days[t-1]} entry={days[t]} np={r[0]:.3g} pub={r[1]} stat={r[2]}")
    # stat-month breakdown of primary rule-4 violations / covered
    bym = {}
    for t,i in pairs:
        r = latest_np(i, days[t-1])
        if r is None or not np.isfinite(r[0]): continue
        mm = r[2][5:7]; a = bym.setdefault(mm, [0,0]); a[1] += 1; a[0] += int(r[0] <= 0)
    print("  4_by_statMonth " + " ".join(f"{mm}:{v[0]}/{v[1]}({v[0]/v[1]*100:.1f}%)" for mm,v in sorted(bym.items())))
    rep("5_sealedLU_entry", [k for k,(t,i) in enumerate(pairs) if luS[t, i]])
    if exits is not None:
        holds = np.array([ex - t for (t,i), ex in zip(pairs, exits)])
        rep("6_T+1_exit<=entry", [k for k in range(n) if holds[k] < 1])
        print(f"  6_hold_trading_days min={holds.min()} med={np.median(holds):.0f} max={holds.max()} "
              f"hold==10:{int((holds==10).sum())} hold>10_deferred:{int((holds>10).sum())} hold<10:{int((holds<10).sum())}")
    else:
        holds = np.array([planned_exit(t, i) - t for t,i in pairs])
        rep("6_T+1_planned_exit<=entry", [k for k in range(n) if holds[k] < 1])
        print(f"  6_planned_hold min={holds.min()} med={np.median(holds):.0f} max={holds.max()} "
              f"hold>10_deferred:{int((holds>10).sum())}")

audit(cand_pairs, "A_all_candidates")
audit([(en, i) for _, en, _, i in trades], "B_actual_8slot_30seeds_instances",
      exits=[ex for _, _, ex, _ in trades])
# unique entry-stock: exit varies by seed only via deferral (same rule) -> planned_exit
audit(uniq_trades, "C_actual_unique_entry_stock",
      exits=[planned_exit(en, i) for en, i in uniq_trades])

# ---- P2 stats (62 recomputed) ----
dts = days[s:e+1]
def st(curves):
    fin_ = curves[:, -1]; pk = np.maximum.accumulate(curves, 1); mdd = (curves/pk-1).min(1)
    return (f"med={np.median(fin_):.4f} p10={np.percentile(fin_,10):.4f} p90={np.percentile(fin_,90):.4f} "
            f"mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f}")
for ci, cost in enumerate((0.0025, 0.005, 0.01)):
    print(f"P2 cost{cost}: cold62 {st(cold['curves'][:,:,ci])}")
cc = cold["curves"][:, :, 1]
def seg(cur, y0, y1):
    idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
    base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
    return cur[:, idx[-1]]/base
print(f"P2 SEG cold62@0.5% 2021-23 med={np.median(seg(cc,2021,2023)):.4f} 2024-26 med={np.median(seg(cc,2024,2026)):.4f}")
for y in range(2021, 2027):
    print(f"P2 YEAR {y} cold62@0.5% med={np.median(seg(cc,y,y)):.4f}")
wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
groups = wk.groupby(wk).indices
def weekly(curves):
    return np.array([[curves[k][idx[-1]]/(curves[k][idx[0]-1] if idx[0] > 0 else 1.0)-1
                      for idx in groups.values()] for k in range(len(curves))])
eqw = np.cumprod(1+mret[s:e+1])[None, :]
print(f"P2 EQW terminal={np.prod(1+mret[s:e+1]):.4f}")
we = weekly(eqw)[0]; w = weekly(cc)
ts = [stats.ttest_rel(w[k], we).statistic for k in range(30)]
print(f"P2 WEEKT cold62 vsEQW t_med={np.median(ts):.3f} p10={np.percentile(ts,10):.3f} p90={np.percentile(ts,90):.3f} nweeks={len(we)}")
rand = cold_run(elig)
rc_ = rand["curves"][:, :, 1]
print(f"P2 RANDOM_elig@0.5% {st(rc_)}")
ts2 = [stats.ttest_rel(w[k], weekly(rc_)[k]).statistic for k in range(30)]
print(f"P2 WEEKT cold62 vs random t_med={np.median(ts2):.3f} p10={np.percentile(ts2,10):.3f} p90={np.percentile(ts2,90):.3f}")
prod = np.ones(30)
for y in range(2023, 2027): prod *= seg(cc, y, y)
print(f"P2 ROLL pseudoOOS 2023-26 yearly-fixed product med={np.median(prod):.4f} p10={np.percentile(prod,10):.4f} p90={np.percentile(prod,90):.4f}")
print("DONE")
