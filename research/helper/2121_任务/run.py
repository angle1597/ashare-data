"""2121: split-half validation of 2118 position cap f=0.3225 for 62-leg K1.
2118 derived binding cap f=0.3225 from criterion A (single-trade p1 net loss
* f <= 5% of account) on the FULL universe. This run asks only: does the
reduced-position version (f=0.3225 of current equity per trade, rest idle
cash, calendar mark-to-market) hold up in code-last-digit odd/even halves,
i.e. is it worth entering paper adjudication? It changes no rule and
reports no pass unless both halves pass all five lines below.

Split-half (292 gate, fixed, no alternative split): candidate lists are the
frozen 2111/2102 62 candidates filtered by code last digit parity; gate,
percentile mask (full eligible universe), hold10, limit-up pend, limit-down
defer, rng (k,t) shuffle all frozen verbatim from 2111. f is fixed at
exactly 0.3225 (2118 binding value, rounded as published); NO f scan, no
other f values. Comparator per half = same half f=1.0 (current full size).
Benchmark per half = that half's main-board equal-weight (no cost).
Position model: at entry invest f*equity, (1-f)*equity idle cash; exit
equity = cash + invested*(1+gross-cost); daily mark = cash + invested*P
ratio. f=1 replicates 2111 K1 exactly (anchor check). Lot rounding at
10000 CNY is NOT in the primary equity path (fractional, as 2118 FRAC);
lot feasibility at the initial 3225 CNY budget is reported descriptively
per half; the skip/over-budget rule for <1 lot is undecided (unverified).

Pre-registered per-half verdict lines (f=0.3225 vs f=1, same half; 0.5%
headline unless stated). NOTE: unlike 2111 K10 (claim was terminal-not-
down), a position cap by construction trades terminal for risk budget
(2118), so no line requires terminal >= full-size; terminal retention is
reported descriptively and the adjudicator weighs it:
 L1 budget holds in-half: f*|p1 pooled net trade loss (0.5%)| <= 0.05
    AND terminal median (0.5%) > 1
 L2 |mdd_med| f <= 0.50 * |mdd_med| full   (drawdown at least halved)
 L3 terminal p10 f > p10 full
 L4 both segments (2021-23, 2024-26) f factor median > 1
 L5 1% cost terminal median f > 1
Both halves all 5 -> worth entering paper adjudication (candidate only,
still not a rule change). Any half fails any line -> downgrade to
observation, do not report as passing, no re-split, no f rescue scan.
Trials: 1 pre-specified comparison (f=0.3225 vs f=1) x 2 halves; f itself
was derived from full-sample 2118 criterion A (selection noted: L1 in-half
is the out-of-derivation check of that derivation).
Anchors 0.5% f=1 (2111): FULL med 2.3442 mdd -0.4215; ODD 2.1846/-0.4702;
EVEN 1.9323/-0.4122; EW FULL 1.3631 ODD 1.3569 EVEN 1.3691.
"""
import os, warnings, hashlib
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

F_CAP = 0.3225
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
      f"window={days[s0]}..{days[e0]} ndays={e0-s0+1} f_cap={F_CAP}")
for _p in [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz",
           os.path.expanduser("~/workspace/2111_task/run.py"),
           os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-0147-1214/2118_任务/run.py")]:
    _h = hashlib.sha256()
    with open(_p, "rb") as _f:
        for _chunk in iter(lambda: _f.read(1 << 20), b""): _h.update(_chunk)
    print(f"MANIFEST2121 sha256={_h.hexdigest()} bytes={os.path.getsize(_p)} path={_p}")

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
for nm in EW: print(f"EW2121 {nm} term={EW[nm][0][-1]:.4f} nweeks={len(GROUPS)}")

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
          f"roll504_med={o['roll504_med']:.4f} roll504_p10={o['roll504_p10']:.4f} "
          f"roll504_gt1={o['roll504_gt1']:.4f} nweeks={len(GROUPS)}")
    return o

# ---------- 62 candidate construction (2111/2102 verbatim) ----------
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
pool = {}
for nm in CANDS:
    cc = CANDS[nm]; names = set()
    for t in range(s0, e0):
        if cc[t] is not None: names.update(int(i) for i in cc[t])
    pool[nm] = sum(len(c) for c in cc[s0:e0] if c is not None)
    print(f"FUNNEL2121 {nm} gate_days={int(above[s0:e0].sum())}/{e0-s0} "
          f"cand_days={sum(1 for c in cc[s0:e0] if c is not None)} "
          f"cand_pool={pool[nm]} distinct_names={len(names)}")

