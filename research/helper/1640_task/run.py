#!/usr/bin/env python3
"""1640: quantify residual lookahead of elig[t] entry recheck in 62 full
three-fix version (1625 full, 1632 Leg A / 1636 engine verbatim).

ONE change only: in cold_cands, entry recheck elig[t] -> elig[t-1]
(i.e. entry decision uses only t-1 and earlier information; traded[t]
executability check, gate lag above[t-1], raw price>=3 / real amt inside
elig, next-day substitute for sealed limit-up picks, 8 slots, hold 10d,
limit-down/suspension exit delay: all unchanged).
Note mask[t-1] is a subset of elig[t-1], so for the strategy the
elig[t-1] term is redundant by construction; the change exactly drops
the t-day recheck (isST[t], close_bs[t]>=3, amt_raw[t]>0, bad60[t],
finite r20/off60 at t). Same one change applied to random control
(mask:=elig) for a fair increment.
Anchor first: original must reproduce 2.1868 (0.5%) and rand 0.9069,
else stop. Seeds 0-29 main, costs 0.25/0.5/1%, main judgement 0.5%.
Five lines (1636 definition) for both versions at 0.5%:
  L1 median > 1.44; L2 both segments > 1; L3 p10 > 1;
  L4 median(strategy)-median(same-version random) > 0.2;
  L5 fresh-seed resample 1000-1029 p10 > 1.
Trials: 2 versions x (strategy+random+resample) x 3 costs = 18 configs;
no parameter search, no rule change beyond the one recheck lag.
Panel: cache_full5_v2 + bs_aligned_v2, same as 1625/1632/1636.
"""
import os, sys, warnings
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
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
COSTS = (0.0025, 0.005, 0.01)
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
      f"full={days[s0]}..{days[e0]} ndays={e0-s0+1}")

# ---------- shared features (1625/1632/1636 verbatim) ----------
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

# full-universe setup (1636 half_setup(None) verbatim)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma
elig = elig_b
mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
       & (pct_within(off60, elig) <= 0.2)
print(f"FUNNEL_POOL FULL elig_days_med={np.median(elig[s0:e0].sum(1)):.0f} "
      f"mask_days_med={np.median(mask[s0:e0].sum(1)):.0f} gate_days={int(above[s0:e0].sum())}/{e0-s0}")

def cold_cands(mask_, elig_, elig_lag):
    """elig_lag=0: original elig[t] recheck. elig_lag=1: THE one change,
    elig[t-1] (only t-1 and earlier info). traded[t] kept both versions."""
    cands = [None]*T
    for t in range(s0, e0):
        if not above[t-1]: continue
        idx = np.where(mask_[t-1] & traded[t] & elig_[t-elig_lag])[0]
        if len(idx): cands[t] = idx
    return cands

def cold_run(cands_, K=8, Hd=10, nsim=30, seed_off=0):
    """1632 Leg A cold_run verbatim (1636 copy)."""
    nc = len(COSTS); curves = []; stats_l = []
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        pend = [-1]*K; eq = np.zeros((e0-s0+1, nc))
        ntr = att = blk = sub = nosub = 0; entries = []
        for t in range(s0, e0+1):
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
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-s0] = v.sum(0)
        curves.append(eq)
        stats_l.append(dict(ntr=ntr, att=att, blk=blk, sub=sub, nosub=nosub,
                            entries=len(entries)))
    return np.array(curves), stats_l

# ---------- candidate-pool funnel: what elig[t] recheck removes ----------
def pool_funnel(name, mask_):
    co = cm = do = dm = 0
    reasons = dict(isST_t=0, raw_lt3_or_nan_t=0, amt_raw_le0_t=0, bad60_t=0,
                   nhist_lt120_t=0, r20_off60_nan_t=0)
    for t in range(s0, e0):
        if not above[t-1]: continue
        base = mask_[t-1] & traded[t] & elig[t-1]   # modified pool
        orig = base & elig[t]                        # original pool
        cm += int(base.sum()); co += int(orig.sum())
        dm += int(base.any()); do += int(orig.any())
        rem = base & ~elig[t]
        if rem.any():
            reasons["isST_t"] += int((rem & ISST[t]).sum())
            reasons["raw_lt3_or_nan_t"] += int((rem & ~(np.isfinite(RAW[t]) & (RAW[t] >= 3))).sum())
            reasons["amt_raw_le0_t"] += int((rem & ~(amt_raw[t] > 0)).sum())
            reasons["bad60_t"] += int((rem & (bad60[t] != 0)).sum())
            reasons["nhist_lt120_t"] += int((rem & (nhist[t] < 120)).sum())
            reasons["r20_off60_nan_t"] += int((rem & ~(np.isfinite(r20[t]) & np.isfinite(off60[t]))).sum())
    print(f"POOL {name} gate_open_cand_stockdays orig_elig_t={co} mod_elig_tminus1={cm} "
          f"removed_by_recheck={cm-co} removed_pct_of_mod={100*(cm-co)/max(cm,1):.2f}% "
          f"days_with_cands orig={do} mod={dm}")
    print(f"POOL_REMOVED_REASONS {name} (non-exclusive) " +
          " ".join(f"{k}={v}" for k, v in reasons.items()))

