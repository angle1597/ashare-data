#!/usr/bin/env python3
"""Item 351: strategy-62 with smallest float-cap-proxy exclusion (bottom 10/20/30%).

62 engine/data identical to items 317/341: cold picks signal t-1 (G1 r20 pct>0.6 &
G2 amt20 pct<=0.2 & G3 off60 pct<=0.2 among eligible) + G4 gate (main-board EQW
level above 20d MA on entry day t), entry t close (eligible/traded/not sealed
limit-up), hold 10 trading days close sell (sealed limit-down/suspension defer),
8 slots equal weight, seeds 0..29 paired, round-trip costs 0.25/0.5/1%,
window 2021-01-04..2026-11-30. Universe: main board incl delisted, PIT isST
excluded daily, listed>=120d, close>=3, no |R|>25% prior 60d.
Data: cache_full5_v2.npz + bs_aligned_v2.npz (+ turn_aligned_v2.npz for cap proxy).

Market cap: NO point-in-time total/float cap or share-count field in any local
npz under ~/workspace/18w-work (checked 2026-12-12: cache O/C/H/L/V, bs
isST/amt/close_bs, turn only). Proxy frozen from item 317: float cap ~=
amt/(turn/100), amt=daily_bs amount CNY, turn=daily_bs turnover % , both on
SIGNAL day t-1 (known at signal close, before entry). Official float cap
UNVERIFIED (turn rounding, tiny-turn noise); total cap unavailable. Do NOT read
proxy as true market cap.
Arms (4): base_all; excl10/20/30 = drop candidates whose signal-day cap-proxy
percentile among eligible main-board that day (elig & cap_ok, as 317) is
<=0.10/0.20/0.30. Candidates with missing proxy: kept in base, dropped in
exclusion arms (count printed; 317 found 0). Trials: 4 arms x 3 costs, no search.
Paper only, no orders.
"""
import hashlib, os, datetime as dt, time
import numpy as np, pandas as pd
from scipy import stats
t0 = time.time()
W = os.path.expanduser("~/workspace/18w-work")
FILES = [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz", f"{W}/turn_aligned_v2.npz"]
for f in FILES:
    print(f"INPUT_SHA256 {f} {hashlib.sha256(open(f,'rb').read()).hexdigest()}", flush=True)
d = np.load(FILES[0], allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(FILES[1], allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); AMT_BS = bs["amt"].astype(float)
tu = np.load(FILES[2], allow_pickle=True)
assert list(tu["days"]) == days and list(tu["syms"]) == syms
TURN = tu["turn"].astype(float)
print(f"DATA v2: T={T} N={N} days {days[0]}..{days[-1]}")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60 - 1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
mask = elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)
cap_ok = np.isfinite(AMT_BS) & (AMT_BS > 0) & np.isfinite(TURN) & (TURN > 0)
FCAP = np.where(cap_ok, AMT_BS/(TURN/100.0), np.nan)
cap_pct = pct(np.log(np.where(cap_ok, FCAP, np.nan)), elig & cap_ok)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days) gate_open_entry_days={int(above[S:E].sum())}/{(E-S)}")
print(f"FUNNEL main={int(main.sum())}/{N} elig_stockdays_window={int(elig[S:E].sum())} "
      f"cold_mask_stockdays_window={int(mask[S:E].sum())} isST_stockdays_main_window={int((ISST[S:E] & main).sum())}")
# candidate diagnostics per arm (gate-open entry days)
ARMS = [("base_all", None), ("excl_bottom10", 0.10), ("excl_bottom20", 0.20), ("excl_bottom30", 0.30)]
cand_counts = {tag: 0 for tag, _ in ARMS}; cand_missing = 0; cand_tot = 0
cand_fcap = {tag: [] for tag, _ in ARMS}
for t in range(S, E):
    if not above[t]: continue
    idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
    cand_tot += len(idx)
    for i in idx:
        cp = cap_pct[t-1, i]
        if not np.isfinite(cp): cand_missing += 1
        for tag, thr in ARMS:
            if thr is None or (np.isfinite(cp) and cp > thr):
                cand_counts[tag] += 1
                if np.isfinite(FCAP[t-1, i]): cand_fcap[tag].append(FCAP[t-1, i])
for tag, thr in ARMS:
    v = np.array(cand_fcap[tag])
    print(f"CAND {tag} n={cand_counts[tag]} share_of_base={cand_counts[tag]/max(cand_tot,1):.4f} "
          f"dropped={cand_tot-cand_counts[tag]} fcap_proxy_med={np.median(v):.3g} p10={np.percentile(v,10):.3g} p90={np.percentile(v,90):.3g}" if len(v)
          else f"CAND {tag} n={cand_counts[tag]} fcap=NA")
