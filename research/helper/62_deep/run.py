#!/usr/bin/env python3
"""62-deep: cold-pool final version (D+gate lag1) deep-dive per GUIDE_FROM_HARK / H standard.
Reuses the exact engine formulas of 10_cold_v2/run.py + 62_cold_final/run.py
(same features, eligibility with real per-day isST, slot engine, seeds 0..29,
flat round-trip cost per slot capital: cap *= 1 + r - cost). Extensions only:
breakeven cost scan, monthly concentration, early-segment decomposition,
capacity cap (single ticket <= 1% of entry-day turnover; accounts 100k/500k/2M CNY,
uninvested excess stays cash), turnover-tier slippage stress, >=5 variants,
best/worst trades audit, control weekly t (bench + gated random), rolling OOS
(train 3y -> test next year), regime/failure splits, risk stats.
Data: ~/workspace/18w-work/data/cache_full5_v2.npz (1500x3446, 2020-09-28..2026-12-08)
      + bs_aligned_v2.npz (real isST, amt in CNY) + full5_last_traded_v2.npy + meta.csv (names).
Window 2021-01-04..2026-11-30. Base must reproduce 62: 0.5% med 2.535 p10 2.185 mdd -0.216.
"""
import json, os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))
os.makedirs(OUT, exist_ok=True)

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]
syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
AMT_BS = bs["amt"].astype(float)  # CNY (verified amt/(close*vol_lots) median ~100)
last_traded = np.load(f"{W}/full5_last_traded_v2.npy")
meta = pd.read_csv(f"{W}/data/meta.csv", dtype=str)
name_of = {r.code.replace(".", ""): r.name for r in meta.itertuples()}
print(f"DATA v2: T={T} N={N} days {days[0]}..{days[-1]}")

# ---------- features (identical to 10_cold_v2/run.py) ----------
main = np.array([s[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t - 1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25
Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf * 0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf * 1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf * np.nan_to_num(V), 0.0)  # close*vol(lots); amt20 ranking only, as before
amt20 = rsum(AMT, 20) / 20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"):
    hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf / hi60 - 1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300:
            continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o + 0.5) / len(idx)
    return P_
r20p = pct(r20, elig); amtp = pct(amt20, elig); offp = pct(off60, elig)
def cand_mask(a=0.4, b=0.2, c=0.2):
    return elig & (r20p > 1 - a) & (amtp <= b) & (offp <= c)
mask = cand_mask()
P = np.cumprod(1 + Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1 + mret)
def gate_above(w=20):
    ma = pd.Series(lvl).rolling(w).mean().values
    return lvl > ma
above = gate_above(20)
s = days.index(next(x for x in days if x >= "2021-01-04"))
e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[s]}..{days[e]} ({e - s + 1} trading days, yrs={(e - s) / 243:.2f})")

