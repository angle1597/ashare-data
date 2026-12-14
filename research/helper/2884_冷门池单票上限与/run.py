"""2884 cold-pool single-slot capacity / market-impact estimate.
Frozen 62 single-slot engine verbatim from 2877 (itself 2801/1645); only
docstring, trade-list recording in cold_run, and analysis tail differ.
Anchor asserted: single-slot full med 2.3442 at 0.5% (also odd/even).
Capacity: actual FULL strat trades (30 seeds) entry/exit day panel amount
(AMTBS, yuan) vs fixed nominal full-position sizes 100k/500k/1M CNY:
participation = size/amount distributions. Impact model is an ASSUMPTION,
unverified: one-way impact = k*sqrt(participation), k in {0.01,0.02,0.03}
(main 0.02, conservative-ish), NOT measured slippage. Extra round-trip cost
per trade applied mechanically on top of 0.5% baseline: prod(1+r-0.005-extra).
Missing/nonpositive amount legs counted, excluded from participation stats,
extra=0 in primary drag; sensitivity imputes amount=amt_raw*100 (20d mean).
Equity-scaled sensitivity: size = initial capital * equity at entry.
formal_pass=0, paper only, no rule change."""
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
    nc = len(COSTS); curves = []; stats_l = []; all_trades = []
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        pend = [-1]*K; eq = np.zeros((e0-a+1, nc))
        ntr = att = blk = sub = nosub = 0; entries = []; hold_days = pend_days = 0; trades_rec = []
        for t in range(a, e0+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(COSTS))
                    trades_rec.append(dict(ent=int(ent[j]), exit=int(t), idx=int(i), r=float(r)))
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
        curves.append(eq); all_trades.append(trades_rec)
        stats_l.append(dict(ntr=ntr, att=att, blk=blk, sub=sub, nosub=nosub,
                            entries=len(entries), hold_days=hold_days, pend_days=pend_days))
    globals()['LAST_TRADES'] = all_trades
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



# ---------- 2877 cost-tier analysis ----------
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

def elasticity(name, sts):
    """d ln(median terminal)/d cost; cost as fraction and per 1pp. 3 tiers only."""
    out = []
    for i, j in [(0, 1), (1, 2), (0, 2)]:
        dln = math.log(sts[j]["med"])-math.log(sts[i]["med"])
        dcost = sts[j]["cost"]-sts[i]["cost"]
        e = dict(pair=f"{sts[i]['cost']}->{sts[j]['cost']}", dln_med=float(dln),
                 dcost=float(dcost), elast_per_cost_unit=float(dln/dcost),
                 elast_per_pp=float(dln/(dcost*100)),
                 med_ratio=float(sts[j]["med"]/sts[i]["med"]))
        out.append(e)
        print(f"ELASTICITY {name} {e['pair']} dln_med={dln:.4f} dcost={dcost:.4f} "
              f"dln/dcost={e['elast_per_cost_unit']:.4f} per_pp={e['elast_per_pp']:.4f} "
              f"med_ratio={e['med_ratio']:.4f}")
    return out

def breakeven_approx(name, sts, key, target):
    """3-point log-linear (ln value vs cost) interpolation; extrapolation beyond
    the tier range uses the nearest segment slope. Approximate only."""
    xs = [s["cost"]*100 for s in sts]           # cost in pp
    ys = [math.log(s[key]) for s in sts]
    yt = math.log(target)
    if ys[0] >= yt >= ys[1]:
        seg, kind = 0, "interp"
    elif ys[1] >= yt >= ys[2]:
        seg, kind = 1, "interp"
    elif yt < ys[2]:
        seg, kind = 1, "extrap_beyond_1pct"
    else:
        seg, kind = 0, "extrap_below_0.25pct"
    slope = (ys[seg+1]-ys[seg])/(xs[seg+1]-xs[seg])
    x_star = xs[seg]+(yt-ys[seg])/slope
    print(f"BREAKEVEN_APPROX {name} {key}={target} cost_pp={x_star:.4f} kind={kind} "
          f"segment={xs[seg]}->{xs[seg+1]}pp slope_dln_per_pp={slope:.4f} "
          f"values=" + "/".join(f"{s[key]:.4f}" for s in sts))
    return dict(key=key, target=target, cost_pp=float(x_star), kind=kind,
                segment_pp=[xs[seg], xs[seg+1]], slope_dln_per_pp=float(slope))

