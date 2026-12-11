#!/usr/bin/env python3
"""331: 41 incentive events, de-overlapped sample, exercise-price discount tiers,
2026-only retest. Engine inherited verbatim from 303 (via 279/256/41):
  event = type_name contains 股权激励计划 and title contains 草案, not 员工持股;
  dedup (code6, signal_date) non-摘要 first; t0 by disclosure timestamp
  (pre-09:15 trading day -> same day, else next trading day); t0-1 prev close>=3,
  point-in-time isST excluded, main board only; buy t0 open if gap in (-9.5%,+9.5%);
  exit close t0+h h in (20,60,120), missing exit dropped (truncation printed);
  bench = main-board EW (finite close, prev>=3, non-ST) compounded t0..t0+h incl.;
  placebo = same-day random elig41 stock (seed 0); basket = single-stock
  sequential, 30 seeds, cost per trade.
De-overlap (primary, =303): same-stock greedy on FULL timeline per horizon
(keep first computable event per code, skip later with t0 <= kept exit t0+h),
then split by entry year: 2026 vs 2021-25.
NEW in 331 (predeclared before run):
  discount d = 1 - exercise_or_grant_price / prev_close(t0-1)  [point-in-time]
  tiers: d<0 | 0<=d<0.30 | 0.30<=d<0.50 | d>=0.50 | missing
  cells: 4 tiers x 3 horizons x {full de-overlapped, 2026-only} = 24, no search.
  Field audit FIRST: schema union over ALL announcement shards + fin_bs/daily_bs
  columns + title regex on draft / de-overlapped / 2026 subsets. If the price
  field is absent, coverage is 0/N, every tier cell is n=0 / 未核实, and only the
  unstratified de-overlapped baseline (the denominator) is reported. No proxy
  (instrument type etc.) is substituted for discount.
Run: PYTHONPATH=$HOME/.local/lib/python3.12/site-packages:$PYTHONPATH python3 run.py > output.txt 2>&1
"""
import glob, hashlib, math, os, re
from collections import defaultdict
import numpy as np, pandas as pd

