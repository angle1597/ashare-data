#!/usr/bin/env python3
"""770: cold-pool v2 (frozen cold_A) marginal contribution of >=3yuan and
earnings-non-loss filters. 2x2 factorial, 4 cells, no parameter search.

Frozen rule (research/helper/P1_frozen_rules/frozen_rules.json, cold_A):
 elig=traded,nhist>=120,Cf>=3,~isST,bad60==0; mask=pct(r20)>0.6 &
 pct(off60)<=0.2 & pct(amt20)<=0.2 (pct within elig); gate=main EW>MA20
 on SIGNAL day; signal t-1 -> buy t close, skip sealed limit-up/suspended;
 8 slots, random pick seeds 0-29, hold 10d, exit close, limit-down/
 suspended defer; roundtrip cost deducted per trade.
NOTE: frozen cold_A contains >=3 but NO earnings filter. "Full" cell here =
frozen + earnings-non-loss (62 batch definition: latest fin_bs row with
pubDate<=signal day, epsTTM<0 excluded, no record kept). Hence the
"drop-earnings" cell is exactly frozen cold_A and must reproduce 1.9264
(0.5% cost, P1 anchor). Price clause sits inside elig, so dropping it
redefines the percentile universe (as the rule text would operate);
earnings clause sits outside elig (as in 62/353), pct universe unchanged.
Engine formulas copied from 62_cold_final/run.py; gate moved to signal day
per frozen_rules (62 original used entry-day gate -> 2.535, not used here).
"""
import os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
T, N = C.shape
print(f"PANEL cache_full5_v2+bs_aligned_v2 T={T} N={N} {days[0]}..{days[-1]}")

main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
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
elig0 = main & traded & (nhist >= 120) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)

# earnings flag: latest pubDate<=day epsTTM<0 (point-in-time); no record -> keep
fin = pd.read_csv(f"{W}/data/fin_bs.csv.gz", usecols=["code","pubDate","statDate","epsTTM"])
fin["epsTTM"] = pd.to_numeric(fin["epsTTM"], errors="coerce")
fin["code2"] = fin["code"].str.replace(".", "", regex=False)
print(f"FIN fin_bs.csv.gz rows={len(fin)} pubDate {fin.pubDate.min()}..{fin.pubDate.max()} epsTTM nonnull={fin.epsTTM.notna().sum()}")
loss = np.zeros((T, N), bool); hasfin = np.zeros((T, N), bool)
day_ord = np.array([dt.date.fromisoformat(x).toordinal() for x in days])
code_idx = {s: i for i, s in enumerate(syms)}
fin = fin[fin.code2.isin(code_idx)].sort_values(["code2","pubDate","statDate"])
for code, g in fin.groupby("code2", sort=False):
    j = code_idx[code]
    pub = np.array([dt.date.fromisoformat(str(x)[:10]).toordinal() for x in g.pubDate])
    eps = g.epsTTM.to_numpy(float)
    k = np.searchsorted(pub, day_ord, side="right")-1
    ok = k >= 0
    hasfin[ok, j] = True
    loss[ok, j] = np.isfinite(eps[k[ok]]) & (eps[k[ok]] < 0)
print(f"FIN coverage stock-days hasfin={hasfin.mean():.4f} loss(epsTTM<0)={loss.mean():.4f} of panel; "
      f"loss among hasfin={loss.sum()/max(hasfin.sum(),1):.4f}")

P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

def build_mask(price_on, fin_on):
    elig = elig0 & (Cf >= 3) if price_on else elig0
    def pct(x):
        Pp = np.full_like(x, np.nan)
        for t in range(T):
            idx = np.where(elig[t])[0]
            if len(idx) < 300: continue
            o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
        return Pp
    mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
    if fin_on: mask = mask & ~loss
    return elig, mask

def run(elig, mask, costs=(0.0025, 0.005, 0.01), start="2021-01-04", end="2026-11-30", nsim=30):
    K, Hd, lag = 8, 10, 1
    s = days.index(next(x for x in days if x >= start))
    e = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T; funnel_exec = 0; funnel_days = 0
    for t in range(s, e):
        if not above[t-lag]: continue          # gate on signal day (frozen)
        idx = np.where(mask[t-lag] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx): cands[t] = idx; funnel_exec += len(idx); funnel_days += 1
    nc = len(costs); fin_ = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc))
    ntr = np.zeros(nsim); curves = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e-s+1, nc)); ntl = 0
        for t in range(s, e+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i]/P[ent[j], i]-1
                    cap[j] *= (1+r-np.array(costs)); hold[j] = -1; ntl += 1
            if t < e and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                i = hold[j]
                if i >= 0: v[j] = cap[j]*P[t, i]/P[ent[j], i]
            eq[t-s] = v.sum(0)
        fin_[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0)
        ntr[k] = ntl; curves.append(eq[:, 1])   # 0.5% curve
    return dict(fin=fin_, mdd=mdd, ntr=ntr, curves=np.array(curves), s=s, e=e,
                funnel_exec=funnel_exec, funnel_days=funnel_days)

