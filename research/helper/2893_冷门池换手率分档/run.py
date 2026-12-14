"""2893 cold-pool entry-day turnover tercile diagnostic for frozen 62 single-slot.
Engine verbatim from 2885/2877/2801 (1645); only docstring + analysis tail differ,
plus cold_run_log = cold_run copy with per-trade logging (anchors asserted
2.3442/2.0377/1.5890). Turnover: data-3y panel field, percent units (2851:
median 1.6773), coverage 2023-12-12.. only, so entry days before that are
MISSING (reported, not imputed). Tercile cutoffs fixed from candidate-pool
turnover quantiles (1/3, 2/3) over non-missing candidates; no threshold scan.
Per-tier stats for actual trades (30 seeds) and candidates (hypothetical 10d
forward return, same exit rule; includes sealed-limit-up candidates that could
not be bought). Only-tier reruns filter candidates by entry-day turnover tier
(known only at entry close -> post-hoc diagnostic, not executable rule, no
five-line judgement). formal_pass=0.
"""
import os, warnings, json, math
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float)
AMTBS = bs["amt"].astype(float); T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
last_digit = np.array([int(s[-1]) for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
COSTS = (0.0025, 0.005, 0.01)
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
      f"full={days[s0]}..{days[e0]} ndays={e0-s0+1}")
print(f"SPLIT odd_lastdigit_main={int((main & (last_digit % 2 == 1)).sum())} "
      f"even_lastdigit_main={int((main & (last_digit % 2 == 0)).sum())}")

# ---------- shared features (1625/1632 Leg A verbatim) ----------
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS/100.0, 0.0), 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
base_elig = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & main & (~ISST)
elig_b = base_elig & np.isfinite(RAW) & (RAW >= 3) & (amt_raw > 0)
def pct_within(x, elig):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
P = np.cumprod(1+Rc, axis=0)

def half_setup(half_mask):
    """All half-local: mret/gate/EQW, elig, mask. half_mask=None => full."""
    hm = np.ones(N, bool) if half_mask is None else half_mask
    m = main & hm & traded & ~bad & (np.arange(T)[:, None] > 0)
    mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
    lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values
    above = lvl > ma
    elig = elig_b & hm
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
           & (pct_within(off60, elig) <= 0.2)
    return mret, above, elig, mask

def cold_cands(mask_, elig_, above_, a=s0):
    cands = [None]*T
    for t in range(a, e0):
        if not above_[t-1]: continue
        idx = np.where(mask_[t-1] & traded[t] & elig_[t])[0]
        if len(idx): cands[t] = idx
    return cands

def cold_run(cands_, a=s0, K=8, Hd=10, nsim=30, seed_off=0):
    """1632 Leg A cold_run verbatim; seed_off only for resample line."""
    nc = len(COSTS); curves = []; stats_l = []
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        pend = [-1]*K; eq = np.zeros((e0-a+1, nc))
        ntr = att = blk = sub = nosub = 0; entries = []; hold_days = pend_days = 0
        for t in range(a, e0+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(COSTS))
                    hold[j] = -1; ntr += 1
            if t < e0:
                for j in range(K):
                    i = pend[j]
                    if i >= 0 and traded[t, i] and not luS[t, i]:
                        hold[j] = i; ent[j] = t; exd[j] = t+Hd; pend[j] = -1; entries.append(t)
            if t < e0 and cands_[t] is not None:
                free = [j for j in range(K) if hold[j] < 0 and pend[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0) | set(p for p in pend if p >= 0)
                    cl = [int(i) for i in cands_[t] if int(i) not in held]
                    rng = np.random.default_rng((k+seed_off, t)); rng.shuffle(cl)
                    picks = list(zip(free, cl))
                    rest = [i for i in cl[len(picks):] if not luS[t, i]]
                    for j, i in picks:
                        att += 1
                        if luS[t, i]:
                            blk += 1
                            if rest: pend[j] = rest.pop(0); sub += 1
                            else: nosub += 1
                        else:
                            hold[j] = i; ent[j] = t; exd[j] = t+Hd; entries.append(t)
            hold_days += sum(1 for h in hold if h >= 0)
            pend_days += sum(1 for h in pend if h >= 0)
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-a] = v.sum(0)
        curves.append(eq)
        stats_l.append(dict(ntr=ntr, att=att, blk=blk, sub=sub, nosub=nosub,
                            entries=len(entries), hold_days=hold_days, pend_days=pend_days))
    return np.array(curves), stats_l

