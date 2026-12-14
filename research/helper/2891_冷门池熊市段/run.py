"""2891 cold-pool bear-segment standalone performance (frozen 62 single-slot).
Engine verbatim from 2885/2877/2801 (1645); only docstring + analysis tail differ,
plus cold_run_seg = cold_run copy generalized to segment [a,b] with per-trade log
(anchor asserted on full period first). Bear segments fixed ex ante:
2022 full year; 2024-01-01..2024-02-29; sensitivity 2024-01-01..2024-04-30
(reported, not selected). Each segment: empty restart (capital 1, no holdings),
features/gate use prior-day PIT data as usual, forced exit at segment end b,
30 seeds, costs 0.25/0.5/1% with 0.5% primary. No threshold scan, no re-split.
formal_pass=0.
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



# ---------- 2891 bear segments (empty restart) ----------
def cold_run_seg(cands_, a, b, K=1, Hd=10, nsim=30, seed_off=0):
    """cold_run copy with e0->b segment end + per-trade log. Logic identical."""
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
                                   forced_end=bool(t == b and t < exd[j]),
                                   delayed=bool(t > exd[j])))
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
        # any still-held at b must have been force-exited above (t==b branch)
        assert all(h < 0 for h in hold), "holding left after segment end"
        curves.append(eq); trades_l.append(tr)
        stats_l.append(dict(ntr=ntr, att=att, blk=blk, sub=sub, nosub=nosub,
                            entries=len(entries), hold_days=hold_days, pend_days=pend_days))
    return np.array(curves), stats_l, trades_l

def seg_cands(mask_, elig_, above_, a, b):
    cands = [None]*T
    for t in range(a, b):
        if not above_[t-1]: continue
        idx = np.where(mask_[t-1] & traded[t] & elig_[t])[0]
        if len(idx): cands[t] = idx
    return cands

RESULTS = {"task": "2891_冷门池熊市段单独表现", "formal_pass": 0,
  "definition": "frozen 62 single-slot; bear segments fixed: 2022 full year, 2024-01-01..2024-02-29, sensitivity 2024-01-01..2024-04-30 (not selected); each empty restart capital=1 no holdings, PIT features/gate from prior day, forced exit at segment end, 30 seeds, 0.5% primary cost; EQW = prod(1+mret[a+1..b]) full-universe main-board equal weight aligned to holding window",
  "panel": dict(T=int(T), N=int(N), first=days[0], last=days[-1], sample=[days[s0], days[e0]]),
  "anchors": {}, "segments": {}}

# anchors first (full period, strat only)
for label, hm, anchor in [("FULL1", None, 2.3442), ("ODD", last_digit % 2 == 1, 2.0377),
                          ("EVEN", last_digit % 2 == 0, 1.5890)]:
    mret_h, above_h, elig_h, mask_h = half_setup(hm)
    cur, st = cold_run(cold_cands(mask_h, elig_h, above_h), K=1)
    sts = report_cost(f"{label} strat", cur, mret_h, int(np.median([x['ntr'] for x in st])))
    funnel(f"{label} strat", st)
    med = sts[1]['med']; ok = abs(med-anchor) < 0.00005
    print(f"ANCHOR {label} med={med:.4f} must={anchor:.4f} match={ok}")
    assert ok, f"replication fail {label}"
    RESULTS["anchors"][label] = dict(med=med, p10=sts[1]['p10'], p90=sts[1]['p90'],
        mdd_med=sts[1]['mdd_med'], trades_med=int(np.median([x['ntr'] for x in st])),
        costs=sts)
    if label == "FULL1":
        mret_f, above_f, elig_f, mask_f = mret_h, above_h, elig_h, mask_h

SEGMENTS = [("2022", "2022-01-01", "2022-12-31", "primary"),
            ("2024Q1early", "2024-01-01", "2024-02-29", "primary"),
            ("2024JanApr_sens", "2024-01-01", "2024-04-30", "sensitivity_not_selected")]
for label, d0, d1, kind in SEGMENTS:
    a = min(i for i, x in enumerate(days) if x >= d0)
    b = max(i for i, x in enumerate(days) if x <= d1)
    cands = seg_cands(mask_f, elig_f, above_f, a, b)
    cand_days = sum(1 for t in range(a, b) if cands[t] is not None)
    cand_sd = sum(len(cands[t]) for t in range(a, b) if cands[t] is not None)
    gate_days = int(above_f[a-1:b-1].sum())  # signal days t-1 for entries t in [a,b)
    cur, st, trades_l = cold_run_seg(cands, a, b, K=1)
    # EQW aligned: returns a+1..b
    eqw_curve = np.cumprod(1+mret_f[a+1:b+1]) if b > a else np.array([1.0])
    eqw_term = float(eqw_curve[-1]) if len(eqw_curve) else 1.0
    eqw_ext = np.concatenate([[1.0], eqw_curve])
    eqw_mdd = float((eqw_ext/np.maximum.accumulate(eqw_ext)-1).min())
    print(f"SEGMENT {label} kind={kind} {days[a]}..{days[b]} ndays={b-a+1} "
          f"gate_signal_days={gate_days}/{b-a} cand_days={cand_days} cand_stockdays={cand_sd} "
          f"elig_days_med={np.median(elig_f[a:b].sum(1)):.0f} mask_days_med={np.median(mask_f[a-1:b-1].sum(1)):.0f} "
          f"eqw_term={eqw_term:.4f} eqw_mdd={eqw_mdd:.4f}")
    seg = dict(kind=kind, start=days[a], end=days[b], ndays=int(b-a+1),
               gate_signal_days=gate_days, gate_frac=float(gate_days/(b-a)),
               cand_days=int(cand_days), cand_stockdays=int(cand_sd),
               eqw_term=eqw_term, eqw_mdd=eqw_mdd, costs={})
    for ci, cost in enumerate(COSTS):
        c = cur[:, :, ci]; fin = c[:, -1]
        ext = np.hstack([np.ones((len(c), 1)), c])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        # win rate net of this cost, pooled + per-seed median
        wins_pool = [1.0 if tr["r"]-cost > 0 else 0.0 for seed in trades_l for tr in seed]
        wins_seed = [np.mean([tr["r"]-cost > 0 for tr in seed]) if seed else np.nan for seed in trades_l]
        net_pool = [tr["r"]-cost for seed in trades_l for tr in seed]
        s = dict(cost=float(cost), med=float(np.median(fin)), p10=float(np.percentile(fin,10)),
                 p90=float(np.percentile(fin,90)), min=float(fin.min()), max=float(fin.max()),
                 frac_gt1=float((fin>1).mean()), frac_gt_eqw=float((fin>eqw_term).mean()),
                 excess_med_vs_eqw=float(np.median(fin)-eqw_term),
                 ratio_med_vs_eqw=float(np.median(fin)/eqw_term),
                 mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
                 trades_med=float(np.median([x['ntr'] for x in st])),
                 trades_min=int(min(x['ntr'] for x in st)), trades_max=int(max(x['ntr'] for x in st)),
                 win_rate_pool=float(np.mean(wins_pool)) if wins_pool else None,
                 win_rate_seed_med=float(np.nanmedian(wins_seed)) if wins_pool else None,
                 net_trade_mean_pool=float(np.mean(net_pool)) if net_pool else None,
                 net_trade_med_pool=float(np.median(net_pool)) if net_pool else None)
        seg["costs"][str(cost)] = s
        print(f"SEG_RESULT {label} cost={cost} med={s['med']:.4f} p10={s['p10']:.4f} p90={s['p90']:.4f} "
              f"min={s['min']:.4f} max={s['max']:.4f} frac_gt1={s['frac_gt1']:.3f} frac_gt_eqw={s['frac_gt_eqw']:.3f} "
              f"excess_med={s['excess_med_vs_eqw']:+.4f} ratio_med={s['ratio_med_vs_eqw']:.4f} "
              f"mdd_med={s['mdd_med']:.4f} mdd_worst={s['mdd_worst']:.4f} "
              f"trades_med={s['trades_med']:.0f} trades_range={s['trades_min']}-{s['trades_max']} "
              f"win_pool={s['win_rate_pool']:.4f} win_seed_med={s['win_rate_seed_med']:.4f} "
              f"net_trade_mean={s['net_trade_mean_pool']:+.4f} net_trade_med={s['net_trade_med_pool']:+.4f}")
    funnel(f"SEG {label}", st)
    all_tr = [tr for seed in trades_l for tr in seed]
    seg.update(dict(att_med=float(np.median([x['att'] for x in st])),
                    blk_med=float(np.median([x['blk'] for x in st])),
                    sub_med=float(np.median([x['sub'] for x in st])),
                    nosub_med=float(np.median([x['nosub'] for x in st])),
                    entries_med=float(np.median([x['entries'] for x in st])),
                    hold_days_med=float(np.median([x['hold_days'] for x in st])),
                    pend_days_med=float(np.median([x['pend_days'] for x in st])),
                    exposure_med=float(np.median([x['hold_days'] for x in st])/(b-a+1)),
                    total_seed_trades=len(all_tr),
                    forced_end_trades=int(sum(1 for tr in all_tr if tr['forced_end'])),
                    delayed_trades=int(sum(1 for tr in all_tr if tr['delayed']))))
    print(f"SEG_AUDIT {label} total_seed_trades={len(all_tr)} forced_end={seg['forced_end_trades']} "
          f"delayed={seg['delayed_trades']} exposure_med={seg['exposure_med']:.4f} "
          f"hold_days_med={seg['hold_days_med']:.0f}/{b-a+1}")
    RESULTS["segments"][label] = seg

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
print("NOTE bear segments fixed ex ante; Jan-Apr sensitivity reported not selected; formal_pass=0; frozen rule unchanged")
print("DONE")
