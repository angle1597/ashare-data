#!/usr/bin/env python3
"""1398-1402 R2 announcement narrow / W4 rechecks, paper only, no orders.
1398-1400 R2 frozen cells ctrl_change+earn_up (1326 definition), entry shifted
to signal_date T+1 open (first buyable open within 10 trading days: defer
one-word limit-up / no open; PIT non-ST, prev close>=3), hold5 close exit
(defer limit-down/no-close <=60d), costs 0.25/0.5/1%, single-stock
non-overlap basket 30 seeds. 1399 by category. 1400 controls: same-entry-day
random eligible stock (200 sims) + same-stock random day in same calendar
year (200 sims event layer); NO industry mapping exists in local panel/meta
(searched), so same-industry version is unverified/not fabricated.
1401-1402 W4 frozen (helper981 w4_events/run_w4: prior-day LU, none prior 2d
per LU[en-2] check, rp60<=0.5, open in [0.96,0.97] of prev close, buy open,
sell next close defer limit-down; 1wan lot, single ticket, 30 seeds).
1401 rolling 12m train/3m test windows, frozen rule NO refit in train
(pseudo-OOS label); 1402 segments+yearly. Panel helper942 ext to 2026-12-11
(12-09..11 isST placeholder unverified). Offline, 0 new params selected.
"""
import glob, json, math, os, sys, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.expanduser("~/workspace/helper981"))
sys.path.insert(0, os.path.expanduser("~/.local/lib/python3.12/site-packages"))
import numpy as np, pandas as pd
from run import Panel, mdd, stats, weekly_log, w4_events, run_w4
ITEM = 1398
ANN = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann")
p = Panel(os.path.expanduser("~/workspace/helper942/cache_full5_v3_ext.npz"),
          os.path.expanduser("~/workspace/helper942/bs_aligned_v3_ext.npz"))
