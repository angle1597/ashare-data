#!/usr/bin/env python3
"""Item 326: strategy-62 entry-price basis: next-day open vs next-day avg vs next-day close.
62 = cold picks (r20 pct>0.6 & amt20 pct<=0.2 & off60 pct<=0.2) + gate (main-board EQW
level above 20d MA), 8 slots, signal day T close, entry day t=T+1, hold 10 trading days,
exit close (sealed limit-down/suspension defer <= to window end), costs 0.25/0.5/1%.
Engine/data identical to items 62/292/310 (cache_full5_v2 + bs_aligned_v2 PIT isST).
Baseline (close entry, gate=above[t]) must reproduce 0.5% median 2.535.

FROZEN arms (6 = 1 rule x 3 price bases x 2 gate timings; no parameter search):
  A same-trade-set pure price effect, gate=above[t] as in 62 (gate uses entry-day close
    information): close_A (=62 baseline), open_A, avg_A. open_A/avg_A are DIAGNOSTIC:
    at t open the gate above[t] is not yet knowable, and avg price is known only ex post.
  B executable gate timing, gate=above[t-1] (known at signal-day T close):
    close_B, open_B (auction fill assumed, 未核实 queue/slippage), avg_B (predetermined
    TWAP-style splitting assumed; price proxy only, 未核实).
Entry prices on day t (all same adjusted series as Cf):
  close = Cf[t]; open = O[t]; avg proxy = (O+H+L+C)/4 on t.
  No true VWAP in cache: bs amt is unadjusted CNY while O/H/L/C are adjusted, so
  amt/volume is not on the adjusted price scale -> avg proxy labelled 未核实, not VWAP.
  Missing/nonpositive O/H/L -> fall back to Cf[t] for that component, counted.
Return accounting: entry P-equivalent = P[t]*entry_price/Cf[t]; exit r=P[exit]/that-1;
daily mark likewise. Exit rule/price unchanged in all arms. Same rng seeds 0..29 and
same pick logic in every arm (paired); eligibility unchanged (traded, not sealed
limit-up at t close, elig[t]) so A arms share the identical trade set; B arms may differ
only via gate timing. Diagnostics: entry-price discount vs close, open gap>=+9.5%
(potential unfillable auction) share, fallback counts.
T+1 note: signal at T close, all entries on t=T+1, exit >=t+10: no same-day sell;
close entry is next-day close (not signal-day close), order must be placed before the
close print (MOC-like fill assumed, 未核实); gate above[t] for close_A is only
approximately knowable near the close (intraday estimate), strict version is close_B.
"""
import os, datetime as dt, hashlib
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"SHA256 {f} {hashlib.sha256(open(f,'rb').read()).hexdigest()}")

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
print(f"DATA v2: T={T} N={N} days {days[0]}..{days[-1]}")

main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
Of = np.where(np.isfinite(O) & (O > 0), O, Cf)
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
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
mask = elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20

# entry-price ratio vs close on day t (adjusted scale)
RATIO = {
    "close": np.ones_like(Cf),
    "open": Of / Cf,
    "avg": ((Of + Hf + Lf + Cf) / 4.0) / Cf,
}
S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days) gate_open_A={int(above[S:E].sum())}/{(E-S)} "
      f"gate_open_B={int(above[S-1:E-1].sum())}/{(E-S)}")