# ---------- stats ----------
def wk_groups(dts):
    wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
    return list(wk.groupby(wk).indices.values())
def weekly_from(curves, dts):
    groups = wk_groups(dts); out = []
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    for k in range(len(curves)):
        out.append([ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in groups])
    return np.array(out), len(groups)

def seg_medians(cur05):
    dts = days[s0:e0+1]; segs = []
    for y0, y1 in [(2021, 2023), (2024, 2026)]:
        idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
        base = cur05[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur05))
        segs.append(float(np.median(cur05[:, idx[-1]]/base)))
    yrs = []
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        base = cur05[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur05))
        yrs.append(float(np.median(cur05[:, idx[-1]]/base)))
    return segs, yrs

def report(name, curves, mret_, trades_med):
    """curves (30, ndays, 3). Prints per-cost lines + weekly t at 0.5%
    vs half-local EQW. Returns dict of 0.5% stats."""
    dts = days[s0:e0+1]
    eqw = np.cumprod(1+mret_[s0:e0+1])
    we, nwk = weekly_from(eqw[None, :], dts); we = we[0]
    out = {}
    for ci, cost in enumerate(COSTS):
        cur = curves[:, :, ci]; fin = cur[:, -1]
        ext = np.hstack([np.ones((len(cur), 1)), cur])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        extra = ""
        if ci == 1:
            w, _ = weekly_from(cur, dts)
            t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(len(cur))]
            te = [stats.ttest_rel(w[k], we).statistic for k in range(len(cur))]
            extra = (f" wk_t_vs0_med={np.median(t0):.3f} wk_t_vsEQW_med={np.median(te):.3f} "
                     f"wk_t_vsEQW_p10={np.percentile(te,10):.3f} wk_t_vsEQW_p90={np.percentile(te,90):.3f} "
                     f"nweeks={nwk} wk_mean_med={np.median(w.mean(1)):.5f}")
            segs, yrs = seg_medians(cur)
            out = dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                       p90=float(np.percentile(fin, 90)), mdd_med=float(np.median(mdd)),
                       mdd_worst=float(mdd.min()), segs=segs, yrs=yrs,
                       eqw_term=float(eqw[-1]),
                       eqw_mdd=float((np.concatenate([[1.0], eqw]) /
                                      np.maximum.accumulate(np.concatenate([[1.0], eqw]))-1).min()),
                       t_eqw_med=float(np.median(te)), t0_med=float(np.median(t0)), nwk=nwk)
        print(f"{name} cost={cost} med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} "
              f"p90={np.percentile(fin,90):.4f} mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f} "
              f"trades_med={trades_med}" + extra)
    print(f"SEG {name} 2021-23={out['segs'][0]:.4f} 2024-26={out['segs'][1]:.4f} "
          + " ".join(f"{2021+i}={y:.4f}" for i, y in enumerate(out['yrs'])))
    print(f"EQW_LOCAL {name} terminal={out['eqw_term']:.4f} mdd={out['eqw_mdd']:.4f}")
    return out

def funnel(name, fst):
    print(f"FUNNEL {name} att_med={np.median([x['att'] for x in fst]):.0f} "
          f"blk_med={np.median([x['blk'] for x in fst]):.0f} sub_med={np.median([x['sub'] for x in fst]):.0f} "
          f"nosub_med={np.median([x['nosub'] for x in fst]):.0f} "
          f"entries_med={np.median([x['entries'] for x in fst]):.0f} "
          f"trades_med={np.median([x['ntr'] for x in fst]):.0f} "
          f"hold_days_med={np.median([x['hold_days'] for x in fst]):.0f} "
          f"pend_days_med={np.median([x['pend_days'] for x in fst]):.0f}")




