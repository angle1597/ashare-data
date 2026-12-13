#!/usr/bin/env python3
"""1605: limit-up entry blockage: one-word LU unbuyable share, defer vs abandon.
Frozen legs copied from 1596_task/run.py (62 cold + W4), data cache_full5_v2.npz
+ bs_aligned_v2.npz (real isST). Window entries 2021-01-04..2026-11-30, seeds 0-29.
Definitions:
 sealed LU (frozen 62 exclusion luS): traded & R>=9.5% & close>=high*0.999.
 one-word LU (yizi): traded & R>=9.5% & (max(O,H,L,C)-min(O,H,L,C))/C<=0.001.
62 cold: D+gate lag1, 8 slots, hold 10d, signal mask t-1, buy t close.
 Three entry calibers, paired RNG (per seed,day deterministic shuffle of the
 candidate list, so attempted picks coincide as far as slot state allows):
  SUB  frozen: sealed excluded before picking (slot filled by substitute).
  ABAN abandon: sealed in pool; if picked, slot stays empty that day
       (may pick fresh candidates next day), no same-day substitute.
  DEFER defer: sealed in pool; if picked, that slot buys same stock at close
       of next buyable day (traded & not sealed; mask/gate/elig not rechecked),
       hold 10d from actual entry; never-buyable before window end = abandoned.
W4: prev-day LU>=9.5%, task def prior 2 days no LU (frozen impl 1 day, both
 counted), rp60<=0.5, main nonST price>=3, buy next open in [0.96,0.97] of
 prev close, sell next close (defer LD/halt), single 1w lot, seeds 0-29.
 Entry band is a 3-4% low open, so a one-word LU entry is structurally
 impossible; counted anyway. Pre-band candidates blocked by yizi/sealed on
 entry day are counted for scale but are not attempted trades (no signal),
 so no defer/abandon variant is invented for them.
Costs roundtrip 0.25/0.5/1%. Trials this item: 3 cold calibers + W4(2 prior
defs) + 1 random control = 6 portfolio configurations; no parameter search."""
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
    """mode in SUB/ABAN/DEFER; paired per-(seed,day) shuffle."""
    nc = len(COSTS); curves = []; stats_l = []
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        pend = [-1]*K  # DEFER: stock waiting for next buyable day
        eq = np.zeros((e0-s0+1, nc)); ntr = att = blk = blky = dfr = never = 0; lags = []
        for t in range(s0, e0+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(COSTS)); hold[j] = -1; ntr += 1
            if mode == "DEFER" and t < e0:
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
                    rng = np.random.default_rng((k, t))
                    rng.shuffle(cl)
                    for j, i in zip(free, cl):
                        att += 1
                        if luS[t, i]:
                            blk += 1; blky += int(yizi[t, i])
                            if mode == "DEFER":
                                pend[j] = i; dfr += 1
                                x = t+1
                                while x < e0 and not (traded[x, i] and not luS[x, i]): x += 1
                                if x < e0: lags.append(x-t)
                                else: never += 1
                            # ABAN: slot empty today, retry fresh tomorrow
                        else:
                            hold[j] = i; ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-s0] = v.sum(0)
        curves.append(eq)
        stats_l.append(dict(ntr=ntr, att=att, blk=blk, blky=blky, dfr=dfr, never=never, lags=lags))
    return dict(curves=np.array(curves), st=stats_l)

res = {mode: cold_run(cands, mode) for mode in ("SUB", "ABAN", "DEFER")}
for mode in ("SUB", "ABAN", "DEFER"):
    stl = res[mode]["st"]
    att = np.array([x["att"] for x in stl], float); blk = np.array([x["blk"] for x in stl], float)
    blky = np.array([x["blky"] for x in stl], float); ntr = np.array([x["ntr"] for x in stl], float)
    lags = [l for x in stl for l in x["lags"]]
    print(f"COLD {mode} attempted_med={np.median(att):.0f} blocked_sealed_med={np.median(blk):.0f} "
          f"blocked_share_med={np.median(blk/np.maximum(att,1)):.6f} blocked_yizi_med={np.median(blky):.0f} "
          f"trades_med={np.median(ntr):.0f} defer_lag_med={np.median(lags) if lags else float('nan'):.1f} "
          f"lag_max={max(lags) if lags else 0} lag_n={len(lags)} never_med={np.median([x['never'] for x in stl]):.0f}")

def st(curves):
    fin = curves[:, -1]; pk = np.maximum.accumulate(curves, 1); mdd = (curves/pk-1).min(1)
    return (f"med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} "
            f"mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f}")
