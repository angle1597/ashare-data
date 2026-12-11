#!/usr/bin/env python3
"""13 auction filter (on 62-deep engine) -- see report. Original: 62-deep: cold-pool final version (D+gate lag1) deep-dive per GUIDE_FROM_HARK / H standard.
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
# overnight auction gap: entry-day open / prior close - 1 (daily open = 9:25 auction price)
GAP = np.full_like(C, np.nan)
with np.errstate(all="ignore"):
    GAP[1:] = np.where(np.isfinite(O[1:]) & (O[1:] > 0) & (Cf[:-1] > 0), O[1:] / Cf[:-1] - 1, np.nan)
s = days.index(next(x for x in days if x >= "2021-01-04"))
e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[s]}..{days[e]} ({e - s + 1} trading days, yrs={(e - s) / 243:.2f})")

# ---------- slot engine (10/62 engine + optional capacity/slippage/open-entry/r-cap) ----------
def run(mask_=None, K=8, Hd=10, lag=1, gate=True, gate_w=20, costs=(0.0025, 0.005, 0.01),
        start="2021-01-04", end="2026-11-30", nsim=30, curve=False, collect=0,
        capacity_cny=None, slip_tier=None, r_cap=None, r_zero_above=None, entry_open=False, gap_band=None):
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
        if gap_band is not None:
            lo, hi = gap_band
            g = GAP[t]
            if lo is None:  # complement of (hi) band tuple stored in hi
                mm = mm & np.isfinite(g) & ~((g >= hi[0]) & (g <= hi[1]))
            else:
                mm = mm & np.isfinite(g) & (g >= lo) & (g <= hi)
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
BAND = (-0.02, 0.0)
# ---------- funnel + gap distribution + minute-pilot coverage ----------
cand_entry = []  # (entry_t, idx) gate days, base-eligible candidates
for t in range(s + 1, e):
    if not above[t]:
        continue
    idx = np.where(mask[t - 1] & traded[t] & ~luS[t] & elig[t])[0]
    cand_entry.append((t, idx))
all_idx = np.concatenate([i for _, i in cand_entry]) if cand_entry else np.array([], int)
all_t = np.concatenate([np.full(len(i), t) for t, i in cand_entry]) if cand_entry else np.array([], int)
gaps = GAP[all_t, all_idx]
fin_g = np.isfinite(gaps)
buckets = [("<-5%", gaps < -0.05), ("-5~-2%", (gaps >= -0.05) & (gaps < -0.02)),
           ("-2~0% [FILTER]", (gaps >= -0.02) & (gaps <= 0.0)), ("0~2%", (gaps > 0) & (gaps <= 0.02)),
           ("2~5%", (gaps > 0.02) & (gaps <= 0.05)), (">5%", gaps > 0.05)]
FUNNEL = dict(gate_entry_days=len(cand_entry), cand_stock_days=int(len(all_idx)),
              gap_finite=int(fin_g.sum()), gap_finite_share=round(float(fin_g.mean()), 4),
              gap_med=round(float(np.nanmedian(gaps)), 4),
              buckets={k: dict(n=int((m & fin_g).sum()), share=round(float((m & fin_g).mean()), 4)) for k, m in buckets},
              filter_pass_share=round(float(((gaps >= -0.02) & (gaps <= 0)).mean()), 4),
              cand_per_gate_day_med=float(np.median([len(i) for _, i in cand_entry])),
              cand_pass_per_gate_day_med=float(np.median([int(((GAP[t, i] >= -0.02) & (GAP[t, i] <= 0)).sum()) for t, i in cand_entry])),
              zero_pass_gate_days=int(sum(1 for t, i in cand_entry if ((GAP[t, i] >= -0.02) & (GAP[t, i] <= 0)).sum() == 0)))
print(f"FUNNEL {FUNNEL}", flush=True)
# candidate forward 10d (entry close -> +10 close) by gap bucket, descriptive overlapping
FWD = {}
for k, m in buckets + [("ALL", fin_g)]:
    sel = m & fin_g & (all_t + 10 <= e)
    if sel.sum() == 0:
        continue
    r = P[all_t[sel] + 10, all_idx[sel]] / P[all_t[sel], all_idx[sel]] - 1
    FWD[k] = dict(n=int(sel.sum()), mean_gross=round(float(r.mean()), 4), med_gross=round(float(np.median(r)), 4),
                  win=round(float((r > 0).mean()), 3),
                  mean_net1pct=round(float(r.mean() - 0.01), 4))
    # entry-day intraday open->close (what close-entry gives up / avoids)
    intra = Cf[all_t[sel], all_idx[sel]] / O[all_t[sel], all_idx[sel]] - 1
    FWD[k]["entry_day_open_to_close_mean"] = round(float(np.nanmean(intra)), 4)
print(f"CAND-FWD10-BY-GAP {FWD}", flush=True)
for seg, lo_d, hi_d in (("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")):
    segm = np.array([lo_d <= days[t] <= hi_d for t in all_t])
    for k, m in (("filter-2~0", (gaps >= -0.02) & (gaps <= 0)), ("complement", fin_g & ~((gaps >= -0.02) & (gaps <= 0)))):
        sel = segm & m & (all_t + 10 <= e)
        r = P[all_t[sel] + 10, all_idx[sel]] / P[all_t[sel], all_idx[sel]] - 1
        print(f"CAND-FWD10 {seg} {k}: n={int(sel.sum())} mean_gross={r.mean():.4f} med={np.median(r):.4f} win={(r>0).mean():.3f}", flush=True)
# minute pilot (item 03) coverage: per_stock_coverage.csv codes (parquet engine unavailable locally);
# upper-bound coverage = candidate code in 73-stock pilot AND entry date <= 2026-08-06 (pilot end)
cov = pd.read_csv(os.path.expanduser("~/workspace/helper-03-hf-intraday/per_stock_coverage.csv"), dtype=str)
pcodes = set(cov["code"].str.zfill(6))
cand_keys = [(syms[i][-6:], days[t]) for t, i in zip(all_t, all_idx)]
hit = sum(1 for c, d_ in cand_keys if c in pcodes and d_ <= "2026-08-06")
PILOT = dict(pilot_stocks=len(pcodes), pilot_rows_reported=93650, pilot_date_max="2026-08-06",
             cand_entry_stock_days=len(cand_keys), cand_covered_upper_bound=hit,
             cand_coverage_share_upper_bound=round(hit / max(len(cand_keys), 1), 4),
             note="open5_ret=close(09:34)/open(09:30)-1 NOT auction gap; primary gap=daily open(=9:25 auction)/prev close, coverage 100% of candidates; 5-min data cannot test this filter on full pool")
print(f"MINUTE-PILOT-COVERAGE {PILOT}", flush=True)
# gap sanity: exact-zero share (illiquid open prints) + all-main-board gap buckets same window
gm = GAP[s:e + 1][:, main]; gm = gm[np.isfinite(gm)]
print(f"GAP-SANITY cand gap==0 share={float((gaps==0).mean()):.4f} | all-main n={len(gm)} gap==0 share={float((gm==0).mean()):.4f} "
      f"in[-2,0]={float(((gm>=-0.02)&(gm<=0)).mean()):.4f} <-2%={float((gm<-0.02).mean()):.4f} >2%={float((gm>0.02).mean()):.4f} med={float(np.median(gm)):.4f}", flush=True)
RES["funnel"] = FUNNEL; RES["cand_fwd_by_gap"] = FWD; RES["pilot_coverage"] = PILOT

# ---------- base (unfiltered) reproduction + filtered primary ----------
def pack(o):
    return {f"cost{c}": summ(o, ci) for ci, c in enumerate((0.0025, 0.005, 0.01))}
base = run(curve=True, collect=2)
filt = run(gap_band=BAND, curve=True, collect=2)
for tag, o in (("BASE-unfiltered", base), ("FILT-gap[-2%,0]-close-entry", filt)):
    print(f"{tag}: {pack(o)} yearly0.5={yearly(o,1)} yearly1.0={yearly(o,2)}", flush=True)
    for seg, kw in (("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))):
        gb = BAND if tag.startswith("FILT") else None
        print(f"{tag} {seg}: 0.5%={summ(run(gap_band=gb, **kw),1)} 1%={summ(run(gap_band=gb, **kw),2)}", flush=True)
BENCH = bench_stats(); print(f"BENCH {BENCH}", flush=True)
for seg, kw in (("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))):
    print(f"BENCH {seg}: {bench_stats(**kw)}", flush=True)
print(f"WEEKLY-T filt vs bench (0.5%): {weekly_ttest(filt,1)}", flush=True)
print(f"WEEKLY-T filt vs bench (1%): {weekly_ttest(filt,2)}", flush=True)
print(f"WEEKLY-T base vs bench (0.5%): {weekly_ttest(base,1)}", flush=True)
print(f"WEEKLY-T filt vs base paired (0.5%): {weekly_ttest(filt,1,other=base)}", flush=True)
print(f"WEEKLY-T filt vs base paired (1%): {weekly_ttest(filt,2,other=base)}", flush=True)
# paired seed terminal diff
for ci, c in enumerate((0.0025, 0.005, 0.01)):
    d = filt["fin"][:, ci] - base["fin"][:, ci]
    print(f"PAIRED-SEED filt-base cost{c}: med_diff={np.median(d):.3f} share_seeds_filt_better={(d>0).mean():.3f}", flush=True)
# random control with same filter + unfiltered random
rcf = run(mask_=elig, gap_band=BAND, curve=True)
print(f"RANDOM-FILTERED gated: {pack(rcf)} weekly-t filt vs random-filt {weekly_ttest(filt,1,other=rcf)}", flush=True)
RES["base"] = pack(base); RES["filt"] = pack(filt); RES["bench"] = BENCH
RES["filt_yearly_05"] = yearly(filt, 1); RES["filt_yearly_10"] = yearly(filt, 2)
RES["base_yearly_05"] = yearly(base, 1)
RES["weekly_t_filt_bench_05"] = weekly_ttest(filt, 1); RES["weekly_t_filt_bench_10"] = weekly_ttest(filt, 2)
RES["weekly_t_filt_base_05"] = weekly_ttest(filt, 1, other=base)
RES["weekly_t_filt_base_10"] = weekly_ttest(filt, 2, other=base)
RES["random_filtered"] = pack(rcf); RES["weekly_t_filt_randomfilt"] = weekly_ttest(filt, 1, other=rcf)

# ---------- breakeven (filtered) ----------
grid_costs = tuple(round(0.001 * i, 4) for i in range(0, 31))
def breakeven(o, target=1.0, stat="med"):
    vals = np.array([float(np.median(o["fin"][:, ci])) if stat == "med"
                     else float(np.percentile(o["fin"][:, ci], 10)) for ci in range(len(grid_costs))])
    cs = np.array(grid_costs)
    for i in range(len(cs) - 1):
        if (vals[i] - target) * (vals[i + 1] - target) <= 0 and vals[i] != vals[i + 1]:
            return round(float(cs[i] + (target - vals[i]) * (cs[i + 1] - cs[i]) / (vals[i + 1] - vals[i])), 4), vals
    return None, vals
BE = {}
for seg, kw in (("full", {}), ("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))):
    o = run(costs=grid_costs, gap_band=BAND, **kw)
    bm, vals = breakeven(o, 1.0, "med"); bp, _ = breakeven(o, 1.0, "p10")
    tgt = bench_stats(**kw)["fin"] if kw else BENCH["fin"]
    bb, _ = breakeven(o, tgt, "med")
    BE[seg] = dict(breakeven_med=bm, breakeven_p10=bp, breakeven_vs_bench=bb, bench_fin=tgt)
    print(f"BREAKEVEN-FILT {seg}: med=1 at {bm}, p10=1 at {bp}, med=bench({tgt}) at {bb}", flush=True)
    if seg == "full":
        print(f"COST-SCAN-FILT med terminal: {{ {', '.join(f'{c:.3f}:{vals[i]:.3f}' for i,c in enumerate(grid_costs) if i%2==0)} }}", flush=True)
RES["breakeven_filt"] = BE

# ---------- concentration (filtered, 0.5% and 1%) ----------
def concentration(o, ci):
    cur = np.median(o["curves"][:, :, ci], axis=0)
    dd = np.array(days[o["s"]:o["e"] + 1]); months = sorted(set(x[:7] for x in dd))
    prev = 1.0; lm = {}
    for mo in months:
        idx = np.where([x[:7] == mo for x in dd])[0]
        lm[mo] = float(np.log(cur[idx[-1]] / prev)); prev = float(cur[idx[-1]])
    tot = sum(lm.values()); top3 = sorted(lm.items(), key=lambda kv: -kv[1])[:3]
    return dict(n_months=len(months), total_log=round(tot, 4), terminal_med_curve=round(float(cur[-1]), 3),
                top3=[(m, round(float(np.exp(v) - 1), 4)) for m, v in top3],
                top3_share_log=round(sum(v for _, v in top3) / tot, 4) if tot > 0 else None,
                terminal_wo_top3=round(float(np.exp(tot - sum(v for _, v in top3))), 3),
                pos_months=sum(1 for v in lm.values() if v > 0),
                worst_month=min(lm, key=lm.get), worst_month_ret=round(float(np.exp(min(lm.values())) - 1), 4))
for ci, c in ((1, "0.5%"), (2, "1%")):
    cc = concentration(filt, ci); print(f"CONCENTRATION-FILT {c}: {cc}", flush=True); RES[f"conc_filt_{c}"] = cc
ccb = concentration(base, 1); print(f"CONCENTRATION-BASE 0.5%: {ccb}", flush=True)

# ---------- variants (>=5) + config count ----------
VAR = {}
def go(tag, **kw):
    o = run(**kw); early = run(end="2023-12-29", **kw); late = run(start="2024-01-02", **kw)
    VAR[tag] = dict(med05=summ(o, 1)["med"], p10_05=summ(o, 1)["p10"], med10=summ(o, 2)["med"],
                    p10_10=summ(o, 2)["p10"], mdd05=summ(o, 1)["mdd_med"], ntr=summ(o, 1)["ntr"],
                    early05=summ(early, 1)["med"], late05=summ(late, 1)["med"],
                    early10=summ(early, 2)["med"], late10=summ(late, 2)["med"])
    print(f"VAR {tag}: {VAR[tag]}", flush=True)
go("base_unfiltered_close")
go("filt_[-2,0]_close_PRIMARY", gap_band=BAND)
go("filt_[-1,0]_close", gap_band=(-0.01, 0.0))
go("filt_[-3,0]_close", gap_band=(-0.03, 0.0))
go("filt_[-2,+1]_close", gap_band=(-0.02, 0.01))
go("filt_[-2,0]_OPEN_entry", gap_band=BAND, entry_open=True)
go("unfiltered_OPEN_entry", entry_open=True)
go("complement_outside[-2,0]_close", gap_band=(None, BAND))
go("only_highopen_>0_close", gap_band=(0.0, 0.10))
go("only_deeplow_<-2_close", gap_band=(-0.10, -0.02))
go("filt_[-2,0]_H5", gap_band=BAND, Hd=5)
go("filt_[-2,0]_H15", gap_band=BAND, Hd=15)
go("filt_[-2,0]_no_gate", gap_band=BAND, gate=False)
trf = pd.DataFrame(filt["trades"]); thr95 = float(trf["r"].quantile(0.95))
go("filt_drop_best5pct_zero", gap_band=BAND, r_zero_above=thr95)
go("filt_winsor_best5pct", gap_band=BAND, r_cap=thr95)
print(f"FILT trades pooled={len(trf)} gross p95={thr95:.4f} top5pct_share_net05="
      f"{trf.nlargest(int(0.05*len(trf)),'r')['r'].sub(0.005).sum()/trf['r'].sub(0.005).sum():.3f}", flush=True)
RES["variants"] = VAR
# capacity filtered
for acct in (100_000, 500_000, 2_000_000):
    o = run(costs=(0.005, 0.01), gap_band=BAND, capacity_cny=acct, collect=2)
    t_ = pd.DataFrame(o["trades"])
    print(f"CAPACITY-FILT acct={acct}: 0.5%={summ(o,0)} 1%={summ(o,1)} bind_share={float((t_['f']<0.999).mean()):.4f} mean_f={float(t_['f'].mean()):.4f}", flush=True)

# ---------- rolling OOS: choose band on prior 3y, test next year ----------
BANDS = {"none": None, "[-1,0]": (-0.01, 0.0), "[-2,0]": BAND, "[-3,0]": (-0.03, 0.0), "[-2,+1]": (-0.02, 0.01)}
ROLL = {}; cum_roll = cum_fixed = cum_none = 1.0
for ty, tr_lo, tr_hi in ((2024, "2021-01-04", "2023-12-29"), (2025, "2022-01-04", "2024-12-31"), (2026, "2023-01-03", "2025-12-31")):
    scores = {}
    for name, bd in BANDS.items():
        scores[name] = summ(run(start=tr_lo, end=tr_hi, gap_band=bd, nsim=10), 1)["med"]
    pick = max(scores, key=scores.get)
    te = dict(start=f"{ty}-01-01", end=f"{ty}-12-31" if ty < 2026 else "2026-11-30")
    r_roll = summ(run(gap_band=BANDS[pick], **te), 1); r_fixed = summ(run(gap_band=BAND, **te), 1)
    r_none = summ(run(**te), 1)
    cum_roll *= r_roll["med"]; cum_fixed *= r_fixed["med"]; cum_none *= r_none["med"]
    ROLL[str(ty)] = dict(train_scores=scores, pick=pick, test_roll=r_roll, test_fixed_band=r_fixed, test_unfiltered=r_none)
    print(f"ROLLING {ty}: train={scores} pick={pick} test_roll={r_roll} test_fixed[-2,0]={r_fixed} test_unfiltered={r_none}", flush=True)
print(f"ROLLING cumulative 2024-26 med-product: roll={cum_roll:.3f} fixed[-2,0]={cum_fixed:.3f} unfiltered={cum_none:.3f}", flush=True)
RES["rolling"] = ROLL

# ---------- failure regimes (monthly, filtered 0.5%) ----------
cur = np.median(filt["curves"][:, :, 1], axis=0)
dd = np.array(days[filt["s"]:filt["e"] + 1]); months = sorted(set(x[:7] for x in dd))
lv = np.cumprod(1 + mret[filt["s"]:filt["e"] + 1])
rows = []; ps = pb = 1.0
amt_mkt = np.array([np.nansum(AMT_BS[t][main]) for t in range(filt["s"], filt["e"] + 1)])
for mo in months:
    idx = np.where([x[:7] == mo for x in dd])[0]
    rows.append(dict(mo=mo, strat=float(cur[idx[-1]] / ps - 1), bench=float(lv[idx[-1]] / pb - 1),
                     amt=float(np.median(amt_mkt[idx]))))
    ps = float(cur[idx[-1]]); pb = float(lv[idx[-1]])
rdf = pd.DataFrame(rows); amt_med = rdf["amt"].median()
REG = {}
for name, m in (("bench_month_up>2%", rdf.bench > 0.02), ("bench_month_flat", rdf.bench.abs() <= 0.02),
                ("bench_month_down<-2%", rdf.bench < -0.02), ("mkt_amt_high", rdf.amt >= amt_med),
                ("mkt_amt_low", rdf.amt < amt_med)):
    sub = rdf[m]
    REG[name] = dict(n_months=int(len(sub)), strat_mean=round(float(sub.strat.mean()), 4),
                     bench_mean=round(float(sub.bench.mean()), 4),
                     excess_mean=round(float((sub.strat - sub.bench).mean()), 4),
                     strat_pos_share=round(float((sub.strat > 0).mean()), 3))
    print(f"REGIME-FILT {name}: {REG[name]}", flush=True)
RES["regimes_filt"] = REG
# risk
pk = np.maximum.accumulate(cur); under = cur < pk - 1e-12
longest = cur_run = 0
for u in under:
    cur_run = cur_run + 1 if u else 0; longest = max(longest, cur_run)
print(f"RISK-FILT med-curve mdd={float((cur/pk-1).min()):.4f} longest_underwater_days={longest} "
      f"expo_mean={float(np.median(filt['expo'],axis=0).mean()):.3f} expo_base_mean={float(np.median(base['expo'],axis=0).mean()):.3f}", flush=True)

# ---------- trades seed0 filtered + best/worst ----------
t0 = trf[trf.seed == 0].copy()
t0["code"] = [syms[i] for i in t0["i"]]; t0["name"] = [name_of.get(syms[i].replace(".", ""), "") for i in t0["i"]]
t0["entry_day"] = [days[t] for t in t0["ent"]]; t0["exit_day"] = [days[t] for t in t0["ex"]]
t0["gap"] = [float(GAP[t, i]) for t, i in zip(t0["ent"], t0["i"])]
t0["r_net05"] = t0["r"] - 0.005; t0["r_net10"] = t0["r"] - 0.01
t0[["code", "name", "entry_day", "exit_day", "gap", "r", "r_net05", "r_net10", "amt_en"]].to_csv(f"{OUT}/trades.csv", index=False)
for tag, sub in (("BEST10", t0.nlargest(10, "r")), ("WORST10", t0.nsmallest(10, "r"))):
    for r_ in sub.itertuples():
        print(f"{tag} {r_.code} {r_.name} {r_.entry_day}->{r_.exit_day} gap={r_.gap:.4f} r_net05={r_.r_net05:.4f}", flush=True)
print(f"CONFIG-COUNT: primary 1 band pre-specified by TODO13 ([-2%,0]); variants run={len(VAR)}; "
      f"rolling band grid={len(BANDS)}x3yrs; cost grid={len(grid_costs)}x3segments; "
      f"underlying cold rule inherited from ~15000-config search (62deep) -- filter test does not erase that", flush=True)
json.dump(RES, open(f"{OUT}/results.json", "w"), ensure_ascii=False, indent=1, default=str)
print("DONE results.json + trades.csv written")
