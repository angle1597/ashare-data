#!/usr/bin/env python3
"""Item 348: 62 entry-price calibre, clean version: next open vs VWAP-proxy vs close.

MANIFEST (frozen before run):
- 62 rule copied: data cache_full5_v2.npz + bs_aligned_v2.npz (isST).
  Main board 600/601/603/605/000/001/002/003 incl delisted, PIT isST excluded,
  listed>=120d, price>=3, no |R|>25% in prior 60d. Signal day s=t-1:
  G1 r20 pct>0.6, G2 amt20 pct<=0.2, G3 off60 pct<=0.2 (pct within elig[s]).
  8 slots, hold 10 trading days, seeds 0..29 median/p10/p90,
  costs 0.25/0.5/1% round trip, window 2021-01-04..2026-11-30.
  Reference implementation: 341_g2_yearly/run.py (same universe/funnel/portfolio).
- CLEAN calibres (this item): signal AND G4 use only s-close known info.
  G4_clean: main-board EW level[s] > 20d MA[s]. Entry day t=s+1, candidate =
  mask[s] & above[s] & traded[t] (suspension known at t open). Three fills:
  (a) OPEN  t open; skip if open-limit O[t]>=Cf[s]*1.095 (approx) or O invalid.
  (b) VWAPp t VWAP proxy=(O+H+L+C)/4 -- NO minute/amount data: cache has only
      O/C/H/L/V, V is non-integer adjusted volume, existing AMT=C*V so
      AMT/V=C identically; true VWAP unavailable, proxy UNVERIFIED (未核实).
      Skip if sealed limit-up at t close (luS) or OHLC invalid.
  (c) CLOSE t close; skip if sealed limit-up luS[t].
  Skip counts/rates reported per calibre (denominator mask[s]&above[s]&traded[t]).
  Exit unified: t+10 close, defer if sealed limit-down/suspended (force at end).
  Gross = (Cf[t]/entry_price) * P[exit]/P[t], P=cumprod(1+Rc), Rc clips |R|>25%
  to 0 (341 convention; within-day ratio uses same-day adjusted prices).
- ANCHOR (old calibre, for comparison only): G4 uses t close (above[t]),
  candidate mask[t-1] & traded[t] & ~luS[t] & elig[t], entry t close
  (= baseline 2.535 at 0.5% in 341). Contains same-day timing misalignment:
  gate known only at t close while fill assumed at that same close.
- Item 326 prior finding (given): open-buy advantage was lookahead artefact of
  gate using entry-day close; with signal-day gate close 1.927 > open 1.700,
  mean-price proxy 1.723. This item re-does it cleanly incl. limit-open skips.
- Trials = 3 calibres x 3 costs + 1 anchor = 10. No parameter search.
  Yearly/segment standalone = pseudo-OOS only (params chosen full-sample).
- Paper only, no orders. Slippage beyond cost columns unverified.
"""
import os, hashlib, datetime as dt, time
import numpy as np, pandas as pd
from scipy import stats
t0 = time.time()
W = os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"INPUT_SHA256 {f} {hashlib.sha256(open(f,'rb').read()).hexdigest()}", flush=True)
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
print(f"DATA v2 T={T} N={N} days {days[0]}..{days[-1]} keys={list(d.keys())}")
# V dimension check: no amount field; V non-integer => adjusted volume
vm = np.isfinite(V) & (V > 0)
print(f"VCHECK V_integer_frac={np.mean(np.abs(V[vm]-np.round(V[vm]))<1e-9):.4f} "
      f"V_median={np.median(V[vm]):.1f} no_amount_field=True AMT_defined_as_CxV_so_AMT_over_V_equals_C "
      f"true_VWAP_unavailable_proxy_OHLC4_unverified")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
pr, pa, po = pct(r20, elig), pct(amt20, elig), pct(off60, elig)
G = [elig & (pr > 0.6), elig & (pa <= 0.2), elig & (po <= 0.2)]
mask = G[0] & G[1] & G[2]
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days) above_t={int(above[S:E].sum())} "
      f"above_s_for_entry={int(above[S-1:E-1].sum())} entry_days={E-S}")