# ---------- slot engine (10/62 engine + optional capacity/slippage/open-entry/r-cap) ----------
def run(mask_=None, K=8, Hd=10, lag=1, gate=True, gate_w=20, costs=(0.0025, 0.005, 0.01),
        start="2021-01-04", end="2026-11-30", nsim=30, curve=False, collect=0,
        capacity_cny=None, slip_tier=None, r_cap=None, r_zero_above=None, entry_open=False):
    """collect: 0 none, 1 seed0 trades, 2 all-seed trades.
    capacity_cny: initial account CNY; per-ticket invested CNY <= 1% of entry-day
      turnover (AMT_BS); excess of the slot stays cash (earns 0). Single cost col used.
    slip_tier: (amt_threshold_cny, extra_roundtrip_cost) added when entry amt < threshold.
    r_cap / r_zero_above: cap gross trade return / zero it if above threshold."""
    mask_ = mask if mask_ is None else mask_
    s0 = days.index(next(x for x in days if x >= start))
    e0 = max(i for i, x in enumerate(days) if x <= end)
    okday = gate_above(gate_w) if gate else np.ones(T, bool)
    cands = [None] * T
    for t in range(s0, e0):
        if not okday[t]:
            continue
        if entry_open:  # signal t-1 close, buy t open: only traded-at-open known then
            mm = mask_[t - 1] & traded[t] & np.isfinite(O[t]) & (O[t] > 0)
        else:
            mm = mask_[t - lag] & traded[t] & ~luS[t]
            if lag:
                mm = mm & elig[t]
        idx = np.where(mm)[0]
        if len(idx):
            cands[t] = idx
    nc = len(costs)
    fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves = []; trades = []; expo = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0 / K); hold = [-1] * K; ent = [0] * K; exd = [0] * K
        frac = [1.0] * K; extra = [0.0] * K; slot_cny = [np.nan] * K
        eq = np.zeros((e0 - s0 + 1, nc)); ex_daily = np.zeros(e0 - s0 + 1); tl = []
        for t in range(s0, e0 + 1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i] / P[ent[j], i] - 1
                    if entry_open and np.isfinite(O[ent[j], i]) and O[ent[j], i] > 0:
                        r = (1 + r) * Cf[ent[j], i] / O[ent[j], i] - 1
                    r_raw = r
                    if r_cap is not None:
                        r = min(r, r_cap)
                    if r_zero_above is not None and r > r_zero_above:
                        r = 0.0
                    cap[j] *= (1 + frac[j] * (r - np.array(costs) - extra[j]))
                    tl.append(dict(seed=k, ent=ent[j], ex=t, i=int(i), r=float(r_raw),
                                   f=float(frac[j]), extra=float(extra[j]),
                                   amt_en=float(AMT_BS[ent[j], i]) if np.isfinite(AMT_BS[ent[j], i]) else np.nan,
                                   amt_ex=float(AMT_BS[t, i]) if np.isfinite(AMT_BS[t, i]) else np.nan,
                                   slot_cny_en=float(slot_cny[j])))
                    hold[j] = -1
            if t < e0 and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        i = int(i); hold[j] = i; ent[j] = t; exd[j] = t + Hd
                        amt_en = AMT_BS[t, i]
                        if capacity_cny is not None:
                            slot_cny[j] = cap[j, 0] * capacity_cny
                            frac[j] = 1.0 if not np.isfinite(amt_en) else min(1.0, 0.01 * amt_en / slot_cny[j])
                        else:
                            frac[j] = 1.0
                        extra[j] = slip_tier[1] if (slip_tier and np.isfinite(amt_en) and amt_en < slip_tier[0]) else 0.0
            v = cap.copy()
            for j in range(K):
                i = hold[j]
                if i >= 0:
                    v[j] = cap[j] * (1 + frac[j] * (P[t, i] / P[ent[j], i] - 1))
            eq[t - s0] = v.sum(0)
            ex_daily[t - s0] = sum(1 for h in hold if h >= 0) / K
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq / pk - 1).min(0); ntr[k] = len(tl)
        if curve:
            curves.append(eq); expo.append(ex_daily)
        if collect == 2 or (collect == 1 and k == 0):
            trades.extend(tl)
    out = dict(fin=fin, mdd=mdd, ntr=ntr, yrs=(e0 - s0) / 243, s=s0, e=e0, trades=trades)
    if curve:
        out["curves"] = np.array(curves); out["expo"] = np.array(expo)
    return out

def summ(o, ci=1):
    f = o["fin"][:, ci]; md = o["mdd"][:, ci]; med = np.median(f)
    return dict(med=round(float(med), 3), p10=round(float(np.percentile(f, 10)), 3),
                p90=round(float(np.percentile(f, 90)), 3), cagr=round(float(med ** (1 / o["yrs"]) - 1), 3),
                mdd_med=round(float(np.median(md)), 3), ntr=int(np.median(o["ntr"])))

def yearly(o, ci=1):
    cur = o["curves"][:, :, ci]; dd = np.array(days[o["s"]:o["e"] + 1]); yr = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd])[0]
        if len(idx) == 0:
            continue
        i0 = max(idx[0] - 1, 0); i1 = idx[-1]
        rr = cur[:, i1] / cur[:, i0] - 1 if y > 2021 else cur[:, i1] - 1
        yr[y] = (round(float(np.median(rr)), 3), round(float(np.percentile(rr, 10)), 3))
    return yr

def bench_stats(start="2021-01-04", end="2026-11-30"):
    s0 = days.index(next(x for x in days if x >= start))
    e0 = max(i for i, x in enumerate(days) if x <= end)
    lv = np.cumprod(1 + mret[s0 + 1:e0 + 1])
    pk = np.maximum.accumulate(lv)
    dd = np.array(days[s0:e0 + 1]); by = {}; prev = 1.0
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd[1:]])[0]
        if len(idx) == 0:
            continue
        v = lv[idx[-1]]; by[y] = round(float(v / prev - 1), 3); prev = v
    return dict(fin=round(float(lv[-1]), 3), mdd=round(float((lv / pk - 1).min()), 3), by_year=by)

