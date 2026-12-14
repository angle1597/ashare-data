#!/usr/bin/env python3
"""4018 三条主线年度失效检验.
R1=池内分流(9/104), R2=公告窄口(7/8/103), R3=W4(116).
失效年判定(预先写死): 逐年独立重启终值中位<1 或 事件净均值(扣0.5%)<0, 任一成立即失效年;
只有一种口径可得时按该口径判, 缺失年标未核实不判.
R3 真实复跑: 引擎照 18w-work/44_w4_executability.py (round28 W4: 前日涨停/前2日无涨停/
rp60<=0.5/非ST/价>=3, 次日开盘落在前收[0.96,0.97]买, 次日收盘卖(跌停/停牌顺延),
单槽1万整手, 30 seeds 中位). 数据 cache_full5_v2.npz + bs_aligned_v2.npz.
R1/R2 本地引擎不可复现(公告表/分流池引擎不在本地缓存), 解析 HELPER_TODO 既往逐年数字,
标注来源项号, 未复跑未核实, 不编造.
"""
import re, json, warnings
warnings.filterwarnings('ignore')
import numpy as np
from datetime import date

TODO = "/home/hatch/workspace/goals/goal-4/hidden_files/helper-0547-1215/HELPER_TODO.md"
WORK = "/home/hatch/workspace/18w-work"
YEARS = [2021, 2022, 2023, 2024, 2025, 2026]
print("CRITERION failure_year := yearly_restart_terminal_median<1 OR event_net_mean(cost0.5%)<0")

# ---------- parse prior numbers from HELPER_TODO ----------
lines = open(TODO, encoding="utf-8").read().splitlines()
def find(item):
    for l in lines:
        if re.match(rf"^{item}\.", l):
            return l
    raise SystemExit(f"item {item} not found in HELPER_TODO")

l1393 = find(1393); l476 = find(476); l477 = find(477); l1326 = find(1326)
l1402 = find(1402); l766 = find(766); l3047 = find(3047); l327 = find(327)
print("SRC 1393:", l1393)
print("SRC 476:", l476)
print("SRC 477:", l477)
print("SRC 1326:", l1326)
print("SRC 1402:", l1402)
print("SRC 766:", l766)
print("SRC 3047:", l3047)
print("SRC 327:", l327)

m = re.search(r"0\.5%逐年([\d./]+)", l1393)
r1_yearly = [float(x) for x in m.group(1).split("/")]
assert len(r1_yearly) == 6, r1_yearly
print("R1 yearly_restart_terminal@0.5% (src1393, 未复跑未核实):",
      dict(zip(YEARS, r1_yearly)))
print("R1 failure_years:", [y for y, v in zip(YEARS, r1_yearly) if v < 1])

# R2: only rolling-OOS net means 2024/2025/2026 in 476; no yearly terminal anywhere
r2 = {}
for y in (2024, 2025, 2026):
    mm = re.search(rf"{y}净均值([+-][\d.]+)%|{y}([+-][\d.]+)%", l476)
    r2[y] = float(mm.group(1) or mm.group(2)) / 100.0
print("R2 rolling_OOS event_net_mean (src476, 未复跑未核实):", r2,
      " 2021-2023 yearly: 未核实(无逐年数字)")
print("R2 failure_years(known):", [y for y, v in r2.items() if v < 0],
      " overall src1326 merged5227 hold5 net-1.16% weekly_t=-5.42 terminal_median0.0136")

m = re.search(r"逐年([\d./]+)", l766)
w4_prior766 = [float(x) for x in m.group(1).split("/")]
print("R3 prior yearly (src766, 未复跑):", dict(zip(YEARS, w4_prior766)))
print("R3 prior src1402 seg21-23=2.6825 seg24-26=1.2574 year2026=0.8550 weekly_t=1.51")
print("R3 prior src3047 year2026 n=77 net_mean=-0.440% unique negative year")
print("R3 prior src327 net_mean 2021-23=+0.0179 vs 2024-26=+0.0002, 2026=-0.0041/85trades")