for i, nm in enumerate(["G1_r20>0.6", "G2_amt20<=0.2", "G3_off60<=0.2"]):
    base = elig[S-1:E-1].sum(); pas = G[i][S-1:E-1].sum()
    print(f"FUNNEL {nm}: pass={int(pas)}/{int(base)} share={pas/base:.4f} per_day={pas/(E-S-1):.1f}")
print(f"FUNNEL mask_G1G2G3 signal_days: {int(mask[S-1:E-1].sum())} per_day={mask[S-1:E-1].sum()/(E-S-1):.2f}")

# entry prices / ratios
VWAPp = (np.where(np.isfinite(O), O, np.nan) + H + L + C) / 4.0
open_lim = np.zeros_like(traded); open_lim[1:] = traded[1:] & np.isfinite(O[1:]) & (O[1:] >= Cf[:-1]*1.095)
price = {"OPEN": O, "VWAPp": VWAPp, "CLOSE": C}
ratio = {k: np.where(np.isfinite(v) & (v > 0), Cf/np.where(v > 0, v, np.nan), np.nan) for k, v in price.items()}

cand = {k: [None]*T for k in ["OPEN", "VWAPp", "CLOSE", "ANCHOR"]}
gate = {"OPEN": np.zeros(T, bool), "VWAPp": np.zeros(T, bool), "CLOSE": np.zeros(T, bool), "ANCHOR": above.copy()}
for k in ["OPEN", "VWAPp", "CLOSE"]: gate[k][S:E] = above[S-1:E-1]  # G4 at s=t-1
skip = {k: 0 for k in cand}; denom_clean = 0; denom_anchor = 0
for t in range(S, E):
    base_clean = mask[t-1] & traded[t]
    if above[t-1]:
        denom_clean += int(base_clean.sum())
        ok = {"OPEN": base_clean & np.isfinite(O[t]) & (O[t] > 0) & ~open_lim[t],
              "VWAPp": base_clean & np.isfinite(VWAPp[t]) & (VWAPp[t] > 0) & ~luS[t],
              "CLOSE": base_clean & ~luS[t]}
        for k in ok:
            idx = np.where(ok[k])[0]; skip[k] += int(base_clean.sum() - len(idx))
            if len(idx): cand[k][t] = idx
    if above[t]:
        base_a = mask[t-1]
        denom_anchor += int(base_a.sum())
        idx = np.where(base_a & traded[t] & ~luS[t] & elig[t])[0]
        skip["ANCHOR"] += int(base_a.sum() - len(idx))
        if len(idx): cand["ANCHOR"][t] = idx
for k in cand:
    tot = sum(len(c) for c in cand[k] if c is not None)
    den = denom_anchor if k == "ANCHOR" else denom_clean
    print(f"FUNNEL {k}: cand_total={tot} denom={den} skip={skip[k]} skip_rate={skip[k]/max(den,1):.4f} "
          f"gate_days={int(gate[k][S:E].sum())}")
# entry-day intraday drift of candidates (why calibres differ)
for k in ["OPEN", "VWAPp", "CLOSE"]:
    vals = [ratio[k][t, cand[k][t]] - 1 for t in range(S, E) if cand[k][t] is not None]
    v = np.concatenate(vals)
    print(f"ENTRYDRIFT {k}: Cf/entry-1 mean={v.mean():.4f} median={np.median(v):.4f} n={len(v)}")

def run_port(cand_, gate_, ratio_, seeds, start=S, end=E, K=8, Hd=10, costs=(0.0025, 0.005, 0.01)):
    costs = np.array(costs); nc = len(costs)
    fin = np.zeros((len(seeds), nc)); mdd = np.zeros((len(seeds), nc)); ntr = np.zeros(len(seeds))
    curves = []; occ = np.zeros((len(seeds), end-start+1))
    for si, seed in enumerate(seeds):
        rng = np.random.default_rng(seed)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K; r0 = [1.0]*K
        eq = np.zeros((end-start+1, nc)); tl = 0
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    cap[j] *= (r0[j]*P[t, i]/P[ent[j], i] - costs); tl += 1; hold[j] = -1
            if t < end and gate_[t] and cand_[t] is not None and len(cand_[t]):
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cand_[t] if i not in held]
                    if cl:
                        pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                        for j, i in zip(free, pick):
                            hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
                            r0[j] = 1.0 if ratio_ is None else float(ratio_[t, i])
            occ[si, t-start] = sum(1 for h in hold if h >= 0)
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*r0[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-start] = v.sum(0)
        fin[si] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[si] = (eq/pk-1).min(0)
        curves.append(eq); ntr[si] = tl
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves), occ=occ)

