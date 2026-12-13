"""2111: 62-leg slot K10 decision package (split-half validation of 2102).
Question: 2102 full-universe 62 K10 vs K1: terminal median 2.3867 vs 2.3442,
mdd_med -22.20% vs -42.15%. Is it worth changing the PAPER rule K1->K10?
This run only supplies adjudication material; it does NOT change any rule.

Split-half (292 gate, fixed in advance, no alternative split, no threshold
scan): cross-section by stock-code last digit odd/even. Candidate lists are
the frozen 2102/2086 62 candidates filtered to the half; gate (index>MA20),
percentile mask (computed on full eligible universe), hold10, limit-up pend,
limit-down defer, rng seed (k,t) shuffle, equal 1/K slot capital, idle=cash:
all frozen verbatim from 2102 run.py (62 engine from 1844 via 2086).
Benchmark per half = main-board equal-weight restricted to that half
(no cost); full benchmark = full main-board EW (anchor 1.3631).

Pre-registered per-half verdict lines (K10 vs K1, same half; 0.5% headline):
 L1 terminal median K10 >= K1
 L2 |mdd_med| K10 <= 0.70 * |mdd_med| K1   (drawdown cut >=30%)
 L3 terminal p10 K10 > K1
 L4 both segments (2021-23, 2024-26) K10 factor median > 1
 L5 1% cost terminal median K10 >= K1 and > 1
Both halves pass all 5 -> material supports changing paper rule (candidate,
still needs adjudication). Any half fails any line -> downgrade to
observation, do NOT report as passing. No re-split, no threshold rescue.
Trials: 1 pre-specified comparison (K10 vs K1) x 2 halves; K10 itself was
selected from 2102's 16-cell sensitivity grid (selection bias noted).
Anchors (full, 0.5%): K1 med 2.3442 mdd -0.4215; K10 med 2.3867 mdd -0.2220;
cost meds K1 2.9899/2.3442/1.4380, K10 2.9130/2.3867/1.6012; EW 1.3631.
"""
import os, warnings, hashlib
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
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float); AMTBS = bs["amt"].astype(float)
T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
last_digit = np.array([int(s[-1]) for s in syms])
odd = (last_digit % 2 == 1); even = ~odd
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
dts = days[s0:e0+1]
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
      f"main_odd={int((main&odd).sum())} main_even={int((main&even).sum())} "
      f"window={days[s0]}..{days[e0]} ndays={e0-s0+1}")