# ---------- R3 W4 real rerun ----------
d = np.load(f"{WORK}/data/cache_full5_v2.npz", allow_pickle=False)
O, C, H, L = (d[k].astype(float) for k in "OCHL")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
b = np.load(f"{WORK}/bs_aligned_v2.npz", allow_pickle=False)
ISST = b["isST"].astype(bool)
assert list(b["days"]) == days and list(b["syms"]) == syms
main = np.array([x[-6:][:3] in ("600","601","603","605","000","001","002","003") for x in syms])
print(f"DATA T={T} N={N} {days[0]}..{days[-1]} main_all={bool(main.all())}")

Cf = C.copy()
for t in range(1, T):
    mm = ~np.isfinite(Cf[t]); Cf[t, mm] = Cf[t-1, mm]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
yrs = np.array([int(x[:4]) for x in days]); didx = {x: i for i, x in enumerate(days)}
s, e = didx["2021-01-04"], didx["2026-11-30"]
print(f"WINDOW {days[s]}..{days[e]}")

# rp60: trailing 60d maxH/minL incl current day (44口径), via filled sliding window
from numpy.lib.stride_tricks import sliding_window_view
Hf = np.where(np.isfinite(H), H, -np.inf); Lf = np.where(np.isfinite(L), L, np.inf)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
H60[59:] = sliding_window_view(Hf, 60, axis=0).max(axis=2)
L60[59:] = sliding_window_view(Lf, 60, axis=0).min(axis=2)
H60[~np.isfinite(H60)] = np.nan; L60[~np.isfinite(L60)] = np.nan
rp60 = (Cf - L60) / (H60 - L60)
# self-check vs brute at t=500
assert np.allclose(np.nan_to_num(H60[500], nan=-1),
                   np.nan_to_num(np.nanmax(H[441:501], axis=0), nan=-1))
print("rp60 ready, brute-check t=500 OK")

sig, allpool = {}, {}
for t in range(s+1, e):
    cand = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                    & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
    if len(cand) == 0:
        continue
    op = O[t, cand] / Cf[t-1, cand]
    keep = cand[(op >= 0.96) & (op <= 0.97)]
    if len(keep):
        sig[t] = [int(i) for i in keep]
    allpool[t] = [int(i) for i in np.where(main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3))[0]]
n_sig = sum(len(v) for v in sig.values())
print(f"SIGNALS total={n_sig} days={len(sig)} (44锚 247/186)")

def exit_next_close(en, i):
    x = en + 1
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None

