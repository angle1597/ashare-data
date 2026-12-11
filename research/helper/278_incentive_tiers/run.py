#!/usr/bin/env python3
"""278: 41 equity-incentive draft, scale / exercise-price-discount tiers audit.

256 confirmed the structured fields are absent. This item audits whether the
announcement TITLE can supply scale (grant shares / % of capital) or price /
discount (exercise or grant price, discount vs market): regex counts over all
draft titles, printed below. If absent, those tiers are NOT fabricated and are
reported as unverified. The only title-extractable economic dimension found is
instrument type (restricted stock only / stock option only / both / neither
keyword in title); it is stratified as the extractable part only, and is NOT a
proxy for scale or discount (actual grant price/discount remains unverified).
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
Trials: 3 fixed horizons x (overall + 4 title-instrument classes) = 15 cells;
scale/discount tiers = 0 (fields absent, not fabricated); no parameter search.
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
print(f"TYPE_NAME draft={draft.type_name.value_counts(dropna=False).to_dict()}")
# --- title extractability audit: scale / price / discount patterns ---
PATS = [
    ("scale_pct_number", r"\d+(?:\.\d+)?\s*%|百分之"),
    ("scale_share_count", r"\d+(?:\.\d+)?\s*(?:万股|亿股|万份|亿份)"),
    ("scale_words", r"授予数量|授予股数|股数|份数|占总股本|占公司总股本|授予比例|占比"),
    ("price_exercise_word", r"行权价"),
    ("price_grant_word", r"授予价|授予价格"),
    ("price_yuan_per_share", r"\d+(?:\.\d+)?\s*元\s*/\s*股|元每股"),
    ("price_word", r"价格"),
    ("discount_words", r"折价|溢价|折扣"),
    ("grant_with_number", r"授予.{0,10}\d"),
    ("headcount", r"\d+\s*人|激励对象人数|人数"),
    ("assessment_words", r"考核|业绩条件|解锁|行权期|激励对象"),
    ("any_digit", r"\d"),
    ("year_20xx", r"20\d\d"),
    ("phase_di_qi", r"第[一二三四五六七八九十\d]+期|首期"),
    ("revision_words", r"修订|调整|终止|取消|更正"),
    ("summary_word", r"摘要"),
    ("reserved_word", r"预留"),
    ("yuan_char_any", r"元"),
]
def instr_class(title):
    r, o = "限制性股票" in title, "股票期权" in title
    return ("both" if r and o else "restricted_only" if r else
            "option_only" if o else "neither")
def audit_titles(df, label):
    t = df.title.fillna("")
    counts = {k: int(t.str.contains(p, regex=True).sum()) for k, p in PATS}
    print(f"TITLE_AUDIT {label} n={len(df)} {counts}")
    ic = t.map(instr_class).value_counts().to_dict()
    print(f"TITLE_INSTR {label} {ic}")
    return counts
audit_titles(draft, "draft_excl_employee")
# yuan-char hits: show they are company-name characters, not prices
yuan_titles = draft.loc[draft.title.fillna("").str.contains("元"), "title"]
print(f"YUAN_EXAMPLES {list(yuan_titles.head(6))}")
draft["instr"] = draft.title.fillna("").map(instr_class)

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
grp = draft.groupby(["code6", "signal_date"]).instr.nunique()
print(f"DEDUP_GROUP instr_discordant_groups={int((grp > 1).sum())} of {len(grp)} groups")
draft = draft.sort_values(["signal_date", "code6", "is_summary"]).drop_duplicates(
    ["code6", "signal_date"], keep="first")
print(f"FUNNEL dedup(code6,signal_date)={len(draft)}")
audit_titles(draft, "deduped")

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
               bucket=r.bucket, buyable=buyable, gap=gap, instr=r.instr, title=r.title)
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
print(f"EVENTS n={len(ev)} distinct_codes={ev.code.nunique()} weeks={ev.week.nunique()} "
      f"buyable={int(ev.buyable.sum())} not_buyable={int((~ev.buyable).sum())} skips={dict(skips)}")
print(f"EVENT_YEARS { {int(y): int(n) for y, n in ev.groupby('year').size().items()} }")
print(f"EVENT_BUCKETS { {k: int(n) for k, n in ev.groupby('bucket').size().items()} }")
audit_titles(ev, "events")
print(f"EVENT_INSTR_YEARS " + str({k: {int(y): int(n) for y, n in g.groupby('year').size().items()}
                                   for k, g in ev.groupby('instr')}))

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

# --- title-extractable stratification only: instrument class (NOT scale/discount) ---
for cls in ("restricted_only", "option_only", "both", "neither"):
    sub = ev[ev.instr == cls]
    print(f"CLASS {cls} events={len(sub)} buyable={int(sub.buyable.sum())} "
          f"distinct_codes={sub.code.nunique()}")
    for h in (20, 60, 120):
        v = sub[f"ret{h}"].dropna(); exc = sub[f"exc{h}"]
        xs = wk_mean_series(exc, sub.week)
        xd = wk_mean_series(sub[f"ret{h}"] - sub[f"plac{h}"], sub.week)
        seg = {lab: (round(float(sub.loc[m, f"exc{h}"].mean()), 6),
                     int(sub.loc[m, f"ret{h}"].notna().sum()))
               for lab, m in [("2021-23", sub.year <= 2023), ("2024-26", sub.year >= 2024)]}
        yrs = {int(y): (round(float(g[f"exc{h}"].mean()), 6), int(g[f"ret{h}"].notna().sum()))
               for y, g in sub.groupby("year")}
        print(f"CLASS {cls} HOLD{h} n={len(v)} mean={v.mean():.6f} median={v.median():.6f} "
              f"win={float((v > 0).mean()):.4f} p10={v.quantile(.1):.6f} p90={v.quantile(.9):.6f} "
              f"exc_mean={exc.mean():.6f} exc_median={exc.median():.6f} "
              f"bench_mean={sub.loc[v.index, f'bench{h}'].mean():.6f} "
              f"exc_weekly={xs.mean():.6f} t_week_iid={tstat(xs):.3f} weeks={len(xs)} "
              f"placebo_mean={sub[f'plac{h}'].mean():.6f} diff_plac_weekly={xd.mean():.6f} "
              f"t_vs_placebo={tstat(xd):.3f} "
              f"net_mean_costs={v.mean()-0.0025:.6f}/{v.mean()-0.005:.6f}/{v.mean()-0.01:.6f} "
              f"seg={seg} yearly={yrs}")
        by_day = {}
        for _, r in sub[sub[f"ret{h}"].notna()].iterrows():
            by_day.setdefault(int(r.t0), []).append((int(r.t0) + h, float(r[f"ret{h}"])))
        for c in (0.0025, 0.005, 0.01):
            caps, dds, tks = zip(*[basket(by_day, c, s) for s in range(30)])
            print(f"CLASS {cls} BASKET hold{h} cost={c} term_p10={np.quantile(caps,.1):.4f} "
                  f"term_median={np.median(caps):.4f} term_p90={np.quantile(caps,.9):.4f} "
                  f"maxdd_median={np.median(dds):.4f} trades_median={np.median(tks):.0f}")
        for y in (2024, 2025, 2026):
            prior, cur_y = sub[sub.year.between(y - 3, y - 1)], sub[sub.year == y]
            print(f"CLASS {cls} ROLLING hold{h} test={y} prior3y_exc={prior[f'exc{h}'].mean():.6f} "
                  f"prior_n={int(prior[f'ret{h}'].notna().sum())} "
                  f"test_exc={cur_y[f'exc{h}'].mean():.6f} test_n={int(cur_y[f'ret{h}'].notna().sum())}")
# restricted vs option weekly excess difference (entry-week means, iid, optimistic)
for h in (20, 60, 120):
    a = pd.DataFrame({"v": ev.loc[ev.instr == "restricted_only", f"exc{h}"],
                      "w": ev.loc[ev.instr == "restricted_only", "week"]}).dropna() \
        .groupby("w").v.mean()
    b = pd.DataFrame({"v": ev.loc[ev.instr == "option_only", f"exc{h}"],
                      "w": ev.loc[ev.instr == "option_only", "week"]}).dropna() \
        .groupby("w").v.mean()
    j = pd.concat([a.rename("r"), b.rename("o")], axis=1).dropna()
    print(f"DIFF restricted_minus_option HOLD{h} paired_weeks={len(j)} "
          f"weekly_diff_mean={float((j.r - j.o).mean()):.6f} t_paired_iid={tstat((j.r - j.o).to_numpy()):.3f} "
          f"event_exc_diff={float(ev.loc[ev.instr=='restricted_only', f'exc{h}'].mean() - ev.loc[ev.instr=='option_only', f'exc{h}'].mean()):.6f}")

print("NOTE scale tiers (grant shares / % of capital) and price/discount tiers "
      "(exercise/grant price, discount vs market) are ABSENT from columns and titles: "
      "unverified, not fabricated; instrument class is not a proxy for either")
print("NOTE weekly t is iid on entry-week mean excess; overlapping holds (esp. 60/120) "
      "make iid t optimistic; block-bootstrap CIs are in helper-251, not rerun here")
print("NOTE exit missing close dropped without deferral (truncation printed per horizon); "
      "basket is sequential single-stock random pick, not an equal-weight portfolio")
print("TRIALS: 3 fixed horizons x (overall + 4 title-instrument classes) = 15 cells; "
      "scale/discount tiers = 0 (absent, not fabricated); no parameter search")
print("DONE 278")
