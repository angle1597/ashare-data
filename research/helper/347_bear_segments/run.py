#!/usr/bin/env python3
"""Item 347: 62 bear segments (2022 full year, 2024Q1) standalone + drawdown attribution.

MANIFEST (frozen before run):
- Rule 62 (verified calibre, unchanged): data cache_full5_v2.npz (O,C,H,L,V,days,syms)
  + bs_aligned_v2.npz (isST). Main-board prefixes 600/601/603/605/000/001/002/003
  incl delisted, PIT isST excluded daily, listed>=120d, price>=3, no |R|>25% prior
  60d (R=prev-close-filled return, |R|>0.25 zeroed and counted bad).
  Signal t-1: G1 r20 pct>0.6, G2 amt20 pct<=0.2, G3 off60 pct<=0.2 (pct within eligible);
  G4 entry day t main-board EW level > 20d MA; buy t close (eligible/traded/not sealed
  limit-up luS: R>=0.095 & C>=H*0.999), hold 10 trading days sell close (sealed
  limit-down/suspension defer), 8 slots equal-weight random pick seeds 0..29
  (median/p10/p90), round-trip costs 0.25/0.5/1%. Window 2021-01-04..2026-11-30.
  Engine reused from helper 341 run.py (same loading/elig/pct/run_port).
- This item: bear segments 2022 (2022-01-01..2022-12-31) and 2024Q1
  (2024-01-01..2024-03-31) standalone (capital reset at segment start; positions
  still open at segment end force-closed at segment-end close, as in 341 yearly)
  + full-period baseline, halves 2021-23/2024-26, yearly standalone (for P2 table).
  Per segment: final value 3 costs med/p10/p90, max drawdown, candidate count /
  gate-open days / trades, main-board EW same-period return, weekly t vs EW.
  Drawdown attribution: median-curve (0.5%) peak->trough interval, slot occupancy
  and gate state in that interval, worst trades of representative seed (seed whose
  0.5% final closest to median; codes only, names unverified so not listed).
  Random control: same 8 slots/10d/gate/costs, picks from eligible[t-1]&executable[t].
- Relation to prior items: 240 already did 2024-02 (and 2024-09/10) as continuous-
  portfolio slice; 289 already did 2022 + 2024-02 extreme segments / losing streaks.
  This item differs only in standalone-reset bear windows (2022 full, 2024Q1 whole
  quarter) + attribution; no new-discovery claim.
- Trials: 11 windows (full+2 halves+6 yearly+2 bear) x 3 costs = 33 cells for 62,
  random control 5 windows x 3 costs; bear primary = 2 segments x 3 costs = 6.
  No parameter search. Params chosen full-sample => pseudo-OOS only, no true OOS.
- Paper only, no orders. Close-fill slippage unverified.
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
print(f"DATA v2 T={T} N={N} days {days[0]}..{days[-1]}")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"FUNNEL universe main_board_syms={int(main.sum())}/{N}")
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
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
pr, pa, po = pct(r20, elig), pct(amt20, elig), pct(off60, elig)
G = [elig & (pr > 0.6), elig & (pa <= 0.2), elig & (po <= 0.2)]
mask = G[0] & G[1] & G[2]
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days) gate_open={int(above[S:E].sum())} gate_closed={int((~above[S:E]).sum())}")
print(f"FUNNEL elig_signal_days={int(elig[S-1:E-1].sum())} per_day={elig[S-1:E-1].sum()/(E-S-1):.1f}")
for i, nm in enumerate(["G1_r20>0.6", "G2_amt20<=0.2", "G3_off60<=0.2"]):
    base = elig[S-1:E-1].sum(); pas = G[i][S-1:E-1].sum()
    print(f"FUNNEL {nm}: pass={int(pas)}/{int(base)} share={pas/base:.4f} per_day={pas/(E-S-1):.1f}")
print(f"FUNNEL G1&G2&G3_signal={int(mask[S-1:E-1].sum())} per_day={mask[S-1:E-1].sum()/(E-S-1):.2f}")
exec_t = traded & ~luS & elig
cand62 = [None]*T; cand_rand = [None]*T
for t in range(S, E):
    idx = np.where(mask[t-1] & exec_t[t])[0]
    if len(idx): cand62[t] = idx
    idxr = np.where(elig[t-1] & exec_t[t])[0]
    if len(idxr): cand_rand[t] = idxr
print(f"FUNNEL cand62_exec_total={sum(len(c) for c in cand62 if c is not None)} "
      f"cand62_gate_open={sum(len(cand62[t]) for t in range(S,E) if above[t] and cand62[t] is not None)} "
      f"cand_rand_exec_total={sum(len(c) for c in cand_rand if c is not None)}")

def run_port(cand, gate, seeds, start=S, end=E, K=8, Hd=10, costs=(0.0025, 0.005, 0.01), record=False):
    costs = np.array(costs); nc = len(costs)
    fin = np.zeros((len(seeds), nc)); mdd = np.zeros((len(seeds), nc)); ntr = np.zeros(len(seeds))
    curves = []; occ = np.zeros((len(seeds), end-start+1)); all_trades = []
    for si, seed in enumerate(seeds):
        rng = np.random.default_rng(seed)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((end-start+1, nc)); tl = 0; trades = []
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    gross = P[t, i]/P[ent[j], i] - 1
                    cap[j] *= (1 + gross - costs); tl += 1; hold[j] = -1
                    if record: trades.append((seed, syms[i], days[ent[j]], days[t], gross, gross-0.005, t-ent[j]))
            if t < end and gate[t] and cand[t] is not None and len(cand[t]):
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cand[t] if i not in held]
                    if cl:
                        pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                        for j, i in zip(free, pick):
                            hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            occ[si, t-start] = sum(1 for h in hold if h >= 0)
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-start] = v.sum(0)
        fin[si] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[si] = (eq/pk-1).min(0)
        curves.append(eq); ntr[si] = tl; all_trades.append(trades)
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves), occ=occ, trades=all_trades)

def summ(o, ci):
    f = o["fin"][:, ci]
    return (f"med={np.median(f):.3f} p10={np.percentile(f,10):.3f} p90={np.percentile(f,90):.3f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.3f} mdd_p10={np.percentile(o['mdd'][:,ci],10):.3f} ntr_med={int(np.median(o['ntr']))}")

def seg_idx(a, b):
    return (days.index(next(x for x in days if x >= a)),
            max(i for i, x in enumerate(days) if x <= b))

def weekly_series(curves_ci, start, end):
    """seed-mean weekly log return (ISO week) for curves[:, :, ci] slice passed as 2d."""
    out = {}; lr = np.diff(np.log(np.maximum(curves_ci, 1e-12)), axis=1)
    for i in range(end-start):
        k = dt.date.fromisoformat(days[start+1+i]).isocalendar()[:2]
        out[k] = out.get(k, 0) + lr[:, i]
    return np.array([out[k].mean() for k in sorted(out)]), len(out)

def ew_weekly(start, end):
    wk = {}
    for t in range(start+1, end+1):
        k = dt.date.fromisoformat(days[t]).isocalendar()[:2]
        wk[k] = wk.get(k, 0) + mret[t]
    return np.array([wk[k] for k in sorted(wk)])

def analyze(name, start, end, with_random=False, record=False):
    o = run_port(cand62, above, range(30), start=start, end=end, record=record)
    cand_days = [t for t in range(start, end) if cand62[t] is not None]
    cand_tot = sum(len(cand62[t]) for t in cand_days)
    cand_open = sum(len(cand62[t]) for t in cand_days if above[t])
    zero_days = (end-start) - len(cand_days)
    gate_open = int(above[start:end].sum())
    ew_ret = np.prod(1+mret[start+1:end+1])-1
    ew_lv = np.cumprod(1+mret[start+1:end+1]); ew_mdd = (ew_lv/np.maximum.accumulate(ew_lv)-1).min() if len(ew_lv) else 0
    wa, nwk = weekly_series(o["curves"][:, :, 1], start, end)
    br = ew_weekly(start, end)
    assert len(wa) == len(br) == nwk
    if nwk >= 3 and np.std(wa-br) > 0:
        tt, pp = stats.ttest_1samp(wa-br, 0)
    else:
        tt, pp = float("nan"), float("nan")
    print(f"SEG {name} {days[start]}..{days[end]} ndays={end-start+1} nweeks={nwk} "
          f"cand_total={cand_tot} cand_gate_open={cand_open} cand_per_day={cand_tot/max(end-start,1):.2f} "
          f"zero_cand_entry_days={zero_days}/{end-start} gate_open_days={gate_open}/{end-start} "
          f"occ_mean={o['occ'].mean():.2f} occ_zero_share={np.mean(o['occ']==0):.3f}", flush=True)
    for ci, c in enumerate(["0.25%", "0.5%", "1%"]):
        print(f"SEG {name} 62 cost={c}: {summ(o, ci)}")
    print(f"SEG {name} EW ret={ew_ret:.4f} mdd={ew_mdd:.4f} weekly_vs_EW mean_diff={np.mean(wa-br):.5f} t={tt:.2f} p={pp:.4f} n_weeks={nwk}")
    if with_random:
        orr = run_port(cand_rand, above, range(30), start=start, end=end)
        for ci, c in enumerate(["0.25%", "0.5%", "1%"]):
            print(f"SEG {name} RAND cost={c}: {summ(orr, ci)} occ_mean={orr['occ'].mean():.2f}")
        wr, _ = weekly_series(orr["curves"][:, :, 1], start, end)
        if np.std(wa-wr) > 0:
            tr, prr = stats.ttest_1samp(wa-wr, 0)
        else:
            tr, prr = float("nan"), float("nan")
        print(f"SEG {name} weekly_vs_RAND mean_diff={np.mean(wa-wr):.5f} t={tr:.2f} p={prr:.4f} n_weeks={nwk} "
              f"fin_diff_med0.5={np.median(o['fin'][:,1])-np.median(orr['fin'][:,1]):.3f}")
    return o

def attribution(name, o, start, end):
    med_curve = np.median(o["curves"][:, :, 1], axis=0)
    pk = np.maximum.accumulate(med_curve); dd = med_curve/pk-1
    trough = int(np.argmin(dd)); peak = int(np.argmax(med_curve[:trough+1])) if trough > 0 else 0
    rep = int(np.argmin(np.abs(o["fin"][:, 1]-np.median(o["fin"][:, 1]))))
    occ_seg = o["occ"][:, peak:trough+1]
    gate_seg = above[start+peak:start+trough+1]
    print(f"ATTR {name} median_curve_mdd={dd[trough]:.4f} peak={days[start+peak]}({med_curve[peak]:.4f}) "
          f"trough={days[start+trough]}({med_curve[trough]:.4f}) len_days={trough-peak} "
          f"occ_mean_in_dd={occ_seg.mean():.2f} occ_rep_seed_mean_in_dd={o['occ'][rep, peak:trough+1].mean():.2f} "
          f"gate_open_in_dd={int(gate_seg.sum())}/{len(gate_seg)} rep_seed={rep} rep_fin0.5={o['fin'][rep,1]:.3f} rep_mdd0.5={o['mdd'][rep,1]:.4f}")
    rc = o["curves"][rep, :, 1]; rpk = np.maximum.accumulate(rc); rdd = rc/rpk-1
    rtr = int(np.argmin(rdd)); rpe = int(np.argmax(rc[:rtr+1])) if rtr > 0 else 0
    print(f"ATTR {name} rep_curve_mdd={rdd[rtr]:.4f} peak={days[start+rpe]}({rc[rpe]:.4f}) trough={days[start+rtr]}({rc[rtr]:.4f}) "
          f"len_days={rtr-rpe} occ_rep_mean_in_rep_dd={o['occ'][rep, rpe:rtr+1].mean():.2f} "
          f"gate_open_in_rep_dd={int(above[start+rpe:start+rtr+1].sum())}/{rtr-rpe+1}")
    trades = o["trades"][rep]
    if trades:
        worst = sorted(trades, key=lambda x: x[5])[:10]
        print(f"ATTR {name} rep_seed_trades={len(trades)} win_share_net0.5={np.mean([x[5]>0 for x in trades]):.3f} "
              f"mean_net0.5={np.mean([x[5] for x in trades]):.4f} median_net0.5={np.median([x[5] for x in trades]):.4f}")
        for x in worst:
            print(f"ATTR {name} worst seed={x[0]} code={x[1]} entry={x[2]} exit={x[3]} gross={x[4]:.4f} net0.5={x[5]:.4f} hold_days={x[6]}")
        # worst trades overlapping peak->trough window (entry<=trough and exit>=peak)
        ov = [x for x in trades if x[2] <= days[start+trough] and x[3] >= days[start+peak]]
        for x in sorted(ov, key=lambda x: x[5])[:5]:
            print(f"ATTR {name} worst_in_dd code={x[1]} entry={x[2]} exit={x[3]} gross={x[4]:.4f} net0.5={x[5]:.4f} hold_days={x[6]}")
        print(f"ATTR {name} trades_overlapping_dd={len(ov)}")
        ov2 = [x for x in trades if x[2] <= days[start+rtr] and x[3] >= days[start+rpe]]
        for x in sorted(ov2, key=lambda x: x[5])[:5]:
            print(f"ATTR {name} worst_in_rep_dd code={x[1]} entry={x[2]} exit={x[3]} gross={x[4]:.4f} net0.5={x[5]:.4f} hold_days={x[6]}")
        print(f"ATTR {name} trades_overlapping_rep_dd={len(ov2)}")
    else:
        print(f"ATTR {name} rep_seed_trades=0")

# full baseline + halves + yearly (P2)
full = analyze("FULL", S, E, with_random=True)
for nm, a, b in (("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")):
    s0, e0 = seg_idx(a, b); analyze(nm, s0, e0, with_random=True)
for y in range(2021, 2027):
    s0, e0 = seg_idx(f"{y}-01-01", f"{y}-12-31")
    if y == 2021: s0 = S
    if y == 2026: e0 = E
    analyze(f"YEAR{y}", s0, e0)
# bear segments standalone + attribution
for nm, a, b in (("BEAR2022", "2022-01-01", "2022-12-31"), ("BEAR2024Q1", "2024-01-01", "2024-03-31")):
    s0, e0 = seg_idx(a, b)
    o = analyze(nm, s0, e0, with_random=True, record=True)
    attribution(nm, o, s0, e0)
    # monthly split inside bear segment (standalone each month, 0.5% focus, all costs printed)
    months = sorted(set(days[t][:7] for t in range(s0, e0+1)))
    for mo in months:
        ms, me = seg_idx(mo+"-01", mo+"-31")
        ms, me = max(ms, s0), min(me, e0)
        analyze(f"{nm}_{mo}", ms, me)
print(f"TRIALS 62: 11 windows(full+2halves+6yearly+2bear) x3 costs=33 cells + monthly splits inside bear segments (descriptive); "
      f"RAND 5 windows x3 costs; bear primary 2x3=6; no parameter search. Pseudo-OOS only (params full-sample), no true rolling OOS. "
      f"Elapsed {time.time()-t0:.0f}s. NOTE overlapping 10d holds, weekly t on seed-mean curve; close slippage未核实; paper only, no orders.")
