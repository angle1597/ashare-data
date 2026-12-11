#!/usr/bin/env python3
"""280: random placebo grand check for 62 / W4 / 41, 1000 same-shape random signals each.

62: NOT rerun here. Cited from helper-245 (actual 1000 baseline + 1000 randA + 1000 randB,
same entry dates / gate / candidate counts; constants below copied from 245 output.txt).
W4 (new, 1000 each): baseline = pick among true W4 candidates on each entry day
(t-1 limit-up >=9.5%, t-2 not, rp60<=0.5, main, PIT non-ST, prev>=3, entry t open
with open/prevclose in [0.96,0.97], exit close en+1 defer missing/limit-down,
single stock 10000, 100-share lot, two-pass sequential; 116_deep/241 engine).
  Placebo A (eligibility-matched): same entry-day set, random main/PIT-non-ST/prev>=3/
  valid(t-1) stock with finite open and buyable gap in (-9.5%,+9.5%), buy open, same exit.
  Placebo B (shape-matched): same, but random stock must also open in [0.96,0.97] band
  that day, excluding true W4 candidates -- isolates limit-up identity beyond low-open shape.
41 (new, 1000 each horizon 20/60/120): event/basket engine verbatim from 256
(incentive-draft announcement, t0 open buy, t0+h close sell, sequential single-stock
basket random pick among same-day events). Placebo: same entry days and same per-day
event counts, identity replaced by random elig41 stock (finite close, prev>=3, non-ST
at t0-1; finite open t0 and finite close t0+h, 256 placebo pool). For the basket,
drawing k same-day placebos and picking one is distributionally identical to drawing
one, so one draw per taken day. Also event-mean placebo: one random identity per
event (1000 reps), mean excess vs real mean excess.
p-value main definition (as 245): share of placebo terminals >= real terminal median
(1000 baseline draws); +1 correction and pairwise P(placebo>=baseline draw) also printed.
Real terminal percentile = 100*(1-p_raw) approx, printed exactly as share below median.
Costs 0.25/0.5/1% roundtrip deducted per trade. No parameter search.
Run: PYTHONPATH=$HOME/.local/lib/python3.12/site-packages:$PYTHONPATH python3 run.py > output.txt 2>&1
Deps: ~/workspace/18w-work v2 panel + bs_aligned; ANN_DIR announcement shards (41).
"""
import glob, math, os, re, time
from collections import defaultdict
from datetime import date
import numpy as np, pandas as pd

t_start = time.time()
W = os.path.expanduser("~/workspace/18w-work")
ANN = os.environ.get("ANN_DIR", os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann"))
NSIM = 1000
COSTS = (0.0025, 0.005, 0.01)

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
T, N = C.shape; di = {x: i for i, x in enumerate(days)}
yrs = np.array([int(x[:4]) for x in days])
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N} numpy={np.__version__}")
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
s0 = di["2021-01-04"]; e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[s0]}..{days[e0]} days={e0-s0+1}")

def quant(v):
    v = np.asarray(v, float)
    return {k: round(float(x), 4) for k, x in zip(
        ("mean","sd","p1","p5","p10","p25","p50","p75","p90","p95","p99","max"),
        [v.mean(), v.std(ddof=1)] + list(np.percentile(v, [1,5,10,25,50,75,90,95,99])) + [v.max()])}

def pvals(base, plac, label):
    base = np.asarray(base, float); plac = np.asarray(plac, float)
    med = float(np.median(base)); p10 = float(np.percentile(base, 10))
    ge = int((plac >= med).sum()); ge10 = int((plac >= p10).sum())
    pair = float(np.mean(plac[:, None] >= base[None, :]))
    z = (med - plac.mean()) / plac.std(ddof=1) if plac.std(ddof=1) > 0 else float("nan")
    print(f"PVALUE {label}: baseline_med={med:.4f} baseline_p10={p10:.4f} "
          f"plac_ge_med={ge}/{len(plac)} p_raw={ge/len(plac):.4f} p_plus1={(ge+1)/(len(plac)+1):.4f} "
          f"real_med_percentile_vs_plac={100*float((plac < med).mean()):.1f} "
          f"plac_ge_baseline_p10={ge10}/{len(plac)} pairwise_P_plac_ge_baseline_draw={pair:.4f} "
          f"z_med_vs_plac={z:.2f} plac_max={plac.max():.4f} med_minus_plac_p99={med-float(np.percentile(plac,99)):.4f} "
          f"med_minus_plac_med={med-float(np.median(plac)):.4f}")
    return med