def run(price="close", gate_lag=0, K=8, Hd=10, costs=(0.0025, 0.005, 0.01),
        nsim=30, start=S, end=E):
    ratio = RATIO[price]
    cold = [None]*T
    for t in range(start, end):
        idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx): cold[t] = idx
    nc = len(costs); fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves = []; occ = np.zeros((nsim, end-start+1))
    trades = []  # (entry_t, i, gross_r, open_ratio, avg_ratio, gap)
    for k in range(nsim):
        rngc = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; entP = [0.0]*K; exd = [0]*K
        eq = np.zeros((end-start+1, nc)); tl = 0
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    r = P[t, i]/entP[j] - 1
                    cap[j] *= (1 + r - np.array(costs)); hold[j] = -1; tl += 1
            gate = above[t-gate_lag] if t-gate_lag >= 0 else False
            if t < end and gate and cold[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cold[t] if i not in held]
                    pick = list(rngc.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                    for j, i in zip(free, [int(x) for x in pick]):
                        hold[j] = i; entP[j] = P[t, i]*ratio[t, i]; exd[j] = t+Hd
                        if k == 0 or True:
                            trades.append((t, i, P[min(t+Hd, end), i]/entP[j]-1))
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/entP[j]
            eq[t-start] = v.sum(0); occ[k, t-start] = sum(1 for h in hold if h >= 0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0); ntr[k] = tl
        curves.append(eq)
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves), occ=occ, trades=trades)

def summ(o, ci=1):
    f = o["fin"][:, ci]
    return dict(med=round(float(np.median(f)), 3), p10=round(float(np.percentile(f, 10)), 3),
                p90=round(float(np.percentile(f, 90)), 3),
                mdd_med=round(float(np.median(o["mdd"][:, ci])), 3), ntr=int(np.median(o["ntr"])))

ARMS = [("close_A_gate_t(=62)", "close", 0), ("open_A_gate_t_diag", "open", 0),
        ("avg_A_gate_t_diag", "avg", 0), ("close_B_gate_lag1", "close", 1),
        ("open_B_gate_lag1_exec", "open", 1), ("avg_B_gate_lag1_proxy", "avg", 1)]
res = {}
for tag, price, lag in ARMS:
    o = run(price, lag); res[tag] = o
    print(f"FULL {tag}: 0.25%={summ(o,0)} 0.5%={summ(o,1)} 1%={summ(o,2)} occ_mean={o['occ'].mean():.2f}", flush=True)

base = res["close_A_gate_t(=62)"]
for tag, _, _ in ARMS[1:]:
    o = res[tag]
    for ci, cl in ((0, '0.25%'), (1, '0.5%'), (2, '1%')):
        dd_ = o['fin'][:, ci] - base['fin'][:, ci]
        print(f"PAIRED {tag}-close_A cost {cl}: diff_med={np.median(dd_):.3f} "
              f"ratio_med={np.median(o['fin'][:,ci]/base['fin'][:,ci]):.3f} share_seeds_above={np.mean(dd_>0):.3f}")
# price-only paired within B
for tag in ("open_B_gate_lag1_exec", "avg_B_gate_lag1_proxy"):
    o, b = res[tag], res["close_B_gate_lag1"]
    dd_ = o['fin'][:, 1] - b['fin'][:, 1]
    print(f"PAIRED {tag}-close_B cost 0.5%: diff_med={np.median(dd_):.3f} "
          f"ratio_med={np.median(o['fin'][:,1]/b['fin'][:,1]):.3f} share_seeds_above={np.mean(dd_>0):.3f}")

# entry-price diagnostics on baseline trade set (pooled seeds, overlapping, not independent)
tr = base['trades']; tt = np.array([x[0] for x in tr]); ii = np.array([x[1] for x in tr])
oratio = RATIO['open'][tt, ii]; aratio = RATIO['avg'][tt, ii]
gap = Of[tt, ii]/Cf[tt-1, ii] - 1
o_bad = ~(np.isfinite(O[tt, ii]) & (O[tt, ii] > 0)); h_bad = ~np.isfinite(H[tt, ii]); l_bad = ~np.isfinite(L[tt, ii])
print(f"ENTRYDIAG base trades pooled n={len(tr)} open/close-1 mean={np.mean(oratio-1):.5f} med={np.median(oratio-1):.5f} "
      f"p10={np.percentile(oratio-1,10):.5f} p90={np.percentile(oratio-1,90):.5f} share_open<close={np.mean(oratio<1):.4f}")
