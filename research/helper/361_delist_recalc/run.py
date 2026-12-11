#!/usr/bin/env python3
"""Item 361: after 337 delisted-coverage audit, recalc 62 baseline under
'completed coverage' calibre.

337 finding: 176 delisted main-board stocks (outDate>=2021) are 176/176 in
daily/fin/panel/bs pools code-wise, 174/176 with actual trades in
2021..outDate; missing-trade 2 = 600677 *ST航通 (outDate 2021-03-18,
last trade 2020-04-29) and 600485 *ST信威 (outDate 2021-06-01,
last trade 2020-04-20), zero trades after 2021, placeholder finite C in
panel (49/98 days in 2021..outDate).

This item: list the 2, audit every channel by which they could enter the
62 engine (eligibility/percentile denominator, candidate mask, executable
entry, picks/holdings, EW bench / G4 gate), then recalc the 62 baseline
under the explicit completed calibre: the 2 are IN the universe (main-board
columns kept, forced main=True) but zero-trade => untradable (traded
requirement kept + explicit untradable mask). Assert recalc candidate
lists are elementwise identical to baseline candidate lists, then report
full/segment/yearly/weekly/bench at costs 0.25/0.5/1% and diff vs the
2.535 anchor (358/341 baseline, 0.5% median).

Engine identical to 358 (which reproduced 341/62): main board incl
delisted, PIT isST excl, listed>=120d, close>=3, no |R|>25% prior 60d;
G1 r20 pct>0.6, G2 amt20 pct<=0.2, G3 off60 pct<=0.2 at signal t-1;
G4 EW level>20d MA entry day t; t close buy (eligible/traded/not sealed
limit-up), hold 10d, exit close (sealed limit-down/suspension defer),
8 slots, seeds 0..29, window 2021-01-04..2026-11-30.
Data cache_full5_v2.npz + bs_aligned_v2.npz + meta.csv (names/outDate),
SHA256 printed. Trial count: 1 recalc rule, 0 parameter search.
Paper only, no orders.
"""
import os, csv, hashlib, datetime as dt, time
import numpy as np, pandas as pd
from scipy import stats
t0 = time.time()
W = os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz", f"{W}/data/meta.csv"):
    print(f"INPUT_SHA256 {f} {hashlib.sha256(open(f,'rb').read()).hexdigest()}", flush=True)
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); BSAMT = bs["amt"].astype(float)
print(f"DATA v2 T={T} N={N} days {days[0]}..{days[-1]}")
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
mm = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, mm[t]].mean() if mm[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days) above={int(above[S:E].sum())} below={int((~above[S:E]).sum())}")
for i, nm in enumerate(["G1_r20>0.6", "G2_amt20<=0.2", "G3_off60<=0.2"]):
    base = elig[S-1:E-1].sum(); pas = G[i][S-1:E-1].sum()
    print(f"FUNNEL {nm}: pass={int(pas)}/{int(base)} share={pas/base:.4f} per_day={pas/(E-S-1):.1f}")
exec_t = traded & ~luS & elig
cand62 = [None]*T
for t in range(S, E):
    idx = np.where(mask[t-1] & exec_t[t])[0]
    if len(idx): cand62[t] = idx
n_cand_gate = sum(len(cand62[t]) for t in range(S, E) if above[t] and cand62[t] is not None)
n_cand_all = sum(len(c) for c in cand62 if c is not None)
print(f"FUNNEL cand62_gateopen={n_cand_gate} cand62_alldays={n_cand_all} gateopen_days_with_cand={sum(1 for t in range(S,E) if above[t] and cand62[t] is not None)}")

# ---- the 2 zero-trade delisted stocks (337) + completed-calibre recalc ----
meta = {}
with open(f"{W}/data/meta.csv", newline="", encoding="utf-8") as fh:
    for row in csv.DictReader(fh):
        meta[row["code"][-6:]] = row
