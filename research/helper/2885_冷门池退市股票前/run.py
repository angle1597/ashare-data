"""2885 delisted-stock pre-exclusion omission check for frozen 62 single-slot.
Engine verbatim from 2877/2801 (1645); only docstring + analysis tail differ,
plus cold_run_log = cold_run copy with per-trade logging (anchor asserted).
Panel has NO delisting field (keys O/C/H/L/V/days/syms + isST/amt/close_bs),
so delisting is INFERRED (unverified): primary inferred set = last traded day
inside sample [2021-01-04, 2026-11-30] and >=60 trading days with no trade
through panel end 2026-12-08. Never-traded and last-traded-before-sample
stocks counted separately. Checks: inferred stocks ever in elig/mask/cands/
actual trades (per-trade, 30 seeds); contribution of inferred trades;
diagnostic reruns excluding (D1) all inferred / (D2) only baseline-traded
inferred union -- both use future information (lookahead), diagnostic only,
frozen rule unchanged, no five-line judgement on diagnostics. formal_pass=0.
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


# ---------- 2885 delisting inference + trade-level check ----------
from collections import Counter
last_idx = np.where(traded.any(0), T-1-np.argmax(traded[::-1], axis=0), -1)
first_idx = np.where(traded.any(0), np.argmax(traded, axis=0), -1)
gap_end = (T-1)-last_idx          # never-traded: last=-1 -> gap=T
never = last_idx < 0
pre_sample = (last_idx >= 0) & (last_idx < s0)
inferred = (last_idx >= s0) & (last_idx <= e0) & (gap_end >= 60)   # primary, inferred/unverified
recent20 = (last_idx >= s0) & (gap_end >= 20) & (gap_end < 60)
gap5_19 = (last_idx >= s0) & (gap_end >= 5) & (gap_end < 20)
gap1_4 = (last_idx >= s0) & (gap_end >= 1) & (gap_end < 5)
final_day = gap_end == 0
print(f"PANEL_KEYS cache=O/C/H/L/V/days/syms bs=isST/amt/close_bs delist_field=NONE inferred_unverified=1")
print(f"LASTTRADE never_traded={int(never.sum())} last_before_sample={int(pre_sample.sum())} "
      f"inferred_gap>=60_in_sample={int(inferred.sum())} gap20_59={int(recent20.sum())} "
      f"gap5_19={int(gap5_19.sum())} gap1_4={int(gap1_4.sum())} traded_final_day={int(final_day.sum())} "
      f"sum={int(never.sum()+pre_sample.sum()+inferred.sum()+recent20.sum()+gap5_19.sum()+gap1_4.sum()+final_day.sum())} N={N}")
print("LASTTRADE_YEAR " + " ".join(f"{y}={n}" for y, n in sorted(Counter(
    days[i][:4] if i >= 0 else "never" for i in last_idx).items())))
print("GAP_END_BUCKETS " + " ".join(f"{lo}-{hi}={int(((gap_end>=lo)&(gap_end<=hi)&~never).sum())}"
    for lo, hi in [(0,0),(1,4),(5,19),(20,59),(60,119),(120,249),(250,499),(500,1499)]))
inf_idx = np.where(inferred)[0]
print("INFERRED_LAST_YEAR " + " ".join(f"{y}={n}" for y, n in sorted(Counter(days[last_idx[i]][:4] for i in inf_idx).items())))
if len(inf_idx):
    print(f"INFERRED gap_end min={int(gap_end[inf_idx].min())} med={float(np.median(gap_end[inf_idx])):.0f} "
          f"max={int(gap_end[inf_idx].max())} last_trade_range={days[last_idx[inf_idx].min()]}..{days[last_idx[inf_idx].max()]}")
    st_last = np.array([ISST[last_idx[i], i] for i in inf_idx])
    raw_last = np.array([RAW[last_idx[i], i] for i in inf_idx])
    print(f"INFERRED_AT_LAST_TRADE isST={int(st_last.sum())}/{len(inf_idx)} "
          f"raw_close<3={int((raw_last<3).sum())} raw_close_med={float(np.nanmedian(raw_last)):.4f} "
          f"raw_finite={int(np.isfinite(raw_last).sum())}")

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

RESULTS = {"task": "2885_冷门池退市股票前置剔除遗漏检查", "formal_pass": 0,
  "definition": "panel has no delist field; inferred (unverified) = last traded day in sample and >=60 trading days no trade to panel end; never-traded/pre-sample counted separately; elig/mask/cand/trade membership per-trade over 30 seeds; D1 exclude all inferred, D2 exclude baseline-traded inferred union (both lookahead diagnostics, frozen rule unchanged)",
  "panel": dict(T=int(T), N=int(N), first=days[0], last=days[-1], sample=[days[s0], days[e0]]),
  "lasttrade": dict(never=int(never.sum()), pre_sample=int(pre_sample.sum()),
                    inferred_gap60=int(inferred.sum()), gap20_59=int(recent20.sum()),
                    gap5_19=int(gap5_19.sum()), gap1_4=int(gap1_4.sum()),
                    traded_final_day=int(final_day.sum()),
                    last_year=dict(sorted(Counter(days[i][:4] if i>=0 else "never" for i in last_idx).items())),
                    inferred_last_year=dict(sorted(Counter(days[last_idx[i]][:4] for i in inf_idx).items()))),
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

# ---------- baseline (anchor single-slot 2.3442 asserted) ----------
full_data, (mret_f, above_f, elig_f, mask_f), base_trades = run_group("FULL1", None, anchor_med=2.3442, full_lines=True)
run_group("ODD", last_digit % 2 == 1, anchor_med=2.0377, full_lines=True)
run_group("EVEN", last_digit % 2 == 0, anchor_med=1.5890, full_lines=True)

# ---------- membership: elig / mask / cands / trades ----------
cands_f = cold_cands(mask_f, elig_f, above_f)
cand_ever = np.zeros(N, bool); cand_stockdays = 0
for t in range(s0, e0):
    if cands_f[t] is not None:
        cand_ever[cands_f[t]] = True; cand_stockdays += len(cands_f[t])
elig_ever = elig_f[s0:e0].any(0); mask_ever = mask_f[s0-1:e0-1].any(0)
elig_sd = elig_f[s0:e0].sum(0); mask_sd = mask_f[s0-1:e0-1].sum(0)
for nm, m in [("never", never), ("pre_sample", pre_sample), ("inferred", inferred),
              ("gap20_59", recent20), ("gap5_19", gap5_19), ("gap1_4", gap1_4)]:
    print(f"MEMBER {nm} n={int(m.sum())} elig_ever={int((m&elig_ever).sum())} mask_ever={int((m&mask_ever).sum())} "
          f"cand_ever={int((m&cand_ever).sum())} elig_stockdays={int(elig_sd[m].sum())} mask_stockdays={int(mask_sd[m].sum())}")
print(f"MEMBER_ALL elig_ever={int(elig_ever.sum())} mask_ever={int(mask_ever.sum())} cand_ever={int(cand_ever.sum())} cand_stockdays={cand_stockdays}")

all_tr = [tr for seed in base_trades for tr in seed]
traded_syms = Counter(tr["sym"] for tr in all_tr)
inf_tr = [tr for tr in all_tr if inferred[tr["sym"]]]
inf_traded_syms = sorted(set(tr["sym"] for tr in inf_tr))
per_seed_inf = [sum(1 for tr in seed if inferred[tr["sym"]]) for seed in base_trades]
print(f"TRADES total_seed_trades={len(all_tr)} unique_syms={len(traded_syms)} "
      f"inferred_trades={len(inf_tr)} inferred_unique_syms={len(inf_traded_syms)} "
      f"seeds_with_inferred={sum(1 for x in per_seed_inf if x>0)}/30 per_seed_inferred_min={min(per_seed_inf)} "
      f"med={float(np.median(per_seed_inf)):.1f} max={max(per_seed_inf)}")
for i in inf_traded_syms:
    trs = [tr for tr in inf_tr if tr["sym"] == i]
    print(f"INFERRED_TRADED {syms[i]} n_seed_trades={len(trs)} last_trade={days[last_idx[i]]} gap_end={int(gap_end[i])} "
          f"entries={sorted(set(days[tr['entry']] for tr in trs))} exits={sorted(set(days[tr['exit']] for tr in trs))} "
          f"r_med={float(np.median([tr['r'] for tr in trs])):.4f} r_min={min(tr['r'] for tr in trs):.4f} r_max={max(tr['r'] for tr in trs):.4f} "
          f"entry_to_lasttrade_days_min={min(int(last_idx[i]-tr['entry']) for tr in trs)}")
contrib = []
for seed in base_trades:
    f = 1.0
    for tr in seed:
        if inferred[tr["sym"]]: f *= (1+tr["r"]-0.005)
    contrib.append(f)
contrib = np.array(contrib)
print(f"CONTRIB inferred_factor_0.5pct med={np.median(contrib):.4f} min={contrib.min():.4f} max={contrib.max():.4f} "
      f"seeds_factor>1={int((contrib>1).sum())}/30 (removing these trades w/o substitution would divide terminal by this factor)")
delays = np.array([tr["exit"]-(tr["entry"]+10) for tr in all_tr])
holds = np.array([tr["exit"]-tr["entry"] for tr in all_tr])
print(f"EXIT_AUDIT delay_days med={float(np.median(delays)):.0f} p90={float(np.percentile(delays,90)):.0f} max={int(delays.max())} "
      f"delay>0={int((delays>0).sum())}/{len(delays)} delay>=60={int((delays>=60).sum())} "
      f"hold_days_max={int(holds.max())} forced_e0={sum(1 for tr in all_tr if tr['forced_e0'])}")
if inf_tr:
    d_inf = np.array([tr["exit"]-(tr["entry"]+10) for tr in inf_tr])
    print(f"EXIT_AUDIT_INFERRED delay_max={int(d_inf.max())} delay>0={int((d_inf>0).sum())}/{len(d_inf)} "
          f"forced_e0={sum(1 for tr in inf_tr if tr['forced_e0'])} "
          f"exit_after_last_trade={sum(1 for tr in inf_tr if tr['exit']>last_idx[tr['sym']])}")
RESULTS["membership"] = dict(
    inferred_elig_ever=int((inferred&elig_ever).sum()), inferred_mask_ever=int((inferred&mask_ever).sum()),
    inferred_cand_ever=int((inferred&cand_ever).sum()),
    never_elig_ever=int((never&elig_ever).sum()), pre_sample_elig_ever=int((pre_sample&elig_ever).sum()),
    total_seed_trades=len(all_tr), unique_traded_syms=len(traded_syms),
    inferred_seed_trades=len(inf_tr), inferred_unique_syms=[syms[i] for i in inf_traded_syms],
    per_seed_inferred=[int(x) for x in per_seed_inf],
    contrib_factor_med=float(np.median(contrib)), contrib_factor_min=float(contrib.min()),
    contrib_factor_max=float(contrib.max()),
    exit_delay_max=int(delays.max()), exit_delay_gt0=int((delays>0).sum()),
    forced_e0=int(sum(1 for tr in all_tr if tr['forced_e0'])))

# ---------- diagnostic exclusions (lookahead; not a rule change) ----------
base_med = full_data['strat']['costs'][1]['med']; base_p10 = full_data['strat']['costs'][1]['p10']
for label, excl in [("D1_EXCL_ALL_INFERRED", inferred),
                    ("D2_EXCL_TRADED_INFERRED", np.isin(np.arange(N), inf_traded_syms))]:
    print(f"DIAG {label} excluded_n={int(excl.sum())} lookahead=1 diagnostic_only=1")
    data, _, trs = run_group(label, ~excl)
    s = data['strat']['costs'][1]
    n_inf_left = sum(1 for seed in trs for tr in seed if inferred[tr["sym"]])
    print(f"DIAG_RESULT {label} med05={s['med']:.4f} vs_base={base_med:.4f} delta={s['med']-base_med:+.4f} "
          f"ratio={s['med']/base_med:.4f} p10={s['p10']:.4f} vs_base_p10={base_p10:.4f} "
          f"segs={s['segs'][0]:.4f}/{s['segs'][1]:.4f} trades_med={data['strat']['trades_med']} "
          f"inferred_trades_remaining={n_inf_left}")
    RESULTS["groups"][label]["diag_vs_base"] = dict(
        excluded_n=int(excl.sum()), med_delta=float(s['med']-base_med),
        med_ratio=float(s['med']/base_med), inferred_trades_remaining=int(n_inf_left))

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
print("NOTE inferred delisting unverified (no delist field); exclusions are lookahead diagnostics; formal_pass=0; frozen rule unchanged")
print("DONE")
