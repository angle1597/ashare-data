#!/usr/bin/env python3
"""291 (engine=264 verbatim + attribution tail): 2026-01..2026-11 monthly return / candidate count / drawdown for rule62 and W4,
vs historical monthly distribution (2021-2025, 60 months) and rolling 11-month windows.
Engines identical to helper-236 (62 baseline) and helper-241 (W4 baseline); no parameter search.
2026-12-01..12-08 is a partial month in panel: candidate counts only, returns not counted.
62 monthly return: per-seed equity-curve ratio month-end / prior month-end (30 seeds, median/p10/p90);
  within-month MDD per seed (peak reset at prior month-end point), median.
  Candidates: signal-day mask count (sum, per-day mean, zero days) + entry-day eligible count
  after lag1/gate/recheck (sum) + trades entered (median across seeds).
W4 monthly return: per-seed product of trade factors (1+f*(r-cost)) for trades entered that month
  (same attribution as 241 per-year); within-month MDD on that month's trade sequence, median.
  Candidates = signals entered that month (+ signal days, event mean/median/win gross).
Deviation: percentile rank and z of each 2026 month's median metric within 2021-2025 monthly
  distribution of the same median metric; YTD (Jan-Nov) vs 50 rolling 11-month windows in 2021-2025.
"""
import os, json, math, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
from collections import Counter, defaultdict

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
didx = {x: i for i, x in enumerate(days)}
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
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
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"):
    hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig62 = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) \
         & (amt20 > 0) & main & (Cf >= 3) & (~ISST)
def pct_mat(x, elig):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
mask62 = elig62 & (pct_mat(r20, elig62) > 0.6) & (pct_mat(amt20, elig62) <= 0.2) \
         & (pct_mat(off60, elig62) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m_ew = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m_ew[t]].mean() if m_ew[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

COSTS = (0.0025, 0.005, 0.01)
def run62(mask_, elig, start="2021-01-04", end="2026-11-30", nsim=30, K=8, Hd=10, lag=1):
    s = days.index(next(x for x in days if x >= start))
    e = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T
    for t in range(s, e):
        if not above[t]: continue
        idx = np.where(mask_[t-lag] & traded[t] & elig[t] & ~luS[t])[0]
        if len(idx): cands[t] = idx
    nc = len(COSTS); fin_ = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc))
    ntr = np.zeros(nsim); curves = []; entries = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e-s+1, nc)); ntl = 0; ent_list = []
        for t in range(s, e+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(COSTS)); hold[j] = -1; ntl += 1
            if t < e and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; ent_list.append(t)
            v = cap.copy()
            for j in range(K):
                i = hold[j]
                if i >= 0: v[j] = cap[j]*P[t, i]/P[ent[j], i]
            eq[t-s] = v.sum(0)
        fin_[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0)
        mdd[k] = (eq/pk-1).min(0); ntr[k] = ntl; curves.append(eq); entries.append(ent_list)
    return dict(fin=fin_, mdd=mdd, ntr=ntr, s=s, e=e, curves=np.array(curves),
                cands=cands, entries=entries)

def summ62(o, ci):
    f = o["fin"][:, ci]
    return dict(med=round(float(np.median(f)), 3), p10=round(float(np.percentile(f, 10)), 3),
                p90=round(float(np.percentile(f, 90)), 3),
                mdd_med=round(float(np.median(o["mdd"][:, ci])), 3),
                ntr=int(np.median(o["ntr"])))

o62 = run62(mask62, elig62)
print("BASE62 costs", json.dumps({f"cost{c}": summ62(o62, ci) for ci, c in enumerate(COSTS)}),
      "(236 baseline med 3.119/2.535/1.676)", flush=True)
seg1 = summ62(run62(mask62, elig62, end="2023-12-29"), 1)
seg2 = summ62(run62(mask62, elig62, start="2024-01-02"), 1)
print("BASE62 seg2021_23", json.dumps(seg1), "seg2024_26", json.dumps(seg2),
      "(236: 1.175 / 2.247)", flush=True)
cur = o62["curves"][:, :, 1]; dts = days[o62["s"]:o62["e"]+1]
yr = {}
for y in range(2021, 2027):
    idx = [i for i, x in enumerate(dts) if x[:4] == str(y)]
    rr = cur[:, idx[-1]]/cur[:, idx[0]-1]-1 if y > 2021 else cur[:, idx[-1]]-1
    yr[y] = (round(float(np.median(rr)), 3), round(float(np.percentile(rr, 10)), 3))
