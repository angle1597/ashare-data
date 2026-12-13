#!/usr/bin/env python3
"""1625: 62 three-fix stack: gate lag (1620) + raw price/real amt (1621)
+ next-day substitute (1623 NEXT). Full-fixed terminal/segments/weekly-t.

Protocol note (material): 1620/1621 use sequential RNG rng=default_rng(k)
+ rng.choice on sealed-pre-filtered candidates (anchors orig 2.5349,
lag 1.9272 @0.5%). 1623 uses per-(k,t) shuffle incl. sealed candidates
(anchors SUB 2.6128, NEXT 2.3760). The NEXT mechanism is defined in the
1623 engine, so the stack chain runs in that engine (same-protocol paired
diffs), and the 1620 canonical engine is rerun verbatim for the requested
paired diff vs 2.5349/1.9272 (labelled cross-protocol for full).

Chain (1623 engine, seeds 0-29, costs 0.25/0.5/1% roundtrip):
  origSUB    : qfq levels, gate above[t],   same-day substitute (1623 A)
  origNEXT   : qfq levels, gate above[t],   next-day substitute (1623 C, anchor)
  lagSUB     : qfq levels, gate above[t-1], same-day substitute
  lagbothSUB : raw close_bs>=3 + real amt/100 amt20, gate above[t-1], SUB
  full       : raw/real levels, gate above[t-1], NEXT  <- main
  randfull   : mask=elig_both, gate above[t-1], NEXT (同期随机对照)
Canonical (1620 engine): canon_orig (above[t]), canon_lag (above[t-1]),
both qfq levels + SUB-equivalent pre-filter; anchors 2.5349/1.9272.
Trials: 8 configs x 3 costs, no parameter search. Frozen otherwise:
main-board 3446, daily real isST excl, hist>=120, no |r|>25% in 61d,
mask r20 pct>0.6 & amt20 pct<=0.2 & off60 pct<=0.2 within own elig at t-1,
signal t-1, buy t close, 8 slots, hold 10d close sell, LD/halt defer.
elig[t] entry recheck retained (not one of the three fixes; residual).
NEXT: sealed pick reserves slot, same substitute A would take (next
non-sealed in day shuffle) bought at first buyable close >t, hold 10d
from actual entry, no mask/gate/elig recheck (1623 caliber)."""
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
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
amt_qfq = rsum(np.where(traded, Cf*np.nan_to_num(V), 0.0), 20)/20
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS/100.0, 0.0), 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
base = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & main & (~ISST)
def build(price_ok, amt20):
    elig = base & price_ok & (amt20 > 0)
    def pct(x):
        Pp = np.full_like(x, np.nan)
        for t in range(T):
            idx = np.where(elig[t])[0]
            if len(idx) < 300: continue
            o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
        return Pp
    mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
    return elig, mask
elig_o, mask_o = build(Cf >= 3, amt_qfq)
elig_b, mask_b = build(np.isfinite(RAW) & (RAW >= 3), amt_raw)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
dts = days[s0:e0+1]; COSTS = (0.0025, 0.005, 0.01)
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} window={days[s0]}..{days[e0]} ndays={e0-s0+1}")
print(f"POOL elig_orig={int(elig_o[s0:e0].sum())} elig_both={int(elig_b[s0:e0].sum())} "
      f"mask_orig={int(mask_o[s0:e0].sum())} mask_both={int(mask_b[s0:e0].sum())} "
      f"mask_jaccard={int((mask_o&mask_b)[s0:e0].sum())/int((mask_o|mask_b)[s0:e0].sum()):.4f}")

# ---------- 1623 engine (per-(k,t) shuffle), generalized ----------
def cand_lists(mask_, elig_, gate_lag):
    cands = [None]*T
    for t in range(s0, e0):
        if not above[t-gate_lag]: continue
        idx = np.where(mask_[t-1] & traded[t] & elig_[t])[0]
        if len(idx): cands[t] = idx
    return cands