RESULTS = {"task": "2884_冷门池单票上限与资金容量", "formal_pass": 0,
  "definition": "frozen 62 single-slot baseline (2877 verbatim) + capacity: FULL strat actual trades entry/exit amount (yuan) vs fixed 100k/500k/1M CNY full position participation; impact ASSUMPTION unverified one-way=k*sqrt(participation) k=0.01/0.02/0.03 extra round-trip on top of 0.5% baseline, mechanical terminal drag; missing amount legs excluded/extra=0 primary, amt_raw*100 impute sensitivity; equity-scaled sensitivity",
  "groups": {}}

def run_group(label, hm, anchor_med=None):
    mret_h, above_h, elig_h, mask_h = half_setup(hm)
    print(f"FUNNEL_POOL {label} stocks_main={int((main & (np.ones(N, bool) if hm is None else hm)).sum())} "
          f"elig_days_med={np.median(elig_h[s0:e0].sum(1)):.0f} mask_days_med={np.median(mask_h[s0:e0].sum(1)):.0f} "
          f"gate_days={int(above_h[s0:e0].sum())}/{e0-s0}")
    data = {}
    for kind, cands, seed_off in [("strat", cold_cands(mask_h, elig_h, above_h), 0),
                                  ("rand", cold_cands(elig_h, elig_h, above_h), 0),
                                  ("resample", cold_cands(mask_h, elig_h, above_h), 1000)]:
        cur, st = cold_run(cands, K=1, seed_off=seed_off)
        if label == "FULL1" and kind == "strat":
            globals()['FULL_TRADES'] = LAST_TRADES
            globals()['FULL_TERM05'] = cur[:, -1, 1].copy()
        nm = f"{label} {kind}"
        sts = report_cost(nm, cur, mret_h, int(np.median([x['ntr'] for x in st])))
        funnel(nm, st)
        data[kind] = dict(costs=sts, trades_med=int(np.median([x['ntr'] for x in st])))
    if anchor_med is not None:
        ok = abs(data['strat']['costs'][1]['med']-anchor_med) < 0.00005
        print(f"ANCHOR {label} med={data['strat']['costs'][1]['med']:.4f} must={anchor_med:.4f} match={ok}")
        assert ok, f"replication fail {label}"
    five = [five_at(label, data['strat']['costs'][ci], data['rand']['costs'][ci],
                    data['resample']['costs'][ci]) for ci in range(3)]
    elas = elasticity(label, data['strat']['costs'])
    be = [breakeven_approx(label, data['strat']['costs'], "med", 1.0),
          breakeven_approx(label, data['strat']['costs'], "med", 1.44),
          breakeven_approx(label, data['strat']['costs'], "p10", 1.0)]
    g = dict(data); g["fiveline_by_cost"] = five; g["elasticity"] = elas; g["breakeven_approx"] = be
    RESULTS["groups"][label] = g
    return data

# ---------- anchors (1645/2801) ----------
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