CELLS = [("FULL_price+fin", True, True), ("DROP_price_fin_only", False, True),
         ("DROP_fin_price_only=frozen", True, False), ("DROP_both", False, False)]
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
sig = slice(s0-1, e0)  # signal days for entry window
results = {}
for name, pon, fon in CELLS:
    elig, mask = build_mask(pon, fon)
    o = run(elig, mask)
    seg1 = run(elig, mask, end="2023-12-29"); seg2 = run(elig, mask, start="2024-01-02")
    # funnel (signal stock-days in window, gate-open signal days for cand)
    gate_sig = above[sig]
    cand_sd = int((mask[sig] & gate_sig[:, None]).sum())
    cand_all = int(mask[sig].sum())
    elig_sd = int(elig[sig].sum())
    # yearly from per-seed 0.5% curves
    cur = o["curves"]; dts = days[o["s"]:o["e"]+1]; yr = {}
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dts) if x[:4] == str(y)]
        i0 = max(idx[0]-1, 0); i1 = idx[-1]
        rr = cur[:, i1]/cur[:, i0]-1 if y > 2021 else cur[:, i1]-1
        yr[y] = float(np.median(rr))
    # weekly t: median curve log weekly vs EW; and vs FULL later
    med = np.median(cur, axis=0); lr = np.diff(np.log(med)); br = mret[o["s"]+1:o["e"]+1]
    wk = {}
    for i, dd in enumerate(dts[1:]):
        key = dt.date.fromisoformat(dd).isocalendar()[:2]
        a, b = wk.get(key, (0.0, 0.0)); wk[key] = (a+lr[i], b+br[i])
    keys = sorted(wk); wa = np.array([wk[k][0] for k in keys]); wb = np.array([wk[k][1] for k in keys])
    t_ew = float(stats.ttest_rel(wa, wb).statistic)
    f = o["fin"][:, 1]
    results[name] = dict(o=o, wa=wa, keys=keys)
    print(f"\nCELL {name} price_on={pon} fin_on={fon}")
    print(f" FUNNEL signal_window={days[s0-1]}..{days[e0-1]} elig_stockdays={elig_sd} "
          f"cand_stockdays_all={cand_all} cand_stockdays_gateopen={cand_sd} "
          f"exec_cand_stockdays={o['funnel_exec']} exec_days={o['funnel_days']} "
          f"cand_per_execday={o['funnel_exec']/max(o['funnel_days'],1):.2f} trades_med={np.median(o['ntr']):.0f}")
    if name.startswith("FULL"):
        for ci, c in enumerate((0.0025, 0.005, 0.01)):
            fc = o["fin"][:, ci]
            print(f" COST {c:.4f} terminal med={np.median(fc):.4f} p10={np.percentile(fc,10):.4f} p90={np.percentile(fc,90):.4f}")
    print(f" COST 0.0050 terminal med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} "
          f"mdd_med={np.median(o['mdd'][:,1]):.4f}")
    print(f" SEG 2021-23 med={np.median(seg1['fin'][:,1]):.4f} p10={np.percentile(seg1['fin'][:,1],10):.4f} | "
          f"2024-26 med={np.median(seg2['fin'][:,1]):.4f} p10={np.percentile(seg2['fin'][:,1],10):.4f}")
    print(" YEARLY med " + " ".join(f"{y}:{yr[y]:+.4f}" for y in yr))
    print(f" WEEKLY n={len(keys)} mean_log_excess_vs_EW={np.mean(wa-wb):+.5f} t_vs_EW={t_ew:+.3f}")

full_wa = results["FULL_price+fin"]["wa"]
print("\nMARGINAL (0.5% cost, median terminal, log diff vs FULL, weekly paired t of median-curve log diff vs FULL)")
meds = {n: float(np.median(r["o"]["fin"][:, 1])) for n, r in results.items()}
for name, _, _ in CELLS:
    wa = results[name]["wa"]
    t = float(stats.ttest_rel(wa, full_wa).statistic) if name != "FULL_price+fin" else float("nan")
    print(f" {name}: med={meds[name]:.4f} ratio_vs_FULL={meds[name]/meds['FULL_price+fin']:.4f} "
          f"logdiff={np.log(meds[name]/meds['FULL_price+fin']):+.4f} weekly_t_vs_FULL={t:+.3f}")
print(f" PRICE marginal (fin on): FULL/DROP_price={meds['FULL_price+fin']/meds['DROP_price_fin_only']:.4f} ; "
      f"(fin off): DROP_fin/DROP_both={meds['DROP_fin_price_only=frozen']/meds['DROP_both']:.4f}")
print(f" FIN marginal (price on): FULL/DROP_fin={meds['FULL_price+fin']/meds['DROP_fin_price_only=frozen']:.4f} ; "
      f"(price off): DROP_price/DROP_both={meds['DROP_price_fin_only']/meds['DROP_both']:.4f}")
print(f" ANCHOR frozen DROP_fin med={meds['DROP_fin_price_only=frozen']:.4f} vs P1 frozen cold_A 1.9264 "
      f"diff={meds['DROP_fin_price_only=frozen']-1.9264:+.4f}")
# EW benchmark terminal over window (daily rebalanced, no cost)
ew = float(np.prod(1+mret[s0:e0+1]))
print(f" EW main-board daily-rebal no-cost terminal {days[s0]}..{days[e0]} = {ew:.4f}")
print("TRIALS 4 cells, no parameter search; seeds 0-29 per cell (paired rng streams not identical picks)")
