#!/usr/bin/env python3
"""Item 297: 62 performance in index crash weeks (worst 10% weeks).

62 canonical (items 62/243/289/294): T signal (cold: r20p>0.6, amtp<=0.2,
offp<=0.2), T+1 CLOSE buy, gate = entry-day main-board EQW above its 20d MA,
8 slots, hold 10d, sell close (defer sealed limit-down/halt), no stop.
Universe: main-board prefixes 600/601/603/605/000/001/002/003, incl. delisted,
point-in-time isST excluded, listed>=120d, price>=3, no |R|>25% prior 60d.
Costs {0.25,0.5,1}% round-trip. Seeds 0..29.

INDEX DATA: no local CSI300 (HS300) series found -> proxy = main-board
equal-weight daily return (mret, same series as gate/benchmark), compounded
to ISO weeks. "HS300 unverified, proxy basis" -- do NOT read as HS300.
Crash weeks = bottom decile of proxy weekly returns (count = round(0.1*nwk),
ties by rank). Decomposition crash vs rest: 62 weekly return mean/median
(per-seed weekly returns, median across seeds per week), gate-open day share,
cash weight (free-slot capital / equity, 0.5% cost, median across seeds),
candidate counts (raw signal count pre-gate and gated count, per day),
drawdown contribution (sum of weekly log returns in crash weeks vs rest;
share of all negative weekly log returns; counterfactual compounding ex-crash,
arithmetic only). No parameter search: 1 strategy x 3 costs, decile pre-fixed.
Data: ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz
(daily_bs.parquet is the source panel behind bs_aligned_v2 isST alignment).
"""
import os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
print(f"DATA v2: T={T} N={N} days {days[0]}..{days[-1]}")
print("INDEX HS300 local series: NOT FOUND -> proxy=main-board EQW weekly return (HS300 unverified, proxy basis)")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PREFIX main_board={int(main.sum())}/{N}")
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
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days) gate_open={int(above[S:E].sum())}/{E-S}")

COSTS = (0.0025, 0.005, 0.01)

def cands(pool, start, end):
    out = {}
    for t in range(start, end):
        if not above[t]: continue
        idx = np.where(pool[t-1] & traded[t] & elig[t] & ~luS[t])[0]
        if len(idx): out[t] = [int(i) for i in idx]
    return out

# raw (pre-gate) candidate count per entry day, full window
raw_cnt = np.zeros(E-S+1, dtype=int)
for t in range(S, E):
    raw_cnt[t-S] = int((mask[t-1] & traded[t] & elig[t] & ~luS[t]).sum())
gated_cnt = np.where(above[S:E+1], raw_cnt, 0)

def run(cand, start=S, end=E, nsim=30, K=8, Hd=10):
    nc = len(COSTS); cost_a = np.array(COSTS)[None, :]
    fin = np.zeros((nsim, nc)); mdd = np.zeros_like(fin); ntr = np.zeros(nsim)
    curves = []; cash = np.zeros((nsim, end-start+1)); heldn = np.zeros_like(cash)
    entries = np.zeros((nsim, end-start+1))
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; entP = [1.0]*K; exd = [0]*K
        eq = np.zeros((end-start+1, nc)); ntl = 0
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    cap[j] *= (P[t, i]/entP[j]) - cost_a[0]
                    hold[j] = -1; ntl += 1
            if t < end and t in cand:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = {h for h in hold if h >= 0}
                    cl = [i for i in cand[t] if i not in held]
                    pick = [cl[x] for x in rng.choice(len(cl), len(free), replace=False)] if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = i; entP[j] = P[t, i]; exd[j] = t+Hd
                    entries[k, t-start] = len(pick)
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*(P[t, hold[j]]/entP[j])
            eq[t-start] = v.sum(0)
            free = [j for j in range(K) if hold[j] < 0]
            cash[k, t-start] = cap[free, 1].sum()/eq[t-start, 1] if free else 0.0
            heldn[k, t-start] = K - len(free)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0); ntr[k] = ntl
        curves.append(eq)
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves), cash=cash,
                heldn=heldn, entries=entries, start=start, end=end)

def cell(o, ci):
    f = o["fin"][:, ci]
    return (f"med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.4f}")

cand = cands(mask, S, E)
o = run(cand)
print(f"\nSTRAT62 cand_days={len(cand)} cand_total={sum(len(v) for v in cand.values())} ntr_med={int(np.median(o['ntr']))}")
for ci, c in enumerate(COSTS):
    print(f"GRID cost={c:.2%} {cell(o,ci)}")

