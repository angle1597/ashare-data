#!/usr/bin/env python3
"""279: 41 vs main-board EW excess in event window, overlapping events removed.
Primary de-overlap = same-stock: per horizon, chronological greedy keep first
buyable/computable event per code, skip later event with t0 <= kept exit t0+h.
Sensitivities: (a) global greedy (any stock, sort t0,code; windows disjoint),
(b) open-aligned bench (t0 EW open->close, then close-close t0+1..t0+h) vs
original 41 bench (close-close t0..t0+h inclusive, includes pre-entry gap day).
All-events replication of 256 printed first. 256 header follows:

No stratification (no pre20/amt5 quintiles, no exercise-price/target splits:
those fields are absent from the announcement shards, checked below).
Rule inherited verbatim from helper-41 (via helper-249/251 local copies):
  event = type_name contains 股权激励计划 and title contains 草案, title not 员工持股;
  dedup (code6, signal_date) keeping non-摘要 first;
  signal/entry day t0: disclosure timestamp ei_time else display_time else
    notice_date 15:00; pre-09:15 on a trading day -> same day, else next trading day;
  filters at t0-1: prev close >=3, point-in-time isST False, in panel universe;
  buyable: open gap vs prev close in (-9.5%, +9.5%); entry = t0 open;
  exit = close at t0+h for h in (20,60,120), dropped if that close is missing
    (no deferral; truncation count printed);
  bench = daily equal-weight return of elig41 (finite close, prev close>=3, non-ST)
    compounded t0..t0+h inclusive (original 41 definition, kept for comparability);
  placebo = one same-day random elig41 stock (seed 0 stream, original order),
    open t0 -> close t0+h;
  basket = single-stock sequential, 30 seeds, random pick among same-day events,
    next entry after exit day, cost deducted per trade (original 41 definition).
Trials: 3 fixed horizons, no parameter search, no stratification.
Run: PYTHONPATH=$HOME/.local/lib/python3.12/site-packages:$PYTHONPATH python3 run.py > output.txt 2>&1
"""
import glob, math, os, re
from collections import defaultdict
import numpy as np, pandas as pd

W = os.path.expanduser("~/workspace/18w-work")
ANN = os.environ.get("ANN_DIR", os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann"))
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
T, N = C.shape; di = {x: i for i, x in enumerate(days)}
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
import hashlib
for _f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"INPUT_SHA256 {_f} {hashlib.sha256(open(_f,'rb').read()).hexdigest()}")
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
s0 = di["2021-01-04"]; e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[s0]}..{days[e0]} s0={s0} e0={e0}")

def tstat(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x)))) if len(x) > 1 else float("nan")

# benchmark (original 41)
elig41 = np.isfinite(C) & np.vstack([np.zeros((1, N), bool), C[:-1] >= 3]) & ~ISST
mkt41 = np.where(elig41.sum(1) > 0, (R*elig41).sum(1)/np.maximum(elig41.sum(1), 1), 0.0)
elig_oc = np.isfinite(O) & np.isfinite(C) & np.vstack([np.zeros((1, N), bool), C[:-1] >= 3]) & np.vstack([np.ones((1, N), bool), ~ISST[:-1]])
OC = np.where(np.isfinite(O) & (O > 0), C/np.where(O==0, np.nan, O)-1, 0.0); OC[~np.isfinite(OC)] = 0
mkt_oc = np.where(elig_oc.sum(1) > 0, (OC*elig_oc).sum(1)/np.maximum(elig_oc.sum(1), 1), 0.0)
print(f"BENCH_OC elig_mean={elig_oc[s0:e0+1].sum(1).mean():.1f} elig41_mean={elig41[s0:e0+1].sum(1).mean():.1f}")
bpk = np.maximum.accumulate(np.cumprod(1+mkt41[s0:e0+1]))
print(f"BENCH ew gross s0..e0 incl={float(np.prod(1+mkt41[s0:e0+1])):.4f} "
      f"mdd={float((np.cumprod(1+mkt41[s0:e0+1])/bpk-1).min()):.4f} (41/251 report 1.3427)")

