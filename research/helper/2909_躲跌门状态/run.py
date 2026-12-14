"""2909 empty-day dodging split by gate state, frozen 62 single-slot.
Engine/definitions verbatim from 2903 (anchors 2.3442/2.0377/1.5890 asserted);
only addition: pend_end recording + empty-interval classification.
Empty interval ending t (hold_end[t-1]<0; s0 init) is caused by the entry
opportunity at u=t-1 close: gate=above[u-1]=above[t-2]; candidates=
mask[u-1]&traded[u]&elig[u] (cold_cands def). Classes: gate_closed
(above[t-2]=False); open_no_cand (gate open, candidate count=0);
residual = init(s0) / pend-blocked(pend_end[t-1]>=0) / lu-blocked
(gate open, candidates>0, still empty => pick sealed limit-up, no substitute).
Contribution = empty diff_t=-log(1+mret_t) summed per class/seed/year;
classes sum exactly to 2903 empty dodging (asserted). formal_pass=0.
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
    nc = len(COSTS); curves = []; stats_l = []; trades_l = []; holds_l = []; pends_l = []
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        pend = [-1]*K; eq = np.zeros((e0-a+1, nc))
        ntr = att = blk = sub = nosub = 0; entries = []; hold_days = pend_days = 0
        tr = []; hold_end = np.full(e0-a+1, -1, dtype=int); pend_end = np.full(e0-a+1, -1, dtype=int)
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
            eq[t-a] = v.sum(0); hold_end[t-a] = hold[0]; pend_end[t-a] = pend[0]
        assert len(tr) == ntr
        curves.append(eq); trades_l.append(tr); holds_l.append(hold_end); pends_l.append(pend_end)
        stats_l.append(dict(ntr=ntr, att=att, blk=blk, sub=sub, nosub=nosub,
                            entries=len(entries), hold_days=hold_days, pend_days=pend_days))
    return np.array(curves), stats_l, trades_l, np.array(holds_l), np.array(pends_l)

def run_group(label, hm, anchor_med=None, full_lines=False):
    mret_h, above_h, elig_h, mask_h = half_setup(hm)
    print(f"FUNNEL_POOL {label} stocks_main={int((main & (np.ones(N, bool) if hm is None else hm)).sum())} "
          f"elig_days_med={np.median(elig_h[s0:e0].sum(1)):.0f} mask_days_med={np.median(mask_h[s0:e0].sum(1)):.0f} "
          f"gate_days={int(above_h[s0:e0].sum())}/{e0-s0}")
    data = {}; strat_trades = None; strat_curves = None; strat_hold = None; strat_pend = None
    kinds = [("strat", cold_cands(mask_h, elig_h, above_h), 0)]
    if full_lines:
        kinds += [("rand", cold_cands(elig_h, elig_h, above_h), 0),
                  ("resample", cold_cands(mask_h, elig_h, above_h), 1000)]
    for kind, cands, seed_off in kinds:
        if kind == "strat":
            cur, st, strat_trades, strat_hold, strat_pend = cold_run_log(cands, K=1, seed_off=seed_off); strat_curves = cur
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
    return data, (mret_h, above_h, elig_h, mask_h), strat_trades, strat_curves, strat_hold, strat_pend



# ---------- 2909 gate-state split tail ----------
RESULTS = {"task": "2909_躲跌门状态", "formal_pass": 0,
  "definition": "2903 empty dodging split: empty interval t classified by entry opportunity u=t-1: gate=above[t-2], cand=mask[t-2]&traded[t-1]&elig[t-1]; gate_closed / open_no_cand(cand=0) / residual(init+pend-blocked+lu-blocked-nosub); contribution=sum of -log(1+mret_t) per class/seed/year; classes sum to 2903 empty component asserted; 0.5% cost, 30 seeds",
  "panel": dict(T=int(T), N=int(N), first=days[0], last=days[-1], sample=[days[s0], days[e0]]),
  "groups": {}, "decomp": {}}

def decompose(label, curves, hold_end, mret_h, trades_l):
    """curves (30,ndays,3) use ci=1 (0.5%); hold_end (30,ndays) stock or -1."""
    nd = e0 - s0 + 1
    eq = curves[:, :, 1]
    prev = np.hstack([np.ones((len(eq), 1)), eq[:, :-1]])
    dlog = np.log(eq / prev)                       # (30, nd)
    eqw_log = np.log1p(mret_h[s0:e0+1])            # (nd,)
    diff = dlog - eqw_log[None, :]
    held = np.zeros((len(eq), nd), bool)           # held during interval ending t
    held[:, 1:] = hold_end[:, :-1] >= 0            # s0 empty by definition
    # sanity: empty-day strategy dlog must be 0 (cash), exit day is held
    empty_dlog_max = float(np.abs(dlog[~held]).max()) if (~held).any() else 0.0
    years = [int(days[s0+i][:4]) for i in range(nd)]
    periods = [("FULL", np.ones(nd, bool))] + \
              [(str(y), np.array([yy == y for yy in years])) for y in range(2021, 2027)]
    out = {"empty_dlog_max_abs": empty_dlog_max, "periods": {}}
    print(f"DECOMP_CHECK {label} empty_day_abs_dlog_max={empty_dlog_max:.2e} (must ~0)")
    assert empty_dlog_max < 1e-12
    for pname, pm in periods:
        hold_c = np.where(held & pm[None, :], diff, 0.0).sum(1)
        empty_c = np.where(~held & pm[None, :], diff, 0.0).sum(1)
        tot = diff[:, pm].sum(1)
        err = float(np.abs(hold_c + empty_c - tot).max())
        assert err < 1e-10, (label, pname, err)
        strat_log = dlog[:, pm].sum(1)
        eqw_l = float(eqw_log[pm].sum())
        hold_days = (held & pm[None, :]).sum(1); empty_days = ((~held) & pm[None, :]).sum(1)
        # EQW log return split by held/empty days (per seed), strategy log on held days
        eqw_on_hold = np.where(held & pm[None, :], eqw_log[None, :], 0.0).sum(1)
        eqw_on_empty = np.where(~held & pm[None, :], eqw_log[None, :], 0.0).sum(1)
        share_empty = np.where(np.abs(tot) > 1e-9, empty_c / tot, np.nan)
        d = dict(ndays=int(pm.sum()),
                 hold_days_med=float(np.median(hold_days)), empty_days_med=float(np.median(empty_days)),
                 occupancy_med=float(np.median(hold_days / pm.sum())),
                 total_med=float(np.median(tot)), total_mean=float(tot.mean()),
                 hold_med=float(np.median(hold_c)), hold_mean=float(hold_c.mean()),
                 empty_med=float(np.median(empty_c)), empty_mean=float(empty_c.mean()),
                 hold_p10=float(np.percentile(hold_c, 10)), hold_p90=float(np.percentile(hold_c, 90)),
                 empty_p10=float(np.percentile(empty_c, 10)), empty_p90=float(np.percentile(empty_c, 90)),
                 share_empty_med=float(np.nanmedian(share_empty)),
                 share_empty_mean_of_means=float(empty_c.mean() / tot.mean()) if abs(tot.mean()) > 1e-9 else None,
                 strat_log_med=float(np.median(strat_log)), eqw_log=eqw_l,
                 eqw_on_hold_med=float(np.median(eqw_on_hold)),
                 eqw_on_empty_med=float(np.median(eqw_on_empty)),
                 check_err_max=err)
        out["periods"][pname] = d
        print(f"DECOMP {label} {pname} ndays={d['ndays']} hold_days_med={d['hold_days_med']:.0f} "
              f"empty_days_med={d['empty_days_med']:.0f} occ_med={d['occupancy_med']:.4f} "
              f"total_med={d['total_med']:.4f} total_mean={d['total_mean']:.4f} "
              f"hold_med={d['hold_med']:.4f} hold_mean={d['hold_mean']:.4f} "
              f"empty_med={d['empty_med']:.4f} empty_mean={d['empty_mean']:.4f} "
              f"share_empty_med={d['share_empty_med']:.4f} share_empty_meanratio={d['share_empty_mean_of_means']:.4f} "
              f"strat_log_med={d['strat_log_med']:.4f} eqw_log={eqw_l:.4f} "
              f"eqw_on_hold_med={d['eqw_on_hold_med']:.4f} eqw_on_empty_med={d['eqw_on_empty_med']:.4f} "
              f"check_err={err:.2e}")
    # full-period identity vs terminals
    eqw_term = float(np.exp(eqw_log.sum()))
    ident = np.log(eq[:, -1]) - np.log(eqw_term)
    err_full = float(np.abs(diff.sum(1) - ident).max())
    print(f"DECOMP_IDENTITY {label} max|sum_diff-(log_term-log_eqw_term)|={err_full:.2e} "
          f"eqw_term={eqw_term:.4f} term_med={float(np.median(eq[:, -1])):.4f}")
    assert err_full < 1e-10
    out["eqw_term"] = eqw_term; out["identity_err_max"] = err_full
    # event layer (0.5% net)
    rs = np.array([tr["r"] for seed in trades_l for tr in seed])
    net = rs - 0.005
    out["event"] = dict(seed_trades=int(len(rs)), trades_per_seed_med=float(np.median([len(s) for s in trades_l])),
                        gross_mean=float(rs.mean()), gross_med=float(np.median(rs)),
                        net_mean=float(net.mean()), net_med=float(np.median(net)),
                        win_net=float((net > 0).mean()))
    print(f"EVENT {label} seed_trades={len(rs)} per_seed_med={out['event']['trades_per_seed_med']:.0f} "
          f"gross_mean={rs.mean():.4f} gross_med={np.median(rs):.4f} net05_mean={net.mean():.4f} "
          f"net05_med={np.median(net):.4f} win_net05={float((net>0).mean()):.4f}")
    RESULTS["decomp"][label] = out
    return out


def gate_split(label, curves, hold_end, pend_end, mret_h, above_h, mask_h, elig_h):
    nd = e0 - s0 + 1
    eqw_log = np.log1p(mret_h[s0:e0+1])
    held = np.zeros((len(curves), nd), bool); held[:, 1:] = hold_end[:, :-1] >= 0
    empty = ~held
    pend_prev = np.full_like(pend_end, -1); pend_prev[:, 1:] = pend_end[:, :-1]
    gate_open = np.zeros(nd, bool); cand_n = np.full(nd, -1, dtype=int)
    for idx in range(1, nd):
        u = s0 + idx - 1                      # entry day whose close starts interval t=s0+idx
        gate_open[idx] = bool(above_h[u-1])   # above[t-2]
        cand_n[idx] = int((mask_h[u-1] & traded[u] & elig_h[u]).sum()) if gate_open[idx] else 0
    idx0 = np.zeros(nd, bool); idx0[0] = True
    pend_b = empty & (pend_prev >= 0)
    cls = {
        "gate_closed": empty & ~pend_b & ~idx0[None, :] & ~gate_open[None, :],
        "open_no_cand": empty & ~pend_b & gate_open[None, :] & (cand_n[None, :] == 0),
        "resid_init": empty & idx0[None, :],
        "resid_pend": pend_b & ~idx0[None, :],
        "resid_lu": empty & ~pend_b & gate_open[None, :] & (cand_n[None, :] > 0),
    }
    cls["residual"] = cls["resid_init"] | cls["resid_pend"] | cls["resid_lu"]
    part = cls["gate_closed"] | cls["open_no_cand"] | cls["residual"]
    assert (part == empty).all() and not (cls["gate_closed"] & cls["open_no_cand"]).any()
    # candidate funnel over entry days u=s0..e0-1 (interval idx>=1)
    go = gate_open[1:]; cn = cand_n[1:]
    print(f"CAND_FUNNEL {label} entry_days={nd-1} gate_open={int(go.sum())} gate_closed={int((~go).sum())} "
          f"open_with_cand={int((go & (cn > 0)).sum())} open_no_cand={int((go & (cn == 0)).sum())} "
          f"cand_n_gateopen_med={np.median(cn[go]):.1f} p90={np.percentile(cn[go],90):.1f} max={int(cn[go].max())}")
    years = [int(days[s0+i][:4]) for i in range(nd)]
    periods = [("FULL", np.ones(nd, bool))] + \
              [(str(y), np.array([yy == y for yy in years])) for y in range(2021, 2027)]
    out = {"cand_funnel": dict(entry_days=int(nd-1), gate_open=int(go.sum()),
           gate_closed=int((~go).sum()), open_with_cand=int((go & (cn > 0)).sum()),
           open_no_cand=int((go & (cn == 0)).sum()),
           cand_n_gateopen_med=float(np.median(cn[go])),
           cand_n_gateopen_p90=float(np.percentile(cn[go], 90)), cand_n_max=int(cn[go].max())),
           "periods": {}}
    # seed-independent state of all intervals (context: market on each state day)
    state = {"gate_closed": ~idx0 & ~gate_open, "open_no_cand": gate_open & (cand_n == 0),
             "open_with_cand": gate_open & (cand_n > 0)}
    for pname, pm in periods:
        st = {}
        for k, m in state.items():
            mm = m & pm
            st[k] = dict(n=int(mm.sum()), eqw_log=float(eqw_log[mm].sum()),
                         eqw_log_per_day=float(eqw_log[mm].mean()) if mm.any() else None)
        print(f"STATE_ALL {label} {pname} " + " ".join(
            f"{k}_n={v['n']} {k}_eqwlog={v['eqw_log']:.4f}" for k, v in st.items()))
        empty_c = np.where(empty & pm[None, :], -eqw_log[None, :], 0.0).sum(1)
        d = {"state_all": st, "empty_contrib_med": float(np.median(empty_c)),
             "empty_contrib_mean": float(empty_c.mean()),
             "empty_days_med": float(np.median((empty & pm[None, :]).sum(1)))}
        tot_cls = np.zeros(len(curves))
        for k in ("gate_closed", "open_no_cand", "residual", "resid_init", "resid_pend", "resid_lu"):
            m = cls[k] & pm[None, :]
            contrib = np.where(m, -eqw_log[None, :], 0.0).sum(1)
            cnt = m.sum(1)
            if k in ("gate_closed", "open_no_cand", "residual"): tot_cls += contrib
            d[k] = dict(days_med=float(np.median(cnt)), days_mean=float(cnt.mean()),
                        contrib_med=float(np.median(contrib)), contrib_mean=float(contrib.mean()),
                        share_of_empty_mean=(float(contrib.mean()/empty_c.mean())
                                             if abs(empty_c.mean()) > 1e-9 else None),
                        contrib_per_day=(float(contrib.mean()/cnt.mean()) if cnt.mean() > 0 else None),
                        eqw_log_on_days_med=float(np.median(np.where(m, eqw_log[None, :], 0.0).sum(1))))
        err = float(np.abs(tot_cls - empty_c).max()); d["check_err_max"] = err
        assert err < 1e-10, (label, pname, err)
        out["periods"][pname] = d
        print(f"GATE_SPLIT {label} {pname} empty_days_med={d['empty_days_med']:.0f} "
              f"empty_med={d['empty_contrib_med']:.4f} empty_mean={d['empty_contrib_mean']:.4f} "
              + " ".join(f"{k}_days_med={d[k]['days_med']:.0f} {k}_med={d[k]['contrib_med']:.4f} "
                         f"{k}_mean={d[k]['contrib_mean']:.4f} {k}_share={d[k]['share_of_empty_mean']:.4f} "
                         f"{k}_perday={d[k]['contrib_per_day'] if d[k]['contrib_per_day'] is None else round(d[k]['contrib_per_day'],5)}"
                         for k in ("gate_closed", "open_no_cand", "residual"))
              + f" resid_init_days_med={d['resid_init']['days_med']:.0f} resid_pend_days_med={d['resid_pend']['days_med']:.0f} "
                f"resid_lu_days_med={d['resid_lu']['days_med']:.0f} resid_lu_mean={d['resid_lu']['contrib_mean']:.4f} check_err={err:.2e}")
    RESULTS.setdefault("gate_split", {})[label] = out
    return out

for label, hm, anchor in [("FULL1", None, 2.3442),
                          ("ODD", last_digit % 2 == 1, 2.0377),
                          ("EVEN", last_digit % 2 == 0, 1.5890)]:
    data, (mret_h, above_h, elig_h, mask_h), trades_l, curves, hold_end, pend_end = \
        run_group(label, hm, anchor_med=anchor, full_lines=True)
    decompose(label, curves, hold_end, mret_h, trades_l)
    gate_split(label, curves, hold_end, pend_end, mret_h, above_h, mask_h, elig_h)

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
print("NOTE gate-state split diagnostic only; classes sum to 2903 empty dodging; medians of components need not sum to median total (means do, per-seed identity asserted); cost inside selection; formal_pass=0; frozen rule unchanged")
print("DONE")