def lot_fraction(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(10_000 // (p*100))*100
    return sh*p/10_000 if sh > 0 else 0.0

def run_single(signals, cost=0.005, seeds=range(30), pool=None):
    """44 two-pass single-slot; pool!=None -> random control from pool."""
    runs = []
    for sd in seeds:
        rng = np.random.default_rng(sd if pool is None else 1000+sd)
        tl, free = [], s
        for en in sorted(signals):
            if en < free or en >= e: continue
            src = signals[en] if pool is None else pool.get(en, [])
            idx = [i for i in src if np.isfinite(O[en, i])]
            if not idx: continue
            i = int(rng.choice(idx)); x = exit_next_close(en, i)
            if x is None or x <= en: continue
            tl.append((en, x, i)); free = x + 1
        taken, free2 = [], s
        for en, x, i in tl:
            if en < free2: continue
            f = lot_fraction(O[en, i])
            if f <= 0: continue
            taken.append(dict(en=en, ex=x, i=i, r=float(C[x, i]/O[en, i]-1),
                              f=float(f), yr=int(yrs[en])))
            free2 = x + 1
        eq = 1.0
        for tr in taken: eq *= 1 + tr["f"]*(tr["r"]-cost)
        runs.append(dict(terminal=float(eq), trades=taken))
    return runs

def med_term(runs): return float(np.median([r["terminal"] for r in runs]))

for cost in (0.0025, 0.005, 0.01):
    runs = run_single(sig, cost=cost)
    terms = np.array([r["terminal"] for r in runs])
    print(f"R3 cost={cost} terminal_median={np.median(terms):.4f} "
          f"p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} "
          f"n_trades_median={int(np.median([len(r['trades']) for r in runs]))}")

runs05 = run_single(sig, cost=0.005)
# segments: product of trade factors within segment, median over seeds (44口径)
for nm, cond in (("21-23", lambda y: y <= 2023), ("24-26", lambda y: y >= 2024)):
    vals = [float(np.prod([1+t["f"]*(t["r"]-0.005) for t in r["trades"] if cond(t["yr"])]))
            if any(cond(t["yr"]) for t in r["trades"]) else np.nan for r in runs05]
    print(f"R3 segment {nm} @0.5% median={np.nanmedian(vals):.4f}")
# max drawdown, median seed trade-equity
mrun = runs05[int(np.argsort([r["terminal"] for r in runs05])[15])]
eq = np.cumprod([1+t["f"]*(t["r"]-0.005) for t in mrun["trades"]])
peak = np.maximum.accumulate(np.r_[1.0, eq]); curve = np.r_[1.0, eq]
print(f"R3 maxDD_median_seed={float(np.min(curve/peak-1)):.4f} median_seed_trades={len(mrun['trades'])}")

rc = run_single(sig, cost=0.005, pool=allpool)
print(f"R3 random_control terminal_median={med_term(rc):.4f} "
      f"increment={med_term(runs05)-med_term(rc):.4f}")

# yearly independent restart + event level
print("R3 YEARLY restart (capital=1 each Jan, entry-year attribution):")
fail = []
for y in YEARS:
    sub = {en: v for en, v in sig.items() if yrs[en] == y}
    ev = []
    for en, idxs in sub.items():
        for i in idxs:
            x = exit_next_close(en, i)
            if x is not None and x > en and np.isfinite(C[x, i]) and np.isfinite(O[en, i]):
                ev.append(float(C[x, i]/O[en, i]-1)-0.005)
    ev = np.array(ev)
    row = {}
    for cost in (0.0025, 0.005, 0.01):
        row[cost] = med_term(run_single(sub, cost=cost)) if sub else float("nan")
    ntr = int(np.median([len(r["trades"]) for r in run_single(sub, cost=0.005)])) if sub else 0
    is_fail = (row[0.005] < 1) or (len(ev) and ev.mean() < 0)
    if is_fail: fail.append(y)
    print(f"  {y} signals={sum(len(v) for v in sub.values())} sig_days={len(sub)} "
          f"trades_median={ntr} restart@0.25%={row[0.0025]:.4f} @0.5%={row[0.005]:.4f} "
          f"@1%={row[0.01]:.4f} event_n={len(ev)} event_net_mean@0.5%={ev.mean():+.4f} "
          f"event_win_net={float(np.mean(ev>0)):.3f} failure={is_fail}")
print("R3 failure_years:", fail)

# weekly t on event net returns (all years)
wk = {}
for en, idxs in sig.items():
    iso = date.fromisoformat(days[en]).isocalendar()
    for i in idxs:
        x = exit_next_close(en, i)
        if x is not None and x > en and np.isfinite(C[x, i]) and np.isfinite(O[en, i]):
            wk.setdefault((iso[0], iso[1]), []).append(float(C[x, i]/O[en, i]-1)-0.005)
wm = np.array([np.mean(v) for v in wk.values()])
print(f"R3 event weeks={len(wm)} weekly_mean={wm.mean():+.4f} "
      f"weekly_t={wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm))):.3f}")
ev_all = np.array([v for vs in wk.values() for v in vs])
print(f"R3 event_all n={len(ev_all)} net_mean@0.5%={ev_all.mean():+.4f} "
      f"gross_mean={ev_all.mean()+0.005:+.4f} win_gross={float(np.mean(ev_all+0.005>0)):.3f}")
print("formal_pass=0")
print("CONCLUSION R1失效年=2021-2026全部六年(1393未复跑); R2已知失效年=2024,2026(476未复跑,2021-23未核实,全期证伪); R3失效年见上复跑结果")