def weekly_series(curve_vals, s0, e0):
    dd = np.array(days[s0:e0 + 1])
    lr = np.diff(np.log(curve_vals))
    wk = {}
    for i, dstr in enumerate(dd[1:]):
        key = dt.date.fromisoformat(dstr).isocalendar()[:2]
        wk[key] = wk.get(key, 0.0) + lr[i]
    keys = sorted(wk)
    return keys, np.array([wk[k] for k in keys])

def weekly_ttest(o, ci=1, other=None):
    """Paired t on weekly log returns: strat median curve vs bench (other=None)
    or vs other run's median curve."""
    cur = np.median(o["curves"][:, :, ci], axis=0)
    keys, a = weekly_series(cur, o["s"], o["e"])
    if other is None:
        br = mret[o["s"] + 1:o["e"] + 1]
        wk = {}
        dd = np.array(days[o["s"]:o["e"] + 1])
        for i, dstr in enumerate(dd[1:]):
            key = dt.date.fromisoformat(dstr).isocalendar()[:2]
            wk[key] = wk.get(key, 0.0) + br[i]
        b = np.array([wk[k] for k in keys])
    else:
        ocur = np.median(other["curves"][:, :, ci], axis=0)
        _, b = weekly_series(ocur, other["s"], other["e"])
    t, p = stats.ttest_rel(a, b)
    return dict(n_weeks=len(keys), mean_wk_excess=round(float(np.mean(a - b)), 4),
                t=round(float(t), 2), p=round(float(p), 4),
                mean_wk_strat=round(float(np.mean(a)), 4), mean_wk_other=round(float(np.mean(b)), 4))

