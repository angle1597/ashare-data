#!/usr/bin/env python3
"""Item 266: 62-signal entry-day intraday fillability distributions.

New angle vs 243 (which already measured sealed/one-word/open-LU shares and
fill-variant terminal values; cited, not re-derived as conclusions):
  - where entry-day open/close sit inside the day's [L,H] range
  - graded distance to the (nominal 10%) limit-up price at open/close/high
  - open-gap / close-return / close-vs-open / range / amount distributions
  - near-limit (within 0.5/1/2/3%) shares, touched-limit-but-opened share
  - year/segment stability of unbuyable shares
Populations: candidate-entry opportunities (gate open, before LU exclusion,
same 5788 as 243), kept after sealed exclusion, seed-0 actual entries,
all-seed actual entries (30 seeds, dependent repeats), and all eligible
traded stock-days as context control. Baseline 62 engine rerun for P2 table
(same code path as 243/236). No parameter search; thresholds fixed ex ante.
Limit price approximated as prev_close*1.10 in adjusted scale (tick rounding
ignored; 9.5% threshold retained for sealed/one-word/open-LU flags as in 243).
"""
import os, json, math, datetime as dt, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from collections import Counter

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); amt = bs["amt"].astype(float); close_bs = bs["close_bs"].astype(float)
T, N = C.shape
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]}")
print(f"prefix counter: {dict(Counter(s[:5] for s in syms))}")
for f in ["data/cache_full5_v2.npz", "bs_aligned_v2.npz"]:
    print(f"dep {f}: exists={os.path.exists(os.path.join(W, f))}")

main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
Of = np.where(np.isfinite(O), O, Cf)
sealed = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
oneword_lu = traded & np.isfinite(H) & np.isfinite(L) & (R >= 0.095) & (H <= L*1.001)
open_ret = np.zeros_like(C); open_ret[1:] = Of[1:]/Cf[:-1]-1
open_lu = traded & np.isfinite(O) & (open_ret >= 0.095)
with np.errstate(invalid="ignore", divide="ignore"):
    vwap = np.where(traded & (amt > 0) & (close_bs > 0), amt/(np.nan_to_num(V)*100.0)*(Cf/close_bs), np.nan)

def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig62 = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0) \
         & main & (Cf >= 3) & (~ISST)

def pct_rank(x, elig):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
mask62 = elig62 & (pct_rank(r20, elig62) > 0.6) & (pct_rank(amt20, elig62) <= 0.2) & (pct_rank(off60, elig62) <= 0.2)

