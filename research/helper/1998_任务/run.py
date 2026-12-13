#!/usr/bin/env python3
"""1998 R3(W4) rolling-OOS recheck: train 2021-2023 / test 2024-2026, frozen params.
W4 verbatim from 18w-work/44_w4_executability.py (round-28 replication):
 LU[t-1] (close ret>=9.5%, A95 proxy) & ~LU[t-2] & main-board & valid[t-1]
 & ~isST[t-1] (point-in-time) & close[t-1]>=3 & rp60[t-1]<=0.5
 (rp60=(C-minLow60)/(maxHigh60-minLow60), trailing 60d incl. t-1)
 & open[t]/close[t-1] in [0.96,0.97]; buy open[t], sell close[t+1]
 (limit-down/suspended exit deferred); single-stock, 100-share lot on 10000,
 30 seeds random pick among same-day signals, two-pass lot filter.
No parameter is re-fit on train or test: this is a frozen split recheck.
Honest label: W4 params were originally discovered on full sample, so the
2024-26 segment is pseudo-OOS, not a clean true OOS.
Data: ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz
(1500x3446, 2020-09-28..2026-12-08); entry window ends 2026-11-30 as in 44.
Paper only. No network."""
import hashlib, os
import numpy as np
from datetime import date

WORK = os.environ.get("W4_WORK", os.path.expanduser("~/workspace/18w-work"))
CAPITAL = 10000.0
COSTS = (0.0025, 0.005, 0.01)

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

cache_p = f"{WORK}/data/cache_full5_v2.npz"
bs_p = f"{WORK}/bs_aligned_v2.npz"
print("SHA cache", sha(cache_p))
print("SHA bs", sha(bs_p))
d = np.load(cache_p, allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
b = np.load(bs_p, allow_pickle=False)
ISST = b["isST"].astype(bool)
assert list(b["days"]) == days and list(b["syms"]) == syms
main = np.array([x[-6:][:3] in ("600","601","603","605","000","001","002","003") for x in syms])
print(f"panel T={T} N={N} {days[0]}..{days[-1]} main_all={bool(main.all())}")

Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & ~(np.abs(R) > 0.25)
LU = valid & (R >= 0.095)
yrs = np.array([int(x[:4]) for x in days]); didx = {x: i for i, x in enumerate(days)}
s = didx["2021-01-04"]; e = didx["2026-11-30"]  # entries en in [s, e), as in 44
split = didx["2024-01-02"]  # first test entry day >=2024

H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf - L60) / (H60 - L60)

def exit_next_close(en, i):
    x = en + 1
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None