for _p in [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz",
           os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-0117-1214/2102_任务/run.py")]:
    _h = hashlib.sha256()
    with open(_p, "rb") as _f:
        for _chunk in iter(lambda: _f.read(1 << 20), b""): _h.update(_chunk)
    print(f"MANIFEST2111 sha256={_h.hexdigest()} bytes={os.path.getsize(_p)} path={_p}")

# weekly groups: ISO year-week chronological (2102 grouping)
_iso = pd.to_datetime(dts).isocalendar(); _key = [f"{y}-{w:02d}" for y, w in zip(_iso.year, _iso.week)]
GROUPS = []; _cur = [0]
for _i in range(1, len(dts)):
    if _key[_i] == _key[_i-1]: _cur.append(_i)
    else: GROUPS.append(_cur); _cur = [_i]
GROUPS.append(_cur)
def weekly(curves):
    ext = np.hstack([np.ones((len(curves),1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS] for k in range(len(curves))])

def ew_curve(parity):
    m = main & parity & traded & ~bad & (np.arange(T)[:,None] > 0)
    mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
    return np.cumprod(1+mret[s0:e0+1]), mret
EW = {nm: ew_curve(p) for nm, p in [("FULL", np.ones(N, bool)), ("ODD", odd), ("EVEN", even)]}
for nm in EW: print(f"EW2111 {nm} term={EW[nm][0][-1]:.4f} nweeks={len(GROUPS)}")

def curve_stats(name, curves, bench):
    fin = curves[:, -1]; ext = np.hstack([np.ones((len(curves),1)), curves])
    mdd = (ext/np.maximum.accumulate(ext,1)-1).min(1)
    we = weekly(bench[None, :])[0]; w = weekly(curves)
    t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(len(curves))]
    te = [stats.ttest_rel(w[k], we).statistic for k in range(len(curves))]
    segs = []; yrs = []
    for y0, y1 in [(2021,2023),(2024,2026)]:
        idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
        base = curves[:, idx[0]-1] if idx[0] > 0 else np.ones(len(curves))
        segs.append(float(np.median(curves[:, idx[-1]]/base)))
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        base = curves[:, idx[0]-1] if idx[0] > 0 else np.ones(len(curves))
        yrs.append(float(np.median(curves[:, idx[-1]]/base)))
    # rolling 504d (2y) factor, per-seed median/p10 of windows, then seed median
    roll_med = []; roll_p10 = []; roll_gt1 = []
    for k in range(len(curves)):
        f = ext[k, 504:]/ext[k, :-504]
        roll_med.append(np.median(f)); roll_p10.append(np.percentile(f, 10)); roll_gt1.append((f > 1).mean())
    o = dict(med=float(np.median(fin)), p10=float(np.percentile(fin,10)), p90=float(np.percentile(fin,90)),
             mn=float(fin.min()), mx=float(fin.max()), below1=float((fin<1).mean()), ge2=float((fin>=2).mean()),
             mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()), segs=segs, yrs=yrs,
             t0=float(np.median(t0)), te=float(np.median(te)), te_p10=float(np.percentile(te,10)),
             roll504_med=float(np.median(roll_med)), roll504_p10=float(np.median(roll_p10)),
             roll504_gt1=float(np.median(roll_gt1)))
    print(f"CELL {name} med={o['med']:.4f} p10={o['p10']:.4f} p90={o['p90']:.4f} min={o['mn']:.4f} max={o['mx']:.4f} "
          f"below1={o['below1']:.4f} ge2={o['ge2']:.4f} mdd_med={o['mdd_med']:.4f} mdd_worst={o['mdd_worst']:.4f} "
          f"seg21_23={segs[0]:.4f} seg24_26={segs[1]:.4f} yrs="+" ".join(f"{2021+i}={y:.4f}" for i, y in enumerate(yrs))+
          f" wk_t0_med={o['t0']:.3f} wk_tEW_med={o['te']:.3f} wk_tEW_p10={o['te_p10']:.3f} "
          f"roll504_med={o['roll504_med']:.4f} roll504_p10={o['roll504_p10']:.4f} roll504_gt1={o['roll504_gt1']:.4f} nweeks={len(GROUPS)}")
    return o

# ---------- 62 candidate construction (2102/2086 verbatim) ----------
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS/100.0, 0.0), 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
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
mret_full = EW["FULL"][1]
lvl = np.cumprod(1+mret_full); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma
mask = elig_b & (pct_within(r20, elig_b) > 0.6) & (pct_within(amt_raw, elig_b) <= 0.2) & (pct_within(off60, elig_b) <= 0.2)
cands_full = [None]*T
for t in range(s0, e0):
    if not above[t-1]: continue
    idx = np.where(mask[t-1] & traded[t] & elig_b[t])[0]
    if len(idx): cands_full[t] = idx
CANDS = {"FULL": cands_full}
for nm, par in [("ODD", odd), ("EVEN", even)]:
    cc = [None]*T
    for t in range(s0, e0):
        if cands_full[t] is not None:
            sub = cands_full[t][par[cands_full[t]]]
            if len(sub): cc[t] = sub
    CANDS[nm] = cc
for nm in CANDS:
    cc = CANDS[nm]
    names = set()
    for t in range(s0, e0):
        if cc[t] is not None: names.update(int(i) for i in cc[t])
    print(f"FUNNEL2111 {nm} gate_days={int(above[s0:e0].sum())}/{e0-s0} "
          f"cand_days={sum(1 for c in cc[s0:e0] if c is not None)} "
          f"cand_pool={sum(len(c) for c in cc[s0:e0] if c is not None)} distinct_names={len(names)}")