print(f"CAND total_base={cand_tot} cap_missing={cand_missing}")
v = FCAP[S:E][elig[S:E] & cap_ok[S:E]]
print(f"FCAP_PROXY eligible main-board stock-days: n={len(v)} p10={np.percentile(v,10):.3g} med={np.median(v):.3g} p90={np.percentile(v,90):.3g}")

def run(thr=None, K=8, Hd=10, costs=(0.0025, 0.005, 0.01), nsim=30, start=S, end=E):
    cold = [None]*T
    for t in range(start, end):
        idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        if thr is not None:
            idx = np.array([i for i in idx if np.isfinite(cap_pct[t-1, i]) and cap_pct[t-1, i] > thr], dtype=int)
        if len(idx): cold[t] = idx
    nc = len(costs); fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves = []; occ = np.zeros((nsim, end-start+1))
    for k in range(nsim):
        rngc = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((end-start+1, nc)); tl = 0
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    r = P[t, i]/P[ent[j], i]-1
                    cap[j] *= (1+r-np.array(costs)); hold[j] = -1; tl += 1
            if t < end and above[t] and cold[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cold[t] if i not in held]
                    if cl:
                        pick = list(rngc.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                        for j, i in zip(free, pick):
                            hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            vv = cap.copy()
            for j in range(K):
                if hold[j] >= 0: vv[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-start] = vv.sum(0); occ[k, t-start] = sum(1 for h in hold if h >= 0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0); ntr[k] = tl
        curves.append(eq)
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves), occ=occ)

def summ(o, ci):
    f = o["fin"][:, ci]
    return (f"med={np.median(f):.3f} p10={np.percentile(f,10):.3f} p90={np.percentile(f,90):.3f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.3f} ntr_med={int(np.median(o['ntr']))}")

res = {}
for tag, thr in ARMS:
    o = run(thr); res[tag] = o
    for ci, c in enumerate(["0.25%", "0.5%", "1%"]):
        print(f"FULL {tag} cost={c}: {summ(o,ci)} occ_mean={o['occ'].mean():.2f}", flush=True)

dd = np.array(days[S:E+1])
for tag, thr in ARMS:
    cur = res[tag]['curves'][:, :, 1]; yr = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd])[0]
        i0 = max(idx[0]-1, 0); rr = cur[:, idx[-1]]/cur[:, i0]-1 if y > 2021 else cur[:, idx[-1]]-1
        yr[y] = (round(float(np.median(rr)), 3), round(float(np.percentile(rr, 10)), 3))
    print(f"YEARLY {tag} 0.5% med/p10: {yr}")

for seg, a, b in (("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")):
    s0 = days.index(next(x for x in days if x >= a)); e0 = max(i for i, x in enumerate(days) if x <= b)
    for tag, thr in ARMS:
        o = run(thr, start=s0, end=e0)
        print(f"SEGMENT {seg} {tag} standalone: " +
              " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(["0.25%","0.5%","1%"])) +
              f" occ_mean={o['occ'].mean():.2f}", flush=True)

def weekly(o, ci=1):
    cur = o['curves'][:, :, ci]; out = {}
    lr = np.diff(np.log(np.maximum(cur, 1e-12)), axis=1)
    for i, x in enumerate(dd[1:]):
        key = dt.date.fromisoformat(x).isocalendar()[:2]
        out[key] = out.get(key, 0)+lr[:, i]
    return np.array([out[k] for k in sorted(out)])
wb = weekly(res["base_all"])
wk = {}
for i, x in enumerate(dd[1:]):
    key = dt.date.fromisoformat(x).isocalendar()[:2]; wk[key] = wk.get(key, 0)+mret[S+1+i]
br = np.array([wk[k] for k in sorted(wk)])
for tag, thr in ARMS:
    w = weekly(res[tag])
    t1, p1 = stats.ttest_1samp(w.mean(1)-br, 0)
    line = f"WEEKLY {tag} vs EQW: n={len(br)} mean_diff={np.mean(w.mean(1)-br):.5f} t={t1:.2f} p={p1:.4f}"
    if tag != "base_all":
        t2, p2 = stats.ttest_1samp(w.mean(1)-wb.mean(1), 0)
        line += f" | vs base: mean_diff={np.mean(w.mean(1)-wb.mean(1)):.5f} t={t2:.2f} p={p2:.4f}"
    print(line)
lv = np.cumprod(1+mret[S+1:E+1]); pk = np.maximum.accumulate(lv)
print(f"BENCH main-board EQW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")
print(f"TRIALS 4 arms x 3 costs = 12 cells, 1 rule, no search. Elapsed {time.time()-t0:.0f}s. "
      f"NOTE: float-cap proxy amt/(turn/100) signal-day, official cap 未核实, total cap unavailable; "
      f"exclusion arms differ in occupancy (cash when pool thin); close-fill slippage 未核实; "
      f"weekly t has 10d-hold overlap, significance optimistic; paper only.")