# ---------- 2884 capacity / impact (FULL strat actual trades) ----------
def qstats(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    return dict(n=int(len(x)), med=float(np.median(x)), p90=float(np.percentile(x, 90)),
                p99=float(np.percentile(x, 99)), max=float(x.max()),
                gt1pct=float((x > 0.01).mean()), gt5pct=float((x > 0.05).mean()),
                gt10pct=float((x > 0.10).mean()))

CAP_SIZES = [100000, 500000, 1000000]
K_GRID = [0.01, 0.02, 0.03]
cap_res = {"sizes_cny": CAP_SIZES, "k_grid_assumption_unverified": K_GRID,
           "impact_model": "one-way = k*sqrt(participation); ASSUMPTION, not measured slippage",
           "amount_unit": "yuan (AMTBS panel amt)", "by_size": {}}
# leg-level arrays pooled over seeds
legs = []   # (seed, ent, exit, idx, r, amt_ent, amt_exit)
for si, trs in enumerate(FULL_TRADES):
    for tr in trs:
        legs.append((si, tr["ent"], tr["exit"], tr["idx"], tr["r"],
                     float(AMTBS[tr["ent"], tr["idx"]]), float(AMTBS[tr["exit"], tr["idx"]])))
n_tr = len(legs)
miss_ent = sum(1 for x in legs if not (np.isfinite(x[5]) and x[5] > 0))
miss_exit = sum(1 for x in legs if not (np.isfinite(x[6]) and x[6] > 0))
miss_any = sum(1 for x in legs if not (np.isfinite(x[5]) and x[5] > 0 and np.isfinite(x[6]) and x[6] > 0))
# missing by exit year (extension segment check)
miss_by_year = {}
for x in legs:
    y = days[x[2]][:4]; a, b = miss_by_year.get(y, (0, 0))
    bad = not (np.isfinite(x[5]) and x[5] > 0 and np.isfinite(x[6]) and x[6] > 0)
    miss_by_year[y] = (a + int(bad), b + 1)
print(f"CAP_TRADES seeds={len(FULL_TRADES)} trades_pooled={n_tr} trades_per_seed_med="
      f"{np.median([len(t) for t in FULL_TRADES]):.0f} miss_amt_entry={miss_ent} miss_amt_exit={miss_exit} "
      f"miss_any={miss_any} ({miss_any/n_tr:.4f})")
print("CAP_MISS_BY_EXIT_YEAR " + " ".join(f"{y}={a}/{b}" for y, (a, b) in sorted(miss_by_year.items())))
amt_ent = np.array([x[5] for x in legs]); amt_exit = np.array([x[6] for x in legs])
for nm, a in [("entry", amt_ent), ("exit", amt_exit)]:
    v = a[np.isfinite(a) & (a > 0)]
    print(f"CAP_AMOUNT {nm} n_valid={len(v)} med_yuan={np.median(v):.0f} p10={np.percentile(v,10):.0f} "
          f"p90={np.percentile(v,90):.0f} min={v.min():.0f} max={v.max():.0f}")
cap_res.update(dict(trades_pooled=n_tr, seeds=len(FULL_TRADES),
                    miss_amt_entry=miss_ent, miss_amt_exit=miss_exit, miss_any=miss_any,
                    miss_by_exit_year={y: list(v) for y, v in sorted(miss_by_year.items())},
                    amount_entry_yuan=qstats(amt_ent[np.isfinite(amt_ent) & (amt_ent > 0)]),
                    amount_exit_yuan=qstats(amt_exit[np.isfinite(amt_exit) & (amt_exit > 0)])))
base_med = float(np.median(FULL_TERM05)); base_p10 = float(np.percentile(FULL_TERM05, 10))
print(f"CAP_BASELINE term05 med={base_med:.4f} p10={base_p10:.4f}")
cap_res["baseline_term05"] = dict(med=base_med, p10=base_p10)
# verify product-of-trades reproduces terminal per seed
prod_check = []
for si, trs in enumerate(FULL_TRADES):
    prod_check.append(float(np.prod([1 + tr["r"] - 0.005 for tr in trs])))
max_dev = float(np.max(np.abs(np.array(prod_check) - FULL_TERM05)))
print(f"CAP_PROD_CHECK max_abs_dev_vs_curve={max_dev:.2e}")
assert max_dev < 1e-9
cap_res["prod_check_max_abs_dev"] = max_dev

for size in CAP_SIZES:
    entry = {}
    for nm, a in [("entry", amt_ent), ("exit", amt_exit)]:
        p = np.where(np.isfinite(a) & (a > 0), size / np.where(a > 0, a, np.nan), np.nan)
        st = qstats(p); entry[nm] = st
        print(f"CAP_PART size={size} leg={nm} n={st['n']} med={st['med']:.6f} p90={st['p90']:.6f} "
              f"p99={st['p99']:.6f} max={st['max']:.6f} gt1pct={st['gt1pct']:.4f} "
              f"gt5pct={st['gt5pct']:.4f} gt10pct={st['gt10pct']:.4f}")
    # seed-median participation (entry) to check pooling distortion
    seed_meds = []
    for si in range(len(FULL_TRADES)):
        a = np.array([x[5] for x in legs if x[0] == si])
        v = a[np.isfinite(a) & (a > 0)]
        seed_meds.append(float(np.median(size / v)))
    entry["entry_seed_median_of_medians"] = float(np.median(seed_meds))
    print(f"CAP_PART_SEEDMED size={size} entry_median_of_seed_medians={np.median(seed_meds):.6f}")
    # impact drag per k: primary (missing leg extra=0) + imputed sensitivity
    entry["impact"] = {}
    for k in K_GRID:
        for mode in ["primary", "imputed"]:
            terms, extras_all = [], []
            for si, trs in enumerate(FULL_TRADES):
                fac = 1.0
                for tr in trs:
                    ex = 0.0
                    for tday in (tr["ent"], tr["exit"]):
                        a = float(AMTBS[tday, tr["idx"]])
                        if not (np.isfinite(a) and a > 0) and mode == "imputed":
                            a = float(amt_raw[tday, tr["idx"]]) * 100.0
                        if np.isfinite(a) and a > 0:
                            ex += k * math.sqrt(size / a)
                    extras_all.append(ex)
                    fac *= (1 + tr["r"] - 0.005 - ex)
                terms.append(fac)
            terms = np.array(terms); extras_all = np.array(extras_all)
            rec = dict(extra_rt_pp_med=float(np.median(extras_all) * 100),
                       extra_rt_pp_p90=float(np.percentile(extras_all, 90) * 100),
                       extra_rt_pp_max=float(extras_all.max() * 100),
                       term_med=float(np.median(terms)), term_p10=float(np.percentile(terms, 10)),
                       term_med_ratio_vs_base=float(np.median(terms) / base_med))
            entry["impact"][f"k{k}_{mode}"] = rec
            print(f"CAP_IMPACT size={size} k={k} mode={mode} extra_rt_pp med={rec['extra_rt_pp_med']:.4f} "
                  f"p90={rec['extra_rt_pp_p90']:.4f} max={rec['extra_rt_pp_max']:.4f} "
                  f"term_med={rec['term_med']:.4f} term_p10={rec['term_p10']:.4f} "
                  f"ratio_vs_base={rec['term_med_ratio_vs_base']:.4f}")
    cap_res["by_size"][str(size)] = entry

# participation by entry year at 1M (regime check)
by_year = {}
for x in legs:
    if np.isfinite(x[5]) and x[5] > 0:
        by_year.setdefault(days[x[1]][:4], []).append(1000000 / x[5])
cap_res["part_entry_1M_by_year"] = {y: qstats(v) for y, v in sorted(by_year.items())}
for y, st in cap_res["part_entry_1M_by_year"].items():
    print(f"CAP_PART_YEAR size=1000000 entry year={y} n={st['n']} med={st['med']:.6f} "
          f"p90={st['p90']:.6f} gt5pct={st['gt5pct']:.4f}")
# thinnest entry legs (unique date+sym) at 1M
uniq = {}
for x in legs:
    if np.isfinite(x[5]) and x[5] > 0:
        uniq[(days[x[1]], syms[x[3]])] = x[5]
thin = sorted(uniq.items(), key=lambda kv: kv[1])[:5]
cap_res["thinnest_entry_legs_unique"] = [dict(date=d_, sym=s_, amount_yuan=float(a),
                                              part_1M=float(1000000 / a)) for (d_, s_), a in thin]
for (d_, s_), a in thin:
    print(f"CAP_THIN entry date={d_} sym={s_} amount_yuan={a:.0f} part_1M={1000000/a:.4f} part_100k={100000/a:.4f}")
# equity-scaled sensitivity: initial 1M, size grows with equity (k=0.02)
for size in CAP_SIZES:
    terms, parts = [], []
    for si, trs in enumerate(FULL_TRADES):
        eq = 1.0; fac = 1.0
        for tr in trs:
            ex = 0.0
            for tday, eq_leg in [(tr["ent"], eq), (tr["exit"], eq * (1 + tr["r"]))]:
                a = float(AMTBS[tday, tr["idx"]])
                if np.isfinite(a) and a > 0:
                    pp = size * eq_leg / a; parts.append(pp); ex += 0.02 * math.sqrt(pp)
            fac *= (1 + tr["r"] - 0.005 - ex); eq *= (1 + tr["r"] - 0.005)
        terms.append(fac)
    terms = np.array(terms); pst = qstats(parts)
    rec = dict(part_med=pst["med"], part_p90=pst["p90"], part_max=pst["max"],
               gt5pct=pst["gt5pct"], term_med_k002=float(np.median(terms)),
               ratio_vs_base=float(np.median(terms) / base_med))
    cap_res["by_size"][str(size)]["equity_scaled_k002"] = rec
    print(f"CAP_EQSCALED init_size={size} k=0.02 part med={pst['med']:.6f} p90={pst['p90']:.6f} "
          f"max={pst['max']:.6f} gt5pct={pst['gt5pct']:.4f} term_med={np.median(terms):.4f} "
          f"ratio_vs_base={np.median(terms)/base_med:.4f}")
RESULTS["capacity"] = cap_res

def clean(o):
    if isinstance(o, dict): return {k: clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [clean(v) for v in o]
    if isinstance(o, (np.floating,)): return round(float(o), 6)
    if isinstance(o, float): return round(o, 6)
    if isinstance(o, (np.integer,)): return int(o)
    return o
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json"), "w") as f:
    json.dump(clean(RESULTS), f, ensure_ascii=False, indent=1)
print("NOTE capacity/impact only; impact k is ASSUMPTION unverified, not measured slippage; formal_pass=0; no rule change")
print("DONE")