RES = {}
# ---------- 1. base reproduction (D+gate lag1) ----------
base = run(curve=True, collect=2)
B = {f"cost{c}": summ(base, ci) for ci, c in enumerate((0.0025, 0.005, 0.01))}
B["yearly_0.5%"] = yearly(base, 1)
for seg, kw in (("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))):
    B[seg] = summ(run(**kw), 1)
B["weekly_ttest_vs_bench"] = weekly_ttest(base, 1)
print(f"BASE D+gate lag1: {B}", flush=True)
BENCH = bench_stats()
print(f"BENCH main-board EQW: {BENCH}", flush=True)
for seg, kw in (("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))):
    print(f"BENCH {seg}: {bench_stats(**kw)}", flush=True)
RES["base"] = B; RES["bench"] = BENCH

# random control (gated, same shape) + weekly t vs it
rc = run(mask_=elig, curve=True)
RC = {f"cost{c}": summ(rc, ci) for ci, c in enumerate((0.0025, 0.005, 0.01))}
print(f"RANDOM-CONTROL gated D-shape lag1: {RC}", flush=True)
print(f"WEEKLY-T strat vs random-control: {weekly_ttest(base, 1, other=rc)}", flush=True)
print(f"WEEKLY-T random-control vs bench: {weekly_ttest(rc, 1)}", flush=True)
print(f"SELECTION-CONTRIBUTION (base med 0.5% minus random med): {B['cost0.005']['med'] - RC['cost0.005']['med']:.3f}", flush=True)
RES["random_control"] = RC
RES["weekly_t_vs_random"] = weekly_ttest(base, 1, other=rc)
RES["weekly_t_random_vs_bench"] = weekly_ttest(rc, 1)

# ---------- 2. breakeven cost ----------
grid_costs = tuple(round(0.001 * i, 4) for i in range(0, 31))  # 0%..3.0%
def breakeven(o, target=1.0, stat="med"):
    vals = []
    for ci in range(len(grid_costs)):
        f = o["fin"][:, ci]
        vals.append(float(np.median(f)) if stat == "med" else float(np.percentile(f, 10)))
    vals = np.array(vals); cs = np.array(grid_costs)
    for i in range(len(cs) - 1):
        if (vals[i] - target) * (vals[i + 1] - target) <= 0 and vals[i] != vals[i + 1]:
            return round(float(cs[i] + (target - vals[i]) * (cs[i + 1] - cs[i]) / (vals[i + 1] - vals[i])), 4), vals
    return None, vals
be = {}
for seg, kw in (("full", {}), ("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))):
    o = run(costs=grid_costs, **kw)
    be_med, vals = breakeven(o, 1.0, "med")
    be_p10, _ = breakeven(o, 1.0, "p10")
    tgt = bench_stats(**kw)["fin"] if kw else BENCH["fin"]
    be_bench, _ = breakeven(o, tgt, "med")
    be[seg] = dict(breakeven_med=be_med, breakeven_p10=be_p10, breakeven_vs_bench_med=be_bench, bench_fin=tgt)
    print(f"BREAKEVEN {seg}: med=1 at cost {be_med}, p10=1 at {be_p10}, med=bench({tgt}) at {be_bench}", flush=True)
    if seg == "full":
        tbl = {f"{c:.3f}": round(float(vals[i]), 3) for i, c in enumerate(grid_costs) if i % 2 == 0 or c in (0.0025,)}
        print(f"COST-SCAN full median terminal by round-trip cost: {tbl}", flush=True)
        be["cost_scan_med"] = tbl
RES["breakeven"] = be

# ---------- 3. monthly concentration ----------
cur_med = np.median(base["curves"][:, :, 1], axis=0)
dd = np.array(days[base["s"]:base["e"] + 1])
months = sorted(set(x[:7] for x in dd))
mret_m, bench_m = {}, {}
prev_eq, prev_lv = 1.0, 1.0
lv_win = np.cumprod(1 + mret[base["s"]:base["e"] + 1])  # aligned to dd, lv_win[0]=1+mret[s]
for mo in months:
    idx = np.where([x[:7] == mo for x in dd])[0]
    i1 = idx[-1]
    mret_m[mo] = float(cur_med[i1] / prev_eq - 1); prev_eq = float(cur_med[i1])
    bench_m[mo] = float(lv_win[i1] / prev_lv - 1); prev_lv = float(lv_win[i1])
log_m = {mo: float(np.log1p(v)) for mo, v in mret_m.items()}
total_log = sum(log_m.values())
top3 = sorted(log_m.items(), key=lambda kv: -kv[1])[:3]
top3_log = sum(v for _, v in top3)
conc = dict(n_months=len(months), total_log_gain=round(total_log, 4),
            terminal_median_curve=round(float(cur_med[-1]), 3),
            top3=[(mo, round(mret_m[mo], 4), round(bench_m[mo], 4)) for mo, _ in top3],
            top3_share_of_log_gain=round(top3_log / total_log, 4),
            terminal_without_top3=round(float(np.exp(total_log - top3_log)), 3),
            worst3=[(mo, round(mret_m[mo], 4), round(bench_m[mo], 4)) for mo, _ in sorted(log_m.items(), key=lambda kv: kv[1])[:3]],
            pos_months=sum(1 for v in mret_m.values() if v > 0),
            monthly_table={mo: (round(mret_m[mo], 4), round(bench_m[mo], 4)) for mo in months})
print(f"CONCENTRATION (median curve, 0.5%): { {k: v for k, v in conc.items() if k != 'monthly_table'} }", flush=True)
print(f"MONTHLY strat/bench: {conc['monthly_table']}", flush=True)
# per-seed top3 share distribution
shares, wo = [], []
for k in range(base["curves"].shape[0]):
    c_ = base["curves"][k, :, 1]; prev = 1.0; lm = []
    for mo in months:
        idx = np.where([x[:7] == mo for x in dd])[0]
        lm.append(np.log(c_[idx[-1]] / prev)); prev = c_[idx[-1]]
    lm = np.array(lm); tot = lm.sum()
    if tot > 0:
        shares.append(np.sort(lm)[-3:].sum() / tot)
        wo.append(np.exp(tot - np.sort(lm)[-3:].sum()))
conc["per_seed_top3_share_med"] = round(float(np.median(shares)), 4)
conc["per_seed_terminal_wo_top3_med"] = round(float(np.median(wo)), 3)
print(f"CONCENTRATION per-seed: top3 share med {conc['per_seed_top3_share_med']}, terminal w/o own top3 med {conc['per_seed_terminal_wo_top3_med']}", flush=True)
RES["concentration"] = conc

# ---------- 4. early-segment decomposition: why 2021-23 only 1.175 ----------
nogate = run(gate=False, curve=True)
print(f"NO-GATE D lag1: 0.5%={summ(nogate,1)} yearly={yearly(nogate,1)}", flush=True)
for seg, kw in (("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))):
    print(f"NO-GATE {seg}: {summ(run(gate=False, **kw),1)}", flush=True)
expo_med = np.median(base["expo"], axis=0)
tr = pd.DataFrame(base["trades"])
tr["entry_day"] = [days[t] for t in tr["ent"]]
tr["entry_year"] = tr["entry_day"].str[:4].astype(int)
tr["r_net05"] = tr["r"] - 0.005
for y in range(2021, 2027):
    yy = [t for t in range(s, e + 1) if days[t][:4] == str(y)]
    gate_share = float(np.mean([above[t] for t in yy]))
    cand_day = [int(mask[t].sum()) for t in yy]
    idx = np.where([x[:4] == str(y) for x in dd])[0]
    ty = tr[tr["entry_year"] == y]
    print(f"YEAR-DECOMP {y}: gate_above_share {gate_share:.3f} | candidates/day med {np.median(cand_day):.0f} mean {np.mean(cand_day):.1f} zero-days {sum(1 for c in cand_day if c==0)}/{len(yy)} "
          f"| avg_slots_filled_share {expo_med[idx].mean():.3f} | trades/seed {len(ty)/30:.1f} trade mean_net05 {ty['r_net05'].mean():.4f} median {ty['r_net05'].median():.4f} win {(ty['r_net05']>0).mean():.3f} "
          f"| strat_year_med {B['yearly_0.5%'][y][0]} bench_year {BENCH['by_year'][y]}", flush=True)
# candidate forward returns by entry-day gate state (all candidates, overlapping, descriptive)
fwd = {}
for y in list(range(2021, 2027)) + ["2021-23", "2024-26", "ALL"]:
    for gstate in (True, False):
        vals = []
        for t in range(s, e - 11):
            en = t + 1
            yr_ok = (days[en][:4] == str(y)) if isinstance(y, int) else \
                    (y == "ALL" or (y == "2021-23" and days[en] <= "2023-12-29") or (y == "2024-26" and days[en] >= "2024-01-02"))
            if not yr_ok or bool(above[en]) != gstate:
                continue
            idx = np.where(mask[t] & traded[en] & ~luS[en] & elig[en])[0]
            if len(idx):
                vals.extend((P[en + 10, idx] / P[en, idx] - 1 - 0.005).tolist())
        if vals:
            fwd[f"{y}|gate{'above' if gstate else 'below'}"] = dict(
                n_cand_days=len(vals), mean_net05=round(float(np.mean(vals)), 4),
                median_net05=round(float(np.median(vals)), 4), win=round(float(np.mean(np.array(vals) > 0)), 3))
for k_, v in fwd.items():
    print(f"CAND-FWD10 {k_}: {v}", flush=True)
RES["cand_fwd"] = fwd

# ---------- 5. capacity + slippage tier ----------
print(f"ENTRY-AMT (pooled trades, CNY): med {tr['amt_en'].median():.0f} p10 {tr['amt_en'].quantile(0.1):.0f} p90 {tr['amt_en'].quantile(0.9):.0f} share<1e8 {(tr['amt_en']<1e8).mean():.3f} share<5e7 {(tr['amt_en']<5e7).mean():.3f}", flush=True)
cap_res = {}
for acct in (100_000, 500_000, 2_000_000):
    o = run(costs=(0.005,), capacity_cny=acct, collect=2)
    t_ = pd.DataFrame(o["trades"])
    cap_res[str(acct)] = dict(**summ(o, 0), bind_share=round(float((t_["f"] < 0.999).mean()), 4),
                              mean_f=round(float(t_["f"].mean()), 4),
                              exit_bind_share=round(float((t_["amt_ex"] * 0.01 < t_["slot_cny_en"] * t_["f"] * (1 + t_["r"])).mean()), 4))
    print(f"CAPACITY acct={acct} CNY (ticket<=1% entry-day turnover, excess cash): {cap_res[str(acct)]}", flush=True)
RES["capacity"] = cap_res
for tag, tier in (("slip_extra1.0%_if_amt<1e8", (1e8, 0.01)), ("slip_extra0.5%_if_amt<1e8", (1e8, 0.005)),
                  ("slip_extra1.0%_if_amt<5e7", (5e7, 0.01))):
    o = run(costs=(0.005,), slip_tier=tier, collect=2)
    t_ = pd.DataFrame(o["trades"])
    print(f"SLIPPAGE-TIER {tag} (on top of 0.5% base): {summ(o,0)} affected_share {float((t_['extra']>0).mean()):.3f}", flush=True)
    RES[tag] = summ(o, 0)

# ---------- 6. variants (>=5) ----------
thr95 = float(tr["r"].quantile(0.95))
print(f"TRADE gross-r p95 (pooled): {thr95:.4f}; share of pooled net profit from top5% trades: "
      f"{tr.nlargest(int(0.05*len(tr)),'r_net05')['r_net05'].sum()/tr['r_net05'].sum():.3f}", flush=True)
VAR = {}
def go(tag, **kw):
    o = run(**kw)
    early = run(end="2023-12-29", **kw); late = run(start="2024-01-02", **kw)
    VAR[tag] = dict(med=summ(o, 1)["med"], p10=summ(o, 1)["p10"], mdd=summ(o, 1)["mdd_med"],
                    ntr=summ(o, 1)["ntr"], early_med=summ(early, 1)["med"], late_med=summ(late, 1)["med"])
    print(f"VAR {tag}: {VAR[tag]}", flush=True)
go("base_D+gate_lag1")
go("r20_top30%", mask_=cand_mask(a=0.3))
go("r20_top50%", mask_=cand_mask(a=0.5))
go("amt_le15%", mask_=cand_mask(b=0.15))
go("amt_le25%", mask_=cand_mask(b=0.25))
go("off_le15%", mask_=cand_mask(c=0.15))
go("off_le25%", mask_=cand_mask(c=0.25))
go("H5", Hd=5)
go("H15", Hd=15)
go("K5", K=5)
go("K12", K=12)
go("lag0_sameclose", lag=0)
go("entry_next_open", entry_open=True)
go("no_gate", gate=False)
go("gate_MA10", gate_w=10)
go("gate_MA60", gate_w=60)
go("drop_best5pct_zero", r_zero_above=thr95)
go("winsor_best5pct_cap", r_cap=thr95)
RES["variants"] = VAR

# ---------- 7. risk stats ----------
def dd_stats(curve_vals):
    pk = np.maximum.accumulate(curve_vals)
    under = curve_vals < pk - 1e-12
    longest, cur_len = 0, 0
    for u in under:
        cur_len = cur_len + 1 if u else 0
        longest = max(longest, cur_len)
    return round(float((curve_vals / pk - 1).min()), 4), int(longest)
mdd_med_curve, longest_dd = dd_stats(cur_med)
worst_mo = min(mret_m.items(), key=lambda kv: kv[1])
consec = []
for k in range(30):
    tk = tr[tr["seed"] == k].sort_values("ex")
    best = cur_ = 0
    for v in tk["r_net05"]:
        cur_ = cur_ + 1 if v < 0 else 0
        best = max(best, cur_)
    consec.append(best)
risk = dict(mdd_median_curve=mdd_med_curve, longest_underwater_days_median_curve=longest_dd,
            worst_month=(worst_mo[0], round(worst_mo[1], 4)),
            max_consec_losing_trades_med=int(np.median(consec)), max_consec_losing_trades_max=int(np.max(consec)),
            avg_slots_filled_share=round(float(expo_med.mean()), 3),
            trade_mean_net05=round(float(tr["r_net05"].mean()), 4),
            trade_median_net05=round(float(tr["r_net05"].median()), 4),
            trade_win=round(float((tr["r_net05"] > 0).mean()), 3), n_trades_pooled=int(len(tr)))
print(f"RISK: {risk}", flush=True)
RES["risk"] = risk

# ---------- 8. regime / failure splits (monthly) ----------
gate_share_m, mkt_amt_m, vol_m = {}, {}, {}
tot_amt = np.nansum(np.where(main & traded, AMT_BS, 0), axis=1)
for mo in months:
    idx = [t for t in range(s, e + 1) if days[t][:7] == mo]
    gate_share_m[mo] = float(np.mean([above[t] for t in idx]))
    mkt_amt_m[mo] = float(np.median(tot_amt[idx]))
    vol_m[mo] = float(np.std(mret[idx]) * np.sqrt(20))
def regime(tag, groups):
    for gname, mos in groups.items():
        if not mos:
            continue
        sm = np.array([mret_m[mo] for mo in mos]); bm = np.array([bench_m[mo] for mo in mos])
        print(f"REGIME {tag} {gname}: n_months {len(mos)} strat_mean_mo {sm.mean():.4f} bench_mean_mo {bm.mean():.4f} "
              f"excess_mean_mo {(sm-bm).mean():.4f} strat_pos_share {(sm>0).mean():.3f} beat_bench_share {(sm>bm).mean():.3f}", flush=True)
regime("bench_month", {"bench>+2%": [mo for mo in months if bench_m[mo] > 0.02],
                       "bench_-2..+2%": [mo for mo in months if -0.02 <= bench_m[mo] <= 0.02],
                       "bench<-2%": [mo for mo in months if bench_m[mo] < -0.02]})
med_gs = np.median(list(gate_share_m.values()))
regime("gate_share", {"gate_mostly_above": [mo for mo in months if gate_share_m[mo] >= med_gs],
                      "gate_mostly_below": [mo for mo in months if gate_share_m[mo] < med_gs]})
med_amt = np.median(list(mkt_amt_m.values()))
regime("market_turnover", {"high_turnover": [mo for mo in months if mkt_amt_m[mo] >= med_amt],
                           "low_turnover": [mo for mo in months if mkt_amt_m[mo] < med_amt]})
med_vol = np.median(list(vol_m.values()))
regime("bench_vol", {"high_vol": [mo for mo in months if vol_m[mo] >= med_vol],
                     "low_vol": [mo for mo in months if vol_m[mo] < med_vol]})

# ---------- 9. rolling OOS: train 3y -> test next year ----------
import itertools
masks27 = {(a, b, c): cand_mask(a=a, b=b, c=c) for a in (0.3, 0.4, 0.5) for b in (0.15, 0.2, 0.25) for c in (0.15, 0.2, 0.25)}
WF = {}
for y in (2024, 2025, 2026):
    tr0, tr1 = f"{y-3}-01-01", f"{y-1}-12-31"
    te0, te1 = f"{y}-01-01", ("2026-11-30" if y == 2026 else f"{y}-12-31")
    sc = []
    for mk, g, Hd in itertools.product(masks27, (True, False), (5, 10)):
        o = run(mask_=masks27[mk], gate=g, Hd=Hd, nsim=10, start=tr0, end=tr1)
        sc.append((float(np.median(o["fin"][:, 1])), mk, g, Hd))
    sc.sort(key=lambda x: -x[0])
    _, mk, g, Hd = sc[0]
    o = run(mask_=masks27[mk], gate=g, Hd=Hd, nsim=30, start=te0, end=te1)
    o_fixed = run(nsim=30, start=te0, end=te1)
    WF[y] = dict(train=f"{tr0}..{tr1}", chosen=dict(abc=mk, gate=g, H=Hd, train_med=round(sc[0][0], 3)),
                 test_med=summ(o, 1)["med"], test_p10=summ(o, 1)["p10"],
                 fixed_base_test_med=summ(o_fixed, 1)["med"], fixed_base_test_p10=summ(o_fixed, 1)["p10"],
                 n_grid=len(sc))
    print(f"WF3 {y}: {WF[y]}", flush=True)
cum_chosen = float(np.prod([WF[y]["test_med"] for y in WF]))
cum_fixed = float(np.prod([WF[y]["fixed_base_test_med"] for y in WF]))
print(f"WF3 cumulative 2024-26: chosen-params {cum_chosen:.3f} fixed-base {cum_fixed:.3f} (grid {WF[2024]['n_grid']} combos/yr, train nsim10, test nsim30)", flush=True)
RES["wf3"] = {str(k): v for k, v in WF.items()}
RES["wf3_cum"] = dict(chosen=round(cum_chosen, 3), fixed=round(cum_fixed, 3))

# ---------- 10. best/worst 10 trades (seed 0) + full trade file ----------
t0 = tr[tr["seed"] == 0].copy()
rows = []
for r_ in t0.itertuples():
    en, ex, i = int(r_.ent), int(r_.ex), int(r_.i)
    seg = Cf[en:ex + 1, i]
    became_st = bool(ISST[en + 1:ex + 1, i].any()) if ex > en else False
    n_ld = int(dnS[en + 1:ex + 1, i].sum()) if ex > en else 0
    bench_hold = float(np.prod(1 + mret[en + 1:ex + 1]) - 1)
    rows.append(dict(sym=syms[i], name=name_of.get(syms[i], "未核实"), entry=days[en], exit=days[ex],
                     hold=ex - en, r_gross=round(float(r_.r), 4), r_net05=round(float(r_.r - 0.005), 4),
                     bench_hold=round(bench_hold, 4), close_en=round(float(Cf[en, i]), 2),
                     amt_en_cny=float(r_.amt_en) if np.isfinite(r_.amt_en) else None,
                     maxdd_hold=round(float(np.min(seg / seg[0] - 1)), 4),
                     n_limitdown_hold=n_ld, became_ST=became_st, deferred=bool((ex - en) > 10),
                     last_traded=days[int(last_traded[i])] if last_traded[i] >= 0 else None))
df0 = pd.DataFrame(rows).sort_values("entry")
df0.to_csv(f"{OUT}/trades.csv", index=False)
print(f"TRADES seed0: n={len(df0)} mean_net {df0['r_net05'].mean():.4f} median_net {df0['r_net05'].median():.4f} win {(df0['r_net05']>0).mean():.3f}", flush=True)
print("BEST10 seed0:\n" + df0.nlargest(10, "r_net05").to_string(index=False), flush=True)
print("WORST10 seed0:\n" + df0.nsmallest(10, "r_net05").to_string(index=False), flush=True)
los = df0[df0["r_net05"] < 0]
print(f"LOSS-DIAG seed0: n_loss {len(los)} became_ST {int(los['became_ST'].sum())} deferred {int(los['deferred'].sum())} "
      f"with_limitdown {int((los['n_limitdown_hold']>0).sum())} bench_also_down {int((los['bench_hold']<0).sum())} "
      f"mean_bench_hold_on_losses {los['bench_hold'].mean():.4f} mean_bench_hold_on_wins {df0[df0['r_net05']>=0]['bench_hold'].mean():.4f}", flush=True)


# ---------- 11. diagnostics: start-of-window cash, zero months, open-entry anatomy ----------
first_cand = next(days[t] for t in range(s, e + 1) if mask[t].any())
print(f"FIRST candidate signal day in window: {first_cand}; first seed0 entry: {df0['entry'].min()} "
      f"(nhist>=120 counted from panel start {days[0]}, so 2021Q1 is forced cash)", flush=True)
for mo in months:
    if abs(mret_m[mo]) < 1e-9:
        print(f"ZERO-MONTH {mo}: strat 0.0 bench {bench_m[mo]:.4f} gate_above_share {gate_share_m[mo]:.3f}", flush=True)
# per-day equal-weight candidate forward return (vs candidate-day pooled above)
for seg_name, lo, hi in (("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30"), ("ALL", "2021-01-04", "2026-11-30")):
    for gstate in (True, False):
        day_means = []
        for t in range(s, e - 11):
            en = t + 1
            if not (lo <= days[en] <= hi) or bool(above[en]) != gstate:
                continue
            idx = np.where(mask[t] & traded[en] & ~luS[en] & elig[en])[0]
            if len(idx):
                day_means.append(float(np.mean(P[en + 10, idx] / P[en, idx] - 1 - 0.005)))
        if day_means:
            print(f"CAND-FWD10-DAYEW {seg_name}|gate{'above' if gstate else 'below'}: n_days {len(day_means)} "
                  f"mean_of_day_means {np.mean(day_means):.4f} median_day {np.median(day_means):.4f}", flush=True)
# anatomy of entry-day returns for candidates: overnight gap, open->close, signal-close->entry-close
for seg_name, lo, hi in (("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30"), ("ALL", "2021-01-04", "2026-11-30")):
    gaps, intra, c2c = [], [], []
    for t in range(s, e - 1):
        en = t + 1
        if not (lo <= days[en] <= hi) or not above[en]:
            continue
        idx = np.where(mask[t] & traded[en] & np.isfinite(O[en]) & (O[en] > 0))[0]
        if len(idx):
            gaps.extend((O[en, idx] / Cf[t, idx] - 1).tolist())
            intra.extend((Cf[en, idx] / O[en, idx] - 1).tolist())
            c2c.extend((Cf[en, idx] / Cf[t, idx] - 1).tolist())
    print(f"ENTRY-ANATOMY {seg_name} gate-above candidates n={len(gaps)}: overnight_gap mean {np.mean(gaps):.4f} median {np.median(gaps):.4f} | "
          f"open_to_close mean {np.mean(intra):.4f} median {np.median(intra):.4f} | signalclose_to_entryclose mean {np.mean(c2c):.4f} median {np.median(c2c):.4f}", flush=True)

RES["meta"] = dict(data="cache_full5_v2.npz (1500x3446) + bs_aligned_v2.npz real isST/amt(CNY) + full5_last_traded_v2.npy + meta.csv",
                   window="2021-01-04..2026-11-30", seeds="0..29", rule="D+gate lag1: K8 H10 thresholds 0.4/0.2/0.2, gate=bench above 20d MA on entry day",
                   capacity_rule="ticket <=1% entry-day turnover, excess cash, slot CNY = cap*account (cap init 1/8)",
                   slippage="未核实: no full-pool minute data; tier stress is an assumption, labelled as such",
                   trials_note="rule/params inherited from prior ~15000-set search (62 report); this run adds variant/grid counts printed above")
json.dump(RES, open(f"{OUT}/results.json", "w"), ensure_ascii=False, indent=1, default=str)
print("SAVED results.json + trades.csv", flush=True)
