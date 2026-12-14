"""2897 attribution of frozen-62 2026 restart turning negative (2887:
2026 to 2026-11-30 median 0.8966, 12 trades, win 44.4%).
Engine verbatim from 2887/2885/2877/2801 (1645), anchors 2.3442/2.0377/
1.5890 asserted; analysis tail only: 2026 per-trade-slot/per-month
decomposition, vs equal-weight, candidate-pool/gate by year and month,
odd/even-half 2026 restart, decay-vs-path-noise diagnostics (bootstrap
of pre-2026 trade pool, leave-one-slot-out; descriptive only).
No threshold scan, no rule change. formal_pass=0.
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

def cold_cands(mask_, elig_, above_, a=s0, b=e0):
    cands = [None]*T
    for t in range(a, b):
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



def cold_run_log(cands_, a=s0, b=e0, K=1, Hd=10, nsim=30, seed_off=0):
    """cold_run copy + per-trade log; window [a,b] (b=e0 default). Logic identical."""
    nc = len(COSTS); curves = []; stats_l = []; trades_l = []
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        pend = [-1]*K; eq = np.zeros((b-a+1, nc))
        ntr = att = blk = sub = nosub = 0; entries = []; hold_days = pend_days = 0
        tr = []
        for t in range(a, b+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == b):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(COSTS))
                    tr.append(dict(sym=int(i), entry=int(ent[j]), exit=int(t), r=float(r),
                                   forced_b=bool(t == b and not (traded[t, i] and not dnS[t, i]))))
                    hold[j] = -1; ntr += 1
            if t < b:
                for j in range(K):
                    i = pend[j]
                    if i >= 0 and traded[t, i] and not luS[t, i]:
                        hold[j] = i; ent[j] = t; exd[j] = t+Hd; pend[j] = -1; entries.append(t)
            if t < b and cands_[t] is not None:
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
                            entries=len(entries), hold_days=hold_days, pend_days=pend_days,
                            open_at_end=int(hold[0] >= 0) if K == 1 else 0,
                            open_r=float(P[b, hold[0]]/P[ent[0], hold[0]]-1)
                            if K == 1 and hold[0] >= 0 else float("nan")))
    return np.array(curves), stats_l, trades_l


# ---------- 2887 rolling train3y/test1y (no re-estimation) ----------
RESULTS = {"task": "2897_冷门池2026转负归因", "formal_pass": 0,
  "definition": "frozen 62 single-slot rule unchanged; 2026 window 2026-01-05..2026-11-30 restart flat (2887 TEST2026口径) decomposed per trade-slot/month, vs equal-weight, pool/gate by year+month, odd/even-half 2026 restart (half-local gate/elig/mask/eqw); bootstrap/leave-one-slot-out are descriptive diagnostics only, no threshold scan, no rule change; rule selected on full sample (selection contamination), 2026 not complete year",
  "panel": dict(T=int(T), N=int(N), first=days[0], last=days[-1], sample=[days[s0], days[e0]]),
  "groups": {}}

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

# ---------- baseline anchors (must pass before any fold) ----------
full_data, (mret_f, above_f, elig_f, mask_f), base_trades = run_group("FULL1", None, anchor_med=2.3442, full_lines=True)
odd_data, (mret_o, above_o, elig_o, mask_o), odd_trades = run_group("ODD", last_digit % 2 == 1, anchor_med=2.0377, full_lines=True)
even_data, (mret_e, above_e, elig_e, mask_e), even_trades = run_group("EVEN", last_digit % 2 == 0, anchor_med=1.5890, full_lines=True)

cands_f = cold_cands(mask_f, elig_f, above_f)

def year_bounds(y):
    a = max(s0, min(i for i, x in enumerate(days) if x >= f"{y}-01-01"))
    b = min(e0, max(i for i, x in enumerate(days) if x <= f"{y}-12-31"))
    return a, b

def window_run(label, a, b, cands_=None, mret_=None, above_=None, elig_=None, mask_=None):
    """Restart flat at a, force-close at b close. Same cands/seeds as baseline."""
    if cands_ is None: cands_, mret_, above_, elig_, mask_ = cands_f, mret_f, above_f, elig_f, mask_f
    cur, st, trades = cold_run_log(cands_, a=a, b=b, K=1)
    dts = days[a:b+1]
    eqw = np.cumprod(1+mret_[a:b+1])
    we, nwk = weekly_from(eqw[None, :], dts); we = we[0]
    w, _ = weekly_from(cur[:, :, 1], dts)
    t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(len(cur))]
    te = [stats.ttest_rel(w[k], we).statistic for k in range(len(cur))]
    costs = []
    for ci, cost in enumerate(COSTS):
        c = cur[:, :, ci]; fin = c[:, -1]
        ext = np.hstack([np.ones((len(c), 1)), c])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        fin_liq = fin.copy()
        for k in range(len(fin)):
            if st[k]["open_at_end"]:
                r_o = st[k]["open_r"]
                fin_liq[k] = fin[k]*(1+r_o-cost)/(1+r_o)
        costs.append(dict(cost=float(cost), med=float(np.median(fin)),
                          med_liquidated=float(np.median(fin_liq)),
                          p10_liquidated=float(np.percentile(fin_liq, 10)),
                          p10=float(np.percentile(fin, 10)), p90=float(np.percentile(fin, 90)),
                          mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
                          excess_med_minus_eqw=float(np.median(fin)-eqw[-1]),
                          ratio_med_over_eqw=float(np.median(fin)/eqw[-1]),
                          seeds_beat_eqw=int((fin > eqw[-1]).sum()),
                          seeds_gt1=int((fin > 1).sum())))
    all_tr = [tr for seed in trades for tr in seed]
    net05 = np.array([tr["r"]-0.005 for tr in all_tr])
    win_seed = [float(np.mean([tr["r"]-0.005 > 0 for tr in seed])) if seed else float("nan")
                for seed in trades]
    forced = [tr for tr in all_tr if tr["forced_b"]]
    cand_days = sum(1 for t in range(a, b) if cands_[t] is not None)
    cand_sd = sum(len(cands_[t]) for t in range(a, b) if cands_[t] is not None)
    out = dict(label=label, start=days[a], end=days[b], ndays=int(b-a+1), nweeks=int(nwk),
               eqw_term=float(eqw[-1]),
               eqw_mdd=float((np.concatenate([[1.0], eqw]) /
                              np.maximum.accumulate(np.concatenate([[1.0], eqw]))-1).min()),
               costs=costs,
               trades_med=int(np.median([x['ntr'] for x in st])),
               trades_min=int(min(x['ntr'] for x in st)), trades_max=int(max(x['ntr'] for x in st)),
               entries_med=int(np.median([x['entries'] for x in st])),
               att_med=int(np.median([x['att'] for x in st])),
               blk_med=int(np.median([x['blk'] for x in st])),
               sub_med=int(np.median([x['sub'] for x in st])),
               nosub_med=int(np.median([x['nosub'] for x in st])),
               hold_days_med=int(np.median([x['hold_days'] for x in st])),
               pend_days_med=int(np.median([x['pend_days'] for x in st])),
               exposure_med=float(np.median([x['hold_days'] for x in st])/(b-a+1)),
               pooled_seed_trades=len(all_tr),
               win_rate_pooled_net05=float((net05 > 0).mean()) if len(net05) else float("nan"),
               win_rate_seed_med_net05=float(np.nanmedian(win_seed)),
               trade_net05_mean=float(net05.mean()) if len(net05) else float("nan"),
               trade_net05_med=float(np.median(net05)) if len(net05) else float("nan"),
               open_at_end_seeds=int(sum(x["open_at_end"] for x in st)),
               open_r_med=float(np.nanmedian([x["open_r"] for x in st]))
               if any(x["open_at_end"] for x in st) else None,
               forced_close_seed_trades=len(forced),
               forced_close_seeds=int(sum(1 for seed in trades if any(tr["forced_b"] for tr in seed))),
               elig_per_day_med=float(np.median(elig_[a:b].sum(1))),
               mask_per_signal_day_med=float(np.median(mask_[a-1:b-1].sum(1))),
               mask_per_signal_day_mean=float(np.mean(mask_[a-1:b-1].sum(1))),
               gate_days=int(above_[a-1:b-1].sum()), gate_denom=int(b-a),
               gate_rate=float(above_[a-1:b-1].mean()),
               cand_per_candday=float(cand_sd/cand_days) if cand_days else float('nan'),
               cand_days=int(cand_days), cand_stockdays=int(cand_sd),
               wk_t_vs0_med=float(np.median(t0)), wk_t_vsEQW_med=float(np.median(te)),
               wk_t_vsEQW_p10=float(np.percentile(te, 10)), wk_t_vsEQW_p90=float(np.percentile(te, 90)))
    for c in costs:
        print(f"WINDOW {label} {days[a]}..{days[b]} ndays={b-a+1} cost={c['cost']} med={c['med']:.4f} "
              f"p10={c['p10']:.4f} p90={c['p90']:.4f} mdd_med={c['mdd_med']:.4f} mdd_worst={c['mdd_worst']:.4f} "
              f"eqw={eqw[-1]:.4f} excess={c['excess_med_minus_eqw']:+.4f} ratio={c['ratio_med_over_eqw']:.4f} "
              f"seeds_beat_eqw={c['seeds_beat_eqw']}/30 seeds_gt1={c['seeds_gt1']}/30")
    print(f"WINDOW_TRADES {label} trades_med={out['trades_med']} min={out['trades_min']} max={out['trades_max']} "
          f"entries_med={out['entries_med']} pooled={len(all_tr)} win_pooled_net05={out['win_rate_pooled_net05']:.4f} "
          f"win_seed_med={out['win_rate_seed_med_net05']:.4f} trade_net05_mean={out['trade_net05_mean']:+.4f} "
          f"trade_net05_med={out['trade_net05_med']:+.4f} open_at_end_seeds={out['open_at_end_seeds']}/30 "
          f"open_r_med={out['open_r_med']} forced_seed_trades={len(forced)} "
          f"forced_seeds={out['forced_close_seeds']}/30 hold_days_med={out['hold_days_med']} "
          f"exposure_med={out['exposure_med']:.4f} att_med={out['att_med']} blk_med={out['blk_med']} "
          f"sub_med={out['sub_med']} nosub_med={out['nosub_med']} pend_days_med={out['pend_days_med']}")
    print(f"WINDOW_FUNNEL {label} elig/day_med={out['elig_per_day_med']:.0f} "
          f"mask/signalday_med={out['mask_per_signal_day_med']:.0f} gate={out['gate_days']}/{out['gate_denom']} "
          f"cand_days={cand_days} cand_stockdays={cand_sd} nweeks={nwk} "
          f"wk_t_vs0_med={out['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={out['wk_t_vsEQW_med']:.3f} "
          f"wk_t_vsEQW_p10={out['wk_t_vsEQW_p10']:.3f} wk_t_vsEQW_p90={out['wk_t_vsEQW_p90']:.3f} "
          f"eqw_mdd={out['eqw_mdd']:.4f}")
    return out, cur, st, trades

# ---------- 2897 attribution tail (analysis only, frozen rule unchanged) ----------
def q(x, p): return float(np.percentile(x, p))

# calendar-year restart windows 2021..2026 (2026 to 2026-11-30, partial)
year_out, year_cur, year_trades = {}, {}, {}
for y in range(2021, 2027):
    a, b = year_bounds(y)
    out, cur, st, trades = window_run(f"RESTART{y}", a, b)
    year_out[y], year_cur[y], year_trades[y] = out, cur, trades
    print(f"YEARPOOL {y} gate={out['gate_days']}/{out['gate_denom']} rate={out['gate_rate']:.4f} "
          f"cand_days={out['cand_days']} cand_stockdays={out['cand_stockdays']} "
          f"cand_per_candday={out['cand_per_candday']:.2f} mask_med={out['mask_per_signal_day_med']:.0f} "
          f"mask_mean={out['mask_per_signal_day_mean']:.2f} elig_med={out['elig_per_day_med']:.0f} "
          f"trades_med={out['trades_med']} exposure={out['exposure_med']:.4f} "
          f"med05={out['costs'][1]['med']:.4f} eqw={out['eqw_term']:.4f} "
          f"excess={out['costs'][1]['excess_med_minus_eqw']:+.4f} win={out['win_rate_pooled_net05']:.4f} "
          f"trade_mean={out['trade_net05_mean']:+.4f} trade_med={out['trade_net05_med']:+.4f}")
RESULTS["year_restart"] = {str(y): year_out[y] for y in year_out}

# 2887 replication check for 2026
o26 = year_out[2026]
assert abs(o26["costs"][1]["med"] - 0.8966) < 0.00005 and o26["trades_med"] == 12
assert abs(o26["win_rate_pooled_net05"] - 0.4444) < 0.00005
print(f"REPLICA2026 med05={o26['costs'][1]['med']:.4f} must=0.8966 trades={o26['trades_med']} "
      f"win={o26['win_rate_pooled_net05']:.4f} match=True")

xa, xb = year_bounds(2026)
tr26 = year_trades[2026]                      # 30 seeds x 12 trades
cur26 = year_cur[2026][:, :, 1]               # (30, 219) at 0.5%
assert all(len(s) == 12 for s in tr26)
eqw26_daily = mret_f[xa:xb+1]
eqw26 = np.cumprod(1 + eqw26_daily)

# terminal identity: prod(1+r-0.005) per seed == curve terminal (no open leg)
term = cur26[:, -1]
prod_net = np.array([np.prod([1 + tr["r"] - 0.005 for tr in s]) for s in tr26])
prod_gross = np.array([np.prod([1 + tr["r"] for tr in s]) for s in tr26])
assert np.max(np.abs(prod_net - term)) < 1e-9
print(f"TERM2026 med={np.median(term):.4f} p10={q(term,10):.4f} p90={q(term,90):.4f} "
      f"min={term.min():.4f} max={term.max():.4f} seeds_gt1={int((term>1).sum())}/30 "
      f"seeds_beat_eqw={int((term>eqw26[-1]).sum())}/30 eqw={eqw26[-1]:.4f} "
      f"gross_med={np.median(prod_gross):.4f} cost_drag_med={np.median(prod_gross)-np.median(term):.4f} "
      f"log_med={np.median(np.log(term)):+.4f} eqw_log={np.log(eqw26[-1]):+.4f}")

# held vs cash equal-weight decomposition (per seed, medians)
held_eqw, cash_eqw = [], []
for s in tr26:
    held = np.zeros(xb - xa + 1, bool)
    for tr in s: held[tr["entry"]-xa+1:tr["exit"]-xa+1] = True
    held_eqw.append(np.prod(1 + eqw26_daily[held])); cash_eqw.append(np.prod(1 + eqw26_daily[~held]))
print(f"EQW_SPLIT2026 eqw={eqw26[-1]:.4f} held_days_eqw_med={np.median(held_eqw):.4f} "
      f"cash_days_eqw_med={np.median(cash_eqw):.4f} exposure_med={o26['exposure_med']:.4f} "
      f"note=held interval (entry,exit], cash otherwise; medians need not multiply to eqw")
RESULTS["eqw_split2026"] = dict(eqw=float(eqw26[-1]), held_med=float(np.median(held_eqw)),
    cash_med=float(np.median(cash_eqw)), gross_med=float(np.median(prod_gross)),
    term_med=float(np.median(term)), cost_drag_med=float(np.median(prod_gross)-np.median(term)))

# per-trade-slot decomposition (ordinal 1..12 across 30 seeds)
slots = []
for j in range(12):
    grp = [s[j] for s in tr26]
    net = np.array([tr["r"] - 0.005 for tr in grp])
    eqw_h = np.array([np.prod(1 + mret_f[tr["entry"]+1:tr["exit"]+1]) - 1 for tr in grp])
    ent_d = sorted(days[tr["entry"]] for tr in grp); ex_d = sorted(days[tr["exit"]] for tr in grp)
    d = dict(slot=j+1, entry_min=ent_d[0], entry_med=ent_d[len(ent_d)//2], entry_max=ent_d[-1],
             exit_med=ex_d[len(ex_d)//2], distinct_syms=int(len({tr["sym"] for tr in grp})),
             net_mean=float(net.mean()), net_med=float(np.median(net)),
             net_p10=q(net, 10), net_p90=q(net, 90), win=float((net > 0).mean()),
             eqw_hold_mean=float(eqw_h.mean()), excess_mean=float((net - eqw_h).mean()),
             log_contrib_med=float(np.median(np.log1p(net))))
    slots.append(d)
    print(f"SLOT {j+1:2d} entry={d['entry_min']}..{d['entry_max']} med={d['entry_med']} exit_med={d['exit_med']} "
          f"syms={d['distinct_syms']} net_mean={d['net_mean']:+.4f} net_med={d['net_med']:+.4f} "
          f"p10={d['net_p10']:+.4f} p90={d['net_p90']:+.4f} win={d['win']:.3f} "
          f"eqw_hold_mean={d['eqw_hold_mean']:+.4f} excess_mean={d['excess_mean']:+.4f} "
          f"log_med={d['log_contrib_med']:+.4f}")
RESULTS["slots2026"] = slots
neg_slots = [d["slot"] for d in slots if d["net_mean"] < 0]
print(f"SLOT_SUM neg_mean_slots={neg_slots} n_neg={len(neg_slots)}/12 "
      f"sum_log_med={sum(d['log_contrib_med'] for d in slots):+.4f} "
      f"worst3_log_share={sum(sorted(d['log_contrib_med'] for d in slots)[:3])/sum(d['log_contrib_med'] for d in slots):.3f}")

# leave-one-slot-out (diagnostic only)
loo = []
for j in range(12):
    t_loo = np.array([term[k] / (1 + tr26[k][j]["r"] - 0.005) for k in range(30)])
    loo.append(dict(slot=j+1, med=float(np.median(t_loo)), p10=q(t_loo, 10)))
    print(f"LOO drop_slot={j+1} med={np.median(t_loo):.4f} p10={q(t_loo,10):.4f}")
RESULTS["loo2026"] = loo

# pooled extremes
pool26 = [(tr["r"] - 0.005, tr) for s in tr26 for tr in s]
pool26.sort(key=lambda x: x[0])
for tag, items in [("WORST5", pool26[:5]), ("BEST5", pool26[-5:][::-1])]:
    for net, tr in items:
        print(f"{tag} sym={syms[tr['sym']]} entry={days[tr['entry']]} exit={days[tr['exit']]} net05={net:+.4f}")
RESULTS["pool2026"] = dict(n=len(pool26), net_mean=float(np.mean([x[0] for x in pool26])),
    net_med=float(np.median([x[0] for x in pool26])),
    net_p10=q([x[0] for x in pool26], 10), net_p90=q([x[0] for x in pool26], 90),
    win=float(np.mean([x[0] > 0 for x in pool26])),
    worst5=[dict(sym=syms[tr["sym"]], entry=days[tr["entry"]], exit=days[tr["exit"]], net05=float(net)) for net, tr in pool26[:5]],
    best5=[dict(sym=syms[tr["sym"]], entry=days[tr["entry"]], exit=days[tr["exit"]], net05=float(net)) for net, tr in pool26[-5:][::-1]])

# monthly decomposition of 2026 restart curves + pool/gate
months = []
dts26 = days[xa:xb+1]
for m in range(1, 13):
    idx = [i for i, x in enumerate(dts26) if int(x[5:7]) == m]
    if not idx: continue
    base = cur26[:, idx[0]-1] if idx[0] > 0 else np.ones(30)
    fac = cur26[:, idx[-1]] / base
    eqw_fac = float(np.prod(1 + eqw26_daily[idx]))
    a_m, b_m = xa + idx[0], xa + idx[-1]
    gate = int(above_f[a_m-1:b_m].sum()); gate_den = b_m - a_m + 1
    cand_d = sum(1 for t in range(a_m, b_m+1) if cands_f[t] is not None)
    cand_sd = sum(len(cands_f[t]) for t in range(a_m, b_m+1) if cands_f[t] is not None)
    ent_m = [tr for s in tr26 for tr in s if int(days[tr["entry"]][5:7]) == m]
    held_days = sum(max(0, min(tr["exit"], b_m) - max(tr["entry"], a_m-1)) for s in tr26 for tr in s)
    d = dict(month=m, ndays=len(idx), strat_med=float(np.median(fac)), strat_p10=q(fac, 10),
             eqw=eqw_fac, excess_med=float(np.median(fac) - eqw_fac),
             gate=gate, gate_den=int(gate_den), cand_days=int(cand_d), cand_stockdays=int(cand_sd),
             mask_med=float(np.median(mask_f[a_m-1:b_m].sum(1))),
             entries_pooled=len(ent_m),
             entry_net_mean=float(np.mean([tr["r"]-0.005 for tr in ent_m])) if ent_m else None,
             exposure_pooled=float(held_days / (30 * len(idx))))
    months.append(d)
    print(f"MONTH 2026-{m:02d} ndays={len(idx)} strat_med={d['strat_med']:.4f} p10={d['strat_p10']:.4f} "
          f"eqw={eqw_fac:.4f} excess={d['excess_med']:+.4f} gate={gate}/{gate_den} cand_days={cand_d} "
          f"cand_sd={cand_sd} mask_med={d['mask_med']:.0f} entries_pooled={len(ent_m)} "
          f"entry_net_mean={d['entry_net_mean'] if d['entry_net_mean'] is None else round(d['entry_net_mean'],4)} "
          f"exposure={d['exposure_pooled']:.3f}")
RESULTS["months2026"] = months
cum = np.median(cur26, axis=0)
for m in range(1, 13):
    idx = [i for i, x in enumerate(dts26) if int(x[5:7]) == m]
    if idx: print(f"CUMMED 2026-{m:02d} end_med_curve={cum[idx[-1]]:.4f} eqw_cum={eqw26[idx[-1]]:.4f}")

# odd/even-half 2026 restart (half-local everything)
halves26 = {}
for label, mret_h, above_h, elig_h, mask_h in [
        ("ODD", mret_o, above_o, elig_o, mask_o), ("EVEN", mret_e, above_e, elig_e, mask_e)]:
    cands_h = cold_cands(mask_h, elig_h, above_h)
    out, cur, st, trades = window_run(f"{label}2026", xa, xb, cands_h, mret_h, above_h, elig_h, mask_h)
    halves26[label] = out
    print(f"HALF2026 {label} med05={out['costs'][1]['med']:.4f} p10={out['costs'][1]['p10']:.4f} "
          f"p90={out['costs'][1]['p90']:.4f} eqw={out['eqw_term']:.4f} "
          f"excess={out['costs'][1]['excess_med_minus_eqw']:+.4f} trades={out['trades_med']} "
          f"win={out['win_rate_pooled_net05']:.4f} trade_mean={out['trade_net05_mean']:+.4f} "
          f"gate={out['gate_days']}/{out['gate_denom']} cand_days={out['cand_days']} "
          f"cand_sd={out['cand_stockdays']} mask_med={out['mask_per_signal_day_med']:.0f} "
          f"exposure={out['exposure_med']:.4f} seeds_gt1={out['costs'][1]['seeds_gt1']}/30 "
          f"seeds_beat_eqw={out['costs'][1]['seeds_beat_eqw']}/30")
RESULTS["halves2026_restart"] = halves26

# full-sample trade pool by entry year (carried path, descriptive) + pre-2026 bootstrap
by_year = {}
for y in range(2021, 2027):
    net = np.array([tr["r"] - 0.005 for s in base_trades for tr in s if int(days[tr["entry"]][:4]) == y])
    by_year[y] = dict(n_pooled=int(len(net)), mean=float(net.mean()), med=float(np.median(net)),
                      win=float((net > 0).mean()), p10=q(net, 10), p90=q(net, 90))
    print(f"FULLPOOL entry_year={y} n_pooled={len(net)} mean={net.mean():+.4f} med={np.median(net):+.4f} "
          f"win={(net>0).mean():.4f} p10={q(net,10):+.4f} p90={q(net,90):+.4f}")
RESULTS["fullpool_by_entry_year"] = {str(k): v for k, v in by_year.items()}

pre = np.array([tr["r"] - 0.005 for s in base_trades for tr in s if int(days[tr["entry"]][:4]) < 2026])
rng = np.random.default_rng(2897)
draws = rng.choice(pre, size=(20000, 12), replace=True)
bterm = np.prod(1 + draws, axis=1); bmean = draws.mean(1)
obs_med = float(np.median(term)); obs_mean = float(np.mean([x[0] for x in pool26]))
boot = dict(pre_n_pooled=int(len(pre)), pre_mean=float(pre.mean()), pre_win=float((pre > 0).mean()),
            draws=20000, k=12, term_med=float(np.median(bterm)), term_p10=q(bterm, 10),
            term_p90=q(bterm, 90), p_term_le_obs=float((bterm <= obs_med).mean()),
            p_term_lt1=float((bterm < 1).mean()), p_mean_le_obs=float((bmean <= obs_mean).mean()),
            obs_term_med=obs_med, obs_trade_mean=obs_mean)
print(f"BOOT pre2026_n={len(pre)} pre_mean={pre.mean():+.4f} pre_win={(pre>0).mean():.4f} "
      f"k=12 draws=20000 term_med={boot['term_med']:.4f} p10={boot['term_p10']:.4f} p90={boot['term_p90']:.4f} "
      f"P(term<={obs_med:.4f})={boot['p_term_le_obs']:.4f} P(term<1)={boot['p_term_lt1']:.4f} "
      f"P(mean<={obs_mean:+.4f})={boot['p_mean_le_obs']:.4f} "
      f"note=pooled seed-trades not independent, descriptive only")
RESULTS["bootstrap_pre2026_k12"] = boot

# seed-dispersion context: restart terminal p90-p10 by year
for y in range(2021, 2027):
    c = year_out[y]["costs"][1]
    print(f"SEEDDISP {y} med={c['med']:.4f} p10={c['p10']:.4f} p90={c['p90']:.4f} "
          f"spread90_10={c['p90']-c['p10']:.4f} seeds_gt1={c['seeds_gt1']}/30 "
          f"seeds_beat_eqw={c['seeds_beat_eqw']}/30")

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
print("NOTE attribution only; no threshold scan; frozen rule unchanged; formal_pass=0")
print("DONE")
