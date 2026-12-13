"""1645: 62 full three-fix SINGLE-slot (K=1, 1641) cross-sectional
split-half by last digit of stock code (odd/even), 292 lesson gate.
Only combination: 1641 K=1 engine + 1636 split-half/five-line definitions.
Anchors first: full-universe 8-slot must match 2.1868 and full-universe
1-slot median must match 2.3442 (0.5% cost, seeds 0-29), then halves.
Universe split ONLY by last digit parity; no other split, no threshold scan.
Within each half EVERYTHING recomputed inside that half only (1636 verbatim):
elig restricted to half, pct_within percentiles within half-eligible,
gate/EQW from half-only mret, random control on half-eligible only.
Engine: signal t-1, gate above[t-1], buy t close, hold 10, sealed limit-up
substitute pend, limit-down/suspension exit delay (1632/1636/1641 verbatim),
but K=1: full capital in one slot, occupied (hold/pend) => no new entry,
idle cash earns 0, each free day rng(seed,t) shuffle candidates take first.
Random control: same K=1 engine, candidates=half elig pool, same half gate.
L5 resample: fresh seeds 1000-1029, same half/K=1 rules, p10 of 30 terminals.
Seeds 0-29 main; costs 0.25/0.5/1%, main judgement 0.5%.
Five lines per half at 0.5% (1636): L1 med>1.44; L2 both segs>1; L3 p10>1;
L4 median(strategy)-median(same-half K=1 random)>0.2; L5 resample p10>1.
Plus >=2 target reported. Both halves 5/5 => passing candidate;
any half fails => downgrade observation only. No split change, no rescue scan.
Trials: anchors(8slot+1slot full) + 2 halves x (strategy+random+resample)
x 3 costs; no parameter search.
Panel: cache_full5_v2 + bs_aligned_v2, same as 1625/1632/1636/1641.
"""
import os, warnings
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

# ---------- anchor: full universe ----------
mret_f, above_f, elig_f, mask_f = half_setup(None)
print(f"FUNNEL_POOL FULL elig_days_med={np.median(elig_f[s0:e0].sum(1)):.0f} "
      f"mask_days_med={np.median(mask_f[s0:e0].sum(1)):.0f} gate_days={int(above_f[s0:e0].sum())}/{e0-s0}")
anc_cur, anc_st = cold_run(cold_cands(mask_f, elig_f, above_f))
anc = report("ANCHOR_FULL 62full", anc_cur, mret_f,
             int(np.median([x["ntr"] for x in anc_st])))
funnel("ANCHOR_FULL 62full", anc_st)
print(f"ANCHOR 62full FULL cost0.005 med={anc['med']:.4f} must=2.1868 "
      f"match={abs(anc['med']-2.1868) < 0.00005}")

# ---------- anchor 2: full-universe 1-slot (1641) ----------
sfull_cur, sfull_st = cold_run(cold_cands(mask_f, elig_f, above_f), K=1)
sfull = report("ANCHOR_SINGLE1 62full_1slot", sfull_cur, mret_f,
               int(np.median([x["ntr"] for x in sfull_st])))
funnel("ANCHOR_SINGLE1 62full_1slot", sfull_st)
print(f"ANCHOR_SINGLE1 62full_1slot FULL cost0.005 med={sfull['med']:.4f} must=2.3442 "
      f"match={abs(sfull['med']-2.3442) < 0.00005}")

# ---------- split halves, K=1 (1636 loop, only K 8->1) ----------
results = {}
for label, hm in [("ODD", last_digit % 2 == 1), ("EVEN", last_digit % 2 == 0)]:
    mret_h, above_h, elig_h, mask_h = half_setup(hm)
    print(f"FUNNEL_POOL {label} stocks_main={int((main & hm).sum())} "
          f"elig_days_med={np.median(elig_h[s0:e0].sum(1)):.0f} "
          f"elig_days_min={int(elig_h[s0:e0].sum(1).min())} "
          f"mask_days_med={np.median(mask_h[s0:e0].sum(1)):.0f} "
          f"gate_days={int(above_h[s0:e0].sum())}/{e0-s0}")
    strat_cur, strat_st = cold_run(cold_cands(mask_h, elig_h, above_h), K=1)
    strat = report(f"{label} 62full_half_1slot", strat_cur, mret_h,
                   int(np.median([x["ntr"] for x in strat_st])))
    funnel(f"{label} 62full_half_1slot", strat_st)
    rand_cur, rand_st = cold_run(cold_cands(elig_h, elig_h, above_h), K=1)
    rand = report(f"{label} 62rand_half_1slot", rand_cur, mret_h,
                  int(np.median([x["ntr"] for x in rand_st])))
    funnel(f"{label} 62rand_half_1slot", rand_st)
    res_cur, res_st = cold_run(cold_cands(mask_h, elig_h, above_h), K=1, seed_off=1000)
    res = report(f"{label} 62full_half_1slot_resample_seeds1000-1029", res_cur, mret_h,
                 int(np.median([x["ntr"] for x in res_st])))
    funnel(f"{label} 62full_half_1slot_resample", res_st)
    fin05 = strat_cur[:, -1, 1]
    print(f"DISPERSION {label} 1slot cost0.005 min={fin05.min():.4f} max={fin05.max():.4f} "
          f"frac_below1={float((fin05 < 1).mean()):.4f} frac_ge2={float((fin05 >= 2).mean()):.4f}")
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
    results[label] = (strat, rand, res, npass)

both = all(results[k][3] == 5 for k in ("ODD", "EVEN"))
print(f"VERDICT both_halves_1slot_5of5={both} "
      + ("PASSING_CANDIDATE" if both else "DOWNGRADE_OBSERVATION"))
print("NOTE gate/EQW/percentiles/random all half-local; split=last-digit parity only, no threshold scan")
print("NOTE K=1 only vs 1636 halves; occupied (hold or pend) => no new entry; idle cash earns 0")
print("NOTE L5 method=fresh seed resample 1000-1029 rerun, p10 of 30 terminals")
print("DONE")