def stats_at(curves, mret_, ci):
    dts = days[s0:e0+1]
    eqw = np.cumprod(1+mret_[s0:e0+1])
    we, nwk = weekly_from(eqw[None, :], dts); we = we[0]
    cur = curves[:, :, ci]; fin = cur[:, -1]
    ext = np.hstack([np.ones((len(cur), 1)), cur])
    mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
    w, _ = weekly_from(cur, dts)
    t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(len(cur))]
    te = [stats.ttest_rel(w[k], we).statistic for k in range(len(cur))]
    segs, yrs = seg_medians(cur)
    return dict(cost=float(COSTS[ci]), med=float(np.median(fin)),
                p10=float(np.percentile(fin, 10)), p90=float(np.percentile(fin, 90)),
                mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
                segs=segs, yrs=yrs, eqw_term=float(eqw[-1]),
                eqw_mdd=float((np.concatenate([[1.0], eqw]) /
                               np.maximum.accumulate(np.concatenate([[1.0], eqw]))-1).min()),
                t_eqw_med=float(np.median(te)), t_eqw_p10=float(np.percentile(te, 10)),
                t_eqw_p90=float(np.percentile(te, 90)), t0_med=float(np.median(t0)),
                nwk=nwk, wk_mean_med=float(np.median(w.mean(1))))

def report_cost(name, curves, mret_, trades_med):
    out = []
    for ci in range(len(COSTS)):
        s = stats_at(curves, mret_, ci); out.append(s)
        print(f"{name} cost={s['cost']} med={s['med']:.4f} p10={s['p10']:.4f} p90={s['p90']:.4f} "
              f"mdd_med={s['mdd_med']:.4f} mdd_worst={s['mdd_worst']:.4f} trades_med={trades_med} "
              f"wk_t_vs0_med={s['t0_med']:.3f} wk_t_vsEQW_med={s['t_eqw_med']:.3f} "
              f"wk_t_vsEQW_p10={s['t_eqw_p10']:.3f} wk_t_vsEQW_p90={s['t_eqw_p90']:.3f} "
              f"nweeks={s['nwk']} wk_mean_med={s['wk_mean_med']:.5f}")
        print(f"SEG {name} cost={s['cost']} 2021-23={s['segs'][0]:.4f} 2024-26={s['segs'][1]:.4f} "
              + " ".join(f"{2021+i}={y:.4f}" for i, y in enumerate(s['yrs'])))
    print(f"EQW_LOCAL {name} terminal={out[1]['eqw_term']:.4f} mdd={out[1]['eqw_mdd']:.4f}")
    return out

def five_at(name, strat, rand, res):
    incr = strat["med"]-rand["med"]
    lines = [("L1", strat["med"]>1.44), ("L2", strat["segs"][0]>1 and strat["segs"][1]>1),
             ("L3", strat["p10"]>1), ("L4", incr>0.2), ("L5", res["p10"]>1)]
    n = sum(ok for _, ok in lines)
    print(f"FIVELINE {name} cost={strat['cost']} " + " ".join(f"{a}={'PASS' if ok else 'FAIL'}" for a, ok in lines) +
          f" TOTAL {n}/5 med={strat['med']:.4f} segs={strat['segs'][0]:.4f}/{strat['segs'][1]:.4f} "
          f"p10={strat['p10']:.4f} rand_med={rand['med']:.4f} incr={incr:.4f} resample_p10={res['p10']:.4f}")
    return dict(cost=strat["cost"], lines={a: bool(ok) for a, ok in lines},
                total=int(n), incr=float(incr))



