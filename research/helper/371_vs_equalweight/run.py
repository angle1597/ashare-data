#!/usr/bin/env python3
"""Item 371: rule-62 (H=10, frozen) vs full main-board equal-weight, same window.
62 engine identical to 349_hold_grid/run.py H=10 (anchor 0.5% med 2.535):
 main board incl delisted, PIT isST excluded, listed>=120d, close>=3,
 no |R|>25% prior 60d; signal t-1 G1 r20 pct>0.6 / G2 amt20 pct<=0.2 /
 G3 off60 pct<=0.2; G4 entry-day main-board EW level>20d MA (349 mret def);
 buy t close (traded, not sealed LU), hold 10d, sell close (sealed LD/
 suspension defer), 8 slots, seeds 0..29, costs 0.25/0.5/1% roundtrip,
 window 2021-01-04..2026-11-30. Paper only.
Equal-weight (EW) primary = 359 calibre: elig_ew[t]=main & valid[t-1] &
 ~ISST[t-1] & Cf[t-1]>=3 & valid[t], valid=finite close & |R|<=25%;
 daily EW return = cross-sectional mean of R[t] over elig_ew[t], i.e.
 DAILY REBALANCED to equal weight (not buy-and-hold), NO cost, includes
 delisted names while valid (a delisting crash day with |R|>25% or missing
 close drops out that day -> EW optimistic, unquantified). 359 printed
 terminal 1.3380 includes ew_r[S] (2021-01-04 return vs prior close);
 strategy starts in cash at S close and cannot earn it, so primary synced
 EW excludes day S; both printed. 349-style bench (main&traded&~bad, no
 ST/price filter) also printed for reconciliation (1.346).
Weekly excess = weekly log return of 62 minus weekly log return of EW,
 ISO calendar weeks. Information ratio IR = mean(weekly excess) /
 std(weekly excess, ddof=1) * sqrt(52). t = mean/(std/sqrt(n_weeks));
 Newey-West lag-4 t also printed (overlapping 10d holds autocorrelate).
Cash/position decomposition: w[t-1]=actual invested value share of 62 at
 prior close (seed-mean). Exposure-matched EW daily return = w[t-1]*ew_r[t]
 (rest cash, 0%). Weekly log diffs: total = strat-EW;
 exposure/gate-cash = expEW-EW; selection(+costs) = strat-expEW.
Yearly/segment excess from the CONTINUOUS full run (median seed factor);
 standalone segment/year restarts also printed (pseudo-OOS, params chosen
 full-sample, NOT rolling OOS). Trials: 1 fixed rule, no search this item.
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
# 349 mret (gate + reconciliation bench): main & traded & ~bad, no ST/price filter
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
# 359 EW
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
elig_ew = np.zeros_like(valid)
elig_ew[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
cnt = elig_ew.sum(axis=1)
ew_r = np.where(cnt > 0, np.where(elig_ew, R, 0).sum(axis=1)/np.maximum(cnt, 1), 0.0); ew_r[0] = 0.0
S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days) gate_open={int(above[S:E].sum())} gate_closed={int((~above[S:E]).sum())}")
print(f"FUNNEL elig_per_day={elig[S-1:E-1].sum()/(E-S-1):.1f} mask62_per_day={mask[S-1:E-1].sum()/(E-S-1):.2f} ew_elig_per_day={cnt[S+1:E+1].mean():.1f}")
exec_t = traded & ~luS & elig
cand = [None]*T
for t in range(S, E):
    idx = np.where(mask[t-1] & exec_t[t])[0]
    if len(idx): cand[t] = idx
print(f"FUNNEL cand62_gateopen_total={sum(len(cand[t]) for t in range(S,E) if above[t] and cand[t] is not None)} cand_days_gateopen={sum(1 for t in range(S,E) if above[t] and cand[t] is not None)}")

def run_port(Hd=10, seeds=range(30), start=S, end=E, K=8, costs=(0.0025, 0.005, 0.01)):
    costs = np.array(costs); nc = len(costs)
    fin = np.zeros((len(seeds), nc)); mdd = np.zeros((len(seeds), nc)); ntr = np.zeros(len(seeds))
    curves = []; occ = np.zeros((len(seeds), end-start+1)); invw = np.zeros((len(seeds), end-start+1))
    for si, seed in enumerate(seeds):
        rng = np.random.default_rng(seed)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((end-start+1, nc)); tl = 0
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    cap[j] *= (1+P[t, i]/P[ent[j], i]-1-costs); tl += 1; hold[j] = -1
            if t < end and above[t] and cand[t] is not None and len(cand[t]):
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
            invw[si, t-start] = sum(v[j, 1] for j in range(K) if hold[j] >= 0)/eq[t-start, 1]
        fin[si] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[si] = (eq/pk-1).min(0)
        curves.append(eq); ntr[si] = tl
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves), occ=occ, invw=invw)

def summ(o, ci):
    f = o["fin"][:, ci]
    return (f"med={np.median(f):.3f} p10={np.percentile(f,10):.3f} p90={np.percentile(f,90):.3f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.3f} ntr_med={int(np.median(o['ntr']))}")

# --- EW benchmarks ---
def ew_stats(r, a, b, lab):  # returns over days a..b inclusive (r[t] earned on day t)
    lv = np.cumprod(1+r[a:b+1]); pk = np.maximum.accumulate(lv)
    print(f"{lab} fin={lv[-1]:.4f} mdd={(lv/pk-1).min():.4f} ndays={b-a+1}")
    return lv[-1]
ew_stats(ew_r, S, E, "EW359_as_printed_incl_Sday")
ew_fin = ew_stats(ew_r, S+1, E, "EW359_synced_excl_Sday PRIMARY")
ew_stats(mret, S+1, E, "BENCH349_style_recon")

o = run_port()
for ci, c in enumerate(["0.25%", "0.5%", "1%"]):
    print(f"R62 FULL cost={c}: {summ(o,ci)} occ_mean={o['occ'].mean():.2f} invw_mean={o['invw'].mean():.3f} cashw_mean={1-o['invw'].mean():.3f}")
print(f"R62 vs EWsynced ratio_med_cost0.5={np.median(o['fin'][:,1])/ew_fin:.3f} excess_pp_med={np.median(o['fin'][:,1])-ew_fin:.3f}")

# --- weekly series (ISO weeks), days S+1..E ---
dd = days[S:E+1]
wk_keys = [dt.date.fromisoformat(x).isocalendar()[:2] for x in dd[1:]]
weeks = sorted(set(wk_keys)); widx = {k: i for i, k in enumerate(weeks)}
def weekly_from_daily_log(lr):  # lr aligned to dd[1:] (days S+1..E), shape (..., n)
    out = np.zeros(lr.shape[:-1] + (len(weeks),))
    for i, k in enumerate(wk_keys): out[..., widx[k]] += lr[..., i]
    return out
ew_wk = weekly_from_daily_log(np.log1p(ew_r[S+1:E+1]))
# exposure-matched EW: w[t-1] seed-mean invested weight (0.5% curve) x ew_r[t]
wmean = o["invw"].mean(0)  # aligned dd, wmean[i] at close of dd[i]
exp_r = wmean[:-1]*ew_r[S+1:E+1]
exp_wk = weekly_from_daily_log(np.log1p(exp_r))
exp_fin = float(np.prod(1+exp_r)); lv = np.cumprod(1+exp_r); pk = np.maximum.accumulate(lv)
print(f"EXPEW exposure-matched fin={exp_fin:.4f} mdd={(lv/pk-1).min():.4f} w_mean={wmean.mean():.3f}")

def ir_t(x, lab):
    x = np.asarray(x, float); n = len(x); mu = x.mean(); sd = x.std(ddof=1)
    ir = mu/sd*np.sqrt(52); t = mu/(sd/np.sqrt(n)); p = 2*stats.t.sf(abs(t), n-1)
    # Newey-West lag4
    xc = x-mu; s = (xc@xc)/n
    for lag in range(1, 5):
        s += 2*(1-lag/5)*((xc[lag:]@xc[:-lag])/n)
    t_nw = mu/np.sqrt(max(s, 1e-18)/n)
    ac1 = np.corrcoef(x[:-1], x[1:])[0, 1] if n > 2 else np.nan
    print(f"{lab} n_weeks={n} mean_wk_logexcess={mu:.5f} std={sd:.5f} IR={ir:.3f} t={t:.2f} p={p:.4f} t_NW4={t_nw:.2f} ac1={ac1:.3f} winshare={np.mean(x>0):.3f}")
    return ir, t

for ci, c in enumerate(["0.25%", "0.5%", "1%"]):
    lr = np.diff(np.log(np.maximum(o["curves"][:, :, ci], 1e-12)), axis=1)
    wk = weekly_from_daily_log(lr)
    ir_t(wk.mean(0)-ew_wk, f"WEEKLY cost={c} seedmean_vs_EW")
    if ci == 1:
        per_ir = []; per_t = []
        for si in range(30):
            x = wk[si]-ew_wk; per_ir.append(x.mean()/x.std(ddof=1)*np.sqrt(52))
            per_t.append(x.mean()/(x.std(ddof=1)/np.sqrt(len(x))))
        print(f"WEEKLY cost=0.5% per-seed IR med={np.median(per_ir):.3f} p10={np.percentile(per_ir,10):.3f} p90={np.percentile(per_ir,90):.3f} "
              f"t med={np.median(per_t):.2f} p10={np.percentile(per_t,10):.2f} p90={np.percentile(per_t,90):.2f}")
        wk05 = wk
# decomposition (0.5%, seed-mean weekly)
strat_wk = wk05.mean(0)
ir_t(strat_wk-ew_wk, "DECOMP total strat-EW")
ir_t(exp_wk-ew_wk, "DECOMP exposure_gatecash expEW-EW")
ir_t(strat_wk-exp_wk, "DECOMP selection_incl_cost strat-expEW")
print(f"DECOMP terminal strat_med={np.median(o['fin'][:,1]):.4f} expEW={exp_fin:.4f} EW={ew_fin:.4f} "
      f"log_total={np.log(np.median(o['fin'][:,1])/ew_fin):.4f} log_exposure={np.log(exp_fin/ew_fin):.4f} log_selection_resid={np.log(np.median(o['fin'][:,1])/exp_fin):.4f}")

# --- segments & years: continuous factors + weekly stats; standalone restarts ---
def seg_bounds(a, b):
    return days.index(next(x for x in days if x >= a)), max(i for i, x in enumerate(days) if x <= b)
def period(lab, a, b):
    s0, e0 = seg_bounds(a, b); e0 = min(e0, E)
    # continuous factor: curve index s0-S .. e0-S (for first period s0=S, eq=1)
    base_i = max(s0-S-1, 0) if s0 > S else 0
    fac = o["curves"][:, e0-S, 1]/o["curves"][:, base_i, 1]
    ewf = float(np.prod(1+ew_r[max(s0, S+1):e0+1]))
    expf = float(np.prod(1+exp_r[max(s0, S+1)-S-1:e0-S]))
    sel = [i for i, k in enumerate(weeks) if a[:4] <= str(k[0]) <= b[:4]]
    # week selection by week-start date instead: rebuild from wk_keys dates
    wsel = []
    seen = {}
    for i, x in enumerate(dd[1:]):
        seen.setdefault(wk_keys[i], x)
    for i, k in enumerate(weeks):
        if a <= seen[k] <= b: wsel.append(i)
    x = (strat_wk-ew_wk)[wsel]
    print(f"PERIOD {lab} {days[s0]}..{days[e0]} cont62_med={np.median(fac):.4f} cont62_p10={np.percentile(fac,10):.4f} cont62_p90={np.percentile(fac,90):.4f} "
          f"EW={ewf:.4f} expEW={expf:.4f} excess_ratio_med={np.median(fac)/ewf-1:.4f} excess_pp_med={np.median(fac)-ewf:.4f} occ_mean={o['occ'][:, s0-S:e0-S+1].mean():.2f} invw_mean={o['invw'][:, s0-S:e0-S+1].mean():.3f}")
    ir_t(x, f"PERIOD {lab} weekly_vs_EW")
    os_ = run_port(start=s0, end=e0)
    print(f"PERIOD {lab} standalone: " + " | ".join(f"{c} {summ(os_,ci)}" for ci, c in enumerate(["0.25%", "0.5%", "1%"])) +
          f" occ={os_['occ'].mean():.2f}")
period("2021-23", "2021-01-04", "2023-12-29")
period("2024-26", "2024-01-02", "2026-11-30")
for y in range(2021, 2027):
    period(str(y), f"{y}-01-01", f"{y}-12-31")

print(f"TRIALS 1 fixed rule (62 H=10 frozen in 349), no parameter search this item; EW daily-rebalanced no-cost is a "
      f"favourable-to-bench convention (real EW turnover cost 未核实); 62 close-price slippage 未核实; "
      f"yearly/segment standalone=pseudo-OOS not rolling OOS; weekly t assumes iid, NW4 shown. Elapsed {time.time()-t0:.0f}s. Paper only.")