# announcement shards + missing-field audit
files = sorted(glob.glob(f"{ANN}/data_raw/ann_raw_*.parquet"))
cols_all = list(pd.read_parquet(files[0]).columns)
print(f"ANN files={len(files)} {os.path.basename(files[0])}..{os.path.basename(files[-1])} columns={cols_all}")
want = ["行权价", "授予价", "授予数量", "授予比例", "占总股本", "考核目标", "业绩条件",
        "解锁", "行权期", "激励对象", "限制性股票", "股票期权", "折价", "content", "正文"]
print(f"MISSING_FIELDS none_of_these_are_columns={[w for w in want if w not in cols_all]}")
raw = pd.concat([pd.read_parquet(f, columns=["code","title","type_name","notice_date",
                                              "display_time","ei_time"]) for f in files],
                ignore_index=True)
print(f"ANN_RAW rows={len(raw)}")
tt_, tn = raw.title.fillna(""), raw.type_name.fillna("")
draft = raw[tn.str.contains("股权激励计划") & tt_.str.contains("草案")].copy()
print(f"FUNNEL type股权激励计划+title草案={len(draft)}")
draft = draft[~draft.title.str.contains("员工持股", na=False)].copy()
print(f"FUNNEL excl员工持股={len(draft)}")
for kw in ("限制性股票", "股票期权", "摘要"):
    print(f"TITLE_KEYWORD {kw} n={int(draft.title.str.contains(kw, na=False).sum())} "
          f"(title text only, not a structured field; not used for stratification)")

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
    if not ts: return None, "unknown"
    dd, tm = ts[:10], ts[11:19]
    bucket = "pre" if tm < "09:15:00" else ("intra" if "09:30:00" <= tm < "15:00:00" else "post")
    if dd not in di: bucket = "post"
    if bucket == "pre" and dd in di: return dd, bucket
    nxt = [x for x in days if x > dd]
    return (nxt[0] if nxt else None), bucket

draft[["signal_date", "bucket"]] = draft.apply(lambda r: pd.Series(signal_date(r)), axis=1)
print(f"BUCKETS pre/intra/post/unknown="
      f"{ {k: int((draft.bucket==k).sum()) for k in ('pre','intra','post','unknown')} }")
draft["code6"] = draft.code.astype(str).str.zfill(6)
draft["is_summary"] = draft.title.str.contains("摘要", na=False).astype(int)
draft = draft.sort_values(["signal_date", "code6", "is_summary"]).drop_duplicates(
    ["code6", "signal_date"], keep="first")
print(f"FUNNEL dedup(code6,signal_date)={len(draft)}")

ci = {s[-6:]: i for i, s in enumerate(syms)}
rng0 = np.random.default_rng(0); recs = []; skips = defaultdict(int)
for _, r in draft.iterrows():
    sd = str(r.signal_date)[:10]
    if sd not in di or r.code6 not in ci:
        skips["not_in_calendar_or_universe"] += 1; continue
    t, i = di[sd], ci[r.code6]
    if t-21 < 0 or t+20 >= T:
        skips["incomplete_window20"] += 1; continue
    if not (s0 <= t <= e0):
        skips["outside_window"] += 1; continue
    prev = C[t-1, i]
    if not np.isfinite(prev) or prev < 3:
        skips["prev_lt3_or_missing"] += 1; continue
    if ISST[t-1, i]:
        skips["st_pit_tminus1"] += 1; continue
    if not main[i]:
        skips["non_main_board"] += 1; continue
    gap = O[t, i]/prev-1 if np.isfinite(O[t, i]) else np.nan
    buyable = bool(np.isfinite(gap) and -0.095 < gap < 0.095)
    rec = dict(code=r.code6, signal_date=sd, year=int(sd[:4]), t0=t,
               bucket=r.bucket, buyable=buyable, gap=gap)
    for h in (20, 60, 120):
        ok = buyable and t+h < T and np.isfinite(C[t+h, i])
        rec[f"ret{h}"] = C[t+h, i]/O[t, i]-1 if ok else np.nan
        rec[f"bench{h}"] = float(np.prod(1+mkt41[t:t+h+1])-1) if t+h < T else np.nan
        rec[f"exc{h}"] = rec[f"ret{h}"]-rec[f"bench{h}"] if np.isfinite(rec[f"ret{h}"]) else np.nan
        rec[f"benchA{h}"] = float((1+mkt_oc[t])*np.prod(1+mkt41[t+1:t+h+1])-1) if t+h < T else np.nan
        rec[f"excA{h}"] = rec[f"ret{h}"]-rec[f"benchA{h}"] if np.isfinite(rec[f"ret{h}"]) else np.nan
        if t+h < T:
            pool = np.where(elig41[t-1] & np.isfinite(O[t]) & np.isfinite(C[t+h]))[0]
            j = pool[rng0.integers(len(pool))] if len(pool) else -1
            rec[f"plac{h}"] = C[t+h, j]/O[t, j]-1 if j >= 0 else np.nan
        else:
            rec[f"plac{h}"] = np.nan
    recs.append(rec)