def cold_run_log(cands_, a=s0, K=1, Hd=10, nsim=30, seed_off=0):
    """cold_run copy + per-trade log (sym, entry t, exit t, gross r). Logic identical."""
    nc = len(COSTS); curves = []; stats_l = []; trades_l = []
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        pend = [-1]*K; eq = np.zeros((e0-a+1, nc))
        ntr = att = blk = sub = nosub = 0; entries = []; hold_days = pend_days = 0
        tr = []
        for t in range(a, e0+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(COSTS))
                    tr.append(dict(sym=int(i), entry=int(ent[j]), exit=int(t), r=float(r),
                                   forced_e0=bool(t == e0 and not (traded[t, i] and not dnS[t, i]))))
                    hold[j] = -1; ntr += 1
            if t < e0:
                for j in range(K):
                    i = pend[j]
                    if i >= 0 and traded[t, i] and not luS[t, i]:
                        hold[j] = i; ent[j] = t; exd[j] = t+Hd; pend[j] = -1; entries.append(t)
            if t < e0 and cands_[t] is not None:
                free = [j for j in range(K) if hold[j] < 0 and pend[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0) | set(p for p in pend if p >= 0)
                    cl = [int(i) for i in cands_[t] if int(i) not in held]
                    rng = np.random.default_rng((k+seed_off, t)); rng.shuffle(cl)
                    picks = list(zip(free, cl))
                    rest = [i for i in cl[len(picks):] if not luS[t, i]]
                    for j, i in picks:
                        att += 1
                        if luS[t, i]:
                            blk += 1
                            if rest: pend[j] = rest.pop(0); sub += 1
                            else: nosub += 1
                        else:
                            hold[j] = i; ent[j] = t; exd[j] = t+Hd; entries.append(t)
            hold_days += sum(1 for h in hold if h >= 0)
            pend_days += sum(1 for p in pend if p >= 0)
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-a] = v.sum(0)
        assert len(tr) == ntr
        curves.append(eq); trades_l.append(tr)
        stats_l.append(dict(ntr=ntr, att=att, blk=blk, sub=sub, nosub=nosub,
                            entries=len(entries), hold_days=hold_days, pend_days=pend_days))
    return np.array(curves), stats_l, trades_l

def run_group(label, hm, anchor_med=None, full_lines=False):
    mret_h, above_h, elig_h, mask_h = half_setup(hm)
    print(f"FUNNEL_POOL {label} stocks_main={int((main & (np.ones(N, bool) if hm is None else hm)).sum())} "
          f"elig_days_med={np.median(elig_h[s0:e0].sum(1)):.0f} mask_days_med={np.median(mask_h[s0:e0].sum(1)):.0f} "
          f"gate_days={int(above_h[s0:e0].sum())}/{e0-s0}")
    data = {}; strat_trades = None
    kinds = [("strat", cold_cands(mask_h, elig_h, above_h), 0)]
    if full_lines:
        kinds += [("rand", cold_cands(elig_h, elig_h, above_h), 0),
                  ("resample", cold_cands(mask_h, elig_h, above_h), 1000)]
    for kind, cands, seed_off in kinds:
        if kind == "strat":
            cur, st, strat_trades = cold_run_log(cands, K=1, seed_off=seed_off)
        else:
            cur, st = cold_run(cands, K=1, seed_off=seed_off)
        nm = f"{label} {kind}"
        sts = report_cost(nm, cur, mret_h, int(np.median([x['ntr'] for x in st])))
        funnel(nm, st)
        data[kind] = dict(costs=sts, trades_med=int(np.median([x['ntr'] for x in st])))
    if anchor_med is not None:
        ok = abs(data['strat']['costs'][1]['med']-anchor_med) < 0.00005
        print(f"ANCHOR {label} med={data['strat']['costs'][1]['med']:.4f} must={anchor_med:.4f} match={ok}")
        assert ok, f"replication fail {label}"
    g = dict(data)
    if full_lines:
        g["fiveline_by_cost"] = [five_at(label, data['strat']['costs'][ci], data['rand']['costs'][ci],
                                         data['resample']['costs'][ci]) for ci in range(3)]
    RESULTS["groups"][label] = g
    return data, (mret_h, above_h, elig_h, mask_h), strat_trades


