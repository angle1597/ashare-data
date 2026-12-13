#!/usr/bin/env python3
"""1623: 62 sealed-limit substitute same-day-information correction.
Isolates substitute mechanism after sealed-LU exclusion. Frozen 62 leg copied
from 1596/1605 run.py, data cache_full5_v2.npz + bs_aligned_v2.npz (real
isST). Window entries 2021-01-04..2026-11-30, seeds 0-29, paired RNG
(per seed,day deterministic shuffle of candidate list, as 1605).
Sealed LU luS: traded & R>=9.5% & close>=high*0.999 (frozen exclusion).
Three calibers (+1 anchor reference, no parameter search, trials=5 configs
incl. random control):
 A SUB   frozen: sealed excluded before picking, substitute bought same
         day t close (uses t-close sealed outcome to swap, then fills at
         that same close -- the same-day-information caliber).
 B NOSUB no substitute: sealed pick leaves slot locked empty for the
         would-be 10d holding window (unlock t+10), no trade/cost.
 C NEXT  next-day substitute: sealed pick reserves slot; the SAME
         substitute A would take (next non-sealed in that day's shuffle)
         is bought at close of first day >t where traded & not sealed
         (selection known at t close, execution delayed >=1d; mask/gate/
         elig not rechecked), hold 10d from actual entry. No substitute
         left in list -> slot empty that day, fresh next day (counted).
 D ABAN  anchor only = 1605 abandon (empty that day, fresh candidates
         next day); must reproduce 1605 ABAN/SUB terminals exactly.
A-C = same-day execution/information contribution (same substitute stock,
1+ day delay). C-B = value of delayed fill. A-B = total substitute value.
Costs roundtrip 0.25/0.5/1%. 62: signal t-1, gate above[t], buy t close,
hold 10d close sell (LD/halt defer), 8 slots."""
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
ISST = bs["isST"].astype(bool); T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
ohlc_ok = np.isfinite(O) & np.isfinite(H) & np.isfinite(L) & np.isfinite(C)
spread = np.where(ohlc_ok, (np.nanmax(np.stack([O, H, L, C]), 0) -
                            np.nanmin(np.stack([O, H, L, C]), 0)) / np.where(C > 0, C, np.nan), np.nan)
yizi = traded & ohlc_ok & (R >= 0.095) & (spread <= 0.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) \
       & (amt20 > 0) & main & (Cf >= 3) & (~ISST)
def pct(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
dts = days[s0:e0+1]; COSTS = (0.0025, 0.005, 0.01)
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} window {days[s0]}..{days[e0]} ndays={e0-s0+1}")
print(f"YIZI panel stock-days={int(yizi[s0:e0+1].sum())} sealed stock-days={int(luS[s0:e0+1].sum())} "
      f"yizi_subset_sealed={bool((yizi <= luS).all())}")

# ---------- 62 cold candidates (before sealed exclusion) ----------
def cand_lists(mask_):
    cands = [None]*T
    for t in range(s0, e0):
        if not above[t]: continue
        idx = np.where(mask_[t-1] & traded[t] & elig[t])[0]
        if len(idx): cands[t] = idx
    return cands
cands = cand_lists(mask)
tot = sum(len(c) for c in cands[s0:e0] if c is not None)
nseal = sum(int(luS[t, c].sum()) for t, c in enumerate(cands) if c is not None)
nyizi = sum(int(yizi[t, c].sum()) for t, c in enumerate(cands) if c is not None)
gate_days = sum(1 for c in cands[s0:e0] if c is not None)
print(f"COLD cand stock-days={tot} gate_days_with_cand={gate_days} sealed={nseal} ({nseal/tot:.6f}) "
      f"yizi={nyizi} ({nyizi/tot:.6f}) sealed_non_yizi={nseal-nyizi}")
for y in range(2021, 2027):
    tt = [t for t in range(s0, e0) if int(days[t][:4]) == y and cands[t] is not None]
    a = sum(len(cands[t]) for t in tt); b = sum(int(luS[t, cands[t]].sum()) for t in tt)
    g = sum(int(yizi[t, cands[t]].sum()) for t in tt)
    print(f"COLDYEAR {y} cand={a} sealed={b} ({b/a:.6f}) yizi={g} ({g/a:.6f})")