DELIST2 = ["600677", "600485"]  # 337 missing-trade list, verified below from meta+panel
idx2 = []
for code in DELIST2:
    hits = [i for i, s in enumerate(syms) if s[-6:] == code]
    assert len(hits) == 1, (code, hits)
    i = hits[0]; idx2.append(i)
    m = meta[code]
    win = slice(S, E+1)
    finC = np.isfinite(C[:, i])
    print(f"DELIST2 {code} name={m['name']} ipoDate={m['ipoDate']} outDate={m['outDate']} "
          f"status={m['status']} sym={syms[i]} col={i} main={bool(main[i])}")
    print(f"DELIST2 {code} panel finiteC_all={int(finC.sum())} "
          f"finiteC_{days[finC.argmax()]}..{days[T-1-finC[::-1].argmax()]} "
          f"finiteC_window={int(finC[win].sum())} C_window_finite_unique="
          f"{sorted(set(np.round(C[win, i][finC[win]], 4).tolist()))} Cf_at_S={Cf[S, i]:.4f} Cf_at_E={Cf[E, i]:.4f}")
    print(f"DELIST2 {code} traded_all={int(traded[:, i].sum())} traded_window={int(traded[win, i].sum())} "
          f"Vpos_all={int((np.nan_to_num(V[:, i]) > 0).sum())} bsamt_pos_all={int((BSAMT[:, i] > 0).sum())} "
          f"bsamt_pos_window={int((BSAMT[win, i] > 0).sum())} isST_all={int(ISST[:, i].sum())} "
          f"isST_window={int(ISST[win, i].sum())} nhist_max={int(nhist[:, i].max())} "
          f"amt20_max_window={amt20[win, i].max():.6g} bad60_window_max={int(bad60[win, i].max())}")
    print(f"DELIST2 {code} channels elig_days_window={int(elig[win, i].sum())} "
          f"mask_days_signal={int(mask[S-1:E, i].sum())} exec_days_window={int(exec_t[win, i].sum())} "
          f"EW_mm_days_window={int(mm[win, i].sum())} pct_finite_days={int(np.isfinite(pr[win, i]).sum())}/"
          f"{int(np.isfinite(pa[win, i]).sum())}/{int(np.isfinite(po[win, i]).sum())} "
          f"cand_days_gateopen={sum(1 for t in range(S, E) if above[t] and cand62[t] is not None and i in cand62[t])} "
          f"cand_days_all={sum(1 for t in range(S, E) if cand62[t] is not None and i in cand62[t])}")

# completed calibre: explicitly IN universe (force main), zero-trade => untradable
main2 = main.copy(); main2[idx2] = True
untradable2 = np.zeros((T, N), bool); untradable2[:, idx2] = True
elig2 = (main2 & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0)
         & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0) & ~untradable2)
print(f"RECALC elig_identical={bool((elig2 == elig).all())} elig_diff_cells={int((elig2 != elig).sum())} "
      f"main_forced_already_main={[bool(main[i]) for i in idx2]}")
# percentiles/bench/gate depend only on elig & mm; both exclude the 2 (audited
# above: elig_days=0, EW_mm_days=0), so pr/pa/po/mret/above are unchanged.
mask2 = elig2 & (pr > 0.6) & (pa <= 0.2) & (po <= 0.2)
exec2 = traded & ~luS & elig2 & ~untradable2
cand_recalc = [None]*T
for t in range(S, E):
    idx = np.where(mask2[t-1] & exec2[t])[0]
    if len(idx): cand_recalc[t] = idx
same = all((a is None and b is None) or (a is not None and b is not None and np.array_equal(a, b))
           for a, b in zip(cand62, cand_recalc))
print(f"RECALC cand_lists_elementwise_identical={same} "
      f"cand_gateopen_recalc={sum(len(cand_recalc[t]) for t in range(S, E) if above[t] and cand_recalc[t] is not None)} "
      f"cand_all_recalc={sum(len(c) for c in cand_recalc if c is not None)}")
assert same and (elig2 == elig).all()