# ---------- 2893 turnover load (data-3y panel, percent units, 2851) ----------
import csv, gzip
from collections import Counter
PANEL3Y = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
day_idx = {d: i for i, d in enumerate(days)}; sym_idx = {s: i for i, s in enumerate(syms)}
TO = np.full((T, N), np.nan)
rows = matched = blank = unmatched_day = unmatched_sym = dup = 0
panel_dates = []
with gzip.open(PANEL3Y, "rt", encoding="utf-8", newline="") as f:
    for row in csv.DictReader(f):
        rows += 1; panel_dates.append(row["date"])
        t = day_idx.get(row["date"]); i = sym_idx.get(row["symbol"])
        if t is None: unmatched_day += 1; continue
        if i is None: unmatched_sym += 1; continue
        raw = (row.get("turnover") or "").strip()
        if raw == "": blank += 1; continue
        if np.isfinite(TO[t, i]): dup += 1
        TO[t, i] = float(raw); matched += 1
to_finite = np.isfinite(TO)
print(f"TURNOVER_PANEL rows={rows} dates={min(panel_dates)}..{max(panel_dates)} matched_finite={matched} "
      f"blank={blank} unmatched_day={unmatched_day} unmatched_sym={unmatched_sym} dup_overwrite={dup}")
print(f"TURNOVER_ALIGNED finite_cells={int(to_finite.sum())} med={float(np.nanmedian(TO)):.4f} "
      f"p90={float(np.nanpercentile(TO,90)):.4f} max={float(np.nanmax(TO)):.4f} "
      f"first_finite_day={days[int(np.where(to_finite.any(1))[0][0])]} last_finite_day={days[int(np.where(to_finite.any(1))[0][-1])]}")
# missing by sample year (all main-board cells, and candidate/trade level below)
for y in range(2021, 2027):
    idx = [t for t in range(s0, e0+1) if int(days[t][:4]) == y]
    cells = to_finite[idx][:, main]
    print(f"TURNOVER_COVER year={y} sample_days={len(idx)} main_cells={cells.size} finite={int(cells.sum())} "
          f"finite_share={cells.mean():.4f}")

RESULTS = {"task": "2893_冷门池换手率分档对照", "formal_pass": 0,
  "definition": "entry-day turnover (data-3y panel, percent units per 2851, coverage 2023-12-12..; earlier entry days missing, not imputed); tercile cutoffs = candidate-pool turnover 1/3 & 2/3 quantiles over non-missing candidates, fixed, no threshold scan; actual-trade stats over 30 seeds; candidate hypothetical 10d forward return with same exit rule (incl sealed-LU unbuyable); only-tier reruns filter cands by entry-day tier (post-hoc diagnostic, turnover known at entry close, not executable, no five-line judgement); missing-tier excluded from reruns so pre-2023-12-12 idle cash",
  "panel": dict(T=int(T), N=int(N), first=days[0], last=days[-1], sample=[days[s0], days[e0]]),
  "turnover_panel": dict(rows=int(rows), matched_finite=int(matched), blank=int(blank),
                         unmatched_day=int(unmatched_day), unmatched_sym=int(unmatched_sym),
                         dup_overwrite=int(dup), aligned_finite=int(to_finite.sum()),
                         aligned_median=float(np.nanmedian(TO))),
  "groups": {}}

# ---------- baseline (anchors asserted) ----------
full_data, (mret_f, above_f, elig_f, mask_f), base_trades = run_group("FULL1", None, anchor_med=2.3442, full_lines=True)
run_group("ODD", last_digit % 2 == 1, anchor_med=2.0377, full_lines=True)
run_group("EVEN", last_digit % 2 == 0, anchor_med=1.5890, full_lines=True)