print(f"ENTRYDIAG avgproxy/close-1 mean={np.mean(aratio-1):.5f} med={np.median(aratio-1):.5f} "
      f"p10={np.percentile(aratio-1,10):.5f} p90={np.percentile(aratio-1,90):.5f} share_avg<close={np.mean(aratio<1):.4f}")
print(f"ENTRYDIAG open gap vs prev close mean={np.mean(gap):.5f} med={np.median(gap):.5f} "
      f"share_gap>=+9.5%={np.mean(gap>=0.095):.4f} share_gap<=-9.5%={np.mean(gap<=-0.095):.4f} "
      f"fallback O/H/L={o_bad.sum()}/{h_bad.sum()}/{l_bad.sum()}")
for tag, _, _ in ARMS:
    g = np.array([x[2] for x in res[tag]['trades']])
    print(f"TRADEGROSS {tag}: n={len(g)} mean={g.mean():.5f} med={np.median(g):.5f} win={np.mean(g>0):.4f} "
          f"(gross, exit at t+10 close no defer adj in this diag)")

ddays = np.array(days[S:E+1])
for tag, _, _ in ARMS:
    cur = res[tag]['curves'][:, :, 1]; yr = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in ddays])[0]
        i0 = max(idx[0]-1, 0); rr = cur[:, idx[-1]]/cur[:, i0]-1 if y > 2021 else cur[:, idx[-1]]-1
        yr[y] = (round(float(np.median(rr)), 3), round(float(np.percentile(rr, 10)), 3))
    print(f"YEARLY {tag} 0.5% med/p10: {yr}")

for seg, a, b in (("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")):
    s0 = days.index(next(x for x in days if x >= a)); e0 = max(i for i, x in enumerate(days) if x <= b)
    for tag, price, lag in ARMS:
        o = run(price, lag, start=s0, end=e0)
        print(f"SEGMENT {seg} {tag} standalone 0.5%: {summ(o,1)}", flush=True)

def weekly(o, ci=1):
    cur = o['curves'][:, :, ci]; out = {}
    lr = np.diff(np.log(cur), axis=1)
    for i, x in enumerate(ddays[1:]):
        key = dt.date.fromisoformat(x).isocalendar()[:2]
        out[key] = out.get(key, 0) + lr[:, i]
    return np.array([out[k] for k in sorted(out)])
wb = weekly(base)
wk = {}
for i, x in enumerate(ddays[1:]):
    key = dt.date.fromisoformat(x).isocalendar()[:2]; wk[key] = wk.get(key, 0) + mret[S+1+i]
br = np.array([wk[k] for k in sorted(wk)])
for tag, _, _ in ARMS:
    w = weekly(res[tag])
    t1, p1 = stats.ttest_1samp(w.mean(1)-br, 0)
    line = f"WEEKLY {tag} vs EQW: n={len(br)} mean_diff={np.mean(w.mean(1)-br):.5f} t={t1:.2f} p={p1:.4f}"
    if tag != "close_A_gate_t(=62)":
        t2, p2 = stats.ttest_1samp(w.mean(1)-wb.mean(1), 0)
        line += f" | vs close_A: mean_diff={np.mean(w.mean(1)-wb.mean(1)):.5f} t={t2:.2f} p={p2:.4f}"
    print(line)
lv = np.cumprod(1+mret[S+1:E+1]); pk = np.maximum.accumulate(lv)
print(f"BENCH main-board EQW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")
print("NOTE: avg=(O+H+L+C)/4 proxy, no VWAP (amt unadjusted vs adjusted prices) 未核实; "
      "open auction fill/queue 未核实; close MOC-like fill 未核实; A open/avg diagnostic (gate above[t] "
      "not knowable at open, avg ex post); B gate above[t-1] executable timing; pooled trades overlap seeds.")