# ---------------- 62: cited from helper-245, not rerun ----------------
print("CITED62 source=helper-245 actual_nsim=1000 baseline + 1000 randA + 1000 randB (not rerun in 280)")
print("CITED62 baseline cost0.0025/0.005/0.01 med=3.1964/2.6003/1.7194 p10(0.5%)=2.1464 p90(0.5%)=3.2165 ntr_med=675 mdd_med(0.5%)=-0.219")
print("CITED62 randA_eligibility_matched med(0.25/0.5/1%)=1.3016/1.0374/0.6605 p99(0.5%)=2.0496 max(0.5%)=2.7850 ntr_med=726")
print("CITED62 randB_main_nonST med(0.25/0.5/1%)=1.3358/1.0680/0.6841 p99(0.5%)=2.3679 max(0.5%)=3.6864 ntr_med=726")
print("CITED62 PVALUE randA cost0.005: plac_ge_med=1/1000 p_raw=0.0010 p_plus1=0.0020 real_med_percentile=99.9 pairwise=0.0031 z=4.68")
print("CITED62 PVALUE randB cost0.005: plac_ge_med=6/1000 p_raw=0.0060 p_plus1=0.0070 real_med_percentile=99.4 pairwise=0.0082 z=4.00")
print("CITED62 PVALUE randA cost0.0025 p_raw=0.0010 cost0.01 p_raw=0.0010; randB cost0.0025 p_raw=0.0080 cost0.01 p_raw=0.0050")
print("CITED62 seg2021_23 med(0.5%)=1.188 seg2024_26=2.198 weekly_t_vs_mainEQW=1.17 p=0.2422 bench_mainEQW=1.363")

# ---------------- W4 ----------------
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
H60[:60] = np.nan; L60[:60] = np.nan
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf - L60) / (H60 - L60)
# EW daily return as 241 (for weekly t)
elig_ew = np.zeros_like(valid)
elig_ew[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
cnt = elig_ew.sum(axis=1)
ew_r = np.where(cnt > 0, np.where(elig_ew, R, 0).sum(axis=1) / np.maximum(cnt, 1), 0.0); ew_r[0] = 0.0

sig = {}; poolA = {}; poolB = {}
for t in range(2, T):
    if t < s0 or t >= e0: continue  # 241: entry t < 2026-11-30, replicates 247 signals
    cand = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                    & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
    if len(cand):
        op = O[t, cand] / Cf[t-1, cand]
        keep = cand[(op >= 0.96) & (op <= 0.97)]
        if len(keep): sig[t] = [int(i) for i in keep]
for t in sorted(sig):
    base_pool = np.where(main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3)
                         & np.isfinite(O[t]))[0]
    gap = O[t, base_pool] / Cf[t-1, base_pool] - 1
    poolA[t] = base_pool[(gap > -0.095) & (gap < 0.095)]
    band = base_pool[(gap >= -0.04) & (gap <= -0.03)]
    poolB[t] = np.array([i for i in band if i not in set(sig[t])], dtype=int)
nsig = sum(len(v) for v in sig.values())
print(f"W4 signals={nsig} entry_days={len(sig)} cand_per_day_mean={nsig/len(sig):.2f} "
      f"poolA_mean={np.mean([len(v) for v in poolA.values()]):.1f} "
      f"poolB_mean={np.mean([len(v) for v in poolB.values()]):.1f} "
      f"poolB_min={min(len(v) for v in poolB.values())} poolB_empty_days={sum(1 for v in poolB.values() if len(v)==0)}")

def exit_day(en, i, hold=1):
    x = en + hold
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None