ev = pd.DataFrame(recs)
ev["week"] = pd.to_datetime(ev.signal_date).dt.strftime("%G-W%V")
print(f"EVENTS n={len(ev)} distinct_codes={ev.code.nunique()} weeks={ev.week.nunique()} "
      f"buyable={int(ev.buyable.sum())} not_buyable={int((~ev.buyable).sum())} skips={dict(skips)}")
print(f"EVENT_YEARS { {int(y): int(n) for y, n in ev.groupby('year').size().items()} }")
print(f"EVENT_BUCKETS { {k: int(n) for k, n in ev.groupby('bucket').size().items()} }")

def wk_mean_series(vals, weeks):
    s = pd.DataFrame({"v": np.asarray(vals, float), "w": np.asarray(weeks)}).dropna() \
        .groupby("w").v.mean().sort_index()
    return s.to_numpy()

def basket(by_day, cost, seed):
    rng = np.random.default_rng(seed); cap, free, eq, taken = 1.0, -1, [1.0], 0
    for en in sorted(by_day):
        if en <= free: continue
        ex, ret = by_day[en][rng.integers(len(by_day[en]))]
        cap *= (1+ret-cost); free = ex; eq.append(cap); taken += 1
    eq = np.array(eq)
    return cap, float((eq/np.maximum.accumulate(eq)-1).min()), taken

for h in (20, 60, 120):
    v = ev[f"ret{h}"].dropna(); exc = ev[f"exc{h}"]
    xs = wk_mean_series(exc, ev.week)
    xd = wk_mean_series(ev[f"ret{h}"]-ev[f"plac{h}"], ev.week)
    trunc = int(ev.buyable.sum() - len(v))
    print(f"HOLD{h} n={len(v)} buyable_truncated_no_exit_close={trunc} weeks={len(xs)} "
          f"mean={v.mean():.6f} median={v.median():.6f} win={float((v>0).mean()):.4f} "
          f"p10={v.quantile(.1):.6f} p90={v.quantile(.9):.6f}")
    print(f"HOLD{h} exc_mean_event={exc.mean():.6f} exc_median_event={exc.median():.6f} "
          f"bench_mean={ev.loc[v.index, f'bench{h}'].mean():.6f} "
          f"exc_mean_weekly={xs.mean():.6f} t_week_exc_iid={tstat(xs):.3f}")
    print(f"HOLD{h} placebo_mean={ev[f'plac{h}'].mean():.6f} "
          f"diff_vs_placebo_weekly_mean={xd.mean():.6f} t_week_vs_placebo_iid={tstat(xd):.3f}")
    print(f"HOLD{h} net_mean cost0.25/0.5/1%={v.mean()-0.0025:.6f}/{v.mean()-0.005:.6f}/{v.mean()-0.01:.6f}")
    seg = {lab: (round(float(ev.loc[m, f"exc{h}"].mean()), 6), int(ev.loc[m, f"ret{h}"].notna().sum()))
           for lab, m in [("2021-23", ev.year <= 2023), ("2024-26", ev.year >= 2024)]}
    yrs = {int(y): (round(float(g[f"exc{h}"].mean()), 6), int(g[f"ret{h}"].notna().sum()))
           for y, g in ev.groupby("year")}
    print(f"HOLD{h} exc seg(mean,n)={seg} yearly(mean,n)={yrs}")
    by_day = {}
    for _, r in ev[ev[f"ret{h}"].notna()].iterrows():
        by_day.setdefault(int(r.t0), []).append((int(r.t0)+h, float(r[f"ret{h}"])))
    for c in (0.0025, 0.005, 0.01):
        caps, dds, tks = zip(*[basket(by_day, c, s) for s in range(30)])
        print(f"BASKET hold{h} cost={c} term_p10={np.quantile(caps,.1):.4f} "
              f"term_median={np.median(caps):.4f} term_p90={np.quantile(caps,.9):.4f} "
              f"maxdd_median={np.median(dds):.4f} trades_median={np.median(tks):.0f}")
    for y in (2024, 2025, 2026):
        prior, cur_y = ev[ev.year.between(y-3, y-1)], ev[ev.year == y]
        print(f"ROLLING hold{h} test={y} prior3y_exc={prior[f'exc{h}'].mean():.6f} "
              f"prior_n={int(prior[f'ret{h}'].notna().sum())} "
              f"test_exc={cur_y[f'exc{h}'].mean():.6f} test_n={int(cur_y[f'ret{h}'].notna().sum())}")