# ---------- 62 K-slot engine (2102 run62K verbatim, cands parameterised) ----------
def run62K(k, cost, K, cands, Hd=10):
    cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K; pend = [-1]*K
    eq = np.zeros(e0-s0+1); ntr = 0; occ = 0.0
    for t in range(s0, e0+1):
        for j in range(K):
            if hold[j] >= 0 and t >= exd[j] and (traded[t, hold[j]] and not dnS[t, hold[j]] or t == e0):
                r = P[t, hold[j]]/P[ent[j], hold[j]]-1; cap[j] *= (1+r-cost); ntr += 1; hold[j] = -1
        if t < e0:
            for j in range(K):
                if pend[j] >= 0 and traded[t, pend[j]] and not luS[t, pend[j]]:
                    hold[j] = pend[j]; ent[j] = t; exd[j] = t+Hd; pend[j] = -1
            free = [j for j in range(K) if hold[j] < 0 and pend[j] < 0]
            if cands[t] is not None and free:
                cl = [int(i) for i in cands[t]]
                rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                used = set(h for h in hold if h >= 0) | set(p for p in pend if p >= 0)
                ptr = 0
                for j in free:
                    while ptr < len(cl) and cl[ptr] in used: ptr += 1
                    if ptr >= len(cl): break
                    i = cl[ptr]; ptr += 1
                    if luS[t, i]:
                        while ptr < len(cl) and (cl[ptr] in used or luS[t, cl[ptr]]): ptr += 1
                        if ptr < len(cl):
                            pend[j] = cl[ptr]; used.add(cl[ptr]); ptr += 1
                    else:
                        hold[j] = i; ent[j] = t; exd[j] = t+Hd; used.add(i)
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
        eq[t-s0] = v.sum(); occ += sum(1 for h in hold if h >= 0)/K
    return eq, ntr, occ/len(eq)

# ---------- run cells ----------
COSTS = [0.0025, 0.005, 0.01]
CUR = {}; STAT = {}; META = {}
for nm in ["FULL", "ODD", "EVEN"]:
    for K in [1, 10]:
        for cost in COSTS:
            curves = []; ntrs = []; occs = []
            for k in range(30):
                eq, n, oc = run62K(k, cost, K, CANDS[nm])
                curves.append(eq); ntrs.append(n); occs.append(oc)
            CUR[(nm, K, cost)] = np.array(curves)
            if cost == 0.005:
                META[(nm, K)] = (float(np.median(ntrs)), float(np.median(occs)))
                print(f"META2111 {nm}_K{K} trades_med={np.median(ntrs):.0f} occ_med={np.median(occs):.4f}")
        meds = [float(np.median(CUR[(nm, K, c)][:, -1])) for c in COSTS]
        print(f"COSTS2111 {nm}_K{K} med_0.25={meds[0]:.4f} med_0.5={meds[1]:.4f} med_1={meds[2]:.4f}")
        for cost in COSTS:
            STAT[(nm, K, cost)] = curve_stats(f"{nm}_K{K}_flat{cost}", CUR[(nm, K, cost)], EW[nm][0])

# paired K10 vs K1 (same seed, 0.5%)
for nm in ["FULL", "ODD", "EVEN"]:
    a = CUR[(nm, 10, 0.005)]; b = CUR[(nm, 1, 0.005)]
    ratio = a[:, -1]/b[:, -1]
    wa, wb = weekly(a), weekly(b)
    tp = [stats.ttest_rel(wa[k], wb[k]).statistic for k in range(30)]
    print(f"PAIRED2111 {nm} term_ratio_med={np.median(ratio):.4f} term_ratio_p10={np.percentile(ratio,10):.4f} "
          f"term_ratio_p90={np.percentile(ratio,90):.4f} win_rate={float((ratio>1).mean()):.4f} "
          f"wk_diff_t_med={np.median(tp):.3f} wk_diff_t_p10={np.percentile(tp,10):.3f}")