# ---- weekly decomposition (ISO weeks; first partial week kept, returns from day S) ----
dd = days[S:E+1]
wk_keys = [dt.date.fromisoformat(x).isocalendar()[:2] for x in dd]
uniq = sorted(set(wk_keys))
wk_end_idx = [max(i for i, k in enumerate(wk_keys) if k == u) for u in uniq]  # into dd
wk_start_idx = [min(i for i, k in enumerate(wk_keys) if k == u) for u in uniq]
nwk = len(uniq)
# proxy weekly return: compound mret over days in week (day S return excluded: mret[S] is vs S-1, belongs to prior close; include from S+1 for first week via prev-end convention)
bench_wk = np.zeros(nwk); prev = -1
for wi, ei in enumerate(wk_end_idx):
    seg = mret[S+prev+1:S+ei+1] if prev >= 0 else mret[S+1:S+ei+1]
    bench_wk[wi] = np.prod(1+seg)-1; prev = ei
# 62 weekly return per seed per cost: eq at week end / eq at prev week end (first: /1.0 at S close approx -> use eq[S] base, label)
strat_wk = np.zeros((30, nwk, 3))
for wi, ei in enumerate(wk_end_idx):
    base = o["curves"][:, wk_end_idx[wi-1], :] if wi > 0 else np.ones((30, 3))
    strat_wk[:, wi, :] = o["curves"][:, ei, :]/base - 1
med_wk = np.median(strat_wk, axis=0)  # (nwk,3)
ncrash = int(round(0.1*nwk))
order = np.argsort(bench_wk)
crash = np.zeros(nwk, bool); crash[order[:ncrash]] = True
print(f"\nWEEKS n={nwk} crash_n={ncrash} crash_threshold_proxy_wk_ret<={bench_wk[order[ncrash-1]]:.4f} "
      f"next={bench_wk[order[ncrash]]:.4f} proxy_wk_mean={bench_wk.mean():.4f} median={np.median(bench_wk):.4f}")
print(f"CRASH_WEEKS {[f'{uniq[i][0]}W{uniq[i][1]:02d}({dd[wk_end_idx[i]]},{bench_wk[i]:+.4f})' for i in range(nwk) if crash[i]]}")

cash_med = np.median(o["cash"], axis=0); held_med = np.median(o["heldn"], axis=0)
ent_med = np.median(o["entries"], axis=0)
def wk_day_agg(arr, how="mean"):
    out = np.zeros(nwk)
    for wi in range(nwk):
        seg = arr[wk_start_idx[wi]:wk_end_idx[wi]+1]
        out[wi] = seg.mean() if how == "mean" else seg.sum()
    return out
gate_wk = wk_day_agg(above[S:E+1].astype(float))
cash_wk = wk_day_agg(cash_med); held_wk = wk_day_agg(held_med)
raw_wk = wk_day_agg(raw_cnt.astype(float)); gated_wk = wk_day_agg(gated_cnt.astype(float))
ent_wk = wk_day_agg(ent_med, "sum")

for label, sel in (("CRASH", crash), ("REST", ~crash)):
    print(f"\n{label} nwk={int(sel.sum())} proxy_wk mean={bench_wk[sel].mean():.4f} median={np.median(bench_wk[sel]):.4f} "
          f"min={bench_wk[sel].min():.4f} max={bench_wk[sel].max():.4f}")
    for ci, c in enumerate(COSTS):
        x = med_wk[sel, ci]
        print(f"{label} strat62 cost={c:.2%} wk_ret mean={x.mean():.4f} median={np.median(x):.4f} "
              f"min={x.min():.4f} max={x.max():.4f} win_rate={(x>0).mean():.4f} "
              f"excess_vs_proxy_mean={(x-bench_wk[sel]).mean():.4f}")
    print(f"{label} gate_open_day_share mean={gate_wk[sel].mean():.4f} median={np.median(gate_wk[sel]):.4f} "
          f"cash_weight mean={cash_wk[sel].mean():.4f} median={np.median(cash_wk[sel]):.4f} "
          f"held_slots mean={held_wk[sel].mean():.4f}")
    print(f"{label} cand_per_day raw mean={raw_wk[sel].mean():.4f} median={np.median(raw_wk[sel]):.4f} "
          f"gated mean={gated_wk[sel].mean():.4f} median={np.median(gated_wk[sel]):.4f} "
          f"entries_per_week_med={ent_wk[sel].mean():.4f}")

# drawdown contribution (0.5% cost, median weekly series; log additive)
for ci, c in enumerate(COSTS):
    lr = np.log1p(med_wk[:, ci])
    neg = lr[lr < 0].sum()
    print(f"\nDDCONTRIB cost={c:.2%} total_log={lr.sum():.4f} crash_log_sum={lr[crash].sum():.4f} "
          f"rest_log_sum={lr[~crash].sum():.4f} crash_share_of_total_log={lr[crash].sum()/lr.sum():.4f} "
          f"crash_share_of_negative_log={lr[crash][lr[crash]<0].sum()/neg:.4f} "
          f"compound_ex_crash={np.exp(lr[~crash].sum()):.4f} compound_crash_only={np.exp(lr[crash].sum()):.4f} "
          f"worst_wk={med_wk[:,ci].min():.4f} worst_wk_is_crash={bool(crash[np.argmin(med_wk[:,ci])])}")