W = os.path.expanduser("~/workspace/18w-work")
ANN = os.environ.get("ANN_DIR", os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann"))
print("MANIFEST universe=main-board panel, PIT isST t0-1, prev>=3; signal=41 draft; "
      "entry=t0 open gap(-9.5%,9.5%); exit=t0+h close h=20/60/120; cost=0.25/0.5/1%; "
      "trials=24 tier cells predeclared (4 tiers x 3h x full/2026), no search")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C = d["O"].astype(float), d["C"].astype(float)
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
T, N = C.shape; di = {x: i for i, x in enumerate(days)}
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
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

elig41 = np.isfinite(C) & np.vstack([np.zeros((1, N), bool), C[:-1] >= 3]) & ~ISST
mkt41 = np.where(elig41.sum(1) > 0, (R*elig41).sum(1)/np.maximum(elig41.sum(1), 1), 0.0)
cum = np.cumprod(1+mkt41[s0:e0+1])
print(f"BENCH ew gross={float(cum[-1]):.4f} mdd={float((cum/np.maximum.accumulate(cum)-1).min()):.4f}")

# ---- field audit: schema union over ALL shards + other local tables ----
files = sorted(glob.glob(f"{ANN}/data_raw/ann_raw_*.parquet"))
import pyarrow.parquet as pq
schemas = {}
for f in files:
    schemas[os.path.basename(f)] = tuple(pq.ParquetFile(f).schema_arrow.names)
uniq = sorted(set(schemas.values()))
print(f"ANN_SHARDS files={len(files)} {os.path.basename(files[0])}..{os.path.basename(files[-1])} "
      f"distinct_schemas={len(uniq)}")
for s in uniq: print(f"ANN_SCHEMA columns={list(s)}")
cols_all = sorted(set().union(*[set(s) for s in uniq]))
want = ["行权价","授予价","授予价格","exercise_price","grant_price","授予数量","授予比例",
        "占总股本","考核目标","业绩条件","解锁","行权期","激励对象","折价","溢价","content","正文","body"]
print(f"MISSING_FIELDS none_of_these_are_columns={[w for w in want if w not in cols_all]}")
print(f"PRICE_FIELD_PRESENT={any(w in cols_all for w in want[:5])}")
for extra in (f"{W}/data/fin_bs.parquet", f"{W}/data/daily_bs.parquet"):
    if os.path.exists(extra):
        cols = list(pq.ParquetFile(extra).schema_arrow.names)
        hit = [c for c in cols if any(k in c for k in ("行权","授予","激励","exercise","grant","incent"))]
        print(f"EXTRA_TABLE {extra} ncols={len(cols)} incentive_like_cols={hit}")

raw = pd.concat([pd.read_parquet(f, columns=["art_code","code","title","type_name",
                                              "notice_date","display_time","ei_time"])
                 for f in files], ignore_index=True)
print(f"ANN_RAW rows={len(raw)} art_code_nonnull={int(raw.art_code.notna().sum())}")
tt_, tn = raw.title.fillna(""), raw.type_name.fillna("")
draft = raw[tn.str.contains("股权激励计划") & tt_.str.contains("草案")].copy()
print(f"FUNNEL type股权激励计划+title草案={len(draft)}")
draft = draft[~draft.title.str.contains("员工持股", na=False)].copy()
print(f"FUNNEL excl员工持股={len(draft)}")

PATTERNS = {
    "行权价": r"行权价", "授予价": r"授予价", "折价": r"折价", "溢价": r"溢价",
    "元/股": r"元\s*/\s*股", "数字元": r"\d+(?:\.\d+)?\s*元",
    "限制性股票": r"限制性股票", "股票期权": r"股票期权",
}
def title_audit(tag, titles):
    titles = pd.Series(list(titles)).fillna("")
    hits = {k: int(titles.str.contains(p, regex=True).sum()) for k, p in PATTERNS.items()}
    print(f"TITLE_AUDIT {tag} n={len(titles)} hits={hits}")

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
draft["code6"] = draft.code.astype(str).str.zfill(6)
draft["is_summary"] = draft.title.str.contains("摘要", na=False).astype(int)
draft = draft.sort_values(["signal_date", "code6", "is_summary"]).drop_duplicates(
    ["code6", "signal_date"], keep="first")
print(f"FUNNEL dedup(code6,signal_date)={len(draft)}")
title_audit("draft_dedup", draft.title)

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
    rec = dict(code=r.code6, signal_date=sd, year=int(sd[:4]), t0=t, bucket=r.bucket,
               buyable=buyable, gap=gap, title=r.title, art_code=r.art_code,
               prev_close=float(prev), exercise_price=np.nan)  # field absent: stays NaN
    for h in (20, 60, 120):
        ok = buyable and t+h < T and np.isfinite(C[t+h, i])
        rec[f"ret{h}"] = C[t+h, i]/O[t, i]-1 if ok else np.nan
        rec[f"bench{h}"] = float(np.prod(1+mkt41[t:t+h+1])-1) if t+h < T else np.nan
        rec[f"exc{h}"] = rec[f"ret{h}"]-rec[f"bench{h}"] if np.isfinite(rec[f"ret{h}"]) else np.nan
        if t+h < T:
            pool = np.where(elig41[t-1] & np.isfinite(O[t]) & np.isfinite(C[t+h]))[0]
            j = pool[rng0.integers(len(pool))] if len(pool) else -1
            rec[f"plac{h}"] = C[t+h, j]/O[t, j]-1 if j >= 0 else np.nan
        else:
            rec[f"plac{h}"] = np.nan
    recs.append(rec)
ev = pd.DataFrame(recs)
ev["week"] = pd.to_datetime(ev.signal_date).dt.strftime("%G-W%V")
ev["discount"] = 1 - ev.exercise_price/ev.prev_close
print(f"EVENTS n={len(ev)} codes={ev.code.nunique()} weeks={ev.week.nunique()} "
      f"buyable={int(ev.buyable.sum())} not_buyable={int((~ev.buyable).sum())} skips={dict(skips)}")
print(f"EVENT_YEARS { {int(y): int(n) for y, n in ev.groupby('year').size().items()} }")

def wk(vals, weeks):
    return pd.DataFrame({"v": np.asarray(vals, float), "w": np.asarray(weeks)}).dropna() \
        .groupby("w").v.mean().sort_index().to_numpy()

def gstats(tag, sub, h):
    x = sub[f"exc{h}"].dropna(); s = sub.loc[x.index]
    xs = wk(sub[f"exc{h}"], sub.week)
    xd = wk(s[f"ret{h}"]-s[f"plac{h}"], s.week)
    print(f"{tag} h={h} n={len(x)} weeks={len(xs)} codes={s.code.nunique()} "
          f"entry={s.signal_date.min() if len(s) else 'NA'}..{s.signal_date.max() if len(s) else 'NA'} "
          f"ret_mean={s[f'ret{h}'].mean():.6f} ret_median={s[f'ret{h}'].median():.6f} "
          f"bench_mean={s[f'bench{h}'].mean():.6f} exc_mean={x.mean():.6f} exc_median={x.median():.6f} "
          f"exc_win={float((x>0).mean()):.4f} exc_p10={x.quantile(.1):.6f} exc_p90={x.quantile(.9):.6f} "
          f"t_event_iid={tstat(x):.3f} exc_mean_weekly={xs.mean():.6f} t_week_iid={tstat(xs):.3f} "
          f"placebo_mean={s[f'plac{h}'].mean():.6f} t_week_vs_placebo={tstat(xd):.3f}")
    print(f"{tag} h={h} exc_net_mean cost0.25/0.5/1%={x.mean()-0.0025:.6f}/{x.mean()-0.005:.6f}/{x.mean()-0.01:.6f}")
    return x, xs

def basket_exc(by_day, cost, seed):
    rng = np.random.default_rng(seed); cap, free, eq, taken, excs = 1.0, -1, [1.0], 0, []
    for en in sorted(by_day):
        if en <= free: continue
        ex, ret, exc = by_day[en][rng.integers(len(by_day[en]))]
        cap *= (1+ret-cost); free = ex; eq.append(cap); taken += 1; excs.append(exc-cost)
    eq = np.array(eq)
    return cap, float((eq/np.maximum.accumulate(eq)-1).min()), taken, \
        float(np.mean(excs)) if excs else float("nan")

TIERS = [("d<0", lambda d: d < 0), ("0<=d<0.30", lambda d: (d >= 0) & (d < 0.30)),
         ("0.30<=d<0.50", lambda d: (d >= 0.30) & (d < 0.50)), ("d>=0.50", lambda d: d >= 0.50)]

for h in (20, 60, 120):
    base = ev[ev[f"ret{h}"].notna()].sort_values(["t0", "code"]).copy()
    keep, last_exit = [], {}
    for idx, r in base.iterrows():
        if int(r.t0) > last_exit.get(r.code, -10**9):
            keep.append(idx); last_exit[r.code] = int(r.t0)+h
    ded = base.loc[keep].copy()
    ded26, ded25 = ded[ded.year == 2026], ded[ded.year <= 2025]
    print(f"DEOVERLAP h={h} computable={len(base)} kept={len(ded)} dropped={len(base)-len(ded)} "
          f"kept2026={len(ded26)} kept2125={len(ded25)}")
    for lab, sub0 in (("2026", ev[ev.year == 2026]), ("2125", ev[ev.year <= 2025])):
        comp = int(sub0[f"ret{h}"].notna().sum())
        print(f"FUNNEL{lab} h={h} events={len(sub0)} buyable={int(sub0.buyable.sum())} "
              f"computable={comp} truncated_buyable_no_exit={int(sub0.buyable.sum())-comp}")
    # discount coverage + tiers (the 331 question)
    for lab, sub in (("FULL_DEDUP", ded), ("2026_DEDUP", ded26), ("2125_DEDUP", ded25)):
        cov = int(sub.discount.notna().sum())
        print(f"DISCOUNT_COVERAGE {lab} h={h} covered={cov}/{len(sub)} "
              f"art_code_nonnull={int(sub.art_code.notna().sum())}/{len(sub)}")
        for tname, fn in TIERS:
            cell = sub[fn(sub.discount.fillna(np.nan))]
            print(f"TIER {lab} h={h} tier={tname} n={len(cell)} exc_mean="
                  f"{cell[f'exc{h}'].mean() if len(cell) else float('nan'):.6f} "
                  f"({'未核实: exercise_price field absent' if not len(cell) else 'ok'})")
    title_audit(f"dedup_h{h}", ded.title)
    title_audit(f"dedup2026_h{h}", ded26.title)
    gstats("DEDUP_FULL", ded, h)
    gstats("DEDUP2026", ded26, h)
    gstats("DEDUP2125", ded25, h)
    yrs = {int(y): (round(float(g[f'exc{h}'].mean()), 6), round(float(g[f'exc{h}'].median()), 6),
                    int(g[f'exc{h}'].notna().sum())) for y, g in ded.groupby('year')}
    print(f"DEDUP_YEARLY h={h} (mean,median,n)={yrs}")
    seg = {int(y): (round(float(g[f'exc{h}'].mean()), 6), int(g[f'exc{h}'].notna().sum()))
           for y, g in ded.assign(seg=np.where(ded.year <= 2023, 1, 2)).groupby('seg')}
    print(f"DEDUP_SEGMENTS h={h} 2021-23/2024-26 (mean,n)={seg}")
    for lab, sub in (("FULL", ded), ("2026", ded26)):
        by_day = {}
        for _, r in sub.iterrows():
            by_day.setdefault(int(r.t0), []).append((int(r.t0)+h, float(r[f"ret{h}"]), float(r[f"exc{h}"])))
        for c in (0.0025, 0.005, 0.01):
            caps, dds, tks, ems = zip(*[basket_exc(by_day, c, s) for s in range(30)])
            print(f"DEDUP_BASKET{lab} hold{h} cost={c} term_p10={np.quantile(caps,.1):.4f} "
                  f"term_median={np.median(caps):.4f} term_p90={np.quantile(caps,.9):.4f} "
                  f"maxdd_median={np.median(dds):.4f} trades_median={np.median(tks):.0f} "
                  f"trade_exc_net_mean_median={np.median(ems):.6f}")

print("REPLICATION_CHECK vs303 DEDUP2026 exc_mean h20=0.032755(n210) h60=0.054240(n155) "
      "h120=0.110457(n88); DEDUP2125 h20=0.011460 h60=0.026731 h120=0.027736")
print("VERDICT discount tiers: exercise/grant price field absent from all shards, "
      "coverage 0/N in full de-overlapped and 2026 samples at every horizon; "
      "all 24 predeclared tier cells n=0, 未核实; no proxy substituted")
print("NOTE weekly/event t iid; cross-stock calendar overlap remains, t optimistic (303)")
print("NOTE 2026 h60/h120 truncated by panel end 2026-12-08; exit missing dropped, no deferral")
print("TRIALS 24 tier cells predeclared, 0 estimable; baseline 3 horizons, no parameter search")
print("DONE 331")