def cold_run(cands_, mode, K=8, Hd=10, nsim=30):
    """mode SUB (same-day substitute) / NEXT (next-day substitute), 1623 verbatim logic."""
    nc = len(COSTS); curves = []; stats_l = []
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        pend = [-1]*K
        eq = np.zeros((e0-s0+1, nc))
        ntr = att = blk = sub = nosub = never = 0; lags = []
        for t in range(s0, e0+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(COSTS))
                    hold[j] = -1; ntr += 1
            if mode == "NEXT" and t < e0:
                for j in range(K):
                    i = pend[j]
                    if i >= 0 and traded[t, i] and not luS[t, i]:
                        hold[j] = i; ent[j] = t; exd[j] = t+Hd; pend[j] = -1
            if t < e0 and cands_[t] is not None:
                free = [j for j in range(K) if hold[j] < 0 and pend[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0) | set(p for p in pend if p >= 0)
                    cl = [int(i) for i in cands_[t] if int(i) not in held]
                    if mode == "SUB": cl = [i for i in cl if not luS[t, i]]
                    rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                    picks = list(zip(free, cl))
                    rest = [i for i in cl[len(picks):] if not luS[t, i]]
                    for j, i in picks:
                        att += 1
                        if luS[t, i]:
                            blk += 1
                            if mode == "NEXT":
                                if rest:
                                    s = rest.pop(0); pend[j] = s; sub += 1
                                    x = t+1
                                    while x < e0 and not (traded[x, s] and not luS[x, s]): x += 1
                                    if x < e0: lags.append(x-t)
                                    else: never += 1
                                else:
                                    nosub += 1
                        else:
                            hold[j] = i; ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-s0] = v.sum(0)
        curves.append(eq)
        stats_l.append(dict(ntr=ntr, att=att, blk=blk, sub=sub, nosub=nosub, never=never, lags=lags))
    return dict(curves=np.array(curves), st=stats_l)

# ---------- 1620 canonical engine (sequential RNG), verbatim ----------
def canon_run(gate_lag, K=8, Hd=10, nsim=30):
    cands = [None]*T
    for t in range(s0, e0):
        if not above[t-gate_lag]: continue
        idx = np.where(mask_o[t-1] & traded[t] & elig_o[t] & ~luS[t])[0]
        if len(idx): cands[t] = idx
    nc = len(COSTS); curves = []; ntr = np.zeros(nsim)
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e0-s0+1, nc)); ntl = 0
        for t in range(s0, e0+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(COSTS)); hold[j] = -1; ntl += 1
            if t < e0 and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-s0] = v.sum(0)
        curves.append(eq); ntr[k] = ntl
    return dict(curves=np.array(curves), ntr=ntr)

CONFIGS = [
    ("origSUB",    mask_o, elig_o, 0, "SUB"),
    ("origNEXT",   mask_o, elig_o, 0, "NEXT"),
    ("lagSUB",     mask_o, elig_o, 1, "SUB"),
    ("lagbothSUB", mask_b, elig_b, 1, "SUB"),
    ("full",       mask_b, elig_b, 1, "NEXT"),
    ("randfull",   elig_b, elig_b, 1, "NEXT"),
]
res = {}
for name, mk, el, gl, mode in CONFIGS:
    cands = cand_lists(mk, el, gl)
    tot = sum(len(c) for c in cands[s0:e0] if c is not None)
    nseal = sum(int(luS[t, c].sum()) for t, c in enumerate(cands) if c is not None)
    gdays = sum(1 for c in cands[s0:e0] if c is not None)
    res[name] = cold_run(cands, mode)
    stl = res[name]["st"]; lags = [l for x in stl for l in x["lags"]]
    print(f"CAND {name} cand_stockdays={tot} gate_days_with_cand={gdays} sealed={nseal} ({nseal/max(tot,1):.6f}) "
          f"att_med={np.median([x['att'] for x in stl]):.0f} blk_med={np.median([x['blk'] for x in stl]):.0f} "
          f"trades_med={np.median([x['ntr'] for x in stl]):.0f} trades_range={min(x['ntr'] for x in stl)}-{max(x['ntr'] for x in stl)} "
          f"sub_med={np.median([x['sub'] for x in stl]):.0f} nosub_med={np.median([x['nosub'] for x in stl]):.0f} "
          f"sub_lag_med={np.median(lags) if lags else float('nan'):.1f} lag_max={max(lags) if lags else 0} "
          f"never_med={np.median([x['never'] for x in stl]):.0f}")
res["canon_orig"] = canon_run(0); res["canon_lag"] = canon_run(1)
for name in ("canon_orig", "canon_lag"):
    print(f"CAND {name} trades_med={int(np.median(res[name]['ntr']))} range={int(res[name]['ntr'].min())}-{int(res[name]['ntr'].max())}")

def st(curves):
    fin = curves[:, -1]; pk = np.maximum.accumulate(curves, 1); mdd = (curves/pk-1).min(1)
    return (f"med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} "
            f"mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f}")
