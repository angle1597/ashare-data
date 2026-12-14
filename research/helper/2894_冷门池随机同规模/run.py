"""2894 cold-pool random same-size sampling, 1000 replicates.
Frozen 62 single-slot engine verbatim from 2885/2877/2801 (1645) incl.
cold_run_log; anchors 2.3442/2.0377/1.5890 asserted before any random draw.
Random control (fixed): each replicate reuses one frozen seed's exact entry
schedule and trade count (replicate i -> seed i%30, so the 30 schedules are
used 33/34 times each); at each entry day t draw 1 stock uniformly WITH
replacement across trades from (A) elig[t] & traded[t] & ~luS[t] or
(B) main & traded[t] & ~luS[t] (full main board incl. ST/price<3);
hold to t+10 close, gross r=P[t+10]/P[t]-1 (engine P, Rc capped/ffilled),
compound prod(1+r-0.005). 1000 replicates per pool, RNG
default_rng([2894,1]) elig / ([2894,2]) main. Exit-day non-traded/dnS draws
are audited (fixed t+10 exit is then not literally executable; no delay,
to keep schedule/trade count identical). Supplementary proper-statistic
check: 1000 medians-of-30 (one random path per frozen schedule per
replicate, RNG [2894,3]/[2894,4]), because frozen 2.3442 is a median of
30 seeds, not a single path. Random control is not a pass. formal_pass=0.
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



RESULTS = {"task": "2894_冷门池随机同规模抽样1000次的分位数", "formal_pass": 0,
  "definition": "replicate i reuses frozen seed i%30 exact entry schedule/trade count; per entry draw 1 uniformly with replacement from A elig[t]&traded&~luS or B main&traded&~luS; hold t+10 close r=P[t+10]/P[t]-1; compound prod(1+r-0.005); 1000 replicates/pool; RNG default_rng([2894,1]) elig, ([2894,2]) main; supplementary 1000 medians-of-30 RNG [2894,3]/[2894,4]",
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


# ---------- baseline anchors (asserted in run_group) ----------
full_data, (mret_f, above_f, elig_f, mask_f), base_trades = run_group("FULL1", None, anchor_med=2.3442, full_lines=True)
run_group("ODD", last_digit % 2 == 1, anchor_med=2.0377, full_lines=True)
run_group("EVEN", last_digit % 2 == 0, anchor_med=1.5890, full_lines=True)
frozen_med = float(full_data['strat']['costs'][1]['med'])   # exact, ~2.3442
frozen_terms = np.array([np.prod([1+tr["r"]-0.005 for tr in seed]) for seed in base_trades])
print(f"FROZEN_TERMS_FROM_LOG med={np.median(frozen_terms):.6f} min={frozen_terms.min():.4f} "
      f"max={frozen_terms.max():.4f} p10={np.percentile(frozen_terms,10):.4f} p90={np.percentile(frozen_terms,90):.4f}")
assert abs(np.median(frozen_terms)-frozen_med) < 1e-9

# ---------- schedules ----------
schedules = [[tr["entry"] for tr in seed] for seed in base_trades]
exits = [[tr["exit"] for tr in seed] for seed in base_trades]
counts = np.array([len(s) for s in schedules])
holds = np.array([x-t for s, xs in zip(schedules, exits) for t, x in zip(s, xs)])
gaps = np.array([s[i+1]-xs[i] for s, xs in zip(schedules, exits) for i in range(len(s)-1)])
uniq_entries = sorted(set(t for s in schedules for t in s))
print(f"SCHEDULE seeds=30 trades_per_seed min={counts.min()} med={np.median(counts):.0f} max={counts.max()} "
      f"total={counts.sum()} unique_entry_days={len(uniq_entries)} entry_range={days[uniq_entries[0]]}..{days[uniq_entries[-1]]} "
      f"hold_days min={holds.min()} max={holds.max()} gap_exit_to_next_entry min={gaps.min()} med={np.median(gaps):.0f} max={gaps.max()}")
assert (holds == 10).all()

# ---------- pools per entry day ----------
pool_defs = {
    "ELIG": elig_f & traded & ~luS,
    "MAIN": np.broadcast_to(main, (T, N)) & traded & ~luS,
}
pool_idx, pool_stats = {}, {}
for name, pm in pool_defs.items():
    pool_idx[name] = {t: np.where(pm[t])[0] for t in uniq_entries}
    sizes = np.array([len(pool_idx[name][t]) for t in uniq_entries])
    raw = (elig_f if name == "ELIG" else np.broadcast_to(main, (T, N)))
    raw_sizes = np.array([int(raw[t].sum()) for t in uniq_entries])
    pool_stats[name] = dict(size_min=int(sizes.min()), size_med=float(np.median(sizes)),
                            size_max=int(sizes.max()), raw_med=float(np.median(raw_sizes)),
                            excluded_lu_or_nottraded_med=float(np.median(raw_sizes-sizes)))
    print(f"POOL {name} entry_days={len(uniq_entries)} size min={sizes.min()} med={np.median(sizes):.0f} "
          f"max={sizes.max()} raw_med={np.median(raw_sizes):.0f} "
          f"excluded_nottraded_or_luS_med={np.median(raw_sizes-sizes):.0f}")
    assert sizes.min() > 100

def draw_paths(pool_name, schedule_ids, rng):
    """One random path per schedule id in schedule_ids (in order).
    Returns terminals, per-draw gross r list, audit counters."""
    terms, all_r = [], []
    audit = dict(draws=0, exit_not_traded=0, exit_dnS=0, exit_not_exec=0, in_mask_prev=0, same_as_frozen=0)
    for k in schedule_ids:
        fac = 1.0
        for j, t in enumerate(schedules[k]):
            idx = pool_idx[pool_name][t]
            i = int(idx[rng.integers(len(idx))])
            r = P[t+10, i]/P[t, i]-1
            fac *= (1+r-0.005); all_r.append(r)
            audit["draws"] += 1
            audit["exit_not_traded"] += int(not traded[t+10, i])
            audit["exit_dnS"] += int(dnS[t+10, i])
            audit["exit_not_exec"] += int((not traded[t+10, i]) or dnS[t+10, i])
            audit["in_mask_prev"] += int(mask_f[t-1, i])
            audit["same_as_frozen"] += int(i == base_trades[k][j]["sym"])
        terms.append(fac)
    return np.array(terms), np.array(all_r), audit

def draw_paths_vec(pool_name, k, nrep, rng):
    """nrep random paths on schedule k, vectorised over replicates per trade."""
    fac = np.ones(nrep)
    for t in schedules[k]:
        idx = pool_idx[pool_name][t]
        pick = idx[rng.integers(len(idx), size=nrep)]
        fac *= (1 + (P[t+10, pick]/P[t, pick]-1) - 0.005)
    return fac

def dist_stats(name, terms, ref):
    qs = {f"p{q}": float(np.percentile(terms, q)) for q in (1, 5, 10, 25, 50, 75, 90, 95, 99)}
    n_ge = int((terms >= ref).sum()); n_gt = int((terms > ref).sum())
    out = dict(n=int(len(terms)), mean=float(terms.mean()), sd=float(terms.std(ddof=1)),
               min=float(terms.min()), max=float(terms.max()), quantiles=qs,
               frac_gt_1=float((terms > 1).mean()), frac_gt_144=float((terms > 1.44).mean()),
               ref=float(ref), n_ge_ref=n_ge, n_gt_ref=n_gt,
               pct_rank_ref=float((terms < ref).mean()*100),
               emp_p_ge=float((1+n_ge)/(len(terms)+1)))
    print(f"DIST {name} n={len(terms)} mean={out['mean']:.4f} sd={out['sd']:.4f} min={out['min']:.4f} "
          + " ".join(f"p{q}={qs[f'p{q}']:.4f}" for q in (1, 5, 10, 25, 50, 75, 90, 95, 99))
          + f" max={out['max']:.4f} frac>1={out['frac_gt_1']:.3f} frac>1.44={out['frac_gt_144']:.3f}")
    print(f"REF {name} frozen_med={ref:.6f} pct_rank={out['pct_rank_ref']:.2f} "
          f"n_ge={n_ge}/{len(terms)} emp_p={(1+n_ge)/(len(terms)+1):.4f}")
    return out

RESULTS["frozen"] = dict(med_exact=frozen_med, terms_min=float(frozen_terms.min()),
                         terms_max=float(frozen_terms.max()),
                         trades_per_seed=[int(x) for x in counts],
                         unique_entry_days=len(uniq_entries))
RESULTS["pools"] = pool_stats
RESULTS["random1000"] = {}
for pi, pool_name in enumerate(("ELIG", "MAIN")):
    rng = np.random.default_rng([2894, 1+pi])
    terms, all_r, audit = draw_paths(pool_name, [i % 30 for i in range(1000)], rng)
    print(f"AUDIT {pool_name} draws={audit['draws']} exit_not_traded={audit['exit_not_traded']} "
          f"({audit['exit_not_traded']/audit['draws']:.4f}) exit_dnS={audit['exit_dnS']} "
          f"exit_not_exec={audit['exit_not_exec']} ({audit['exit_not_exec']/audit['draws']:.4f}) "
          f"in_mask_prev={audit['in_mask_prev']} ({audit['in_mask_prev']/audit['draws']:.4f}) "
          f"same_as_frozen={audit['same_as_frozen']}")
    print(f"PERTRADE {pool_name} r_mean={all_r.mean():.5f} r_med={np.median(all_r):.5f} "
          f"r_p10={np.percentile(all_r,10):.4f} r_p90={np.percentile(all_r,90):.4f} "
          f"net_mean={all_r.mean()-0.005:.5f} win_frac={(all_r>0.005).mean():.3f}")
    st = dist_stats(pool_name+"_1000", terms, frozen_med)
    st["audit"] = audit
    st["pertrade"] = dict(r_mean=float(all_r.mean()), r_med=float(np.median(all_r)),
                          win_frac=float((all_r > 0.005).mean()))
    RESULTS["random1000"][pool_name] = st

# ---------- supplementary: distribution of median-of-30 ----------
RESULTS["median30_1000"] = {}
for pi, pool_name in enumerate(("ELIG", "MAIN")):
    rng = np.random.default_rng([2894, 3+pi])
    mat = np.column_stack([draw_paths_vec(pool_name, k, 1000, rng) for k in range(30)])
    meds = np.median(mat, axis=1)
    st = dist_stats(pool_name+"_MEDIAN30", meds, frozen_med)
    st["single_path_pooled_p50"] = float(np.median(mat))
    RESULTS["median30_1000"][pool_name] = st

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
print("NOTE single-path 1000 vs frozen median-of-30 is descriptive (variance mismatch); "
      "median30_1000 is the like-for-like statistic; random control only, formal_pass=0")
print("DONE")