# ---------- candidate pool + tercile cutoffs (fixed from candidate pool) ----------
cands_f = cold_cands(mask_f, elig_f, above_f)
cand_list = [(t, int(i)) for t in range(s0, e0) if cands_f[t] is not None for i in cands_f[t]]
cand_days = sum(1 for t in range(s0, e0) if cands_f[t] is not None)
cand_to = np.array([TO[t, i] for t, i in cand_list])
cand_finite = np.isfinite(cand_to)
q1, q2 = np.nanpercentile(cand_to, [100/3, 200/3])
print(f"CANDS stockdays={len(cand_list)} cand_days={cand_days} turnover_finite={int(cand_finite.sum())} "
      f"missing={int((~cand_finite).sum())} missing_share={float((~cand_finite).mean()):.4f}")
print(f"CAND_TURNOVER med={float(np.nanmedian(cand_to)):.4f} p10={float(np.nanpercentile(cand_to,10)):.4f} "
      f"p90={float(np.nanpercentile(cand_to,90)):.4f} min={float(np.nanmin(cand_to)):.4f} max={float(np.nanmax(cand_to)):.4f}")
print(f"TERCILE_CUTOFFS q33={q1:.6f} q67={q2:.6f} (percent units; tier LOW<=q33<MID<=q67<HIGH; fixed, no scan)")
for y in range(2021, 2027):
    sel = [k for k, (t, i) in enumerate(cand_list) if int(days[t][:4]) == y]
    fin = int(cand_finite[sel].sum()) if sel else 0
    print(f"CAND_COVER year={y} cands={len(sel)} turnover_finite={fin} missing={len(sel)-fin}")
RESULTS["tercile"] = dict(q33=float(q1), q67=float(q2), cand_stockdays=len(cand_list),
                          cand_days=int(cand_days), cand_finite=int(cand_finite.sum()),
                          cand_missing=int((~cand_finite).sum()),
                          cand_turnover_median=float(np.nanmedian(cand_to)))

def tier_of(v):
    if not np.isfinite(v): return "MISSING"
    return "LOW" if v <= q1 else ("MID" if v <= q2 else "HIGH")

def tier_stats(label, rs, tos):
    """rs gross returns array, tos turnover array. Net = gross-0.005."""
    out = {}
    for tier in ["LOW", "MID", "HIGH", "MISSING", "ALL"]:
        sel = np.ones(len(rs), bool) if tier == "ALL" else np.array([tier_of(v) == tier for v in tos])
        r = rs[sel]; net = r - 0.005
        if len(r) == 0:
            print(f"TIER {label} {tier} n=0"); out[tier] = dict(n=0); continue
        d = dict(n=int(len(r)), share=float(len(r)/len(rs)),
                 to_med=float(np.nanmedian(tos[sel])) if np.isfinite(tos[sel]).any() else None,
                 gross_mean=float(r.mean()), gross_med=float(np.median(r)),
                 net_mean=float(net.mean()), net_med=float(np.median(net)),
                 win_gross=float((r > 0).mean()), win_net=float((net > 0).mean()),
                 p10=float(np.percentile(r, 10)), p90=float(np.percentile(r, 90)))
        out[tier] = d
        print(f"TIER {label} {tier} n={d['n']} share={d['share']:.4f} to_med={d['to_med']} "
              f"gross_mean={d['gross_mean']:.4f} gross_med={d['gross_med']:.4f} "
              f"net05_mean={d['net_mean']:.4f} net05_med={d['net_med']:.4f} "
              f"win_gross={d['win_gross']:.4f} win_net05={d['win_net']:.4f} p10={d['p10']:.4f} p90={d['p90']:.4f}")
    return out

# candidate hypothetical forward return: exit first t'>=t+10 traded & not dnS, cap e0 (same rule)
cand_r = np.empty(len(cand_list))
for k, (t, i) in enumerate(cand_list):
    x = e0
    for tt in range(min(t+10, e0), e0+1):
        if traded[tt, i] and not dnS[tt, i]: x = tt; break
    cand_r[k] = P[x, i]/P[t, i]-1
cand_lu = np.array([bool(luS[t, i]) for t, i in cand_list])
print(f"CAND_HYP sealed_lu_at_entry={int(cand_lu.sum())}/{len(cand_list)} (unbuyable, included in hypothetical, diagnostic)")
RESULTS["cand_tiers"] = tier_stats("CAND", cand_r, cand_to)
RESULTS["cand_sealed_lu"] = int(cand_lu.sum())