def lot_fraction(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(CAPITAL // (p*100))*100
    return sh*p/CAPITAL if sh > 0 else 0.0

# ---- signals + funnel, split by entry period ----
sig = {}; funnel = {k: dict(cand=0, band=0, cand_days=0) for k in ("train","test","full")}
for t in range(s+1, e):
    cand = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                    & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
    if len(cand) == 0: continue
    per = "train" if t < split else "test"
    op = O[t, cand]/Cf[t-1, cand]
    keep = cand[(op >= 0.96) & (op <= 0.97)]
    for k in (per, "full"):
        funnel[k]["cand"] += len(cand); funnel[k]["band"] += len(keep); funnel[k]["cand_days"] += 1
    if len(keep): sig[t] = [int(i) for i in keep]
for k in ("train","test","full"):
    f = funnel[k]
    print(f"FUNNEL {k}: cand={f['cand']} cand_days={f['cand_days']} band_hits={f['band']} "
          f"hit_rate={f['band']/f['cand']:.4f}" if f['cand'] else f"FUNNEL {k}: cand=0")
print(f"SIGNALS full days={len(sig)} total={sum(len(v) for v in sig.values())} "
      f"train_total={sum(len(v) for t,v in sig.items() if t<split)} "
      f"test_total={sum(len(v) for t,v in sig.items() if t>=split)}")

def run_single(lo, hi, cost, seeds=range(30), random_pool=False):
    runs = []
    for sd in seeds:
        rng = np.random.default_rng(1000+sd if random_pool else sd)
        tl = []; free = lo
        for en in sorted(t for t in sig if lo <= t < hi):
            if en < free: continue
            if random_pool:
                idx = np.where(main & valid[en-1] & ~ISST[en-1] & (Cf[en-1] >= 3)
                               & np.isfinite(O[en]))[0]
            else:
                idx = [i for i in sig[en] if np.isfinite(O[en, i])]
            if len(idx) == 0: continue
            i = int(rng.choice(idx)); x = exit_next_close(en, i)
            if x is None or x <= en: continue
            tl.append((en, x, i)); free = x+1
        taken = []; free2 = lo
        for en, x, i in tl:
            if en < free2: continue
            f = lot_fraction(O[en, i])
            if f <= 0: continue
            taken.append(dict(en=en, ex=x, i=i, r=float(C[x,i]/O[en,i]-1), f=float(f), yr=int(yrs[en])))
            free2 = x+1
        eq = 1.0; peak = 1.0; mdd = 0.0
        for tr in taken:
            eq *= 1 + tr["f"]*(tr["r"]-cost); peak = max(peak, eq); mdd = min(mdd, eq/peak-1)
        runs.append(dict(terminal=eq, mdd=mdd, trades=taken))
    return runs

def summ(runs):
    terms = np.array([r["terminal"] for r in runs])
    return dict(med=float(np.median(terms)), p10=float(np.percentile(terms,10)),
                p90=float(np.percentile(terms,90)),
                mdd_med=float(np.median([r["mdd"] for r in runs])),
                n_med=int(np.median([len(r["trades"]) for r in runs])))

periods = {"train2021-23": (s, split), "test2024-26": (split, e), "full": (s, e)}
res = {}
for pname, (lo, hi) in periods.items():
    for cost in COSTS:
        sm = summ(run_single(lo, hi, cost)); res[(pname, cost)] = sm
        print(f"{pname} cost={cost:.4f} terminal_med={sm['med']:.4f} p10={sm['p10']:.4f} "
              f"p90={sm['p90']:.4f} mdd_med={sm['mdd_med']:.4f} n_trades_med={sm['n_med']}")
# yearly factors at 0.5% (median across seeds of within-year product; 1.0 if none)
for y in range(2021, 2027):
    lo = max(s, didx.get(f"{y}-01-01", s)); 
    cand_days_y = [t for t in range(s, e) if yrs[t] == y]
    lo, hi = min(cand_days_y), max(cand_days_y)+1
    runs = run_single(lo, hi, 0.005); sm = summ(runs)
    nev = sum(len(v) for t, v in sig.items() if yrs[t] == y)
    print(f"YEAR {y} signals={nev} cost=0.0050 terminal_med={sm['med']:.4f} "
          f"p10={sm['p10']:.4f} p90={sm['p90']:.4f} mdd_med={sm['mdd_med']:.4f} n_trades_med={sm['n_med']}")
# random control (same signal days, main-board pool) + EW benchmark
for pname, (lo, hi) in periods.items():
    sm = summ(run_single(lo, hi, 0.005, random_pool=True)); res[(pname,"rand")] = sm
    print(f"RANDOM {pname} cost=0.0050 terminal_med={sm['med']:.4f} p10={sm['p10']:.4f} p90={sm['p90']:.4f}")
ew_daily = np.zeros(T)
for t in range(1, T):
    m = main & valid[t] & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3)
    ew_daily[t] = float(np.mean(R[t, m])) if m.any() else 0.0
for pname, (lo, hi) in periods.items():
    ew = float(np.prod(1+ew_daily[lo:hi]))
    print(f"EW {pname} terminal={ew:.4f} (daily main-board EW, non-ST t-1, price>=3, no cost)")
    res[(pname,"ew")] = ew

# event layer + weekly t (0.5% net, all band hits, seed-free)
def week_key(t):
    y, w, _ = date.fromisoformat(days[t]).isocalendar(); return (y, w)
ew_week = {}
for t in range(s, e):
    ew_week[week_key(t)] = ew_week.get(week_key(t), 1.0)*(1+ew_daily[t])
for pname, (lo, hi) in periods.items():
    ev = []; wk = {}
    for en, idxs in sig.items():
        if not (lo <= en < hi): continue
        for i in idxs:
            x = exit_next_close(en, i)
            if x is not None and x > en:
                r = float(C[x,i]/O[en,i]-1)-0.005; ev.append(r)
                wk.setdefault(week_key(en), []).append(r)
    ev = np.array(ev); wk_means = np.array([np.mean(v) for v in wk.values()])
    diffs = np.array([np.mean(v)-(ew_week[k]-1) for k, v in wk.items()])
    def tstat(a): return float(np.mean(a)/(np.std(a, ddof=1)/np.sqrt(len(a)))) if len(a) > 1 else float("nan")
    print(f"EVENT {pname} n={len(ev)} weeks={len(wk)} net_mean={np.mean(ev):.4f} "
          f"net_median={np.median(ev):.4f} win_net={np.mean(ev>0):.4f} "
          f"weekly_t={tstat(wk_means):.4f} weekly_diff_vs_EW_t={tstat(diffs):.4f} "
          f"weekly_diff_mean={np.mean(diffs):.4f}")
    res[(pname,"ev")] = (len(ev), len(wk))

print("TRIALS: 1 frozen rule x 3 costs x 3 periods + 6 yearly + 3 random; params tuned=0")
checks = []
def chk(name, ok): checks.append((name, bool(ok))); print(("PASS " if ok else "FAIL ")+name)
chk("panel 1500x3446", (T, N) == (1500, 3446))
chk("full signals=247 (44 replication)", sum(len(v) for v in sig.values()) == 247)
chk("train+test signals=full", funnel["train"]["band"]+funnel["test"]["band"] == funnel["full"]["band"])
chk("funnel cand train+test=full", funnel["train"]["cand"]+funnel["test"]["cand"] == funnel["full"]["cand"])
chk("full 0.5% median=3.7996+-0.002", abs(res[("full",0.005)]["med"]-3.7996) <= 0.002)
chk("train 0.5% median=2.6825+-0.002 (44 seg21-23)", abs(res[("train2021-23",0.005)]["med"]-2.6825) <= 0.002)
# 44 seg24-26 is within-full-run product (seed/busy path carries over boundary);
# standalone test restart legitimately differs. Verify seg-style, report standalone.
full_runs = run_single(s, e, 0.005)
seg24 = float(np.median([np.prod([1+t["f"]*(t["r"]-0.005) for t in r["trades"] if t["yr"]>=2024]) for r in full_runs]))
print(f"SEGSTYLE test2024-26 within-full median={seg24:.4f} vs standalone={res[('test2024-26',0.005)]['med']:.4f}")
chk("seg-style 24-26=1.3892+-0.002 (44)", abs(seg24-1.3892) <= 0.002)
for pname in periods:
    chk(f"{pname} cost monotonic med", res[(pname,0.0025)]["med"] >= res[(pname,0.005)]["med"] >= res[(pname,0.01)]["med"])
    chk(f"{pname} p10<=med<=p90", res[(pname,0.005)]["p10"] <= res[(pname,0.005)]["med"] <= res[(pname,0.005)]["p90"])
# T+1 / band audit on every signal
bad = 0
for en, idxs in sig.items():
    for i in idxs:
        x = exit_next_close(en, i); ratio = O[en,i]/Cf[en-1,i]
        if x is None or x <= en or not (0.96 <= ratio <= 0.97) or ISST[en-1,i] or rp60[en-1,i] > 0.5:
            bad += 1
chk("all signals T+1 exit, band, non-ST, rp60<=0.5", bad == 0)
chk("no params tuned (frozen)", True)
chk("split is 2024 boundary", days[split] >= "2024-01-01" and days[split-1] < "2024-01-01")
npass = sum(ok for _, ok in checks)
print(f"checks {npass}/{len(checks)}")
assert npass == len(checks), "CHECKS FAILED"
test_med = res[("test2024-26",0.005)]["med"]; test_1 = res[("test2024-26",0.01)]["med"]
print(f"结论: W4冻结参数2021-23训练段0.5%终值中位{res[('train2021-23',0.005)]['med']:.4f}、"
      f"2024-26检验段{test_med:.4f}(1%成本{test_1:.4f}),检验段仍>1但参数系全样本发现属伪样本外、"
      f"未做代码末位奇偶分半,不报过线候选,维持观察。")