def cold_run(cands_, mode, K=8, Hd=10, nsim=30):
    """mode in SUB(A)/NOSUB(B)/NEXT(C)/ABAN(D anchor); paired shuffle."""
    nc = len(COSTS); curves = []; stats_l = []
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        pend = [-1]*K      # NEXT: substitute stock waiting for buyable day
        lock = [-1]*K      # NOSUB: unlock day of empty slot
        eq = np.zeros((e0-s0+1, nc))
        ntr = att = blk = blky = sub = nosub = sub_lag1_sealed = never = 0
        lags = []
        for t in range(s0, e0+1):
            for j in range(K):
                if lock[j] >= 0 and t >= lock[j]: lock[j] = -1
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
                free = [j for j in range(K)
                        if hold[j] < 0 and pend[j] < 0 and lock[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0) | set(p for p in pend if p >= 0)
                    cl = [int(i) for i in cands_[t] if int(i) not in held]
                    if mode == "SUB": cl = [i for i in cl if not luS[t, i]]
                    rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                    picks = list(zip(free, cl))
                    # NEXT substitute queue: remaining non-sealed in shuffle
                    rest = [i for i in cl[len(picks):] if not luS[t, i]]
                    for j, i in picks:
                        att += 1
                        if luS[t, i]:
                            blk += 1; blky += int(yizi[t, i])
                            if mode == "NOSUB":
                                lock[j] = t+Hd
                            elif mode == "NEXT":
                                if rest:
                                    s = rest.pop(0); pend[j] = s; sub += 1
                                    if t+1 < e0 and luS[t+1, s]:
                                        sub_lag1_sealed += 1
                                    x = t+1
                                    while x < e0 and not (traded[x, s]
                                                          and not luS[x, s]):
                                        x += 1
                                    if x < e0: lags.append(x-t)
                                    else: never += 1
                                else:
                                    nosub += 1  # empty today, fresh tomorrow
                            # ABAN: empty today, fresh tomorrow
                        else:
                            hold[j] = i; ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0:
                    v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-s0] = v.sum(0)
        curves.append(eq)
        stats_l.append(dict(ntr=ntr, att=att, blk=blk, blky=blky, sub=sub,
                            nosub=nosub, s1s=sub_lag1_sealed, never=never,
                            lags=lags))
    return dict(curves=np.array(curves), st=stats_l)

MODES = ("SUB", "NOSUB", "NEXT", "ABAN")
res = {mode: cold_run(cands, mode) for mode in MODES}
for mode in MODES:
    stl = res[mode]["st"]
    att = np.array([x["att"] for x in stl], float)
    blk = np.array([x["blk"] for x in stl], float)
    lags = [l for x in stl for l in x["lags"]]
    print(f"COLD {mode} attempted_med={np.median(att):.0f} "
          f"blocked_sealed_med={np.median(blk):.0f} "
          f"blocked_share_med={np.median(blk/np.maximum(att,1)):.6f} "
          f"blocked_yizi_med={np.median([x['blky'] for x in stl]):.0f} "
          f"trades_med={np.median([x['ntr'] for x in stl]):.0f} "
          f"sub_assigned_med={np.median([x['sub'] for x in stl]):.0f} "
          f"no_sub_left_med={np.median([x['nosub'] for x in stl]):.0f} "
          f"sub_sealed_nextday_med={np.median([x['s1s'] for x in stl]):.0f} "
          f"sub_lag_med={np.median(lags) if lags else float('nan'):.1f} "
          f"lag_max={max(lags) if lags else 0} lag_n={len(lags)} "
          f"never_med={np.median([x['never'] for x in stl]):.0f}")

def st(curves):
    fin = curves[:, -1]; pk = np.maximum.accumulate(curves, 1)
    mdd = (curves/pk-1).min(1)
    return (f"med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} "
            f"p90={np.percentile(fin,90):.4f} mdd_med={np.median(mdd):.4f} "
            f"mdd_worst={mdd.min():.4f}")
PAIRS = (("SUB", "NEXT"), ("NEXT", "NOSUB"), ("SUB", "NOSUB"),
         ("SUB", "ABAN"), ("NEXT", "ABAN"))