def summ(o, ci):
    f = o["fin"][:, ci]
    return (f"med={np.median(f):.3f} p10={np.percentile(f,10):.3f} p90={np.percentile(f,90):.3f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.3f} ntr_med={int(np.median(o['ntr']))}")
COSTS = ["0.25%", "0.5%", "1%"]
full = {}
for k in ["OPEN", "VWAPp", "CLOSE", "ANCHOR"]:
    o = run_port(cand[k], gate[k], None if k in ("CLOSE", "ANCHOR") else ratio[k], range(30))
    full[k] = o
    for ci, c in enumerate(COSTS):
        print(f"FULL {k} cost={c}: {summ(o, ci)} occ_mean={o['occ'].mean():.2f}", flush=True)
for seg, a, b in (("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")):
    s0 = days.index(next(x for x in days if x >= a)); e0 = max(i for i, x in enumerate(days) if x <= b)
    for k in ["OPEN", "VWAPp", "CLOSE", "ANCHOR"]:
        o = run_port(cand[k], gate[k], None if k in ("CLOSE", "ANCHOR") else ratio[k], range(30), start=s0, end=e0)
        print(f"SEGMENT {seg} {k} standalone: " + " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(COSTS)))
for y in range(2021, 2027):
    s0 = S if y == 2021 else days.index(next(x for x in days if x >= f"{y}-01-01"))
    e0 = E if y == 2026 else max(i for i, x in enumerate(days) if x <= f"{y}-12-31")
    for k in ["OPEN", "VWAPp", "CLOSE", "ANCHOR"]:
        o = run_port(cand[k], gate[k], None if k in ("CLOSE", "ANCHOR") else ratio[k], range(30), start=s0, end=e0)
        print(f"YEAR {y} {days[s0]}..{days[e0]} {k}: " +
              " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(COSTS)) + f" occ={o['occ'].mean():.2f}", flush=True)
# weekly t vs EW and vs anchor (0.5% curves, seed-mean weekly log ret)
dd = np.array(days[S:E+1]); wk = {}
for i, x in enumerate(dd[1:]):
    kk = dt.date.fromisoformat(x).isocalendar()[:2]; wk[kk] = wk.get(kk, 0) + mret[S+1+i]
br = np.array([wk[kk] for kk in sorted(wk)])
def weekly(curves):
    out = {}; lr = np.diff(np.log(np.maximum(curves, 1e-12)), axis=1)
    for i, x in enumerate(dd[1:]):
        kk = dt.date.fromisoformat(x).isocalendar()[:2]; out[kk] = out.get(kk, 0) + lr[:, i]
    return np.array([out[kk] for kk in sorted(out)])
wa = {k: weekly(full[k]["curves"][:, :, 1]).mean(1) for k in full}
for k in full:
    tt, pp = stats.ttest_1samp(wa[k]-br, 0)
    ta, pa_ = stats.ttest_1samp(wa[k]-wa["ANCHOR"], 0) if k != "ANCHOR" else (0.0, 1.0)
    print(f"WEEKLY {k} vs EW: n_weeks={len(br)} mean_diff={np.mean(wa[k]-br):.5f} t={tt:.2f} p={pp:.4f} "
          f"| vs ANCHOR mean_diff={np.mean(wa[k]-wa['ANCHOR']):.5f} t={ta:.2f} p={pa_:.4f}")
lv = np.cumprod(1+mret[S+1:E+1]); pk = np.maximum.accumulate(lv)
print(f"BENCH main-board EW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")
for y in range(2021, 2027):
    idx = [t for t in range(S, E+1) if days[t][:4] == str(y)]
    print(f"BENCH_EW year={y} ret={np.prod(1+mret[idx])-1:.4f} ndays={len(idx)}")
print(f"TRIALS 10 (3 calibres x 3 costs + 1 anchor), no search. Yearly/segment standalone=pseudo-OOS "
      f"(params full-sample), NOT true rolling OOS. VWAP proxy unverified; open-limit approx 1.095; "
      f"slippage beyond cost unverified; overlapping holds. Elapsed {time.time()-t0:.0f}s. Paper only.")
