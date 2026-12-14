"""2880 cold-pool vs full-mainboard equal-weight control, by year: frozen 62
single-slot (1645 engine via 2801 run.py, verbatim up to funnel()).
Anchors asserted first (2.3442 / odd 2.0377 / even 1.5890). Then per year
2021..2026 and full period: strategy segment-terminal median (30 seeds,
0.5% cost) vs equal-weight segment terminal, excess as ratio and log-diff,
and per-seed paired weekly-return-difference t vs EQW (median across seeds,
nweeks stated). Odd/even halves same table vs half-local EQW (engine
convention), plus supplementary halves vs full-mainboard EQW. Diagnostic
only, formal_pass=0, no rule/threshold/split change. Seeds 0-29.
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



# ---------- 2880 yearly vs EQW ----------
DTS = days[s0:e0+1]
def five(name, strat, rand, res):
    incr = strat["med"]-rand["med"]
    lines = [("L1", strat["med"]>1.44), ("L2", strat["segs"][0]>1 and strat["segs"][1]>1),
             ("L3", strat["p10"]>1), ("L4", incr>0.2), ("L5", res["p10"]>1)]
    n = sum(ok for _, ok in lines)
    print(f"FIVELINE {name} " + " ".join(f"{a}={'PASS' if ok else 'FAIL'}" for a, ok in lines) +
          f" TOTAL {n}/5 med={strat['med']:.4f} segs={strat['segs'][0]:.4f}/{strat['segs'][1]:.4f} "
          f"p10={strat['p10']:.4f} rand_med={rand['med']:.4f} incr={incr:.4f} resample_p10={res['p10']:.4f}")
    return dict(lines={a: bool(ok) for a, ok in lines}, total=int(n), incr=float(incr))

def period_stats(cur05, mret_, idx, label):
    """cur05 (30,ndays) strategy NAV at 0.5%; idx = period day indices into DTS.
    Segment terminal per seed = eq[idx[-1]]/eq[idx[0]-1] (base 1.0 if idx[0]==0).
    EQW from mret_ (local universe), same segment. Weekly groups = engine
    wk_groups on the period dates (calendar-year prefix + ISO week), so yearly
    week sets partition the full-period 302 weeks; first partial week's base is
    the day before the period. t = per-seed paired ttest_rel(strat_wk, eqw_wk)."""
    base_i = idx[0]-1
    sbase = cur05[:, base_i] if base_i >= 0 else np.ones(len(cur05))
    seg = cur05[:, idx[-1]]/sbase
    eqw = np.cumprod(1+mret_[s0:e0+1])
    ebase = eqw[base_i] if base_i >= 0 else 1.0
    eqw_seg = float(eqw[idx[-1]]/ebase)
    groups = wk_groups([DTS[i] for i in idx])
    def wk(cur):
        ext = np.concatenate([[cur[base_i] if base_i >= 0 else 1.0], cur[idx]])
        return np.array([ext[g[-1]+1]/ext[g[0]]-1 for g in groups])
    we = wk(eqw); ts = []; diffs = []
    for k in range(len(cur05)):
        w = wk(cur05[k]); diffs.append((w-we).mean())
        ts.append(stats.ttest_rel(w, we).statistic)
    ts = np.array(ts); med = float(np.median(seg))
    out = dict(period=label, ndays=len(idx), nweeks=len(groups),
               strat_med=med, strat_p10=float(np.percentile(seg, 10)),
               strat_p90=float(np.percentile(seg, 90)),
               eqw_seg=eqw_seg, excess_ratio=med/eqw_seg,
               excess_log=float(np.log(med)-np.log(eqw_seg)),
               frac_seeds_beat_eqw=float((seg > eqw_seg).mean()),
               wk_t_med=float(np.median(ts)), wk_t_p10=float(np.percentile(ts, 10)),
               wk_t_p90=float(np.percentile(ts, 90)),
               frac_seeds_t_pos=float((ts > 0).mean()),
               wk_diff_mean_med=float(np.median(diffs)))
    print(f"YEARLY {label} ndays={out['ndays']} nweeks={out['nweeks']} "
          f"strat_med={med:.4f} p10={out['strat_p10']:.4f} p90={out['strat_p90']:.4f} "
          f"eqw_seg={eqw_seg:.4f} excess_ratio={out['excess_ratio']:.4f} "
          f"excess_log={out['excess_log']:+.4f} frac_beat_eqw={out['frac_seeds_beat_eqw']:.4f} "
          f"wk_t_med={out['wk_t_med']:.3f} wk_t_p10={out['wk_t_p10']:.3f} wk_t_p90={out['wk_t_p90']:.3f} "
          f"frac_t_pos={out['frac_seeds_t_pos']:.4f} wk_diff_mean_med={out['wk_diff_mean_med']:+.5f}")
    return out

RESULTS = {"task": "2880_冷门池与全主板等", "formal_pass": 0,
  "definition": "per year 2021..2026 + full: frozen62 single-slot segment-terminal median (30 seeds, 0.5% cost) vs equal-weight segment terminal (half-local EQW for odd/even, engine convention; supplementary halves vs full EQW); excess ratio=strat_med/eqw_seg, excess log=ln(strat_med)-ln(eqw_seg); weekly t = per-seed paired ttest_rel on engine weekly groups within period, median across seeds",
  "groups": {}}
FULL_MRET = None
def run_group(label, hm, anchor_med):
    global FULL_MRET
    mret_h, above_h, elig_h, mask_h = half_setup(hm)
    if hm is None: FULL_MRET = mret_h
    print(f"FUNNEL_POOL {label} stocks_main={int((main & (np.ones(N, bool) if hm is None else hm)).sum())} "
          f"elig_days_med={np.median(elig_h[s0:e0].sum(1)):.0f} mask_days_med={np.median(mask_h[s0:e0].sum(1)):.0f} "
          f"gate_days={int(above_h[s0:e0].sum())}/{e0-s0}")
    data = {}
    strat_cur = None
    for kind, cands, seed_off in [("strat", cold_cands(mask_h, elig_h, above_h), 0),
                                  ("rand", cold_cands(elig_h, elig_h, above_h), 0),
                                  ("resample", cold_cands(mask_h, elig_h, above_h), 1000)]:
        cur, st = cold_run(cands, K=1, seed_off=seed_off)
        if kind == "strat": strat_cur = cur
        nm = f"{label} {kind}"
        rep = report(nm, cur, mret_h, int(np.median([x['ntr'] for x in st]))); funnel(nm, st)
        data[kind] = dict(rep=rep, trades_med=int(np.median([x['ntr'] for x in st])),
                          cost_meds=[float(np.median(cur[:, -1, ci])) for ci in range(3)])
        print(f"COSTMED {nm} 025/05/10=" + "/".join(f"{x:.4f}" for x in data[kind]['cost_meds']))
    ok = abs(data['strat']['rep']['med']-anchor_med) < 0.00005
    print(f"ANCHOR {label} med={data['strat']['rep']['med']:.4f} must={anchor_med:.4f} match={ok}")
    assert ok, f"replication fail {label}"
    f = five(label, data['strat']['rep'], data['rand']['rep'], data['resample']['rep'])
    cur05 = strat_cur[:, :, 1]
    yearly = []
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(DTS) if int(x[:4]) == y]
        yearly.append(period_stats(cur05, mret_h, idx, f"{label} {y}"))
    full = period_stats(cur05, mret_h, list(range(len(DTS))), f"{label} FULL")
    assert sum(r['nweeks'] for r in yearly) == full['nweeks'], "yearly weeks must partition full"
    print(f"WEEKSUM {label} sum_yearly_nweeks={sum(r['nweeks'] for r in yearly)} full_nweeks={full['nweeks']}")
    sup = None
    if hm is not None:  # supplementary: halves vs full-mainboard EQW
        sup = []
        for y in range(2021, 2027):
            idx = [i for i, x in enumerate(DTS) if int(x[:4]) == y]
            sup.append(period_stats(cur05, FULL_MRET, idx, f"{label}_vsFULLEQW {y}"))
        sup.append(period_stats(cur05, FULL_MRET, list(range(len(DTS))), f"{label}_vsFULLEQW FULL"))
    RESULTS["groups"][label] = dict(data=data, fiveline=f, yearly=yearly, full=full,
                                    yearly_vs_full_eqw=sup)
    return data

# ---------- anchor 8-slot (1645) ----------
mret_f, above_f, elig_f, mask_f = half_setup(None)
anc_cur, anc_st = cold_run(cold_cands(mask_f, elig_f, above_f))
anc = report("ANCHOR_FULL8 62full", anc_cur, mret_f, int(np.median([x["ntr"] for x in anc_st])))
funnel("ANCHOR_FULL8 62full", anc_st)
print(f"ANCHOR 62full8 med={anc['med']:.4f} must=2.1868 match={abs(anc['med']-2.1868)<0.00005}")
assert abs(anc['med']-2.1868) < 0.00005
RESULTS["anchor_8slot_med"] = anc['med']
run_group("FULL1", None, anchor_med=2.3442)
run_group("ODD", last_digit % 2 == 1, anchor_med=2.0377)
run_group("EVEN", last_digit % 2 == 0, anchor_med=1.5890)
def clean(o):
    if isinstance(o, dict): return {k: clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [clean(v) for v in o]
    if isinstance(o, (np.floating,)): return round(float(o), 6)
    if isinstance(o, float): return round(o, 6)
    if isinstance(o, (np.integer,)): return int(o)
    return o
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json"), "w") as fh:
    json.dump(clean(RESULTS), fh, ensure_ascii=False, indent=1)
print("NOTE yearly excess vs EQW diagnostic only; formal_pass=0; no rule/threshold/split change")
print("DONE")