def run_port(cand, gate, seeds, start=S, end=E, equity=False, K=8, Hd=10, costs=(0.0025, 0.005, 0.01), record=False):
    costs = np.array(costs); nc = len(costs)
    fin = np.zeros((len(seeds), nc)); mdd = np.zeros((len(seeds), nc)); ntr = np.zeros(len(seeds))
    curves = []; occ = np.zeros((len(seeds), end-start+1)); picks = []
    for si, seed in enumerate(seeds):
        rng = np.random.default_rng(seed)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((end-start+1, nc)) if equity else None; tl = 0
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    cap[j] *= (1 + P[t, i]/P[ent[j], i] - 1 - costs); tl += 1; hold[j] = -1
            if t < end and gate[t] and cand[t] is not None and len(cand[t]):
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cand[t] if i not in held]
                    if cl:
                        pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                        for j, i in zip(free, pick):
                            hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
                            if record: picks.append((t, int(i)))
            occ[si, t-start] = sum(1 for h in hold if h >= 0)
            if equity:
                v = cap.copy()
                for j in range(K):
                    if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
                eq[t-start] = v.sum(0)
        if equity:
            fin[si] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[si] = (eq/pk-1).min(0); curves.append(eq)
        else:
            fin[si] = cap.sum(0)
        ntr[si] = tl
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves) if equity else None, occ=occ, picks=picks)

def summ(o, ci):
    f = o["fin"][:, ci]
    return (f"med={np.median(f):.3f} p10={np.percentile(f,10):.3f} p90={np.percentile(f,90):.3f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.3f} ntr_med={int(np.median(o['ntr']))}")

base = run_port(cand_recalc, above, range(30), equity=True, record=True)
pick2 = {code: sum(1 for _, i in base["picks"] if i == idx) for code, idx in zip(DELIST2, idx2)}
print(f"RECALC picks_pooled30seed={len(base['picks'])} picks_of_delist2={pick2}")
for ci, c in enumerate(["0.25%", "0.5%", "1%"]):
    print(f"RECALC62 FULL cost={c}: {summ(base, ci)} occ_mean={base['occ'].mean():.2f}")
med05 = float(np.median(base["fin"][:, 1]))
print(f"ANCHOR med_0.5pct={med05:.6f} anchor_2.535 diff={med05-2.535:+.6f} "
      f"rounded3={med05:.3f} match_anchor={f'{med05:.3f}' == '2.535'}")
for seg, a, b in (("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")):
    s0 = days.index(next(x for x in days if x >= a)); e0 = max(i for i, x in enumerate(days) if x <= b)
    o = run_port(cand_recalc, above, range(30), start=s0, end=e0, equity=True)
    print(f"SEGMENT {seg} 62 standalone: " + " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(["0.25%","0.5%","1%"])))
for y in range(2021, 2027):
    s0 = S if y == 2021 else days.index(next(x for x in days if x >= f"{y}-01-01"))
    e0 = E if y == 2026 else max(i for i, x in enumerate(days) if x <= f"{y}-12-31")
    o = run_port(cand_recalc, above, range(30), start=s0, end=e0, equity=True)
    print(f"YEAR {y} {days[s0]}..{days[e0]} 62 standalone ndays={e0-s0+1}: " +
          " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(["0.25%","0.5%","1%"])) + f" occ={o['occ'].mean():.2f}")
dd = np.array(days[S:E+1]); wk = {}
for i, x in enumerate(dd[1:]):
    k = dt.date.fromisoformat(x).isocalendar()[:2]; wk[k] = wk.get(k, 0) + mret[S+1+i]
br = np.array([wk[k] for k in sorted(wk)])
def weekly(curves):
    out = {}; lr = np.diff(np.log(np.maximum(curves, 1e-12)), axis=1)
    for i, x in enumerate(dd[1:]):
        k = dt.date.fromisoformat(x).isocalendar()[:2]; out[k] = out.get(k, 0) + lr[:, i]
    return np.array([out[k] for k in sorted(out)])
wa = weekly(base["curves"][:, :, 1])
tt, pp = stats.ttest_1samp(wa.mean(1)-br, 0)
print(f"WEEKLY 62 vs EW: n_weeks={len(br)} mean_diff={np.mean(wa.mean(1)-br):.5f} t={tt:.2f} p={pp:.4f}")
lv = np.cumprod(1+mret[S+1:E+1]); pk = np.maximum.accumulate(lv)
print(f"BENCH main-board EW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")
print(f"TRIALS 1 recalc rule, 0 search; completed calibre = 2 in universe but "
      f"zero-trade untradable; cand identical assertion passed; meta denominator "
      f"not independently verified (337 note carries over); elapsed {time.time()-t0:.0f}s; paper only, no orders.")