# ---------- K1 engine with position fraction f (2111 selection frozen) ----------
def run62K1f(k, cost, f, cands, Hd=10):
    cap = 1.0; cash = 1.0; invested = 0.0; hold = -1; ent = 0; exd = 0; pend = -1
    eq = np.zeros(e0-s0+1); trades = []; occ = 0.0
    for t in range(s0, e0+1):
        if hold >= 0 and t >= exd and (traded[t, hold] and not dnS[t, hold] or t == e0):
            r = P[t, hold]/P[ent, hold]-1
            cap = cash + invested*(1+r-cost)
            trades.append((k, ent, t, hold, float(RAW[ent, hold]), float(r), float(r-cost)))
            hold = -1; cash = cap; invested = 0.0
        if t < e0:
            if pend >= 0 and traded[t, pend] and not luS[t, pend]:
                hold = pend; ent = t; exd = t+Hd; pend = -1
                invested = f*cap; cash = cap - invested
            if cands[t] is not None and hold < 0 and pend < 0:
                cl = [int(i) for i in cands[t]]
                rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                i = cl[0]
                if luS[t, i]:
                    rest = [j for j in cl[1:] if not luS[t, j]]
                    if rest: pend = rest[0]
                else:
                    hold = i; ent = t; exd = t+Hd
                    invested = f*cap; cash = cap - invested
        eq[t-s0] = cash + invested*(P[t, hold]/P[ent, hold]) if hold >= 0 else cap
        occ += 1.0 if hold >= 0 else 0.0
    return eq, trades, occ/len(eq)

COSTS = [0.0025, 0.005, 0.01]
CUR = {}; STAT = {}; META = {}; TRADES = {}
for nm in ["FULL", "ODD", "EVEN"]:
    for f in [1.0, F_CAP]:
        tag = "f1" if f == 1.0 else "f03225"
        for cost in COSTS:
            curves = []; ntrs = []; occs = []; alltr = []
            for k in range(30):
                eq, tr, oc = run62K1f(k, cost, f, CANDS[nm])
                curves.append(eq); ntrs.append(len(tr)); occs.append(oc)
                if cost == 0.005: alltr += tr
            CUR[(nm, f, cost)] = np.array(curves)
            if cost == 0.005:
                META[(nm, f)] = (float(np.median(ntrs)), float(np.median(occs)), ntrs)
                TRADES[(nm, f)] = alltr
                print(f"META2121 {nm}_{tag} trades_med={np.median(ntrs):.0f} occ_med={np.median(occs):.4f}")
        meds = [float(np.median(CUR[(nm, f, c)][:, -1])) for c in COSTS]
        print(f"COSTS2121 {nm}_{tag} med_0.25={meds[0]:.4f} med_0.5={meds[1]:.4f} med_1={meds[2]:.4f}")
        for cost in COSTS:
            STAT[(nm, f, cost)] = curve_stats(f"{nm}_{tag}_flat{cost}", CUR[(nm, f, cost)], EW[nm][0])

# per-half pooled trade distribution at 0.5% (selection identical across f)
TRADE = {}
for nm in ["FULL", "ODD", "EVEN"]:
    tr = TRADES[(nm, 1.0)]
    net = np.array([x[6] for x in tr]); price = np.array([x[4] for x in tr])
    p1 = float(np.percentile(net, 1)); worst = float(net.min())
    lots = np.floor(10000*F_CAP/(100*price)); feas = lots >= 1
    TRADE[nm] = dict(n=len(net), win=float((net > 0).mean()), mean=float(net.mean()),
                     median=float(np.median(net)), p1=p1, p5=float(np.percentile(net,5)),
                     worst=worst, best=float(net.max()),
                     acct_p1=F_CAP*abs(p1), acct_worst=F_CAP*abs(worst),
                     lot_feas=float(feas.mean()),
                     lots_med=float(np.median(lots[feas])) if feas.any() else 0.0,
                     price_med=float(np.median(price)))
    o = TRADE[nm]
    print(f"TRADE2121 {nm} n_pooled={o['n']} win_rate={o['win']:.4f} mean={o['mean']:.4f} "
          f"median={o['median']:.4f} p1={o['p1']:.4f} p5={o['p5']:.4f} worst={o['worst']:.4f} best={o['best']:.4f} "
          f"f_abs_p1_acct={o['acct_p1']:.4f} f_abs_worst_acct={o['acct_worst']:.4f} "
          f"lot_feas_at_3225={o['lot_feas']:.4f} lots_med={o['lots_med']:.0f} price_med={o['price_med']:.2f}")