def lot_fraction(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(10000.0 // (p*100)) * 100
    return sh*p/10000.0 if sh > 0 else 0.0

def w4_sim(cand_by_day, rng):
    """Two-pass sequential as 241: pass1 pick/free-advance, pass2 lot-fraction filter."""
    tl = []; free = s0
    for en in sorted(cand_by_day):
        if en < free: continue
        idx = cand_by_day[en]
        if len(idx) == 0: continue
        i = int(idx[rng.integers(len(idx))])
        if not np.isfinite(O[en, i]): continue
        x = exit_day(en, i)
        if x is None or x <= en: continue
        tl.append((en, x, i)); free = x + 1
    trades = []; free2 = -1
    for en, x, i in tl:
        if en < free2: continue
        f = lot_fraction(O[en, i])
        if f <= 0: continue
        trades.append((en, x, i, float(C[x, i]/O[en, i]-1), float(f)))
        free2 = x + 1
    return trades

def terminals(trades_list, cost):
    return np.array([float(np.prod([1+f*(r-cost) for _,_,_,r,f in tr])) if tr else 1.0
                     for tr in trades_list])

def mdd_of(trades, cost):
    eq = peak = 1.0; mdd = 0.0
    for _,_,_,r,f in trades:
        eq *= 1+f*(r-cost); peak = max(peak, eq); mdd = min(mdd, eq/peak-1)
    return mdd

w4 = {}
for label, cand, seed in [("baseline", {t: np.array(v) for t, v in sig.items()}, 280001),
                          ("placA", poolA, 280002), ("placB", poolB, 280003)]:
    rng = np.random.default_rng(seed)
    w4[label] = [w4_sim(cand, rng) for _ in range(NSIM)]
    ntr = [len(tr) for tr in w4[label]]
    print(f"W4 {label} nsim={NSIM} seed={seed} ntr_med={int(np.median(ntr))} ntr_mean={np.mean(ntr):.1f}")
    for cost in COSTS:
        term = terminals(w4[label], cost)
        print(f"W4 {label} cost={cost}: quantiles={quant(term)} "
              f"mdd_med={float(np.median([mdd_of(tr, cost) for tr in w4[label]])):.4f}")
for label in ("placA", "placB"):
    for cost in COSTS:
        pvals(terminals(w4["baseline"], cost), terminals(w4[label], cost), f"W4 {label} cost={cost}")
# baseline segments / yearly / weekly t (1000 draws; median-seed weekly as 241)
for lab, yset in [("seg2021_23", {2021,2022,2023}), ("seg2024_26", {2024,2025,2026})]:
    vals = [float(np.prod([1+f*(r-0.005) for en,_,_,r,f in tr if yrs[en] in yset])) if any(yrs[en] in yset for en,_,_,_,_ in tr) else 1.0
            for tr in w4["baseline"]]
    print(f"W4 baseline {lab} cost0.005 med={np.median(vals):.4f} p10={np.percentile(vals,10):.4f} p90={np.percentile(vals,90):.4f}")
for y in range(2021, 2027):
    vals = [float(np.prod([1+f*(r-0.005) for en,_,_,r,f in tr if yrs[en] == y])) if any(yrs[en] == y for en,_,_,_,_ in tr) else 1.0
            for tr in w4["baseline"]]
    print(f"W4 baseline yearly {y} cost0.005 med={np.median(vals):.4f} p10={np.percentile(vals,10):.4f}")
term05 = terminals(w4["baseline"], 0.005)
med_tr = w4["baseline"][int(np.argsort(term05)[NSIM//2])]
def wk_log(trades, cost=0.005):
    out = {}
    for en,_,_,r,f in trades:
        yy, mm, dd = map(int, days[en].split("-")); k = date(yy, mm, dd).isocalendar()[:2]
        out[k] = out.get(k, 0.0) + math.log(max(1e-12, 1+f*(r-cost)))
    return out
A = wk_log(med_tr)
E = {}
for t in range(max(s0,1), min(e0+1, T)):
    yy, mm, dd = map(int, days[t].split("-")); k = date(yy, mm, dd).isocalendar()[:2]
    E[k] = E.get(k, 0.0) + math.log1p(ew_r[t])
ks = sorted(set(A) & set(E)); diff = np.array([A[k]-E[k] for k in ks])
print(f"W4 baseline weekly_t_vs_EW median_seed weeks={len(ks)} mean_diff={diff.mean():.4f} "
      f"t={diff.mean()/(diff.std(ddof=1)/math.sqrt(len(diff))):.2f} bench_EW_terminal={float(np.prod(1+ew_r[s0:e0+1])):.4f}")
ev_r = [float(C[exit_day(en, i), i]/O[en, i]-1) for en, lst in sig.items() for i in lst if exit_day(en, i)]
print(f"W4 event_layer n={len(ev_r)} mean={np.mean(ev_r):.4f} median={np.median(ev_r):.4f} "
      f"win={np.mean(np.array(ev_r)>0):.3f} t={np.mean(ev_r)/(np.std(ev_r,ddof=1)/math.sqrt(len(ev_r))):.2f}")

# ---------------- 41 ----------------
elig41 = np.isfinite(C) & np.vstack([np.zeros((1, N), bool), C[:-1] >= 3]) & ~ISST
mkt41 = np.where(elig41.sum(1) > 0, (R*elig41).sum(1)/np.maximum(elig41.sum(1), 1), 0.0)
print(f"BENCH41 ew gross s0..e0 incl={float(np.prod(1+mkt41[s0:e0+1])):.4f} (256 report 1.3427)")
files = sorted(glob.glob(f"{ANN}/data_raw/ann_raw_*.parquet"))
raw = pd.concat([pd.read_parquet(f, columns=["code","title","type_name","notice_date",
                                              "display_time","ei_time"]) for f in files],
                ignore_index=True)
tt_, tn = raw.title.fillna(""), raw.type_name.fillna("")
draft = raw[tn.str.contains("股权激励计划") & tt_.str.contains("草案")].copy()
draft = draft[~draft.title.str.contains("员工持股", na=False)].copy()
print(f"ANN41 raw={len(raw)} draft_excl_esop={len(draft)}")
def signal_date(row):
    ts = ""
    for col in ("ei_time", "display_time"):
        v = str(row.get(col) or "").strip().replace("T", " ")
        mm = re.match(r"(\d{4}-\d{2}-\d{2})[ ](\d{2}:\d{2}:\d{2})", v)
        if mm: ts = f"{mm.group(1)} {mm.group(2)}"; break
        mm = re.match(r"(\d{4}-\d{2}-\d{2})", v)
        if mm: ts = f"{mm.group(1)} 15:00:00"; break
    if not ts:
        nd = str(row.get("notice_date") or "")[:10]
        ts = f"{nd} 15:00:00" if nd else ""
    if not ts: return None
    dd, tm = ts[:10], ts[11:19]
    if tm < "09:15:00" and dd in di: return dd
    nxt = [x for x in days if x > dd]
    return nxt[0] if nxt else None
draft["signal_date"] = draft.apply(signal_date, axis=1)
draft["code6"] = draft.code.astype(str).str.zfill(6)
draft["is_summary"] = draft.title.str.contains("摘要", na=False).astype(int)
draft = draft.sort_values(["signal_date", "code6", "is_summary"]).drop_duplicates(
    ["code6", "signal_date"], keep="first")
ci = {s[-6:]: i for i, s in enumerate(syms)}
recs = []; skips = defaultdict(int)
for _, r in draft.iterrows():
    sd = str(r.signal_date)[:10]
    if sd not in di or r.code6 not in ci: skips["not_in_calendar_or_universe"] += 1; continue
    t, i = di[sd], ci[r.code6]
    if t-21 < 0 or t+20 >= T: skips["incomplete_window20"] += 1; continue
    if not (s0 <= t <= e0): skips["outside_window"] += 1; continue
    prev = C[t-1, i]
    if not np.isfinite(prev) or prev < 3: skips["prev_lt3_or_missing"] += 1; continue
    if ISST[t-1, i]: skips["st_pit_tminus1"] += 1; continue
    if not main[i]: skips["non_main_board"] += 1; continue
    gap = O[t, i]/prev-1 if np.isfinite(O[t, i]) else np.nan
    buyable = bool(np.isfinite(gap) and -0.095 < gap < 0.095)
    rec = dict(code=r.code6, year=int(sd[:4]), t0=t, buyable=buyable)
    for h in (20, 60, 120):
        ok = buyable and t+h < T and np.isfinite(C[t+h, i])
        rec[f"ret{h}"] = C[t+h, i]/O[t, i]-1 if ok else np.nan
        rec[f"bench{h}"] = float(np.prod(1+mkt41[t:t+h+1])-1) if t+h < T else np.nan
        rec[f"exc{h}"] = rec[f"ret{h}"]-rec[f"bench{h}"] if np.isfinite(rec[f"ret{h}"]) else np.nan
    recs.append(rec)
ev = pd.DataFrame(recs)
print(f"EVENTS41 n={len(ev)} buyable={int(ev.buyable.sum())} skips={dict(skips)}")

def basket_terms(by_day_ret, rng, nsim=NSIM):
    """by_day_ret: day -> array of gross returns (exit=day+h fixed per horizon call)."""
    all_trades = []
    day_list = sorted(by_day_ret)
    for _ in range(nsim):
        trades = []; free = -1
        for en in day_list:
            if en <= free: continue
            arr = by_day_ret[en]
            trades.append((en, float(arr[rng.integers(len(arr))])))
            free = en + by_day_ret_h[0]
        all_trades.append(trades)
    return all_trades

for h in (20, 60, 120):
    sub = ev[ev[f"ret{h}"].notna()]
    by_day = {}
    for t, g in sub.groupby("t0"):
        by_day[int(t)] = g[f"ret{h}"].to_numpy(float)
    # placebo pool returns per entry day
    plac_pool = {}
    for t in by_day:
        pool = np.where(elig41[t-1] & np.isfinite(O[t]) & np.isfinite(C[t+h]))[0]
        plac_pool[t] = C[t+h, pool]/O[t, pool]-1
    print(f"HOLD{h} n_events={len(sub)} entry_days={len(by_day)} trunc={int(ev.buyable.sum()-len(sub))} "
          f"exc_mean={sub[f'exc{h}'].mean():.6f} exc_median={sub[f'exc{h}'].median():.6f} "
          f"ret_mean={sub[f'ret{h}'].mean():.6f} bench_mean={sub[f'bench{h}'].mean():.6f} "
          f"plac_pool_mean_size={np.mean([len(v) for v in plac_pool.values()]):.1f}")
    by_day_ret_h = [h]
    base_tr = basket_terms(by_day, np.random.default_rng(280100+h))
    plac_tr = basket_terms(plac_pool, np.random.default_rng(280200+h))
    for label, trs in [("baseline", base_tr), ("placebo", plac_tr)]:
        print(f"HOLD{h} {label} nsim={NSIM} ntr_med={int(np.median([len(x) for x in trs]))}")
        for cost in COSTS:
            term = np.array([float(np.prod([1+r-cost for _, r in tr])) if tr else 1.0 for tr in trs])
            mdds = []
            for tr in trs:
                eq = peak = 1.0; mdd = 0.0
                for _, r in tr:
                    eq *= 1+r-cost; peak = max(peak, eq); mdd = min(mdd, eq/peak-1)
                mdds.append(mdd)
            print(f"HOLD{h} {label} cost={cost}: quantiles={quant(term)} mdd_med={float(np.median(mdds)):.4f}")
    for cost in COSTS:
        bt = np.array([float(np.prod([1+r-cost for _, r in tr])) for tr in base_tr])
        pt = np.array([float(np.prod([1+r-cost for _, r in tr])) for tr in plac_tr])
        pvals(bt, pt, f"41 hold{h} basket cost={cost}")
    # event-mean placebo: one random identity per event, 1000 reps
    rng = np.random.default_rng(280300+h)
    plac_means = np.zeros(NSIM)
    for t, g in sub.groupby("t0"):
        pool_ret = plac_pool[int(t)]; k = len(g)
        draws = pool_ret[rng.integers(0, len(pool_ret), size=(NSIM, k))]
        plac_means += draws.sum(axis=1)
    plac_means = plac_means/len(sub) - float(sub[f"bench{h}"].mean())
    real_exc = float(sub[f"exc{h}"].mean())
    ge = int((plac_means >= real_exc).sum())
    print(f"HOLD{h} event_mean_placebo nsim={NSIM} real_exc_mean={real_exc:.6f} "
          f"plac_exc_mean_med={np.median(plac_means):.6f} plac_p95={np.percentile(plac_means,95):.6f} "
          f"plac_p99={np.percentile(plac_means,99):.6f} plac_max={plac_means.max():.6f} "
          f"plac_ge_real={ge}/{NSIM} p_raw={ge/NSIM:.4f} p_plus1={(ge+1)/(NSIM+1):.4f} "
          f"real_percentile={100*float((plac_means < real_exc).mean()):.1f}")
    for lab, m in [("2021-23", sub.year <= 2023), ("2024-26", sub.year >= 2024)]:
        print(f"HOLD{h} exc seg {lab} mean={sub.loc[m, f'exc{h}'].mean():.6f} n={int(m.sum())}")
    print(f"HOLD{h} exc yearly=" + str({int(y): (round(float(g[f'exc{h}'].mean()),6), int(len(g)))
                                        for y, g in sub.groupby('year')}))

print("TRIALS: 62 cited 245 (1000+1000+1000, not rerun); W4 baseline/placA/placB 1000 each new; "
      "41 hold20/60/120 baseline basket 1000 + placebo basket 1000 + event-mean placebo 1000 each new; "
      "no parameter search; actual_nsim=1000 everywhere (not reduced)")
print("NOTE placebo p is conditional on the rule being given; search/selection effect across "
      "the whole helper programme is NOT corrected here (item 281); overlapping holds make "
      "41 event-mean placebo dispersion understated vs calendar-clustered reality")
print(f"RUNTIME_SEC {time.time()-t_start:.1f}")
print("DONE 280")