for ci, cost in enumerate(COSTS):
    for mode in ("SUB", "ABAN", "DEFER"):
        print(f"cost{cost}: cold_{mode} {st(res[mode]['curves'][:,:,ci])}")
    d_da = res["DEFER"]["curves"][:, -1, ci] - res["ABAN"]["curves"][:, -1, ci]
    d_ds = res["DEFER"]["curves"][:, -1, ci] - res["SUB"]["curves"][:, -1, ci]
    d_as = res["ABAN"]["curves"][:, -1, ci] - res["SUB"]["curves"][:, -1, ci]
    for lab, dd in (("DEFER-ABAN", d_da), ("DEFER-SUB", d_ds), ("ABAN-SUB", d_as)):
        print(f"cost{cost}: DIFF {lab} med={np.median(dd):+.4f} p10={np.percentile(dd,10):+.4f} "
              f"p90={np.percentile(dd,90):+.4f} frac_pos={np.mean(dd>0):.3f}")

def seg(cur, y0, y1):
    idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
    base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
    return cur[:, idx[-1]]/base
for mode in ("SUB", "ABAN", "DEFER"):
    cur = res[mode]["curves"][:, :, 1]
    print(f"SEG cold_{mode} cost0.005 2021-23 med={np.median(seg(cur,2021,2023)):.4f} 2024-26 med={np.median(seg(cur,2024,2026)):.4f}")
    print("YEAR cold_%s cost0.005 "%mode + " ".join(f"{y}={np.median(seg(cur,y,y)):.4f}" for y in range(2021, 2027)))
prod = {}
for mode in ("SUB", "ABAN", "DEFER"):
    cur = res[mode]["curves"][:, :, 1]; pr = np.ones(30)
    for y in range(2023, 2027): pr *= seg(cur, y, y)
    prod[mode] = pr
    print(f"ROLL pseudoOOS cold_{mode} 2023-26 yearly-fixed med={np.median(pr):.4f} p10={np.percentile(pr,10):.4f} p90={np.percentile(pr,90):.4f}")

wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
groups = wk.groupby(wk).indices
def weekly(curves):
    return np.array([[curves[k][idx[-1]]/(curves[k][idx[0]-1] if idx[0] > 0 else 1.0)-1
                      for idx in groups.values()] for k in range(len(curves))])
print(f"EQW terminal={np.prod(1+mret[s0:e0+1]):.4f} nweeks={len(groups)}")
we = weekly(np.array([np.cumprod(1+mret[s0:e0+1])]))[0]
wres = {}
for mode in ("SUB", "ABAN", "DEFER"):
    w = weekly(res[mode]["curves"][:, :, 1]); wres[mode] = w
    ts = [stats.ttest_rel(w[k], we).statistic for k in range(30)]
    print(f"WEEKT cold_{mode} vsEQW t_med={np.median(ts):.3f} p10={np.percentile(ts,10):.3f} p90={np.percentile(ts,90):.3f}")
for a, b in (("DEFER", "ABAN"), ("DEFER", "SUB"), ("ABAN", "SUB")):
    ts = [stats.ttest_rel(wres[a][k], wres[b][k]).statistic for k in range(30)]
    print(f"WEEKT cold_{a} vs cold_{b} t_med={np.median(ts):.3f} p10={np.percentile(ts,10):.3f} p90={np.percentile(ts,90):.3f}")
# random control: elig pool, ABAN caliber
rand = cold_run(cand_lists(elig), "ABAN")
print(f"RANDOM cold_elig_ABAN cost0.005 {st(rand['curves'][:,:,1])} "
      f"blocked_med={np.median([x['blk'] for x in rand['st']]):.0f} att_med={np.median([x['att'] for x in rand['st']]):.0f}")
wr = weekly(rand["curves"][:, :, 1])
for mode in ("ABAN", "DEFER"):
    ts = [stats.ttest_rel(wres[mode][k], wr[k]).statistic for k in range(30)]
    print(f"WEEKT cold_{mode} vs random t_med={np.median(ts):.3f} p10={np.percentile(ts,10):.3f} p90={np.percentile(ts,90):.3f}")

# ---------- W4 ----------
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
H60[59:] = np.nanmax(sw(H, 60, axis=0), axis=2); L60[59:] = np.nanmin(sw(L, 60, axis=0), axis=2)
H60b = np.full_like(C, np.nan); L60b = np.full_like(C, np.nan)
H60b[60:] = H60[60:]; L60b[60:] = L60[60:]
with np.errstate(invalid="ignore", divide="ignore"): rp60 = (Cf-L60b)/(H60b-L60b)
def w4(prior2):
    sig = {}; pre = pre_seal = pre_yizi = 0
    for t in range(3, T):
        c = LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) \
            & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5)
        if prior2: c &= ~LU[t-3]
        cand = np.where(c)[0]
        if s0 <= t < e0 and len(cand):
            pre += len(cand); pre_seal += int(luS[t, cand].sum()); pre_yizi += int(yizi[t, cand].sum())
        if len(cand):
            op = O[t, cand]/Cf[t-1, cand]
            keep = cand[(op >= 0.96) & (op <= 0.97)]
            if len(keep): sig[t] = [int(i) for i in keep]
    return sig, pre, pre_seal, pre_yizi