# proxy same
lrb = np.log1p(bench_wk)
print(f"DDCONTRIB proxy total_log={lrb.sum():.4f} crash_log_sum={lrb[crash].sum():.4f} rest_log_sum={lrb[~crash].sum():.4f} "
      f"crash_share_of_negative_log={lrb[crash].sum()/lrb[lrb<0].sum():.4f} compound_ex_crash={np.exp(lrb[~crash].sum()):.4f}")
# week-after-crash (does gate/cash lag matter)
after = np.zeros(nwk, bool); after[1:] = crash[:-1]
for label, sel in (("AFTER_CRASH", after), ("CRASH_OR_AFTER", crash | after)):
    x = med_wk[sel, 1]
    print(f"{label} nwk={int(sel.sum())} strat62 cost=0.50% wk mean={x.mean():.4f} median={np.median(x):.4f} "
          f"proxy mean={bench_wk[sel].mean():.4f} gate_share={gate_wk[sel].mean():.4f} cash={cash_wk[sel].mean():.4f} gated_cand={gated_wk[sel].mean():.4f}")
# crash weeks by year
for y in range(2021, 2027):
    sel = np.array([u[0] == y for u in uniq])
    if sel.sum():
        print(f"YEARWKS {y} nwk={int(sel.sum())} crash={int((sel&crash).sum())} "
              f"strat62_wk_mean_crash={med_wk[sel&crash,1].mean() if (sel&crash).any() else float('nan'):.4f} "
              f"strat62_wk_mean_rest={med_wk[sel&~crash,1].mean():.4f}")

# ---- P2 support: weekly t, yearly, segments, controls, fixed-param ----
def weekly_t(ci):
    a = np.log1p(med_wk[:, ci]); b = np.log1p(bench_wk)
    t, p = stats.ttest_rel(a, b)
    return f"n={nwk} mean_excess_log={np.mean(a-b):.4f} t={t:.2f} p={p:.4f}"
for ci, c in enumerate(COSTS):
    print(f"\nWEEKLY_T cost={c:.2%} {weekly_t(ci)}")
ddarr = np.array(dd)
for ci, c in enumerate(COSTS):
    out = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in ddarr])[0]
        if len(idx) == 0: continue
        i0 = max(idx[0]-1, 0)
        rr = o["curves"][:, idx[-1], ci]/o["curves"][:, i0, ci]-1 if y > 2021 else o["curves"][:, idx[-1], ci]-1
        out[y] = (round(float(np.median(rr)), 4), round(float(np.percentile(rr, 10)), 4))
    print(f"YEARLY cost={c:.2%} med/p10 {out}")
for seg, a, b in (("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")):
    s0 = days.index(next(x for x in days if x >= a)); e0 = max(i for i, x in enumerate(days) if x <= b)
    oo = run(cands(mask, s0, e0), start=s0, end=e0)
    for ci, c in enumerate(COSTS):
        print(f"SEGMENT {seg} cost={c:.2%} {cell(oo,ci)} ntr_med={int(np.median(oo['ntr']))}")
lv = np.cumprod(1+mret[S+1:E+1]); pk = np.maximum.accumulate(lv)
print(f"\nBENCH main-board EQW fin={lv[-1]:.4f} mdd={(lv/pk-1).min():.4f}")
rand = run(cands(elig, S, E))
for ci, c in enumerate(COSTS):
    print(f"RANDOM cost={c:.2%} {cell(rand,ci)} ntr_med={int(np.median(rand['ntr']))} "
          f"sel_med_minus_rand_med={np.median(o['fin'][:,ci])-np.median(rand['fin'][:,ci]):.4f}")
fy = {}
for y in (2023, 2024, 2025, 2026):
    s0 = days.index(next(x for x in days if x >= f"{y}-01-01"))
    e0 = max(i for i, x in enumerate(days) if x <= ("2026-11-30" if y == 2026 else f"{y}-12-31"))
    fy[y] = round(float(np.median(run(cands(mask, s0, e0), start=s0, end=e0)["fin"][:, 1])), 4)
print(f"FIXED-PARAM yearly cost=0.50% {fy} cum={np.prod(list(fy.values())):.4f} (params full-sample, NOT OOS)")
print("\nTRIALS pre-fixed: 1 strategy x 3 costs, crash=bottom decile proxy weeks; no search, no selection")