for ci, cost in enumerate(COSTS):
    for mode in MODES:
        print(f"cost{cost}: cold_{mode} {st(res[mode]['curves'][:,:,ci])}")
    for a, b in PAIRS:
        dd = (res[a]["curves"][:, -1, ci] - res[b]["curves"][:, -1, ci])
        print(f"cost{cost}: DIFF {a}-{b} med={np.median(dd):+.4f} "
              f"p10={np.percentile(dd,10):+.4f} p90={np.percentile(dd,90):+.4f} "
              f"frac_pos={np.mean(dd>0):.3f}")
    # log-ratio decomposition check A-B = (A-C)+(C-B) in logs, per seed
    la = np.log(res["SUB"]["curves"][:, -1, ci])
    lb = np.log(res["NOSUB"]["curves"][:, -1, ci])
    lc = np.log(res["NEXT"]["curves"][:, -1, ci])
    print(f"cost{cost}: LOGDIFF A-C med={np.median(la-lc):+.4f} "
          f"C-B med={np.median(lc-lb):+.4f} A-B med={np.median(la-lb):+.4f} "
          f"A-C_share_of_A-B_med={np.median((la-lc)/np.where(np.abs(la-lb)>1e-9,la-lb,np.nan)):.3f}")

def seg(cur, y0, y1):
    idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
    base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
    return cur[:, idx[-1]]/base
for mode in MODES:
    cur = res[mode]["curves"][:, :, 1]
    print(f"SEG cold_{mode} cost0.005 2021-23 med={np.median(seg(cur,2021,2023)):.4f} "
          f"2024-26 med={np.median(seg(cur,2024,2026)):.4f}")
    print("YEAR cold_%s cost0.005 " % mode +
          " ".join(f"{y}={np.median(seg(cur,y,y)):.4f}" for y in range(2021, 2027)))
for mode in MODES:
    cur = res[mode]["curves"][:, :, 1]; pr = np.ones(30)
    for y in range(2023, 2027): pr *= seg(cur, y, y)
    print(f"ROLL pseudoOOS cold_{mode} 2023-26 yearly-fixed med={np.median(pr):.4f} "
          f"p10={np.percentile(pr,10):.4f} p90={np.percentile(pr,90):.4f}")

wk = (pd.Series(dts).str[:4] + "-" +
      pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2))
groups = wk.groupby(wk).indices
def weekly(curves):
    return np.array([[curves[k][idx[-1]]/(curves[k][idx[0]-1] if idx[0] > 0 else 1.0)-1
                      for idx in groups.values()] for k in range(len(curves))])
print(f"EQW terminal={np.prod(1+mret[s0:e0+1]):.4f} nweeks={len(groups)}")
we = weekly(np.array([np.cumprod(1+mret[s0:e0+1])]))[0]
wres = {}
for mode in MODES:
    w = weekly(res[mode]["curves"][:, :, 1]); wres[mode] = w
    ts = [stats.ttest_rel(w[k], we).statistic for k in range(30)]
    print(f"WEEKT cold_{mode} vsEQW t_med={np.median(ts):.3f} "
          f"p10={np.percentile(ts,10):.3f} p90={np.percentile(ts,90):.3f}")
for a, b in PAIRS:
    ts = [stats.ttest_rel(wres[a][k], wres[b][k]).statistic for k in range(30)]
    print(f"WEEKT cold_{a} vs cold_{b} t_med={np.median(ts):.3f} "
          f"p10={np.percentile(ts,10):.3f} p90={np.percentile(ts,90):.3f}")
rand = cold_run(cand_lists(elig), "ABAN")
print(f"RANDOM cold_elig_ABAN cost0.005 {st(rand['curves'][:,:,1])} "
      f"blocked_med={np.median([x['blk'] for x in rand['st']]):.0f} "
      f"att_med={np.median([x['att'] for x in rand['st']]):.0f}")
wr = weekly(rand["curves"][:, :, 1])
for mode in ("SUB", "NEXT", "NOSUB"):
    ts = [stats.ttest_rel(wres[mode][k], wr[k]).statistic for k in range(30)]
    print(f"WEEKT cold_{mode} vs random t_med={np.median(ts):.3f} "
          f"p10={np.percentile(ts,10):.3f} p90={np.percentile(ts,90):.3f}")
print("ANCHOR 1605 SUB med0.005=2.6128 ABAN med0.005=2.3468 (must match above)")
print("DONE")