def exit_day(en, i):
    x = en+1
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)): x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
def lot_fraction(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(10000//(p*100))*100
    return sh*p/10000 if sh > 0 else 0.0
def w4_trades(seed, sig):
    rng = np.random.default_rng(seed); tl = []; free = s0
    for en in sorted(sig):
        if en < s0 or en >= e0 or en < free: continue
        idx = [i for i in sig[en] if np.isfinite(O[en, i])]
        if not idx: continue
        i = int(rng.choice(idx)); x = exit_day(en, i)
        if x is None or x <= en: continue
        tl.append((en, x, i)); free = x+1
    taken = []; free2 = s0
    for en, x, i in tl:
        if en < free2: continue
        f = lot_fraction(O[en, i])
        if f <= 0: continue
        taken.append(dict(en=en, ex=x, i=i, f=f, r=float(C[x, i]/O[en, i]-1))); free2 = x+1
    return taken
def w4_curve(trades, cost):
    eq = np.ones(e0-s0+1); cur = 1.0; ti = 0
    trades = [t for t in trades if s0 <= t["en"] < e0]
    for t in range(s0, e0+1):
        while ti < len(trades) and trades[ti]["ex"] < t: ti += 1
        if ti < len(trades) and trades[ti]["en"] <= t <= trades[ti]["ex"]:
            tr = trades[ti]
            if t == tr["ex"]:
                cur = cur*(1+tr["f"]*(tr["r"]-cost)); eq[t-s0] = cur; ti += 1
            else: eq[t-s0] = cur*((1-tr["f"]) + tr["f"]*Cf[t, tr["i"]]/O[tr["en"], tr["i"]])
        else: eq[t-s0] = cur
    return eq
for prior2, lab in ((True, "taskdef_prior2"), (False, "frozen_prior1")):
    sig, pre, pre_seal, pre_yizi = w4(prior2)
    sig_in = {t: v for t, v in sig.items() if s0 <= t < e0}
    n_sig = sum(len(v) for v in sig_in.values())
    sig_seal = sum(int(luS[t, v].sum()) for t, v in sig_in.items())
    sig_yizi = sum(int(yizi[t, v].sum()) for t, v in sig_in.items())
    trs = [w4_trades(k, sig) for k in range(30)]
    tr_seal = [sum(int(luS[t["en"], t["i"]]) for t in tr) for tr in trs]
    tr_yizi = [sum(int(yizi[t["en"], t["i"]]) for t in tr) for tr in trs]
    print(f"W4 {lab} preband_cand={pre} preband_sealed={pre_seal} ({pre_seal/max(pre,1):.6f}) "
          f"preband_yizi={pre_yizi} ({pre_yizi/max(pre,1):.6f}) inband_sig={n_sig} sig_days={len(sig_in)} "
          f"inband_close_sealed={sig_seal} inband_yizi={sig_yizi} trades_med={int(np.median([len(t) for t in trs]))} "
          f"trade_entry_close_sealed_max={max(tr_seal)} trade_entry_yizi_max={max(tr_yizi)} entry_blocked=0")
    for ci, cost in enumerate(COSTS):
        wc = np.array([w4_curve(trs[k], cost) for k in range(30)])
        print(f"cost{cost}: W4_{lab} defer=aban {st(wc)} DIFF_DEFER-ABAN med=+0.0000 (0 blocked)")
    if prior2:
        wc = np.array([w4_curve(trs[k], 0.005) for k in range(30)])
        print(f"SEG W4 cost0.005 2021-23 med={np.median(seg(wc,2021,2023)):.4f} 2024-26 med={np.median(seg(wc,2024,2026)):.4f}")
        print("YEAR W4 cost0.005 " + " ".join(f"{y}={np.median(seg(wc,y,y)):.4f}" for y in range(2021, 2027)))
        ww = weekly(wc); ts = [stats.ttest_rel(ww[k], we).statistic for k in range(30)]
        print(f"WEEKT W4 vsEQW t_med={np.median(ts):.3f} p10={np.percentile(ts,10):.3f} p90={np.percentile(ts,90):.3f}")
        pr = np.ones(30)
        for y in range(2023, 2027): pr *= seg(wc, y, y)
        print(f"ROLL pseudoOOS W4 2023-26 yearly-fixed med={np.median(pr):.4f} p10={np.percentile(pr,10):.4f} p90={np.percentile(pr,90):.4f}")
print("DONE")