# ---- 279 de-overlap analysis ----
def stats_line(tag, sub, h, col=None):
    col = col or f"exc{h}"
    x = sub[col].dropna(); r = sub.loc[x.index, f"ret{h}"]; b = sub.loc[x.index, f"benchA{h}" if col==f"excA{h}" else f"bench{h}"]
    xs = wk_mean_series(sub[col], sub.week)
    seg = {lab: (round(float(sub.loc[m, col].mean()),6), int(sub.loc[m, col].notna().sum()))
           for lab, m in [("2021-23", sub.year<=2023), ("2024-26", sub.year>=2024)]}
    yrs = {int(y): (round(float(g[col].mean()),6), int(g[col].notna().sum())) for y,g in sub.groupby("year")}
    print(f"{tag} h={h} n={len(x)} weeks={len(xs)} codes={sub.loc[x.index,'code'].nunique()} "
          f"ret_mean={r.mean():.6f} bench_mean={b.mean():.6f} exc_mean={x.mean():.6f} exc_median={x.median():.6f} "
          f"exc_win={float((x>0).mean()):.4f} exc_p10={x.quantile(.1):.6f} exc_p90={x.quantile(.9):.6f} "
          f"t_event_iid={tstat(x):.3f} exc_mean_weekly={xs.mean():.6f} t_week_iid={tstat(xs):.3f}")
    print(f"{tag} h={h} exc_net_mean cost0.25/0.5/1%={x.mean()-0.0025:.6f}/{x.mean()-0.005:.6f}/{x.mean()-0.01:.6f} seg={seg} yearly={yrs}")
    return x