O, C, H, L, isST = p.O, p.C, p.H, p.L, p.ISST
days, syms, T, N = p.days, p.syms, p.T, p.N
di = {x: i for i, x in enumerate(days)}; ci = {s[-6:]: i for i, s in enumerate(syms)}
Cf = p.Cf
Rday = np.zeros((T, N)); Rday[1:] = Cf[1:] / Cf[:-1] - 1; Rday[~np.isfinite(Rday)] = 0
a, b = di["2021-01-04"], di["2026-12-11"]
dates = days[a:b+1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
ew_rets = ew[1:] / ew[:-1] - 1
print(f"ITEM{ITEM} WINDOW {dates[0]}..{dates[-1]} PANEL {days[0]}..{days[-1]} T={T} N={N}")
print(f"EW term_gross={ew[-1]:.4f} mdd={mdd(ew):.4f} seg21-23={np.prod(1+ew_rets[ret_yrs<=2023]):.4f} "
      f"seg24-26={np.prod(1+ew_rets[ret_yrs>=2024]):.4f} "
      + " ".join(f"yr{y}={np.prod(1+ew_rets[ret_yrs==y]):.4f}" for y in range(2021, 2027)))

def tstat(v):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    if len(v) < 2 or v.std(ddof=1) == 0: return len(v), float('nan'), float('nan')
    return len(v), float(v.mean()), float(v.mean() / (v.std(ddof=1) / math.sqrt(len(v))))

def exit_idx(en, i, h):
    ex = en + h
    for _ in range(60):
        if ex >= T: return None
        if np.isfinite(C[ex, i]) and Rday[ex, i] > -0.095: return ex
        ex += 1
    return None

def basket(by_day, cost, seed):
    rng = np.random.default_rng(seed); cap, free, eq, taken = 1.0, -1, [1.0], []
    for en in sorted(by_day):
        if en <= free: continue
        ex, r = by_day[en][int(rng.integers(0, len(by_day[en])))]
        cap *= 1 + r - cost; eq.append(cap); free = ex; taken.append((en, r))
    eq = np.array(eq)
    seg = {nm: float(np.prod([1 + r - cost for en, r in taken if m(int(days[en][:4]))])) if taken else np.nan
           for nm, m in (("21-23", lambda y: y <= 2023), ("24-26", lambda y: y >= 2024))}
    yr = {y: float(np.prod([1 + r - cost for en, r in taken if int(days[en][:4]) == y])) for y in range(2021, 2027)}
    return cap, float((eq / np.maximum.accumulate(eq) - 1).min()), len(taken), seg, yr

def basket_summary(tag, by_day, cost, seeds=range(30)):
    runs = [basket(by_day, cost, s) for s in seeds]
    terms = np.array([r[0] for r in runs])
    print(f"{tag} cost={cost:.3%} term_med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} "
          f"p90={np.percentile(terms,90):.4f} mdd_med={np.median([r[1] for r in runs]):.4f} "
          f"ntr_med={np.median([r[2] for r in runs]):.0f} "
          f"seg21-23={np.median([r[3]['21-23'] for r in runs]):.4f} seg24-26={np.median([r[3]['24-26'] for r in runs]):.4f} "
          + " ".join(f"yr{y}={np.median([r[4][y] for r in runs]):.4f}" for y in range(2021, 2027)))
    return float(np.median(terms))

# ---------------- R2 (1398-1400) ----------------
def r2_frames():
    cl = pd.concat([pd.read_parquet(f) for f in
                    sorted(glob.glob(f"{ANN}/classified/ann_classified_20??.parquet"))],
                   ignore_index=True)
    print("ANN_CLASSIFIED", cl.shape, cl.category.value_counts().to_dict())
    frames = {}
    for cat, tag in (("ctrl_change", "ctrl"), ("earn_up", "earn")):
        e = cl[cl.category == cat].copy()
        e["code6"] = e.code.astype(str).str.zfill(6)
        e = e.sort_values("disclose_ts").drop_duplicates(["code6", "signal_date"], keep="first")
        rows, skips = [], {}
        for _, r in e.iterrows():
            sd = str(r.signal_date)[:10]
            if sd not in di or r.code6 not in ci:
                skips["not_in_calendar_or_universe"] = skips.get("not_in_calendar_or_universe", 0) + 1; continue
            t0, i = di[sd], ci[r.code6]; entry = None
            for k in range(1, 12):  # T+1 first candidate, defer <=10d
                t = t0 + k
                if t >= T: break
                prev, o = Cf[t - 1, i], O[t, i]
                if not np.isfinite(o) or o <= 0: continue
                if not np.isfinite(prev) or prev < 3 or isST[t, i]:
                    entry = "drop"; break
                gap = o / prev - 1
                if gap >= 0.095 and np.isfinite(H[t, i]) and H[t, i] == L[t, i]: continue
                entry = (t, o); break
            if entry is None:
                skips["no_buyable_open_T1_to_T11"] = skips.get("no_buyable_open_T1_to_T11", 0) + 1; continue
            if entry == "drop":
                skips["prev_lt3_or_ST_at_candidate"] = skips.get("prev_lt3_or_ST_at_candidate", 0) + 1; continue
            t, o = entry; ex = exit_idx(t, i, 5)
            if ex is None:
                skips["exit_void"] = skips.get("exit_void", 0) + 1; continue
            rows.append(dict(category=cat, code=r.code6, bucket=r.bucket, signal_date=sd,
                             entry_date=days[t], entry_idx=t, exit_idx=ex, stock_idx=i,
                             defer_days=t - t0 - 1, ret5=float(C[ex, i] / o - 1)))
        tr = pd.DataFrame(rows)
        tr = tr.sort_values(["signal_date"]).drop_duplicates(["code", "entry_date"], keep="first").reset_index(drop=True)
        tr["year"] = tr.entry_date.str[:4].astype(int)
        tr["week"] = pd.to_datetime(tr.entry_date).dt.strftime("%G-W%V")
        frames[tag] = tr
        print(f"FUNNEL{ITEM} {tag} entered={len(tr)} weeks={tr.week.nunique()} "
              f"entry {tr.entry_date.min()}..{tr.entry_date.max()} skips={skips} "
              f"defer={tr.defer_days.value_counts().sort_index().to_dict()}")
    both = pd.concat([frames["ctrl"], frames["earn"]], ignore_index=True)
    both["week"] = pd.to_datetime(both.entry_date).dt.strftime("%G-W%V")
    frames["both"] = both
    print(f"FUNNEL{ITEM} both entered={len(both)} weeks={both.week.nunique()}")
    return frames

def event_line(tag, tr, cost=0.005):
    net = tr.ret5 - cost
    wk = tr.assign(x=net).groupby("week").x.mean()
    n, mu, tv = tstat(wk.values)
    print(f"EVENT{ITEM} {tag} cost={cost:.3%} n={len(tr)} net_mean={net.mean():.4f} "
          f"net_median={net.median():.4f} winrate={(net>0).mean():.4f} "
          f"weekly_n={n} weekly_mean={mu:.4f} weekly_t={tv:.2f} "
          + " ".join(f"yr{y}_mean={(g.ret5-cost).mean():.4f}(n={len(g)})" for y, g in tr.groupby('year'))
          + f" seg21-23_mean={(tr[tr.year<=2023].ret5-cost).mean():.4f} seg24-26_mean={(tr[tr.year>=2024].ret5-cost).mean():.4f}")

def by_day_of(tr):
    d = {}
    for _, r in tr.iterrows():
        d.setdefault(int(r.entry_idx), []).append((int(r.exit_idx), float(r.ret5)))
    return d

if ITEM in (1398, 1399, 1400):
    fr = r2_frames()
    if ITEM == 1398:
        for tag in ("ctrl", "earn", "both"):
            for cost in (0.0025, 0.005, 0.01):
                event_line(tag, fr[tag], cost)
                basket_summary(f"BASKET1398 {tag}", by_day_of(fr[tag]), cost)
    elif ITEM == 1399:
        for tag in ("ctrl", "earn", "both"):
            event_line(tag, fr[tag], 0.005)
            basket_summary(f"BASKET1399 {tag}", by_day_of(fr[tag]), 0.005)
            for bk, g in fr[tag].groupby("bucket"):
                if len(g) >= 30: event_line(f"{tag}/{bk}", g, 0.005)
                else: print(f"EVENT1399 {tag}/{bk} n={len(g)} <30 unverified")
    elif ITEM == 1400:
        tr = fr["both"]; bd = by_day_of(tr)
        event_line("both", tr, 0.005)
        ev_med = basket_summary("BASKET1400 both", bd, 0.005)
        # control A: same entry day, random eligible stock
        def eligible(t):
            prev, o = C[t - 1], O[t]; gap = o / prev - 1
            oneword = np.isfinite(H[t]) & (H[t] == L[t]) & (gap >= 0.095)
            return np.where(p.main & np.isfinite(prev) & (prev >= 3) & (~isST[t]) &
                            np.isfinite(o) & (o > 0) & (~oneword))[0]
        ctrl_day = {}
        for en in bd:
            idx = eligible(en); lst = []
            for i in idx:
                ex = exit_idx(en, int(i), 5)
                if ex is not None: lst.append((ex, float(C[ex, i] / O[en, i] - 1)))
            if lst: ctrl_day[en] = lst
        runs = [basket(ctrl_day, 0.005, 100000 + s) for s in range(200)]
        ct = np.array([r[0] for r in runs])
        print(f"CTRL1400 same_day_random_stock nsims=200 term_med={np.median(ct):.4f} "
              f"p10={np.percentile(ct,10):.4f} p90={np.percentile(ct,90):.4f} "
              f"hit_rate_random_ge_event={(ct>=ev_med).mean():.4f} event_term_med={ev_med:.4f}")
        # control B: same stock, random day in same calendar year (event layer)
        rng = np.random.default_rng(20261213); sim_means = []
        years_idx = {y: [t for t in range(a, b - 6) if int(days[t][:4]) == y] for y in range(2021, 2027)}
        ev_list = [(int(r.stock_idx), int(r.year)) for _, r in tr.iterrows()]
        for s in range(200):
            rets = []
            for i, y in ev_list:
                for _try in range(20):
                    t = years_idx[y][int(rng.integers(len(years_idx[y])))]
                    if np.isfinite(O[t, i]) and O[t, i] > 0 and Cf[t-1, i] >= 3 and not isST[t, i]:
                        ex = exit_idx(t, i, 5)
                        if ex is not None:
                            rets.append(C[ex, i] / O[t, i] - 1 - 0.005); break
            sim_means.append(np.mean(rets))
        sim_means = np.array(sim_means); ev_mean = float((tr.ret5 - 0.005).mean())
        print(f"CTRL1400 same_stock_random_day_same_year nsims=200 sim_net_mean_med={np.median(sim_means):.4f} "
              f"p10={np.percentile(sim_means,10):.4f} p90={np.percentile(sim_means,90):.4f} "
              f"event_net_mean={ev_mean:.4f} share_sims_ge_event={(sim_means>=ev_mean).mean():.4f}")
        print("CTRL1400 same_industry: no industry mapping in local panel/meta/ann table "
              "(searched) -> unverified, not fabricated; controls A/B are the substitutes")

# ---------------- W4 (1401-1402) ----------------
if ITEM in (1401, 1402):
    by = w4_events(p, a, b)
    nev = sum(len(v) for v in by.values())
    print(f"W4FUNNEL{ITEM} entry_days={len(by)} events={nev} "
          f"{days[min(by)]}..{days[max(by)]}")
    def w4_summary(tag, aa, bb, cost):
        eqs, ntrs = [], []
        for sd in range(30):
            eq, tr = run_w4(p, aa, bb, cost, sd, by); eqs.append(eq); ntrs.append(len(tr))
        eqs = np.array(eqs); tm, t10, t90 = stats(eqs[:, -1])
        dm, _, _ = stats([mdd(e) for e in eqs])
        print(f"{tag} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
              f"mdd_med={dm:.4f} ntr_med={np.median(ntrs):.0f}")
        return eqs
    if ITEM == 1402:
        for cost in (0.0025, 0.005, 0.01):
            eqs = w4_summary("W4_1402", a, b, cost)
            rets = eqs[:, 1:] / eqs[:, :-1] - 1
            print(f"W4_1402 cost={cost:.3%} seg21-23={np.median([np.prod(1+rets[k,ret_yrs<=2023]) for k in range(30)]):.4f} "
                  f"seg24-26={np.median([np.prod(1+rets[k,ret_yrs>=2024]) for k in range(30)]):.4f} "
                  + " ".join(f"yr{y}={np.median([np.prod(1+rets[k,ret_yrs==y]) for k in range(30)]):.4f}" for y in range(2021, 2027)))
            ts, te = [], []
            for k in range(30):
                lw = weekly_log(eqs[k], dates); ts.append(tstat(lw.values)[2])
                df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
                te.append(tstat((df.iloc[:, 0] - df.iloc[:, 1]).values)[2])
            print(f"W4_1402 cost={cost:.3%} weekly_t_self_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f}")
        # event layer
        evr = []
        for en, lst in by.items():
            for i, op, x in lst:
                evr.append((en, float(Cf[x, i] / O[en, i] - 1)))
        net = np.array([r - 0.005 for _, r in evr])
        wk = pd.DataFrame(evr, columns=["en", "r"]).assign(
            week=lambda d: pd.to_datetime([days[t] for t in d.en]).strftime("%G-W%V"), x=lambda d: d.r - 0.005)
        n, mu, tv = tstat(wk.groupby("week").x.mean().values)
        print(f"W4EVENT1402 n={len(net)} net_mean={net.mean():.4f} net_median={np.median(net):.4f} "
              f"winrate={(net>0).mean():.4f} weekly_n={n} weekly_mean={mu:.4f} weekly_t={tv:.2f}")
    elif ITEM == 1401:
        # rolling: 12m train (no refit, frozen) -> 3m test, step 3m, from 2022-01
        starts = []
        y, m = 2022, 1
        while (y, m) <= (2026, 10):
            starts.append((y, m)); m += 3
            if m > 12: m -= 12; y += 1
        for (y, m) in starts:
            s = f"{y}-{m:02d}-01"
            ey, em = (y + (m + 2) // 12, (m + 2) % 12 + 1)
            e = f"{ey}-{em:02d}-01"
            idx = [t for t in range(a, b + 1) if s <= days[t] < e]
            if len(idx) < 20: continue
            aa, bb = idx[0], idx[-1]
            nev_w = sum(len(by.get(t, [])) for t in idx)
            eqs, ntrs = [], []
            for sd in range(30):
                eq, tr = run_w4(p, aa, bb, 0.005, sd, by); eqs.append(eq); ntrs.append(len(tr))
            eqs = np.array(eqs); tm, t10, t90 = stats(eqs[:, -1])
            dm, _, _ = stats([mdd(x) for x in eqs])
            ew_win = float(np.prod(1 + p.mret[aa+1:bb+1]))
            print(f"ROLL1401 test={s}..{days[bb]} train12m_prior_norefit events={nev_w} "
                  f"term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} "
                  f"ntr_med={np.median(ntrs):.0f} ew_gross={ew_win:.4f}")
        w4_summary("W4_1401_fullwindow", a, b, 0.005)
        print("ROLL1401 note: frozen rule, train window does no refit/selection; "
              "windows are pseudo-OOS slices of the selection sample, not true OOS")

print(f"TRIALS{ITEM} 0 new parameters selected; frozen definitions only")
print(f"NOTE{ITEM} 2026-12-09..11 isST placeholder unverified; delisted final-crash, "
      "dividend adjustment, fill/slippage beyond fixed cost unverified. Paper only.")
print(f"DONE{ITEM}")
