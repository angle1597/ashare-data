#!/usr/bin/env python3
"""Item 358: 62 candidate liquidity - amt20 percentiles + tradable amount (200k/1M CNY).

MANIFEST (frozen before run):
- 62 baseline identical to 341/310: main board incl delisted, PIT isST excl,
  listed>=120d, close>=3, no |R|>25% prior 60d; G1 r20 pct>0.6, G2 amt20
  pct<=0.2, G3 off60 pct<=0.2 at signal t-1; G4 EW level>20d MA entry day t;
  t close buy (eligible/traded/not sealed limit-up), hold 10d, exit close
  (sealed limit-down/suspension defer), 8 slots, seeds 0..29, costs
  0.25/0.5/1% round trip, window 2021-01-04..2026-11-30.
  Data cache_full5_v2.npz + bs_aligned_v2.npz, SHA256 printed.
- AMT calibre check vs item 310: 310 used bs_aligned_v2 'amt' (daily_bs
  turnover, CNY) on entry day. Here signal amt20 = mean20(C*V) as in 62/341
  (C adjusted close, V adjusted volume). Dimension check printed:
  (C*V)/bs_amt ratio distribution -> if ~0.01, V is in lots (1 lot=100 sh)
  and CNY turnover ~= 100*C*V (close vs VWAP diff remains). Primary CNY
  liquidity = bs amt20 = mean20(bs amt) at t-1 (true CNY, same source as
  310); 100*amt20_CV shown as cross-check. Adjustment-factor exactness
  of V: unverified (未核实).
- Layers: CAND = gate-open (G4) candidate-days (mask t-1 & executable t);
  SEL = pooled filled entries over 30 seeds (repeated picks, not indep).
  Also CAND_ALLDAYS for reference.
- Stats: amt20 (CNY) p5/p10/p25/p50/p75/p90; ticket share ticket/amt20 for
  capital 200k (ticket 25k) and 1M (ticket 125k), fixed initial ticket
  (no compounding; compounding variant is item 310), share>1/2/5%;
  same vs entry-day bs amt for 310 comparability; tradable estimate:
  max ticket at participation cap 1/2/5% of amt20 (percentiles) and implied
  max capital = 8x ticket. Yearly CAND amt20 median + SEL share>1% (1M).
- Trial count: 1 descriptive rule, 0 parameter search. Paper only.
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
# dimension check: C*V vs bs amt (CNY)
mchk = traded & np.isfinite(BSAMT) & (BSAMT > 0)
ratio = (Cf[mchk]*np.nan_to_num(V)[mchk])/BSAMT[mchk]
print("CALIBRE (C*V)/bs_amt_CNY n=%d pct1/5/25/50/75/95/99=%s" % (
    mchk.sum(), "/".join(f"{x:.5f}" for x in np.percentile(ratio, [1,5,25,50,75,95,99]))))
print("CALIBRE implied: V in lots(100sh) if ratio~0.01; CNY turnover ~=100*C*V (close-vs-VWAP gap remains, adj-V exactness unverified)")
bsamt_clean = np.where(np.isfinite(BSAMT) & (BSAMT > 0), BSAMT, 0.0)
bsamt20 = rsum(bsamt_clean, 20)/20  # CNY, zeros for missing/suspended days (as AMT)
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

base = run_port(cand62, above, range(30), equity=True, record=True)
for ci, c in enumerate(["0.25%", "0.5%", "1%"]):
    print(f"BASELINE62 FULL cost={c}: {summ(base, ci)} occ_mean={base['occ'].mean():.2f}")
for seg, a, b in (("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")):
    s0 = days.index(next(x for x in days if x >= a)); e0 = max(i for i, x in enumerate(days) if x <= b)
    o = run_port(cand62, above, range(30), start=s0, end=e0, equity=True)
    print(f"SEGMENT {seg} 62 standalone: " + " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(["0.25%","0.5%","1%"])))
for y in range(2021, 2027):
    s0 = S if y == 2021 else days.index(next(x for x in days if x >= f"{y}-01-01"))
    e0 = E if y == 2026 else max(i for i, x in enumerate(days) if x <= f"{y}-12-31")
    o = run_port(cand62, above, range(30), start=s0, end=e0, equity=True)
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

# ---- liquidity layers ----
def layer_arrays(pairs):
    """pairs: list of (entry t, stock i); signal amt20 at t-1, entry-day amt at t."""
    ts = np.array([p[0] for p in pairs]); ii = np.array([p[1] for p in pairs])
    return dict(t=ts, bs20=bsamt20[ts-1, ii], cv20x100=100*amt20[ts-1, ii],
                entry=bsamt_clean[ts, ii], cv_sig=amt20[ts-1, ii])
cand_pairs = [(t, int(i)) for t in range(S, E) if above[t] and cand62[t] is not None for i in cand62[t]]
cand_all_pairs = [(t, int(i)) for t in range(S, E) if cand62[t] is not None for i in cand62[t]]
layers = {"CAND_gateopen": layer_arrays(cand_pairs),
          "CAND_alldays": layer_arrays(cand_all_pairs),
          "SEL_pooled30seed": layer_arrays(base["picks"])}
QS = [5, 10, 25, 50, 75, 90]
for nm, Lr in layers.items():
    for key, lab in (("bs20", "amt20_bs_CNY"), ("cv20x100", "amt20_100xCV_CNYest"), ("entry", "entryday_bs_CNY")):
        x = Lr[key]; x = x[x > 0]
        print(f"LIQ {nm} {lab} n={len(x)} " + " ".join(f"p{q}={np.percentile(x,q):.4g}" for q in QS) +
              f" mean={x.mean():.4g}")
    # cross-check bs20 vs 100*CV
    ok = (Lr["bs20"] > 0) & (Lr["cv20x100"] > 0)
    rr = Lr["cv20x100"][ok]/Lr["bs20"][ok]
    print(f"LIQ {nm} crosscheck 100xCV/bs20 pct5/50/95=" + "/".join(f"{np.percentile(rr,q):.4f}" for q in (5, 50, 95)))
    for cap, ticket in ((200000, 25000), (1000000, 125000)):
        for key, lab in (("bs20", "amt20"), ("entry", "entryday")):
            x = Lr[key]; x = x[x > 0]; sh = ticket/x
            print(f"PART {nm} capital={cap} ticket={ticket} vs_{lab} n={len(sh)} " +
                  " ".join(f"p{q}={np.percentile(sh,q):.5f}" for q in (50, 75, 90, 95, 99)) +
                  f" share>1%={np.mean(sh>0.01):.4f} share>2%={np.mean(sh>0.02):.4f} share>5%={np.mean(sh>0.05):.4f}")
    # tradable estimate at participation caps of amt20
    x = Lr["bs20"]; x = x[x > 0]
    for capr in (0.01, 0.02, 0.05):
        tk = capr*x
        print(f"TRADABLE {nm} cap={capr:.0%}of_amt20 max_ticket_CNY " +
              " ".join(f"p{q}={np.percentile(tk,q):.4g}" for q in (5, 10, 25, 50)) +
              f" implied_max_capital8x_p10={8*np.percentile(tk,10):.4g} p25={8*np.percentile(tk,25):.4g} p50={8*np.percentile(tk,50):.4g}")
# yearly liquidity
for y in range(2021, 2027):
    for nm in ("CAND_gateopen", "SEL_pooled30seed"):
        Lr = layers[nm]; sel = np.array([days[t][:4] == str(y) for t in Lr["t"]])
        x = Lr["bs20"][sel]; x = x[x > 0]
        if len(x) == 0:
            print(f"LIQYEAR {y} {nm} n=0"); continue
        print(f"LIQYEAR {y} {nm} n={len(x)} amt20_p10={np.percentile(x,10):.4g} med={np.percentile(x,50):.4g} "
              f"share125k>1%={np.mean(125000/x>0.01):.4f} share25k>1%={np.mean(25000/x>0.01):.4f}")
print(f"TRIALS 1 descriptive rule, 0 search; fixed initial ticket (compounding=310); "
      f"SEL pooled repeats not independent; impact cost at participation unverified; "
      f"elapsed {time.time()-t0:.0f}s; paper only, no orders.")
