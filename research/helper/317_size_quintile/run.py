#!/usr/bin/env python3
"""Item 317: strategy-62 cold pool split into market-cap quintiles (main board),
per-quintile return/drawdown at 0.5% cost, two segments.

62 engine/data identical to items 292/310: cold picks (r20 pct>0.6 & amt20 pct<=0.2
& off60 pct<=0.2 among eligible) + gate (main-board EQW level above 20d MA on entry
day), 8 slots equal weight, T signal close / T+1 close buy (entry day eligible,
traded, not sealed limit-up), hold 10 trading days close sell (sealed limit-down /
suspension defer to next tradable day), round-trip costs 0.25/0.5/1%, 30 seeds
(seed=k, paired across arms).

Market cap: NO point-in-time total/float cap field in cache_full5_v2 / bs_aligned_v2.
Proxy (frozen): float cap ~= amt / (turn/100), amt=daily_bs amount CNY and
turn=daily_bs turnover rate in percent (turn_aligned_v2), both on SIGNAL day t-1
(known at signal close, before entry). Sanity: median proxy ~5.6e9 CNY, largest
names are the big banks/Moutai at ~1.8-2.5e12. NOT verified against official
float cap (turn rounding, esp. tiny turn, adds noise); total cap unavailable.
Candidates with missing/nonpositive amt or turn get quintile -1: kept in baseline,
excluded from quintile arms (count printed).

Primary arms Q1..Q5: quintile of signal-day float-cap proxy among eligible
MAIN-BOARD stocks that day (Q1 smallest). Sensitivity arms W1..W5: quintile rank
within that day's cold pool only. Each arm = 62 restricted to candidates in that
quintile (same gate/slots/hold; empty quintile => cash, occupancy printed).
Trials: 1 rule x 11 arms (baseline+5 primary+5 sensitivity) x 3 costs, no search.
"""
import hashlib, os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
FILES = [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz", f"{W}/turn_aligned_v2.npz"]
for f in FILES:
    print(f"INPUT_SHA256 {f} {hashlib.sha256(open(f,'rb').read()).hexdigest()}")

d = np.load(FILES[0], allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(FILES[1], allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); AMT_BS = bs["amt"].astype(float)
tu = np.load(FILES[2], allow_pickle=True)
assert list(tu["days"]) == days and list(tu["syms"]) == syms
TURN = tu["turn"].astype(float)  # percent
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

# float-cap proxy + quintiles (signal day)
cap_ok = np.isfinite(AMT_BS) & (AMT_BS > 0) & np.isfinite(TURN) & (TURN > 0)
FCAP = np.where(cap_ok, AMT_BS/(TURN/100.0), np.nan)
cap_pct = pct(np.log(np.where(cap_ok, FCAP, np.nan)), elig & cap_ok)
Qmain = np.full((T, N), -1, dtype=int)
okq = np.isfinite(cap_pct)
Qmain[okq] = np.minimum(4, (cap_pct[okq]*5).astype(int))
Qwithin = np.full((T, N), -1, dtype=int)
for t in range(T):
    idx = np.where(mask[t] & cap_ok[t])[0]
    if len(idx) == 0: continue
    o = np.argsort(np.argsort(FCAP[t, idx]))
    Qwithin[t, idx] = np.minimum(4, (o*5//len(idx)).astype(int))

P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20

S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days) gate_open_entry_days={int(above[S:E].sum())}/{(E-S)}")
print(f"FUNNEL main={int(main.sum())}/{N} elig_stockdays_window={int(elig[S:E].sum())} "
      f"cold_mask_stockdays_window={int(mask[S:E].sum())} "
      f"isST_stockdays_main_window={int((ISST[S:E] & main).sum())}")

# candidate diagnostics: gate-open entry days, entry-eligible cold candidates
cand = {q: [] for q in range(-1, 5)}; candw = {q: 0 for q in range(-1, 5)}
for t in range(S, E):
    if not above[t]: continue
    idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
    for i in idx:
        cand[int(Qmain[t-1, i])].append(FCAP[t-1, i]); candw[int(Qwithin[t-1, i])] += 1
tot = sum(len(v) for v in cand.values())
for q in range(-1, 5):
    v = np.array([x for x in cand[q] if np.isfinite(x)])
    print(f"CAND Qmain={q} n={len(cand[q])} share={len(cand[q])/tot:.4f} "
          f"fcap_med={np.median(v):.3g} fcap_p10={np.percentile(v,10):.3g} fcap_p90={np.percentile(v,90):.3g}" if len(v)
          else f"CAND Qmain={q} n={len(cand[q])} share={len(cand[q])/tot:.4f} fcap=NA")
print(f"CAND total={tot} Qwithin_counts={[candw[q] for q in range(5)]} Qwithin_missing={candw[-1]}")
v = FCAP[S:E][elig[S:E] & cap_ok[S:E]]
print(f"FCAP eligible main-board stock-days: n={len(v)} p10={np.percentile(v,10):.3g} med={np.median(v):.3g} p90={np.percentile(v,90):.3g}")

def run(qarr=None, qval=None, K=8, Hd=10, costs=(0.0025, 0.005, 0.01), nsim=30, start=S, end=E):
    cold = [None]*T
    for t in range(start, end):
        idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        if qarr is not None:
            idx = np.array([i for i in idx if qarr[t-1, i] == qval], dtype=int)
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
                    pick = list(rngc.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-start] = v.sum(0); occ[k, t-start] = sum(1 for h in hold if h >= 0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0); ntr[k] = tl
        curves.append(eq)
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves), occ=occ)

def summ(o, ci=1):
    f = o["fin"][:, ci]
    return dict(med=round(float(np.median(f)), 3), p10=round(float(np.percentile(f, 10)), 3),
                p90=round(float(np.percentile(f, 90)), 3), mdd_med=round(float(np.median(o["mdd"][:, ci])), 3),
                ntr=int(np.median(o["ntr"])))

ARMS = [("base_all", None, None)] + [(f"Q{q+1}_main", Qmain, q) for q in range(5)] \
       + [(f"W{q+1}_withinpool", Qwithin, q) for q in range(5)]
res = {}
for tag, qa, qv in ARMS:
    o = run(qa, qv); res[tag] = o
    print(f"FULL {tag}: 0.25%={summ(o,0)} 0.5%={summ(o,1)} 1%={summ(o,2)} occ_mean={o['occ'].mean():.2f}", flush=True)

dd = np.array(days[S:E+1])
for tag, qa, qv in ARMS:
    cur = res[tag]['curves'][:, :, 1]; yr = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd])[0]
        i0 = max(idx[0]-1, 0); rr = cur[:, idx[-1]]/cur[:, i0]-1 if y > 2021 else cur[:, idx[-1]]-1
        yr[y] = (round(float(np.median(rr)), 3), round(float(np.percentile(rr, 10)), 3))
    print(f"YEARLY {tag} 0.5% med/p10: {yr}")

