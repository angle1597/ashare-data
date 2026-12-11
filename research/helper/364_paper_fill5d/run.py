#!/usr/bin/env python3
"""Item 364: paper-tracking fill backfill, last 5 consecutive signal days.

MANIFEST (frozen before run):
- 62 rule identical to 358/352: main board incl delisted, PIT isST excl,
  listed>=120d, close>=3, no |R|>25% prior 60d; signal day s (=t-1):
  G1 r20 pct>0.6, G2 amt20 pct<=0.2, G3 off60 pct<=0.2; G4 entry day
  t=s+1 main-board EW level>20d MA. Baseline anchor: t close buy
  (eligible/traded/not sealed limit-up), hold 10d, 8 slots, seeds 0..29,
  costs 0.25/0.5/1%, window 2021-01-04..2026-11-30 (reproduction check).
  Data cache_full5_v2.npz + bs_aligned_v2.npz, SHA256 printed.
- Paper fill (this item): last 5 consecutive signal days s with a next
  trading day t=s+1 in data (data tail). Candidates = mask[s] (G1&G2&G3)
  BEFORE any t-day exec filter (paper list known at s close; pre-filtering
  by t traded/luS/elig would hide exactly the failures being counted).
  Gate: if G4 closed on t, counted candidates = 0 for that day (recorded
  as-is); raw mask list still printed for transparency, excluded from the
  headline buyable ratio. Supplementary: last 5 gate-open entry days.
- Next-day open buyability per candidate (mutually exclusive, priority):
  SUSPENDED = not traded[t] (C nan or V<=0, no成交);
  OPEN_MISSING = traded but O[t] nan;
  OPEN_LIMIT = O[t] >= Cf[s]*1.095 (352 proxy thr; sensitivity 1.09/1.10);
  BUYABLE_OPEN = traded, finite O, not OPEN_LIMIT.
  Extra flags: one-word approx (OPEN_LIMIT & sealed close luS[t] &
  (H-L)/Cf[s]<=0.001, cf. 338 D3), sealed-close luS[t] (R>=0.095 &
  C>=H*0.999), 62 close-exec pass (traded & ~luS & elig[t]), isST[t],
  gap O/Cf[s]-1, close ret, bs amt[t].
  Proxy limits (352/338): open=limit-price is a proxy - opening at limit
  then opening up intraday can still fill later; limit-price cent rounding
  unverified; queue/auction fill unverified; adjusted prices. G4 uses t
  close EW level, so gate status is retrospective at t open (62 buys t
  close; open-buy variant would need s-day gate - above[s] also printed).
- Reference rates: same classification over all gate-open entry days in
  baseline window and last 20 signal days (context only, no search).
- Trials: 1 descriptive rule, 0 parameter search. Paper only, no orders.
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
print(f"FUNNEL cand62_gateopen={sum(len(cand62[t]) for t in range(S,E) if above[t] and cand62[t] is not None)} "
      f"cand62_alldays={sum(len(c) for c in cand62 if c is not None)}")

def run_port(cand, gate, seeds, start=S, end=E, K=8, Hd=10, costs=(0.0025, 0.005, 0.01)):
    costs = np.array(costs); nc = len(costs)
    fin = np.zeros((len(seeds), nc)); mdd = np.zeros((len(seeds), nc)); ntr = np.zeros(len(seeds))
    curves = []; occ = np.zeros((len(seeds), end-start+1))
    for si, seed in enumerate(seeds):
        rng = np.random.default_rng(seed)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((end-start+1, nc)); tl = 0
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
            occ[si, t-start] = sum(1 for h in hold if h >= 0)
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-start] = v.sum(0)
        fin[si] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[si] = (eq/pk-1).min(0)
        curves.append(eq); ntr[si] = tl
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves), occ=occ)
def summ(o, ci):
    f = o["fin"][:, ci]
    return (f"med={np.median(f):.3f} p10={np.percentile(f,10):.3f} p90={np.percentile(f,90):.3f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.3f} ntr_med={int(np.median(o['ntr']))}")
base = run_port(cand62, above, range(30))
for ci, c in enumerate(["0.25%", "0.5%", "1%"]):
    print(f"BASELINE62 FULL cost={c}: {summ(base, ci)} occ_mean={base['occ'].mean():.2f}")
for seg, a, b in (("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")):
    s0 = days.index(next(x for x in days if x >= a)); e0 = max(i for i, x in enumerate(days) if x <= b)
    o = run_port(cand62, above, range(30), start=s0, end=e0)
    print(f"SEGMENT {seg} 62 standalone: " + " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(["0.25%","0.5%","1%"])))
for y in range(2021, 2027):
    s0 = S if y == 2021 else days.index(next(x for x in days if x >= f"{y}-01-01"))
    e0 = E if y == 2026 else max(i for i, x in enumerate(days) if x <= f"{y}-12-31")
    o = run_port(cand62, above, range(30), start=s0, end=e0)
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

# ---- paper fill classification ----
def classify(s, i):
    t = s+1
    if not traded[t, i]:
        cat = "SUSPENDED"
    elif not np.isfinite(O[t, i]):
        cat = "OPEN_MISSING"
    elif O[t, i] >= Cf[s, i]*1.095:
        cat = "OPEN_LIMIT"
    else:
        cat = "BUYABLE_OPEN"
    one = bool(cat == "OPEN_LIMIT" and luS[t, i] and np.isfinite(H[t, i]) and np.isfinite(L[t, i])
               and (H[t, i]-L[t, i])/Cf[s, i] <= 0.001)
    return dict(s=s, t=t, i=int(i), cat=cat, one_word=one,
                sealed_close=bool(luS[t, i]), exec62=bool(exec_t[t, i]),
                isST_t=bool(ISST[t, i]), elig_t=bool(elig[t, i]),
                gap=(O[t, i]/Cf[s, i]-1) if np.isfinite(O[t, i]) else np.nan,
                open_limit_109=bool(traded[t, i] and np.isfinite(O[t, i]) and O[t, i] >= Cf[s, i]*1.09),
                open_limit_110=bool(traded[t, i] and np.isfinite(O[t, i]) and O[t, i] >= Cf[s, i]*1.10))
def day_rows(s):
    return [classify(s, int(i)) for i in np.where(mask[s])[0]]
def agg(rows, label):
    n = len(rows)
    cnt = {c: sum(r["cat"] == c for r in rows) for c in
           ("SUSPENDED", "OPEN_MISSING", "OPEN_LIMIT", "BUYABLE_OPEN")}
    gaps = np.array([r["gap"] for r in rows if np.isfinite(r["gap"])])
    print(f"AGG {label} n={n} " +
          " ".join(f"{c}={cnt[c]}({cnt[c]/n:.4f})" if n else f"{c}=0" for c in cnt) +
          f" buyable_ratio={cnt['BUYABLE_OPEN']/n:.4f}" if n else f"AGG {label} n=0 buyable_ratio=NA")
    if n:
        print(f"AGG {label} flags one_word={sum(r['one_word'] for r in rows)} "
              f"sealed_close={sum(r['sealed_close'] for r in rows)} exec62_pass={sum(r['exec62'] for r in rows)}"
              f"({sum(r['exec62'] for r in rows)/n:.4f}) isST_t={sum(r['isST_t'] for r in rows)} "
              f"open_limit_thr109={sum(r['open_limit_109'] for r in rows)} thr110={sum(r['open_limit_110'] for r in rows)} "
              f"gap_pct10/50/90=" + ("/".join(f"{np.percentile(gaps,q):.4f}" for q in (10,50,90)) if len(gaps) else "NA"))
    return cnt

print(f"TAIL data_last={days[-1]} last_signal_with_next={days[T-2]} -> entry {days[T-1]}")
last5_s = list(range(T-6, T-1))  # s = T-6..T-2, t = T-5..T-1
counted, raw_all = [], []
for s in last5_s:
    t = s+1; rows = day_rows(s); raw_all += rows
    gate = bool(above[t])
    print(f"DAY signal={days[s]} entry={days[t]} gate_G4_entry={'OPEN' if gate else 'CLOSED'} "
          f"gate_above_signalday={bool(above[s])} lvl={lvl[t]:.4f} ma20={ma20[t]:.4f} "
          f"raw_mask_cand={len(rows)} counted_cand={len(rows) if gate else 0}")
    for r in rows:
        i = r["i"]
        print(f"  CAND {syms[i]} close_s={Cf[s,i]:.3f} open_t={O[t,i] if np.isfinite(O[t,i]) else float('nan'):.3f} "
              f"gap={r['gap']:.4f} close_t={Cf[t,i]:.3f} ret_t={R[t,i]:.4f} vol_t={np.nan_to_num(V[t,i]):.0f} "
              f"bsamt_t={BSAMT[t,i]:.4g} cat={r['cat']} one_word={r['one_word']} sealed_close={r['sealed_close']} "
              f"exec62={r['exec62']} isST_t={r['isST_t']}")
    if gate: counted += rows
    agg(rows if gate else [], f"day_{days[s]}_counted")
    agg(rows, f"day_{days[s]}_raw")
agg(counted, "LAST5_COUNTED_gateopen_only")
agg(raw_all, "LAST5_RAW_all_days")
# supplementary: last 5 gate-open entry days (t<=T-1)
go_t = [t for t in range(S, T) if above[t]][-5:]
rows_go = []
for t in go_t:
    rows = day_rows(t-1); rows_go += rows
    print(f"GATEOPEN5 signal={days[t-1]} entry={days[t]} raw_mask_cand={len(rows)}")
    agg(rows, f"gateopen5_{days[t-1]}")
agg(rows_go, "GATEOPEN5_COUNTED")
# context: last 20 signal days counted, and full baseline window gate-open
rows20 = [r for s in range(T-21, T-1) if above[s+1] for r in day_rows(s)]
print(f"CONTEXT last20_signal {days[T-21]}..{days[T-2]} gateopen_days={sum(bool(above[s+1]) for s in range(T-21,T-1))}/20")
agg(rows20, "LAST20_COUNTED")
rows_full = [r for t in range(S, E) if above[t] for r in day_rows(t-1)]
agg(rows_full, "FULLWIN_GATEOPEN_prefilter_mask")
# 352 comparability: among exec62-pass subset (post-filter), open-limit rate
sub = [r for r in rows_full if r["exec62"]]
print(f"CONTEXT fullwin exec62_subset n={len(sub)} open_limit={sum(r['cat']=='OPEN_LIMIT' for r in sub)} "
      f"rate={sum(r['cat']=='OPEN_LIMIT' for r in sub)/max(len(sub),1):.4f} (352 incremental cand rate 0.0021 thr1.095)")
print(f"TRIALS 1 descriptive rule, 0 search; proxy open=limit (352/338), queue fill未核实, "
      f"gate retrospective at open, names未核实 (codes only); elapsed {time.time()-t0:.0f}s; paper only, no orders.")