# anchors vs 2102
def close(a, b): return abs(a-b) < 5e-5
anchor_ok = (close(STAT[("FULL",1,0.005)]['med'], 2.3442) and close(STAT[("FULL",1,0.005)]['mdd_med'], -0.4215)
             and close(STAT[("FULL",10,0.005)]['med'], 2.3867) and close(STAT[("FULL",10,0.005)]['mdd_med'], -0.2220)
             and close(STAT[("FULL",1,0.0025)]['med'], 2.9899) and close(STAT[("FULL",1,0.01)]['med'], 1.4380)
             and close(STAT[("FULL",10,0.0025)]['med'], 2.9130) and close(STAT[("FULL",10,0.01)]['med'], 1.6012)
             and close(float(EW["FULL"][0][-1]), 1.3631))
print(f"ANCHOR2111 full_replicates_2102={anchor_ok}")

# per-half verdict (pre-registered lines above)
verdict = {}
for nm in ["ODD", "EVEN"]:
    k1 = STAT[(nm, 1, 0.005)]; k10 = STAT[(nm, 10, 0.005)]
    k1_1 = STAT[(nm, 1, 0.01)]; k10_1 = STAT[(nm, 10, 0.01)]
    lines = [
        ("L1_med05_K10>=K1", k10['med'] >= k1['med'], f"{k10['med']:.4f}>={k1['med']:.4f}"),
        ("L2_mdd_cut>=30pct", abs(k10['mdd_med']) <= 0.70*abs(k1['mdd_med']),
         f"ratio={abs(k10['mdd_med'])/abs(k1['mdd_med']):.4f} ({k10['mdd_med']:.4f} vs {k1['mdd_med']:.4f})"),
        ("L3_p10_K10>K1", k10['p10'] > k1['p10'], f"{k10['p10']:.4f}>{k1['p10']:.4f}"),
        ("L4_both_segs>1", k10['segs'][0] > 1 and k10['segs'][1] > 1,
         f"seg21_23={k10['segs'][0]:.4f} seg24_26={k10['segs'][1]:.4f}"),
        ("L5_med1pct_K10>=K1_and>1", k10_1['med'] >= k1_1['med'] and k10_1['med'] > 1,
         f"{k10_1['med']:.4f}>={k1_1['med']:.4f}"),
    ]
    verdict[nm] = all(ok for _, ok, _ in lines)
    for lnm, ok, detail in lines:
        print(f"LINE2111 {nm} {lnm} {'PASS' if ok else 'FAIL'} {detail}")
    print(f"VERDICT2111 {nm} all5={verdict[nm]}")
both = verdict["ODD"] and verdict["EVEN"]
print(f"VERDICT2111 BOTH_HALVES={both} "
      f"decision={'supports_paper_rule_change_candidate' if both else 'downgrade_observation_do_not_report_pass'}")

checks = [("anchor_2102_full", bool(anchor_ok)),
          ("halves_partition_pool", bool(
              sum(len(c) for c in CANDS['ODD'][s0:e0] if c is not None)
              + sum(len(c) for c in CANDS['EVEN'][s0:e0] if c is not None)
              == sum(len(c) for c in CANDS['FULL'][s0:e0] if c is not None))),
          ("all_curves_finite_positive", bool(all(np.isfinite(v).all() and (v > 0).all() for v in CUR.values()))),
          ("cells_18", bool(len(CUR) == 18))]
for nm_, okc in checks: print(f"CHECK {nm_} {'PASS' if okc else 'FAIL'}")
print(f"CHECKS all_pass={all(o for _, o in checks)} n={len(checks)} "
      f"trials=1 pre-specified K10-vs-K1 comparison x2 halves (K10 selected from 2102 16-cell grid)")