for seg, a, b in (("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")):
    s0 = days.index(next(x for x in days if x >= a)); e0 = max(i for i, x in enumerate(days) if x <= b)
    for tag, qa, qv in ARMS[:6]:
        o = run(qa, qv, start=s0, end=e0)
        print(f"SEGMENT {seg} {tag} standalone 0.5%: {summ(o,1)} occ_mean={o['occ'].mean():.2f}", flush=True)

def weekly(o, ci=1):
    cur = o['curves'][:, :, ci]; out = {}
    lr = np.diff(np.log(cur), axis=1)
    for i, x in enumerate(dd[1:]):
        key = dt.date.fromisoformat(x).isocalendar()[:2]
        out[key] = out.get(key, 0)+lr[:, i]
    return np.array([out[k] for k in sorted(out)])
wb = weekly(res["base_all"])
wk = {}
for i, x in enumerate(dd[1:]):
    key = dt.date.fromisoformat(x).isocalendar()[:2]; wk[key] = wk.get(key, 0)+mret[S+1+i]
br = np.array([wk[k] for k in sorted(wk)])
for tag, qa, qv in ARMS:
    w = weekly(res[tag])
    t1, p1 = stats.ttest_1samp(w.mean(1)-br, 0)
    line = f"WEEKLY {tag} vs EQW: n={len(br)} mean_diff={np.mean(w.mean(1)-br):.5f} t={t1:.2f} p={p1:.4f}"
    if tag != "base_all":
        t2, p2 = stats.ttest_1samp(w.mean(1)-wb.mean(1), 0)
        line += f" | vs base: mean_diff={np.mean(w.mean(1)-wb.mean(1)):.5f} t={t2:.2f} p={p2:.4f}"
    print(line)
lv = np.cumprod(1+mret[S+1:E+1]); pk = np.maximum.accumulate(lv)
print(f"BENCH main-board EQW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")
print("NOTE: float-cap proxy amt/(turn/100) signal-day, official cap 未核实, total cap unavailable; "
      "quintile arms differ in occupancy (cash when quintile empty); close-fill slippage 未核实; "
      "weekly t has 10d-hold overlap, significance optimistic.")