# actual trades (30 seeds)
all_tr = [tr for seed in base_trades for tr in seed]
tr_r = np.array([tr["r"] for tr in all_tr]); tr_to = np.array([TO[tr["entry"], tr["sym"]] for tr in all_tr])
print(f"TRADES total_seed_trades={len(all_tr)} turnover_finite={int(np.isfinite(tr_to).sum())} "
      f"missing={int((~np.isfinite(tr_to)).sum())} missing_share={float((~np.isfinite(tr_to)).mean()):.4f}")
for y in range(2021, 2027):
    sel = [k for k, tr in enumerate(all_tr) if int(days[tr["entry"]][:4]) == y]
    fin = int(np.isfinite(tr_to[sel]).sum()) if sel else 0
    print(f"TRADE_COVER year={y} seed_trades={len(sel)} turnover_finite={fin} missing={len(sel)-fin}")
RESULTS["trade_tiers"] = tier_stats("TRADE", tr_r, tr_to)
# per-seed tier counts (median) for scale
for tier in ["LOW", "MID", "HIGH", "MISSING"]:
    cnts = [sum(1 for tr in seed if tier_of(TO[tr["entry"], tr["sym"]]) == tier) for seed in base_trades]
    print(f"TRADE_PERSEED {tier} med={float(np.median(cnts)):.1f} min={min(cnts)} max={max(cnts)}")

# ---------- only-tier reruns (post-hoc diagnostic) ----------
base_med = full_data['strat']['costs'][1]['med']; base_p10 = full_data['strat']['costs'][1]['p10']
for tier in ["LOW", "MID", "HIGH"]:
    cands_t = [None]*T; kept = kept_days = 0; first_kept = None
    for t in range(s0, e0):
        if cands_f[t] is None: continue
        idx = np.array([int(i) for i in cands_f[t] if tier_of(TO[t, int(i)]) == tier], dtype=int)
        if len(idx):
            cands_t[t] = idx; kept += len(idx); kept_days += 1
            if first_kept is None: first_kept = days[t]
    print(f"DIAG ONLY_{tier} kept_cand_stockdays={kept} kept_days={kept_days} first_kept_day={first_kept} "
          f"posthoc=1 diagnostic_only=1")
    cur, st, trs = cold_run_log(cands_t, K=1)
    nm = f"ONLY_{tier}"
    sts = report_cost(nm, cur, mret_f, int(np.median([x['ntr'] for x in st])))
    funnel(nm, st)
    s = sts[1]
    print(f"DIAG_RESULT {nm} med05={s['med']:.4f} vs_base={base_med:.4f} ratio={s['med']/base_med:.4f} "
          f"p10={s['p10']:.4f} vs_base_p10={base_p10:.4f} segs={s['segs'][0]:.4f}/{s['segs'][1]:.4f} "
          f"trades_med={int(np.median([x['ntr'] for x in st]))} (idle cash before turnover coverage; not comparable as rule)")
    RESULTS["groups"][nm] = dict(costs=sts, trades_med=int(np.median([x['ntr'] for x in st])),
                                 kept_cand_stockdays=int(kept), kept_days=int(kept_days),
                                 first_kept_day=first_kept,
                                 diag_vs_base=dict(med_ratio=float(s['med']/base_med)))

def clean(o):
    if isinstance(o, dict): return {k: clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [clean(v) for v in o]
    if isinstance(o, (np.floating,)): return round(float(o), 6)
    if isinstance(o, float): return round(o, 6)
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (np.bool_,)): return bool(o)
    return o
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json"), "w") as f:
    json.dump(clean(RESULTS), f, ensure_ascii=False, indent=1)
print("NOTE turnover coverage starts 2023-12-12; earlier entries MISSING not imputed; terciles from candidate pool fixed; only-tier reruns post-hoc diagnostic; formal_pass=0; frozen rule unchanged")
print("DONE")