pool_funnel("62full", mask)
pool_funnel("62rand", elig)

# ---------- stats (1636 report + paired weekly t vs random) ----------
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

def report(name, curves, trades_med, rand_curves=None):
    dts = days[s0:e0+1]
    eqw = np.cumprod(1+mret[s0:e0+1])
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
                     f"wk_t_vsEQW_p10={np.percentile(te,10):.3f} wk_t_vsEQW_p90={np.percentile(te,90):.3f}")
            if rand_curves is not None:
                wr, _ = weekly_from(rand_curves[:, :, 1], dts)
                tr = [stats.ttest_rel(w[k], wr[k]).statistic for k in range(len(cur))]
                extra += (f" wk_t_vsRAND_med={np.median(tr):.3f} "
                          f"wk_t_vsRAND_p10={np.percentile(tr,10):.3f} wk_t_vsRAND_p90={np.percentile(tr,90):.3f}")
            extra += f" nweeks={nwk} wk_mean_med={np.median(w.mean(1)):.5f}"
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
    print(f"EQW {name} terminal={out['eqw_term']:.4f} mdd={out['eqw_mdd']:.4f}")
    return out

def funnel(name, fst):
    print(f"FUNNEL {name} att_med={np.median([x['att'] for x in fst]):.0f} "
          f"blk_med={np.median([x['blk'] for x in fst]):.0f} sub_med={np.median([x['sub'] for x in fst]):.0f} "
          f"nosub_med={np.median([x['nosub'] for x in fst]):.0f} "
          f"entries_med={np.median([x['entries'] for x in fst]):.0f} "
          f"trades_med={np.median([x['ntr'] for x in fst]):.0f}")

def five_lines(label, strat, rand, res):
    incr = strat["med"] - rand["med"]
    lines = [
        ("L1_med>1.44", strat["med"] > 1.44, f"med={strat['med']:.4f}"),
        ("L2_both_segs>1", strat["segs"][0] > 1 and strat["segs"][1] > 1,
         f"2021-23={strat['segs'][0]:.4f} 2024-26={strat['segs'][1]:.4f}"),
        ("L3_p10>1", strat["p10"] > 1, f"p10={strat['p10']:.4f}"),
        ("L4_rand_incr>0.2", incr > 0.2,
         f"incr={incr:.4f} strat_med={strat['med']:.4f} rand_med={rand['med']:.4f} "
         f"ratio={strat['med']/rand['med']:.4f}"),
        ("L5_resample_p10>1", res["p10"] > 1,
         f"resample_p10={res['p10']:.4f} resample_med={res['med']:.4f}"),
    ]
    npass = sum(1 for _, ok, _ in lines if ok)
    for nm, ok, detail in lines:
        print(f"FIVELINE {label} {nm} {'PASS' if ok else 'FAIL'} {detail}")
    print(f"FIVELINE {label} TOTAL {npass}/5 ge2_target_med>=2: "
          f"{'YES' if strat['med'] >= 2 else 'NO'} med={strat['med']:.4f}")
    return npass