for h in (20, 60, 120):
    base = ev[ev[f"ret{h}"].notna()].sort_values(["t0","code"]).copy()
    # concurrency: active windows [t0, t0+h] per calendar day in window
    act = np.zeros(T, int)
    for t0_ in base.t0: act[int(t0_):int(t0_)+h+1] += 1
    seg_act = act[s0:e0+1]
    print(f"OVERLAP h={h} computable={len(base)} active_per_day mean={seg_act.mean():.2f} median={np.median(seg_act):.0f} "
          f"p90={np.quantile(seg_act,.9):.0f} max={seg_act.max()} days_active_gt0={int((seg_act>0).sum())}/{len(seg_act)}")
    # same-stock greedy
    keep, last_exit = [], {}
    for idx, r in base.iterrows():
        if int(r.t0) > last_exit.get(r.code, -10**9):
            keep.append(idx); last_exit[r.code] = int(r.t0)+h
    ded = base.loc[keep].copy()
    print(f"DEOVERLAP_SAMESTOCK h={h} kept={len(ded)} dropped={len(base)-len(ded)} dropped_share={1-len(ded)/len(base):.4f}")
    stats_line("ALL", base, h)
    stats_line("DEDUP", ded, h)
    stats_line("ALL_ALIGNED", base, h, f"excA{h}")
    stats_line("DEDUP_ALIGNED", ded, h, f"excA{h}")
    # dropped subset
    drop = base.drop(index=keep)
    if len(drop): stats_line("DROPPED_SAMESTOCK", drop, h)
    # placebo diff on dedup
    xd = wk_mean_series(ded[f"ret{h}"]-ded[f"plac{h}"], ded.week)
    print(f"DEDUP_PLACEBO h={h} placebo_mean={ded[f'plac{h}'].mean():.6f} diff_mean_event={float((ded[f'ret{h}']-ded[f'plac{h}']).mean()):.6f} "
          f"diff_weekly_mean={xd.mean():.6f} t_week_vs_placebo_iid={tstat(xd):.3f} weeks={len(xd)}")
    # global greedy deterministic
    gkeep, free = [], -10**9
    for idx, r in base.iterrows():
        if int(r.t0) > free:
            gkeep.append(idx); free = int(r.t0)+h
    glob = base.loc[gkeep].copy()
    print(f"DEOVERLAP_GLOBAL h={h} kept={len(glob)} dropped={len(base)-len(glob)} first_codes={list(glob.code[:5])}")
    stats_line("GLOBAL", glob, h)
    # basket (global random sequential, 30 seeds) from dedup set + its excess
    by_day = {}
    for _, r in ded.iterrows():
        by_day.setdefault(int(r.t0), []).append((int(r.t0)+h, float(r[f"ret{h}"]), float(r[f"exc{h}"])))
    def basket_exc(cost, seed):
        rng = np.random.default_rng(seed); cap, free2, eq, taken, excs = 1.0, -1, [1.0], 0, []
        for en in sorted(by_day):
            if en <= free2: continue
            ex, ret, exc = by_day[en][rng.integers(len(by_day[en]))]
            cap *= (1+ret-cost); free2 = ex; eq.append(cap); taken += 1; excs.append(exc-cost)
        eq = np.array(eq)
        return cap, float((eq/np.maximum.accumulate(eq)-1).min()), taken, float(np.mean(excs))
    for c in (0.0025, 0.005, 0.01):
        caps, dds, tks, ems = zip(*[basket_exc(c, s) for s in range(30)])
        print(f"DEDUP_BASKET hold{h} cost={c} term_p10={np.quantile(caps,.1):.4f} term_median={np.median(caps):.4f} "
              f"term_p90={np.quantile(caps,.9):.4f} maxdd_median={np.median(dds):.4f} trades_median={np.median(tks):.0f} "
              f"trade_exc_net_mean_median={np.median(ems):.6f}")
    for y in (2024, 2025, 2026):
        prior, cur = ded[ded.year.between(y-3,y-1)], ded[ded.year==y]
        print(f"DEDUP_ROLLING hold{h} test={y} prior3y_exc={prior[f'exc{h}'].mean():.6f} prior_n={int(prior[f'exc{h}'].notna().sum())} "
              f"test_exc={cur[f'exc{h}'].mean():.6f} test_n={int(cur[f'exc{h}'].notna().sum())}")
print("NOTE primary=DEDUP same-stock; cross-stock calendar overlap remains (active_per_day printed), "
      "so weekly/event t still optimistic; GLOBAL windows are disjoint but code-order tie-break is arbitrary")
print("NOTE weekly t is iid on entry-week mean excess; overlapping holds (esp. 60/120) "
      "make iid t optimistic; block-bootstrap CIs are in helper-251, not rerun here")
print("NOTE exit missing close dropped without deferral (truncation printed per horizon); "
      "basket is sequential single-stock random pick, not an equal-weight portfolio")
print("TRIALS: 3 fixed horizons x (all / same-stock deoverlap primary / global greedy / aligned-bench) predeclared, no parameter search")
print("DONE 279")