print(f"BASE62 yearly_0.5% med/p10: {yr}")
lr = np.diff(np.log(np.median(cur, axis=0))); br = mret[o62["s"]+1:o62["e"]+1]; wk = {}
for i, dd in enumerate(dts[1:]):
    key = dt.date.fromisoformat(dd).isocalendar()[:2]
    wk.setdefault(key, [0.0, 0.0]); wk[key][0] += lr[i]; wk[key][1] += br[i]
keys = sorted(wk); a = np.array([wk[k][0] for k in keys]); b = np.array([wk[k][1] for k in keys])
tt, pp = stats.ttest_rel(a, b)
print(f"BASE62 weekly t vs mainEQW: n_weeks={len(keys)} mean_wk_excess={np.mean(a-b):.4f} t={tt:.2f} p={pp:.4f}")
print(f"BENCH62 mainEQW lvl[e]/lvl[s]={lvl[o62['e']]/lvl[o62['s']]:.3f}")
o_rc = run62(elig62, elig62)
print("RANDOM62 gated", json.dumps({f"cost{c}": summ62(o_rc, ci) for ci, c in enumerate(COSTS)}))
cum = 1.0; parts = {}
for y in range(2023, 2027):
    oy = run62(mask62, elig62, start=f"{y}-01-01", end=f"{y}-12-31" if y < 2026 else "2026-11-30")
    sy = summ62(oy, 1); parts[y] = sy; cum *= sy["med"]
print(f"ROLLING62 fixed-param yearly standalone 0.5%: {parts} cum_product_of_medians={cum:.3f}")

# ---------- monthly helpers ----------
MONTHS = [f"{y}-{m:02d}" for y in range(2021, 2027) for m in range(1, 13)
          if not (y == 2026 and m == 12)]
HIST_MONTHS = [m for m in MONTHS if m < "2026-01"]; M26 = [m for m in MONTHS if m >= "2026-01"]
def dist(vals):
    v = np.array(vals, float)
    return dict(n=int(len(v)), mean=round(float(v.mean()), 4), sd=round(float(v.std(ddof=1)), 4),
                p10=round(float(np.percentile(v, 10)), 4), p25=round(float(np.percentile(v, 25)), 4),
                median=round(float(np.median(v)), 4), p75=round(float(np.percentile(v, 75)), 4),
                p90=round(float(np.percentile(v, 90)), 4), min=round(float(v.min()), 4),
                max=round(float(v.max()), 4))
def rank_z(hist_vals, x):
    v = np.array(hist_vals, float)
    return round(float((v <= x).mean()*100), 1), round(float((x-v.mean())/v.std(ddof=1)), 2)

# ---------- 62 monthly ----------
cand_day = mask62.sum(1)  # signal-day candidates, all panel days
entry_cand = np.zeros(T, int)
for t in range(T):
    if o62["cands"][t] is not None: entry_cand[t] = len(o62["cands"][t])
ent_month_count = [Counter(days[t][:7] for t in el) for el in o62["entries"]]
m62 = {}
for mon in MONTHS:
    idx = [i for i, x in enumerate(dts) if x[:7] == mon]  # curve indices
    gidx = [o62["s"]+i for i in idx]                      # panel indices
    base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(cur.shape[0])
    ret = cur[:, idx[-1]]/base-1
    seg = np.column_stack([base, cur[:, idx]])            # per seed, incl base point
    pk = np.maximum.accumulate(seg, 1); wmdd = (seg/pk-1).min(1)
    ret_costs = {}
    for ci, c in enumerate(COSTS):
        cc = o62["curves"][:, :, ci]
        bb = cc[:, idx[0]-1] if idx[0] > 0 else np.ones(cc.shape[0])
        ret_costs[str(c)] = round(float(np.median(cc[:, idx[-1]]/bb-1)), 4)
    m62[mon] = dict(days=len(idx), ret_med=round(float(np.median(ret)), 4),
                    ret_p10=round(float(np.percentile(ret, 10)), 4),
                    ret_p90=round(float(np.percentile(ret, 90)), 4),
                    ret_med_by_cost=ret_costs,
                    wmdd_med=round(float(np.median(wmdd)), 4),
                    cand_sig_sum=int(cand_day[gidx].sum()),
                    cand_sig_per_day=round(float(cand_day[gidx].mean()), 2),
                    cand_zero_days=int((cand_day[gidx] == 0).sum()),
                    gate_open_days=int(above[gidx].sum()),
                    entry_cand_sum=int(entry_cand[gidx].sum()),
                    trades_entered_med=int(np.median([ent_month_count[k][mon] for k in range(30)])))