P = np.cumprod(1+Rc, axis=0)
m_ew = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m_ew[t]].mean() if m_ew[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW entry {days[s0]}..{days[e0]} gate_days={int(above[s0:e0].sum())}/{e0-s0}")

# ---------- populations ----------
opp = np.zeros((T, N), bool)
for t in range(s0, e0):
    if above[t]: opp[t] = mask62[t-1] & traded[t] & elig62[t]
kept = opp & ~sealed
control = elig62.copy(); control[:s0] = False; control[e0:] = False
print(f"FUNNEL opp(before LU excl)={int(opp.sum())} kept(after sealed excl)={int(kept.sum())} "
      f"control_elig_traded={int(control.sum())}")

# ---------- baseline engine (P2 + actual entries) ----------
cands = {t: [(int(i), 1.0) for i in np.where(kept[t])[0]] for t in range(s0, e0) if kept[t].any()}
def run62(cands, costs=(0.0025, 0.005, 0.01), start=s0, end=e0, nsim=30, curve=False, K=8, Hd=10):
    nc = len(costs); fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves = []; entries = []  # per seed list of (t,i)
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; entP = [1.0]*K; exd = [0]*K
        eq = np.zeros((end-start+1, nc)); ntl = 0; ent = []
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    r = P[t, i]/entP[j]-1; cap[j] *= (1+r-np.array(costs)); hold[j] = -1; ntl += 1
            if t < end and t in cands:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = {h for h in hold if h >= 0}
                    cl = [(i, ratio) for i, ratio in cands[t] if i not in held]
                    pick = [cl[x] for x in rng.choice(len(cl), len(free), replace=False)] if len(cl) > len(free) else cl
                    for j, (i, ratio) in zip(free, pick):
                        hold[j] = i; entP[j] = P[t, i]*ratio; exd[j] = t+Hd; ent.append((t, i))
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/entP[j]
            eq[t-start] = v.sum(0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0); ntr[k] = ntl
        entries.append(ent)
        if curve: curves.append(eq)
    out = dict(fin=fin, mdd=mdd, ntr=ntr, entries=entries)
    if curve: out["curves"] = np.array(curves)
    return out

def summ62(o, ci):
    f = o["fin"][:, ci]
    return dict(med=round(float(np.median(f)), 3), p10=round(float(np.percentile(f, 10)), 3),
                p90=round(float(np.percentile(f, 90)), 3),
                mdd_med=round(float(np.median(o["mdd"][:, ci])), 3), ntr=int(np.median(o["ntr"])))

base = run62(cands, curve=True)
for ci, c in enumerate((0.0025, 0.005, 0.01)):
    print(f"BASE62 cost{c}: {summ62(base, ci)}")
seg_end = max(i for i, x in enumerate(days) if x <= "2023-12-29"); seg_start = days.index("2024-01-02")
print(f"BASE62 seg2021_23_0.5: {summ62(run62(cands, start=s0, end=seg_end), 1)}")
print(f"BASE62 seg2024_26_0.5: {summ62(run62(cands, start=seg_start, end=e0), 1)}")
cur = base["curves"][:, :, 1]; dts = days[s0:e0+1]; yr = {}
for y in range(2021, 2027):
    idx = [i for i, x in enumerate(dts) if x[:4] == str(y)]
    i0, i1 = max(idx[0]-1, 0), idx[-1]
    rr = cur[:, i1]/cur[:, i0]-1 if y > 2021 else cur[:, i1]-1
    yr[y] = (round(float(np.median(rr)), 3), round(float(np.percentile(rr, 10)), 3))
print(f"BASE62 yearly_0.5% med/p10: {yr}")
lr = np.diff(np.log(np.median(cur, axis=0))); br = mret[s0+1:e0+1]; wk = {}
for i, dd in enumerate(dts[1:]):
    key = dt.date.fromisoformat(dd).isocalendar()[:2]
    wk.setdefault(key, [0.0, 0.0]); wk[key][0] += lr[i]; wk[key][1] += br[i]
a = np.array([wk[k][0] for k in sorted(wk)]); b = np.array([wk[k][1] for k in sorted(wk)])
tt, pp = stats.ttest_rel(a, b)
print(f"BASE62 weekly t vs mainEQW: n_weeks={len(a)} mean_wk_excess={np.mean(a-b):.4f} t={tt:.2f} p={pp:.4f}")
bench = float(lvl[e0]/lvl[s0]); bpk = np.maximum.accumulate(lvl[s0:e0+1])
print(f"BENCH mainEQW lvl[e]/lvl[s]={bench:.3f} mdd={float((lvl[s0:e0+1]/bpk-1).min()):.3f}")
rand_cands = {}
for t in range(s0, e0):
    if above[t]:
        idx = np.where(elig62[t-1] & elig62[t] & ~sealed[t])[0]
        if len(idx): rand_cands[t] = [(int(i), 1.0) for i in idx]
o_rc = run62(rand_cands)
print(f"BASE62_RANDOM gated: {{ {', '.join(f'cost{c}: {summ62(o_rc, ci)}' for ci, c in enumerate((0.0025,0.005,0.01)))} }}")
print(f"BASE62_SELECTION 0.5% med diff vs random: {summ62(base,1)['med']-summ62(o_rc,1)['med']:.3f}")
cum = 1.0; parts = {}
for y in range(2023, 2027):
    ys = days.index(next(x for x in days if x >= f"{y}-01-01"))
    ye = max(i for i, x in enumerate(days) if x <= (f"{y}-12-31" if y < 2026 else "2026-11-30"))
    sy = summ62(run62(cands, start=ys, end=ye), 1); parts[y] = sy; cum *= sy["med"]
print(f"BASE62_ROLLING fixed-param yearly standalone 0.5%: {parts} cum_product_of_medians={cum:.3f}")
seed0_pairs = base["entries"][0]
allseed_pairs = [p for ent in base["entries"] for p in ent]
print(f"ENTRIES seed0 n={len(seed0_pairs)} allseed n={len(allseed_pairs)} per-seed median={int(np.median([len(e) for e in base['entries']]))}")

# ---------- distribution machinery ----------
prevC = np.vstack([Cf[:1], Cf[:-1]])
with np.errstate(invalid="ignore", divide="ignore"):
    rng_hl = H - L
    open_pos = np.where(rng_hl > 0, (O-L)/rng_hl, np.nan)
    close_pos = np.where(rng_hl > 0, (C-L)/rng_hl, np.nan)
    range_pct = rng_hl/prevC
    close_open = C/O-1
    dist_open = 1.10/(1+open_ret)-1          # room from open to nominal limit
    dist_close = 1.10/(1+R)-1                # room from close to nominal limit
    high_ret = H/prevC-1
    dist_high = 1.10/(1+high_ret)-1
    low_open = L/O-1; high_open = H/O-1
    vwap_close = vwap/Cf
touched = traded & np.isfinite(H) & (high_ret >= 0.095)

def extract(mask=None, pairs=None):
    if pairs is not None:
        ts = np.array([p[0] for p in pairs]); ii = np.array([p[1] for p in pairs])
        g = lambda M: M[ts, ii]
    else:
        g = lambda M: M[mask]
    return dict(open_ret=g(open_ret), R=g(R), close_open=g(close_open),
                open_pos=g(open_pos), close_pos=g(close_pos), range_pct=g(range_pct),
                dist_open=g(dist_open), dist_close=g(dist_close), dist_high=g(dist_high),
                high_ret=g(high_ret), low_open=g(low_open), high_open=g(high_open),
                amt=g(amt), vwap_close=g(vwap_close),
                sealed=g(sealed), oneword=g(oneword_lu), open_lu=g(open_lu), touched=g(touched))

POPS = [("opp5788", extract(mask=opp)), ("kept5654", extract(mask=kept)),
        ("seed0_entries", extract(pairs=seed0_pairs)), ("allseed_entries", extract(pairs=allseed_pairs)),
        ("control_elig", extract(mask=control))]

def pcts(v):
    v = v[np.isfinite(v)]
    q = np.percentile(v, [1,5,10,25,50,75,90,95,99])
    return f"n={len(v)} mean={v.mean():.4f} p1={q[0]:.4f} p5={q[1]:.4f} p10={q[2]:.4f} p25={q[3]:.4f} " \
           f"p50={q[4]:.4f} p75={q[5]:.4f} p90={q[6]:.4f} p95={q[7]:.4f} p99={q[8]:.4f}"

for name, x in POPS:
    print(f"POP {name} n={len(x['R'])}")
    for k in ["open_ret","R","close_open","open_pos","close_pos","range_pct",
              "dist_open","dist_close","low_open","high_open","vwap_close"]:
        print(f"DIST {name} {k}: {pcts(x[k])}")
    av = x["amt"][np.isfinite(x["amt"])]
    q = np.percentile(av/1e6, [10,25,50,75,90])
    print(f"DIST {name} amt_million_yuan: n={len(av)} mean={av.mean()/1e6:.2f} p10={q[0]:.2f} p25={q[1]:.2f} "
          f"p50={q[2]:.2f} p75={q[3]:.2f} p90={q[4]:.2f} share<5m={float((av<5e6).mean()):.4%} "
          f"share<10m={float((av<10e6).mean()):.4%} share<20m={float((av<20e6).mean()):.4%}")

# graded unbuyable / near-limit shares
for name, x in POPS:
    n = len(x["R"])
    def sh(cond): return f"{int(cond.sum())}/{n}={float(cond.mean()):.4%}"
    print(f"UNBUY {name}: sealed={sh(x['sealed'])} oneword={sh(x['oneword'])} open_lu={sh(x['open_lu'])} "
          f"touched_limit_high={sh(x['touched'])} touched_not_sealed={sh(x['touched'] & ~x['sealed'])} "
          f"open_lu_not_sealed={sh(x['open_lu'] & ~x['sealed'])} sealed_not_oneword={sh(x['sealed'] & ~x['oneword'])}")
    print(f"NEARLIMIT {name} dist_close<=0.5%:{sh(x['dist_close']<=0.005)} <=1%:{sh(x['dist_close']<=0.01)} "
          f"<=2%:{sh(x['dist_close']<=0.02)} <=3%:{sh(x['dist_close']<=0.03)} <=5%:{sh(x['dist_close']<=0.05)} "
          f"| dist_open<=1%:{sh(x['dist_open']<=0.01)} <=2%:{sh(x['dist_open']<=0.02)} <=3%:{sh(x['dist_open']<=0.03)} "
          f"<=5%:{sh(x['dist_open']<=0.05)}")
    cp = x["close_pos"]; op = x["open_pos"]
    fin_cp = np.isfinite(cp); fin_op = np.isfinite(op)
    print(f"POS {name}: close_pos>=0.9 {int((cp>=0.9).sum())}/{int(fin_cp.sum())}={float((cp[fin_cp]>=0.9).mean()):.4%} "
          f"close_pos<=0.1 {float((cp[fin_cp]<=0.1).mean()):.4%} open_pos>=0.9 {float((op[fin_op]>=0.9).mean()):.4%} "
          f"open_pos<=0.1 {float((op[fin_op]<=0.1).mean()):.4%} H==L {int((~fin_cp).sum())}/{n}={float((~fin_cp).mean()):.4%}")
    co = x["close_open"]
    print(f"CHASE {name}: close>open {float((co>0).mean()):.4%} close/open-1>=3% {float((co>=0.03).mean()):.4%} "
          f">=5% {float((co>=0.05).mean()):.4%} <=-3% {float((co<=-0.03).mean()):.4%} <=-5% {float((co<=-0.05).mean()):.4%}")

# bins (opp + kept + control)
EDGES = [-1,-0.095,-0.05,-0.03,-0.01,0,0.01,0.03,0.05,0.095,1]
LABELS = ["<=-9.5%","-9.5~-5%","-5~-3%","-3~-1%","-1~0%","0~1%","1~3%","3~5%","5~9.5%",">=9.5%"]
for name, x in POPS:
    if name == "allseed_entries": continue
    for k in ["open_ret","R"]:
        cnt, _ = np.histogram(x[k][np.isfinite(x[k])], bins=EDGES)
        print(f"BINS {name} {k}: " + " ".join(f"{lab}={c}({c/cnt.sum():.2%})" for lab, c in zip(LABELS, cnt)))

# conditional: sealed / open_lu subsets of opp
opp_ts, opp_ii = np.where(opp)
for lab, flag in [("opp_sealed", sealed), ("opp_open_lu", open_lu), ("opp_touched_not_sealed", touched & ~sealed)]:
    m = opp & flag
    x = extract(mask=m)
    print(f"COND {lab} n={int(m.sum())} open_ret_p50={np.nanmedian(x['open_ret']):.4f} "
          f"range_pct_p50={np.nanmedian(x['range_pct']):.4f} open_pos_p50={np.nanmedian(x['open_pos']):.4f} "
          f"amt_p50_million={np.nanmedian(x['amt'])/1e6:.2f} close_open_p50={np.nanmedian(x['close_open']):.4f}")

# year / segment stability (opp)
opp_year = np.array([int(days[t][:4]) for t in opp_ts])
xo = POPS[0][1]
for lab, sel in [(str(y), opp_year == y) for y in range(2021, 2027)] + \
                [("2021-23", opp_year <= 2023), ("2024-26", opp_year >= 2024)]:
    n = int(sel.sum())
    print(f"YEAR opp {lab}: n={n} sealed={float(xo['sealed'][sel].mean()):.4%} oneword={float(xo['oneword'][sel].mean()):.4%} "
          f"open_lu={float(xo['open_lu'][sel].mean()):.4%} touched={float(xo['touched'][sel].mean()):.4%} "
          f"dist_close<=1%={float((xo['dist_close'][sel]<=0.01).mean()):.4%} "
          f"open_ret_p50={np.median(xo['open_ret'][sel]):.4f} R_p50={np.median(xo['R'][sel]):.4f} "
          f"close_pos_p50={np.nanmedian(xo['close_pos'][sel]):.4f} amt_p50_million={np.median(xo['amt'][sel])/1e6:.2f}")

print("TRIALS: 0 new strategy variants / 0 parameter search; descriptive distributions on fixed populations "
      "+ baseline62 rerun (30 seeds x 3 costs) for P2; thresholds fixed ex ante")
print("DONE 266")