# ---------- run: original (anchor) then modified ----------
runs = {}
for label, lag in [("ORIG_elig_t", 0), ("MOD_elig_tminus1", 1)]:
    sc, ss = cold_run(cold_cands(mask, elig, lag))
    rc, rs = cold_run(cold_cands(elig, elig, lag))
    xc, xs = cold_run(cold_cands(mask, elig, lag), seed_off=1000)
    runs[label] = (sc, ss, rc, rs, xc, xs)
    if label == "ORIG_elig_t":
        med_s = float(np.median(sc[:, -1, 1])); med_r = float(np.median(rc[:, -1, 1]))
        print(f"ANCHOR 62full FULL cost0.005 med={med_s:.4f} must=2.1868 "
              f"match={abs(med_s-2.1868) < 0.00005}")
        print(f"ANCHOR 62rand FULL cost0.005 med={med_r:.4f} must=0.9069 "
              f"match={abs(med_r-0.9069) < 0.00005}")
        if abs(med_s-2.1868) >= 0.00005 or abs(med_r-0.9069) >= 0.00005:
            print("ANCHOR_FAIL stop, modified version not judged")
            sys.exit(1)

stats_by = {}
for label in ("ORIG_elig_t", "MOD_elig_tminus1"):
    sc, ss, rc, rs, xc, xs = runs[label]
    strat = report(f"{label} 62full", sc, int(np.median([x["ntr"] for x in ss])), rand_curves=rc)
    funnel(f"{label} 62full", ss)
    rand = report(f"{label} 62rand", rc, int(np.median([x["ntr"] for x in rs])))
    funnel(f"{label} 62rand", rs)
    res = report(f"{label} 62full_resample_seeds1000-1029", xc,
                 int(np.median([x["ntr"] for x in xs])))
    funnel(f"{label} 62full_resample", xs)
    npass = five_lines(label, strat, rand, res)
    stats_by[label] = (strat, rand, res, npass)

# ---------- residual contribution: MOD minus ORIG, same seeds ----------
sc_o = runs["ORIG_elig_t"][0]; sc_m = runs["MOD_elig_tminus1"][0]
for ci, cost in enumerate(COSTS):
    fo, fm = sc_o[:, -1, ci], sc_m[:, -1, ci]
    print(f"DELTA 62full cost={cost} med_orig={np.median(fo):.4f} med_mod={np.median(fm):.4f} "
          f"med_diff_mod_minus_orig={np.median(fm)-np.median(fo):+.4f} "
          f"med_ratio_mod_over_orig={np.median(fm)/np.median(fo):.4f} "
          f"paired_seed_diff_med={np.median(fm-fo):+.4f} paired_p10={np.percentile(fm-fo,10):+.4f} "
          f"paired_p90={np.percentile(fm-fo,90):+.4f} seeds_mod_lt_orig={int((fm<fo).sum())}/30")
rc_o = runs["ORIG_elig_t"][2]; rc_m = runs["MOD_elig_tminus1"][2]
fo, fm = rc_o[:, -1, 1], rc_m[:, -1, 1]
print(f"DELTA 62rand cost=0.005 med_orig={np.median(fo):.4f} med_mod={np.median(fm):.4f} "
      f"med_diff_mod_minus_orig={np.median(fm)-np.median(fo):+.4f} "
      f"paired_seed_diff_med={np.median(fm-fo):+.4f} seeds_mod_lt_orig={int((fm<fo).sum())}/30")
so, sm = stats_by["ORIG_elig_t"][0], stats_by["MOD_elig_tminus1"][0]
print(f"DELTA_SEG 2021-23 orig={so['segs'][0]:.4f} mod={sm['segs'][0]:.4f} "
      f"diff={sm['segs'][0]-so['segs'][0]:+.4f} | 2024-26 orig={so['segs'][1]:.4f} "
      f"mod={sm['segs'][1]:.4f} diff={sm['segs'][1]-so['segs'][1]:+.4f}")
print("DELTA_YEARS " + " ".join(
    f"{2021+i} orig={so['yrs'][i]:.4f} mod={sm['yrs'][i]:.4f} diff={sm['yrs'][i]-so['yrs'][i]:+.4f}"
    for i in range(6)))
print(f"VERDICT orig_fiveline={stats_by['ORIG_elig_t'][3]}/5 "
      f"mod_fiveline={stats_by['MOD_elig_tminus1'][3]}/5 "
      f"mod_med_0.5={sm['med']:.4f} anchor_med_0.5={so['med']:.4f}")
print("NOTE one change only: elig[t]->elig[t-1] in cold_cands; traded[t] kept; "
      "mask[t-1] subset of elig[t-1] so mod recheck term redundant for strategy")
print("NOTE trials=2 versions x (strategy+random+resample) x 3 costs = 18 configs, no parameter search")
print("DONE")