# 2026 cumulative DD at month-end (peak from 2025-12-31 base point)
dec_idx = [i for i, x in enumerate(dts) if x[:7] == "2025-12"][-1]
for mon in M26:
    idx = [i for i, x in enumerate(dts) if x[:7] == mon]
    seg = np.column_stack([cur[:, dec_idx], cur[:, dec_idx+1:idx[-1]+1]])
    pk = np.maximum.accumulate(seg, 1)
    m62[mon]["cum_dd_end_med"] = round(float(np.median(seg[:, -1]/pk[:, -1]-1)), 4)
    m62[mon]["cum_mdd_ytd_med"] = round(float(np.median((seg/pk-1).min(1))), 4)
hist62 = {k: [m62[m][k] for m in HIST_MONTHS]
          for k in ("ret_med", "cand_sig_per_day", "wmdd_med", "entry_cand_sum", "trades_entered_med")}
for k, v in hist62.items(): print(f"HIST62 {k}", json.dumps(dist(v)))
for mon in M26:
    r = dict(m62[mon])
    for k in hist62: r[k+"_pct"], r[k+"_z"] = rank_z(hist62[k], m62[mon][k])
    print(f"M62 {mon}", json.dumps(r))
print("HIST62 monthly ret_med by year-median",
      json.dumps({y: round(float(np.median([m62[f'{y}-{mm:02d}']['ret_med'] for mm in range(1, 13)])), 4)
                  for y in range(2021, 2026)}))
# YTD 2026 vs rolling 11-month windows 2021-2025
def window62(months):
    idx = [i for i, x in enumerate(dts) if x[:7] in set(months)]
    base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(cur.shape[0])
    ret = cur[:, idx[-1]]/base-1
    seg = np.column_stack([base, cur[:, idx]]); pk = np.maximum.accumulate(seg, 1)
    gidx = [o62["s"]+i for i in idx]
    return dict(ret_med=round(float(np.median(ret)), 4),
                ret_p10=round(float(np.percentile(ret, 10)), 4),
                ret_p90=round(float(np.percentile(ret, 90)), 4),
                mdd_med=round(float(np.median((seg/pk-1).min(1))), 4),
                cand_sig_sum=int(cand_day[gidx].sum()),
                cand_sig_per_day=round(float(cand_day[gidx].mean()), 2),
                entry_cand_sum=int(entry_cand[gidx].sum()),
                trades_entered_med=int(np.median(
                    [sum(ent_month_count[k][m] for m in months) for k in range(30)])))
ytd62 = window62(M26)
ytd62_costs = {}
idx26 = [i for i, x in enumerate(dts) if x[:7] in set(M26)]
for ci, c in enumerate(COSTS):
    cc = o62["curves"][:, :, ci]
    ytd62_costs[str(c)] = dict(
        ret_med=round(float(np.median(cc[:, idx26[-1]]/cc[:, dec_idx]-1)), 4),
        ret_p10=round(float(np.percentile(cc[:, idx26[-1]]/cc[:, dec_idx]-1, 10)), 4),
        ret_p90=round(float(np.percentile(cc[:, idx26[-1]]/cc[:, dec_idx]-1, 90)), 4))
print("YTD62 2026-01..11", json.dumps(ytd62), "by_cost", json.dumps(ytd62_costs))
roll62 = [window62(HIST_MONTHS[i:i+11]) for i in range(len(HIST_MONTHS)-10)]
for k in ("ret_med", "mdd_med", "cand_sig_per_day", "entry_cand_sum"):
    vals = [r[k] for r in roll62]; pct, z = rank_z(vals, ytd62[k])
    print(f"ROLL11_62 {k}", json.dumps(dist(vals)), f"ytd2026={ytd62[k]} pct={pct} z={z}")
dec_days = [t for t in range(T) if days[t][:7] == "2026-12"]
print("DEC_PARTIAL62 2026-12-01..08", json.dumps(dict(
    days=len(dec_days), cand_sig_sum=int(cand_day[dec_days].sum()),
    cand_sig_per_day=round(float(cand_day[dec_days].mean()), 2),
    gate_open_days=int(above[dec_days].sum()))))
dev62 = dict(months_ret_below_hist_median=sum(1 for m in M26 if m62[m]["ret_med"] < np.median(hist62["ret_med"])),
             months_ret_negative=sum(1 for m in M26 if m62[m]["ret_med"] < 0),
             hist_months_ret_negative=sum(1 for v in hist62["ret_med"] if v < 0),
             months_cand_above_hist_p90=sum(1 for m in M26 if m62[m]["cand_sig_per_day"] > np.percentile(hist62["cand_sig_per_day"], 90)),
             months_wmdd_below_hist_p10=sum(1 for m in M26 if m62[m]["wmdd_med"] < np.percentile(hist62["wmdd_med"], 10)))