ORDER = ["canon_orig", "canon_lag", "origSUB", "origNEXT", "lagSUB", "lagbothSUB", "full", "randfull"]
for ci, cost in enumerate(COSTS):
    for name in ORDER:
        print(f"COST {cost}: {name} {st(res[name]['curves'][:,:,ci])}")

PAIRS = [("full", "canon_orig"), ("full", "canon_lag"), ("full", "origSUB"),
         ("full", "lagSUB"), ("full", "lagbothSUB"), ("lagSUB", "origSUB"),
         ("lagbothSUB", "lagSUB"), ("origNEXT", "origSUB")]
for ci, cost in enumerate(COSTS):
    for a, b in PAIRS:
        fa, fb = res[a]["curves"][:, -1, ci], res[b]["curves"][:, -1, ci]
        dd = fa - fb
        print(f"PAIRED cost{cost} {a}-{b} med={np.median(dd):+.4f} p10={np.percentile(dd,10):+.4f} "
              f"p90={np.percentile(dd,90):+.4f} ratio_med={np.median(fa/fb):.4f} "
              f"logdiff_med={np.median(np.log(fa/fb)):+.4f} wins={int((dd>0).sum())}/30 "
              f"sign_p={stats.binomtest(int((dd>0).sum()),30,0.5).pvalue:.4f}")

def seg(cur, y0, y1):
    idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
    base_ = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
    return cur[:, idx[-1]]/base_
for name in ORDER:
    c = res[name]["curves"][:, :, 1]
    print(f"SEG {name} 2021-23 med={np.median(seg(c,2021,2023)):.4f} p10={np.percentile(seg(c,2021,2023),10):.4f} "
          f"2024-26 med={np.median(seg(c,2024,2026)):.4f} p10={np.percentile(seg(c,2024,2026),10):.4f}")
    print(f"YEAR {name} " + " ".join(f"{y}={np.median(seg(c,y,y)):.4f}" for y in range(2021, 2027)))
    pr = np.ones(30)
    for y in range(2023, 2027): pr *= seg(c, y, y)
    print(f"ROLL pseudoOOS {name} 2023-26 med={np.median(pr):.4f} p10={np.percentile(pr,10):.4f} p90={np.percentile(pr,90):.4f}")
for a, b in PAIRS:
    ca, cb = res[a]["curves"][:, :, 1], res[b]["curves"][:, :, 1]
    for y0, y1, lab in [(2021,2023,"2021-23"), (2024,2026,"2024-26")]:
        dd = seg(ca,y0,y1)-seg(cb,y0,y1)
        print(f"SEGDIFF {lab} {a}-{b} med={np.median(dd):+.4f} wins={int((dd>0).sum())}/30")

wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
groups = list(wk.groupby(wk).indices.values())
def weekly(curves):
    return np.array([[curves[k][idx[-1]]/(curves[k][idx[0]-1] if idx[0] > 0 else 1.0)-1
                      for idx in groups] for k in range(len(curves))])
print(f"EQW terminal={np.prod(1+mret[s0:e0+1]):.4f} nweeks={len(groups)}")
we = weekly(np.array([np.cumprod(1+mret[s0:e0+1])]))[0]
wres = {}
for name in ORDER:
    w = weekly(res[name]["curves"][:, :, 1]); wres[name] = w
    t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(30)]
    te = [stats.ttest_rel(w[k], we).statistic for k in range(30)]
    print(f"WEEKT {name} vs0 t_med={np.median(t0):.3f} p10={np.percentile(t0,10):.3f} p90={np.percentile(t0,90):.3f} | "
          f"vsEQW t_med={np.median(te):.3f} p10={np.percentile(te,10):.3f} p90={np.percentile(te,90):.3f} "
          f"wk_mean_med={np.median(w.mean(1)):.5f}")
for a, b in PAIRS + [("full", "randfull")]:
    ts = [stats.ttest_rel(wres[a][k], wres[b][k]).statistic for k in range(30)]
    print(f"WEEKT {a}-vs-{b} paired t_med={np.median(ts):.3f} p10={np.percentile(ts,10):.3f} "
          f"p90={np.percentile(ts,90):.3f} wk_diff_mean_med={np.median((wres[a]-wres[b]).mean(1)):+.6f}")
print("ANCHOR canon_orig med0.005=2.5349 canon_lag=1.9272 origSUB=2.6128 origNEXT=2.3760 (must match above)")
print("DONE")