# paired f vs full (same seed, 0.5%) + retention
for nm in ["FULL", "ODD", "EVEN"]:
    a = CUR[(nm, F_CAP, 0.005)]; b = CUR[(nm, 1.0, 0.005)]
    ratio = a[:, -1]/b[:, -1]
    wa, wb = weekly(a), weekly(b)
    tp = [stats.ttest_rel(wa[k], wb[k]).statistic for k in range(30)]
    print(f"PAIRED2121 {nm} term_ratio_med={np.median(ratio):.4f} term_ratio_p10={np.percentile(ratio,10):.4f} "
          f"term_ratio_p90={np.percentile(ratio,90):.4f} win_rate={float((ratio>1).mean()):.4f} "
          f"wk_diff_t_med={np.median(tp):.3f} med_retention={STAT[(nm,F_CAP,0.005)]['med']/STAT[(nm,1.0,0.005)]['med']:.4f} "
          f"mdd_ratio={abs(STAT[(nm,F_CAP,0.005)]['mdd_med'])/abs(STAT[(nm,1.0,0.005)]['mdd_med']):.4f}")

anchors = {("FULL",): (2.3442, -0.4215), ("ODD",): (2.1846, -0.4702), ("EVEN",): (1.9323, -0.4122)}
anchor_ok = all(abs(STAT[(nm,1.0,0.005)]['med']-v[0]) < 5e-5 and
                abs(STAT[(nm,1.0,0.005)]['mdd_med']-v[1]) < 5e-5
                for (nm,), v in anchors.items())
print(f"ANCHOR2121 f1_replicates_2111_all={anchor_ok}")

verdicts = {}
for nm in ["ODD", "EVEN"]:
    sf = STAT[(nm, F_CAP, 0.005)]; s1 = STAT[(nm, 1.0, 0.005)]; sf1 = STAT[(nm, F_CAP, 0.01)]
    lines = [
        ("L1_budget_p1_le5pct_and_med_gt1",
         TRADE[nm]['acct_p1'] <= 0.05 and sf['med'] > 1,
         f"f_abs_p1={TRADE[nm]['acct_p1']:.4f}<=0.0500 med={sf['med']:.4f}>1"),
        ("L2_mdd_at_least_halved",
         abs(sf['mdd_med']) <= 0.50*abs(s1['mdd_med']),
         f"ratio={abs(sf['mdd_med'])/abs(s1['mdd_med']):.4f} ({sf['mdd_med']:.4f} vs {s1['mdd_med']:.4f})"),
        ("L3_p10_f_gt_full", sf['p10'] > s1['p10'], f"{sf['p10']:.4f}>{s1['p10']:.4f}"),
        ("L4_both_segs_gt1", sf['segs'][0] > 1 and sf['segs'][1] > 1,
         f"seg21_23={sf['segs'][0]:.4f} seg24_26={sf['segs'][1]:.4f}"),
        ("L5_med1pct_gt1", sf1['med'] > 1, f"{sf1['med']:.4f}>1"),
    ]
    verdicts[nm] = all(ok for _, ok, _ in lines)
    for lname, ok, detail in lines:
        print(f"LINE2121 {nm} {lname} {'PASS' if ok else 'FAIL'} {detail}")
    print(f"VERDICT2121 {nm} all5={verdicts[nm]}")
both = verdicts["ODD"] and verdicts["EVEN"]
print(f"VERDICT2121 BOTH_HALVES={both} decision="
      f"{'worth_paper_adjudication_candidate' if both else 'downgrade_observation_do_not_report_pass'}")

sel_same = all(META[(nm,1.0)][2] == META[(nm,F_CAP)][2] for nm in ["FULL","ODD","EVEN"])
checks = [("anchor_2111_f1", bool(anchor_ok)),
          ("halves_partition_pool", pool["ODD"] + pool["EVEN"] == pool["FULL"]),
          ("selection_same_across_f", bool(sel_same)),
          ("all_curves_finite_positive",
           bool(all(np.isfinite(v).all() and (v > 0).all() for v in CUR.values()))),
          ("cells_18", len(STAT) == 18),
          ("f_fixed_03225", F_CAP == 0.3225)]
for nm_, ok in checks: print(f"CHECK {nm_} {'PASS' if ok else 'FAIL'}")
print(f"CHECKS all_pass={all(o for _, o in checks)} n={len(checks)} trials=1 pre-specified "
      f"f=0.3225-vs-f1 comparison x2 halves (f derived from 2118 full-sample criterion A, no f scan)")