print("DEVIATION62", json.dumps(dev62))

# ---------- W4 ----------
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
H60[:60] = np.nan; L60[:60] = np.nan
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf-L60)/(H60-L60)
elig_ew = np.zeros_like(valid)
elig_ew[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
cnt = elig_ew.sum(1)
ew_r = np.where(cnt > 0, np.where(elig_ew, R, 0).sum(1)/np.maximum(cnt, 1), 0.0); ew_r[0] = 0.0
CAPITAL = 10000.0
def exit_day(en, i, hold=1):
    x = en+hold
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)): x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
def lot_fraction(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(CAPITAL//(p*100))*100
    return (sh*p/CAPITAL) if sh > 0 else 0.0
def signals_w4(t0, t1):
    sig = {}
    for t in range(max(t0, 2), t1):
        cand = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                        & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
        if len(cand):
            op = O[t, cand]/Cf[t-1, cand]
            keep = cand[(op >= 0.96) & (op <= 0.97)]
            if len(keep): sig[t] = [int(i) for i in keep]
    return sig
def finish_w4(tl, cost):
    taken = []; free2 = -1
    for tr in tl:
        en, x, i = tr
        if en < free2: continue
        f = lot_fraction(O[en, i])
        if f <= 0: continue
        taken.append(dict(en=en, ex=x, i=int(i), entry=days[en],
                          r=float(C[x, i]/O[en, i]-1), f=float(f), cost=float(cost),
                          yr=int(days[en][:4])))
        free2 = x+1
    eq = 1.0
    for tr in taken: eq *= 1+tr["f"]*(tr["r"]-tr["cost"])
    return eq, taken
def run_w4(sig, cost, s_period, e_period, seeds=range(30)):
    runs = []
    for sd in seeds:
        rng = np.random.default_rng(sd); tl = []; free = s_period
        for en in sorted(sig):
            if en < s_period or en >= e_period or en < free: continue
            idx = [i for i in sig[en] if np.isfinite(O[en, i])]
            if not idx: continue
            i = int(rng.choice(idx)); x = exit_day(en, i, 1)
            if x is None or x <= en: continue
            tl.append((en, x, i)); free = x+1
        eq, taken = finish_w4(tl, cost)
        runs.append(dict(seed=int(sd), terminal=float(eq), trades=taken))
    return runs
def summarize_w4(runs):
    terms = np.array([r["terminal"] for r in runs])
    med_i = int(np.argsort(terms)[len(terms)//2]); tr = runs[med_i]["trades"]
    eq = peak = 1.0; mdd = 0.0
    for t in tr:
        eq *= 1+t["f"]*(t["r"]-t["cost"]); peak = max(peak, eq); mdd = min(mdd, eq/peak-1)
    def seg_prod(years):
        vals = [float(np.prod([1+t["f"]*(t["r"]-t["cost"]) for t in r["trades"] if t["yr"] in years]))
                if any(t["yr"] in years for t in r["trades"]) else 1.0 for r in runs]
        return round(float(np.median(vals)), 4)
    return dict(terminal_median=round(float(np.median(terms)), 4),
                terminal_p10=round(float(np.percentile(terms, 10)), 4),
                terminal_p90=round(float(np.percentile(terms, 90)), 4),
                n_trades_median=int(np.median([len(r["trades"]) for r in runs])),
                max_drawdown_median_seed=round(float(mdd), 4),
                seg_21_23=seg_prod({2021, 2022, 2023}), seg_24_26=seg_prod({2024, 2025, 2026}),
                per_year_median={str(y): seg_prod({y}) for y in range(2021, 2027)})

t0 = didx["2021-01-04"]; t1 = didx["2026-11-30"]
sig = signals_w4(t0, t1)
print("SIGNALS_W4", sum(len(v) for v in sig.values()), "days", len(sig), "(241: 247 / 186)")
ev = []
for en, idxs in sig.items():
    for i in idxs:
        x = exit_day(en, i, 1)
        if x and x > en and np.isfinite(O[en, i]):
            ev.append(dict(en=en, entry=days[en], i=int(i), r=float(C[x, i]/O[en, i]-1)))
ev_r = np.array([e["r"] for e in ev])
print("EVENT_W4", json.dumps(dict(n=len(ev), mean=round(float(ev_r.mean()), 4),
      median=round(float(np.median(ev_r)), 4), win=round(float((ev_r > 0).mean()), 3),
      t=round(float(ev_r.mean()/(ev_r.std(ddof=1)/np.sqrt(len(ev_r)))), 2))))
runs_w4 = {}
for c in COSTS:
    runs_w4[c] = run_w4(sig, c, t0, t1)
    print(f"BASE_W4 cost {c}", json.dumps(summarize_w4(runs_w4[c])),
          "(241 med 5.3617/3.7996/1.9034)", flush=True)
print("EW_W4 2021-2026-11-30 no cost", round(float(np.prod(1+ew_r[t0:t1])), 4), "(241: 1.3009)")
# random control (241 pool口径)
pool = {}
for t in range(1, T):
    pool[t] = [int(i) for i in np.where(main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3))[0]]
def random_w4(cost=0.005):
    runs = []
    for sd in range(30):
        rng = np.random.default_rng(1000+sd); tl = []; free = t0
        for en in sorted(sig):
            if en < t0 or en >= t1 or en < free: continue
            idx = [i for i in pool.get(en, []) if np.isfinite(O[en, i])]
            if not idx: continue
            i = int(rng.choice(idx)); x = exit_day(en, i, 1)
            if x is None or x <= en: continue
            tl.append((en, x, i)); free = x+1
        eq, taken = finish_w4(tl, cost)
        runs.append(dict(seed=1000+sd, terminal=float(eq), trades=taken))
    return runs
rr_w4 = random_w4()
print("RANDOM_W4 0.5", json.dumps(summarize_w4(rr_w4)))
def wk_log(trades):
    out = {}
    for t in trades:
        y, m, dd = map(int, t["entry"].split("-")); k = dt.date(y, m, dd).isocalendar()[:2]
        out[k] = out.get(k, 0.0)+math.log(max(1e-12, 1+t["f"]*(t["r"]-t["cost"])))
    return out
def med_run(runs):
    terms = np.array([r["terminal"] for r in runs])
    return runs[int(np.argsort(terms)[len(terms)//2])]
A = wk_log(med_run(runs_w4[0.005])["trades"]); B = wk_log(med_run(rr_w4)["trades"])
E = {}
for t in range(t0, t1):
    y, m, dd = map(int, days[t].split("-")); k = dt.date(y, m, dd).isocalendar()[:2]
    E[k] = E.get(k, 0.0)+math.log1p(ew_r[t])
for label, other in [("vs_random", B), ("vs_EW", E)]:
    ks = sorted(set(A) & set(other)); diff = np.array([A[k]-other[k] for k in ks])
    print(f"WEEKLY_T_W4 {label}", json.dumps(dict(weeks=len(ks),
          mean_diff=round(float(diff.mean()), 4),
          t=round(float(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff)))), 2))))
# fixed-param yearly standalone (not gate selection)
cum = 1.0; parts = {}
for y in range(2021, 2027):
    ys = [t for t in range(T) if days[t][:4] == str(y)]
    s_y, e_y = ys[0], min(ys[-1]+1, t1)
    sy = summarize_w4(run_w4(signals_w4(s_y, e_y), 0.005, s_y, e_y))
    parts[y] = sy["terminal_median"]; cum *= sy["terminal_median"]
print("ROLLING_W4 fixed-param yearly standalone 0.5% medians", json.dumps(parts),
      "cum_product_of_medians", round(cum, 4))

# W4 monthly
sig_by_month = defaultdict(int); sigdays_by_month = defaultdict(int)
for en, idxs in sig.items():
    sig_by_month[days[en][:7]] += len(idxs); sigdays_by_month[days[en][:7]] += 1
ev_by_month = defaultdict(list)
for e in ev: ev_by_month[e["entry"][:7]].append(e["r"])
def month_trade_stats(runs, months_set):
    rets, mdds, ntrs = [], [], []
    for r in runs:
        tr = [t for t in r["trades"] if t["entry"][:7] in months_set]
        eq = peak = 1.0; mdd = 0.0
        for t in tr:
            eq *= 1+t["f"]*(t["r"]-t["cost"]); peak = max(peak, eq); mdd = min(mdd, eq/peak-1)
        rets.append(eq-1); mdds.append(mdd); ntrs.append(len(tr))
    return np.array(rets), np.array(mdds), np.array(ntrs)
mw4 = {}
for mon in MONTHS:
    ret, wmdd, ntr = month_trade_stats(runs_w4[0.005], {mon})
    evm = np.array(ev_by_month.get(mon, []), float)
    ret_costs = {}
    for c in COSTS:
        rc, _, _ = month_trade_stats(runs_w4[c], {mon})
        ret_costs[str(c)] = round(float(np.median(rc)), 4)
    mw4[mon] = dict(signals=int(sig_by_month.get(mon, 0)),
                    signal_days=int(sigdays_by_month.get(mon, 0)),
                    event_mean=round(float(evm.mean()), 4) if len(evm) else None,
                    event_median=round(float(np.median(evm)), 4) if len(evm) else None,
                    event_win=round(float((evm > 0).mean()), 3) if len(evm) else None,
                    ret_med=round(float(np.median(ret)), 4),
                    ret_p10=round(float(np.percentile(ret, 10)), 4),
                    ret_p90=round(float(np.percentile(ret, 90)), 4),
                    ret_med_by_cost=ret_costs,
                    wmdd_med=round(float(np.median(wmdd)), 4),
                    trades_entered_med=int(np.median(ntr)))
# 2026 cumulative DD at month-end on YTD trade sequence
for mon in M26:
    upto = {m for m in M26 if m <= mon}
    _, mdds, _ = month_trade_stats(runs_w4[0.005], upto)
    # end-of-period DD per seed
    dds = []
    for r in runs_w4[0.005]:
        tr = [t for t in r["trades"] if t["entry"][:7] in upto]
        eq = peak = 1.0
        for t in tr:
            eq *= 1+t["f"]*(t["r"]-t["cost"]); peak = max(peak, eq)
        dds.append(eq/peak-1)
    mw4[mon]["cum_dd_end_med"] = round(float(np.median(dds)), 4)
    mw4[mon]["cum_mdd_ytd_med"] = round(float(np.median(mdds)), 4)
histw4 = {k: [mw4[m][k] for m in HIST_MONTHS]
          for k in ("ret_med", "signals", "wmdd_med", "trades_entered_med")}
histw4["event_mean_nz"] = [mw4[m]["event_mean"] for m in HIST_MONTHS if mw4[m]["event_mean"] is not None]
for k, v in histw4.items(): print(f"HISTW4 {k}", json.dumps(dist(v)))
print("HISTW4 months_with_zero_signals", sum(1 for m in HIST_MONTHS if mw4[m]["signals"] == 0),
      "of", len(HIST_MONTHS))
for mon in M26:
    r = dict(mw4[mon])
    for k in ("ret_med", "signals", "wmdd_med", "trades_entered_med"):
        r[k+"_pct"], r[k+"_z"] = rank_z(histw4[k], mw4[mon][k])
    if mw4[mon]["event_mean"] is not None:
        r["event_mean_pct"], r["event_mean_z"] = rank_z(histw4["event_mean_nz"], mw4[mon]["event_mean"])
    print(f"MW4 {mon}", json.dumps(r))
def window_w4(months):
    ret, mdd, ntr = month_trade_stats(runs_w4[0.005], set(months))
    return dict(ret_med=round(float(np.median(ret)), 4),
                ret_p10=round(float(np.percentile(ret, 10)), 4),
                ret_p90=round(float(np.percentile(ret, 90)), 4),
                mdd_med=round(float(np.median(mdd)), 4),
                signals=int(sum(sig_by_month.get(m, 0) for m in months)),
                trades_entered_med=int(np.median(ntr)))
ytdw4 = window_w4(M26)
ytdw4_costs = {}
for c in COSTS:
    rc, _, _ = month_trade_stats(runs_w4[c], set(M26))
    ytdw4_costs[str(c)] = dict(ret_med=round(float(np.median(rc)), 4),
                               ret_p10=round(float(np.percentile(rc, 10)), 4),
                               ret_p90=round(float(np.percentile(rc, 90)), 4))
ev26 = np.array([e["r"] for e in ev if e["entry"][:4] == "2026"], float)
print("YTDW4 2026-01..11", json.dumps(ytdw4), "by_cost", json.dumps(ytdw4_costs),
      "event", json.dumps(dict(n=len(ev26), mean=round(float(ev26.mean()), 4),
      median=round(float(np.median(ev26)), 4), win=round(float((ev26 > 0).mean()), 3))))
rollw4 = [window_w4(HIST_MONTHS[i:i+11]) for i in range(len(HIST_MONTHS)-10)]
for k in ("ret_med", "mdd_med", "signals"):
    vals = [r[k] for r in rollw4]; pct, z = rank_z(vals, ytdw4[k])
    print(f"ROLL11_W4 {k}", json.dumps(dist(vals)), f"ytd2026={ytdw4[k]} pct={pct} z={z}")
sig_dec = signals_w4(didx["2026-12-01"], T)
print("DEC_PARTIAL_W4 2026-12-01..08", json.dumps(dict(
    signals=int(sum(len(v) for v in sig_dec.values())), signal_days=len(sig_dec))))
devw4 = dict(months_ret_below_hist_median=sum(1 for m in M26 if mw4[m]["ret_med"] < np.median(histw4["ret_med"])),
             months_ret_negative=sum(1 for m in M26 if mw4[m]["ret_med"] < 0),
             hist_months_ret_negative=sum(1 for v in histw4["ret_med"] if v < 0),
             months_signals_above_hist_p90=sum(1 for m in M26 if mw4[m]["signals"] > np.percentile(histw4["signals"], 90)),
             months_wmdd_below_hist_p10=sum(1 for m in M26 if mw4[m]["wmdd_med"] < np.percentile(histw4["wmdd_med"], 10)))
print("DEVIATIONW4", json.dumps(devw4))
# benchmark monthly 2026 (main EQW, 62 lvl口径) for context
bench_m = {}
for mon in M26:
    gidx = [t for t in range(T) if days[t][:7] == mon]
    bench_m[mon] = round(float(lvl[gidx[-1]]/lvl[gidx[0]-1]-1), 4)
print("BENCH_MONTHLY_2026 mainEQW", json.dumps(bench_m),
      "ytd", round(float(lvl[didx['2026-11-30']]/lvl[[t for t in range(T) if days[t][:7]=='2025-12'][-1]]-1), 4))
print("TRIALS: no parameter search; 2 fixed rules x 30 seeds x 3 costs, monthly/rolling stratification only")


# ---------- 291 attribution: 2026 decay by month / industry / amt-tercile ----------
# Industry: Sina 48 current snapshot proxy (270 precedent); Shenwan L1 unverified.
# Mcap: no shares/mktcap field in panel/meta/bs -> amt20 (20d avg turnover) tercile proxy, labelled.
import hashlib
IND_CSV = None
for cand in (os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-291/sina_industry_members.csv"),
             os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-270/sina_industry_members.csv")):
    if os.path.exists(cand): IND_CSV = cand; break
print(f"INPUT291 industry_csv={IND_CSV} sha256[:16]={hashlib.sha256(open(IND_CSV,'rb').read()).hexdigest()[:16]}")
mem = pd.read_csv(IND_CSV, dtype=str); mem = mem[mem.sector_name != "次新股"].copy()
sectors = sorted(mem.sector_name.unique()); sec_i = {s: k for k, s in enumerate(sectors)}
sym_i = {s[-6:]: j for j, s in enumerate(syms)}
ind_arr = np.full(N, -1)
for r in mem.itertuples():
    j = sym_i.get(r.code)
    if j is not None and ind_arr[j] < 0: ind_arr[j] = sec_i[r.sector_name]
print(f"INDUSTRY291 sectors={len(sectors)} panel_mapped={int((ind_arr>=0).sum())}/{N} ({(ind_arr>=0).mean():.3f})")

# amt20 percentile among main traded non-ST price>=3 that day (point-in-time proxy tercile)
amt_pct = np.full_like(C, np.nan)
elig_amt = traded & main & (~ISST) & (Cf >= 3) & (amt20 > 0)
for t in range(T):
    idx = np.where(elig_amt[t])[0]
    if len(idx) < 300: continue
    o = np.argsort(np.argsort(amt20[t, idx])); amt_pct[t, idx] = (o+0.5)/len(idx)
def terc(p):
    return "T1_low_amt" if p <= 1/3 else ("T2_mid_amt" if p <= 2/3 else "T3_high_amt")

# 62 events: entry-day eligible candidates (gate open), fwd10 executable exit (extend if dn/susp)
ev62 = []
for t in range(o62["s"], o62["e"]):
    if o62["cands"][t] is None: continue
    for i in o62["cands"][t]:
        x = t+10
        while x <= o62["e"] and not (traded[x, i] and not dnS[x, i]): x += 1
        if x > o62["e"]: continue
        ev62.append(dict(entry=days[t], i=int(i), r=float(P[x, i]/P[t, i]-1)))
print(f"EV62 n={len(ev62)} (entry-eligible candidates, fwd10 net of cost in tables)")
evw4 = [dict(entry=e["entry"], i=int(e["i"]), r=float(e["r"])) for e in ev]
print(f"EVW4 n={len(evw4)}")

def enrich(evs):
    rows = []
    for e in evs:
        t = didx[e["entry"]]; i = e["i"]
        rows.append(dict(entry=e["entry"], mon=e["entry"][:7], yr=int(e["entry"][:4]),
                         net=e["r"]-0.005, gross=e["r"],
                         industry=sectors[ind_arr[i]] if ind_arr[i] >= 0 else "UNMAPPED",
                         terc=terc(amt_pct[t, i]) if np.isfinite(amt_pct[t, i]) else "NA"))
    return pd.DataFrame(rows)

def shift_share(df, key, label):
    h = df[df.yr <= 2025]; c = df[df.yr == 2026]
    print(f"ATTR {label} by={key} hist2021-25 n={len(h)} mean_net={h.net.mean():.4f} med={h.net.median():.4f} win={(h.net>0).mean():.3f} | "
          f"2026 n={len(c)} mean_net={c.net.mean():.4f} med={c.net.median():.4f} win={(c.net>0).mean():.3f} | delta_mean={c.net.mean()-h.net.mean():.4f}")
    gh = h.groupby(key).net.agg(["size", "mean"]); gc = c.groupby(key).net.agg(["size", "mean", "median"])
    tab = gh.join(gc, lsuffix="_hist", rsuffix="_26", how="outer").fillna({"size_hist": 0, "size_26": 0})
    tab["share_hist"] = tab.size_hist/len(h); tab["share_26"] = tab.size_26/len(c)
    tab["within"] = tab.share_26*(tab["mean_26"]-tab["mean_hist"])   # within-group decay contrib to delta
    tab["mix"] = (tab.share_26-tab.share_hist)*tab["mean_hist"]       # composition contrib
    tab["contrib_delta"] = tab.within.fillna(0)+tab.mix.fillna(0)
    tab = tab.sort_values("contrib_delta")
    for k, r in tab.iterrows():
        print(f"  {k}: n_hist={int(r.size_hist)} mean_hist={r['mean_hist']:.4f} share_hist={r.share_hist:.3f} | "
              f"n26={int(r.size_26)} mean26={r['mean_26'] if np.isfinite(r['mean_26']) else float('nan'):.4f} "
              f"med26={r['median'] if np.isfinite(r['median']) else float('nan'):.4f} share26={r.share_26:.3f} | "
              f"within={r.within if np.isfinite(r.within) else 0:.4f} mix={r.mix if np.isfinite(r.mix) else 0:.4f} contrib_delta={r.contrib_delta:.4f}")
    print(f"  CHECK sum_contrib_delta={tab.contrib_delta.sum():.4f} vs delta_mean={c.net.mean()-h.net.mean():.4f} "
          f"within_sum={tab.within.fillna(0).sum():.4f} mix_sum={tab.mix.fillna(0).sum():.4f}")
    neg = tab[tab.contrib_delta < 0].contrib_delta.sum()
    if neg < 0:
        top3 = tab.nsmallest(3, "contrib_delta").contrib_delta.sum()
        print(f"  CONC neg_contrib_total={neg:.4f} top3_neg_share={top3/neg:.3f} top3={list(tab.nsmallest(3,'contrib_delta').index)}")
    return tab

for label, evs in [("62", ev62), ("W4", evw4)]:
    df = enrich(evs)
    print(f"COVER291 {label} industry_mapped={int((df.industry!='UNMAPPED').sum())}/{len(df)} "
          f"({(df.industry!='UNMAPPED').mean():.3f}) 2026_mapped={int(((df.yr==2026)&(df.industry!='UNMAPPED')).sum())}/{int((df.yr==2026).sum())} "
          f"tercile_na={int((df.terc=='NA').sum())}")
    # by month 2026 vs hist monthly event-mean dist
    hm = df[df.yr <= 2025].groupby("mon").net.mean()
    print(f"MONTH291 {label} hist_monthly_event_mean_net dist", json.dumps(dist(hm.values)), f"hist_months={len(hm)}")
    for mon in M26:
        g = df[df.mon == mon]
        if len(g) == 0:
            print(f"  {mon} n=0"); continue
        pct, z = rank_z(hm.values, g.net.mean())
        print(f"  {mon} n={len(g)} mean_net={g.net.mean():.4f} med={g.net.median():.4f} win={(g.net>0).mean():.3f} "
              f"hist_pct={pct} z={z} unmapped_share={(g.industry=='UNMAPPED').mean():.3f} "
              f"tercile_shares={ {k: round(float((g.terc==k).mean()),3) for k in ('T1_low_amt','T2_mid_amt','T3_high_amt')} }")
    # yearly event means for decay context
    print(f"YEAR291 {label}", json.dumps({int(y): dict(n=int(len(g)), mean_net=round(float(g.net.mean()),4),
          med=round(float(g.net.median()),4), win=round(float((g.net>0).mean()),3))
          for y, g in df.groupby("yr")}))
    shift_share(df, "industry", label)
    shift_share(df, "terc", label)
print("TRIALS291: no parameter search; 2 fixed rules, event-layer shift-share decomposition (within+mix), descriptive")
print("DONE 291")
