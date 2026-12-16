#!/usr/bin/env python3
"""5211 公告窄口R2最近一年信号复盘.
R2 frozen definition (18w-work/46_ann_narrow_prereg.md, 2026-12-11):
 ctrl_change (控股权/实控人变更) + earn_up (业绩预增/扭亏), PIT signal_date
 (pre-open <09:15 same day, else next trading day; field from classify.py),
 dedup code+category+signal_date, buy signal_date open (first executable),
 filters: prev_close>=3, entry isST==0 (NaN fail-closed), open gap vs prev_close
 in (-9.5%,+9.5%) [sealed limit open = not buyable], 10k CNY 100-share lot.
Window: last 12 complete classified months signal_date 2025-12-01..2026-11-30.
Returns: r5/r10 = close(entry+5/+10 trading days)/open(entry)-1, suspended
 forward-filled last close; net = r - cost (0.25/0.5/1% round trip).
Also: weekly-equal t, same-date qualified-mainboard equal-weight control,
 single-slot sequential basket (hold5, seeds 0-29, next entry > prev exit),
 code-last-digit odd/even halves (reported; formal pass needs 5 lines both halves).
"""
import os, bisect
import numpy as np, pandas as pd

ANN_DIR = os.environ.get("ANN_CLASSIFIED_DIR",
    "/home/hatch/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified")
DAILY = os.environ.get("ASHARE_DAILY",
    "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
LO, HI = "2025-12-01", "2026-11-30"

cls = pd.concat([pd.read_csv(os.path.join(ANN_DIR, f"ann_classified_{y}.csv"),
                 dtype={"code": str}, usecols=["code", "signal_date", "category"])
                 for y in (2025, 2026)], ignore_index=True)
cls["code"] = cls["code"].str.zfill(6)
cls["signal_date"] = cls["signal_date"].astype(str).str[:10]
print(f"classified 2025+2026 rows={len(cls)} signal_range={cls.signal_date.min()}..{cls.signal_date.max()}")
sub = cls[cls.category.isin(["ctrl_change", "earn_up"]) & cls.signal_date.between(LO, HI)].copy()
print(f"window {LO}..{HI} R2 raw={len(sub)} by_cat={sub.category.value_counts().to_dict()}")
sub = sub.drop_duplicates(["code", "category", "signal_date"]).sort_values(["signal_date", "code"])
print(f"dedup code+category+signal_date={len(sub)} by_cat={sub.category.value_counts().to_dict()}")

d = pd.read_csv(DAILY, dtype={"code": str},
                usecols=["date", "code", "open", "close", "prev_close", "isST"])
d["code"] = d["code"].str.zfill(6); d["date"] = d["date"].astype(str).str[:10]
print(f"daily rows={len(d)} codes={d.code.nunique()} range={d.date.min()}..{d.date.max()} isST_NaN={int(d.isST.isna().sum())}")
cal = sorted(d.date.unique()); cal_idx = {x: i for i, x in enumerate(cal)}
by, dates_of = {}, {}
for code, g in d.sort_values("date").groupby("code"):
    by[code] = {r.date: (r.open, r.close, r.prev_close, r.isST) for r in g.itertuples(index=False)}
    dates_of[code] = sorted(by[code])

def close_ff(code, date):
    ds = dates_of.get(code, []); i = bisect.bisect_right(ds, date) - 1
    return by[code][ds[i]][1] if i >= 0 else np.nan

rows, funnel = [], {}
for r in sub.itertuples(index=False):
    def drop(k): funnel[k] = funnel.get(k, 0) + 1
    if r.signal_date not in cal_idx: drop("signal_not_trading_day"); continue
    en = cal_idx[r.signal_date]; rec = by.get(r.code, {}).get(r.signal_date)
    if rec is None: drop("no_entry_row_suspended_or_missing"); continue
    o, c, pc, st = rec
    if pd.isna(st) or st != 0: drop("isST_failclosed_or_ST"); continue
    if pd.isna(pc) or pc < 3: drop("prev_close<3_or_nan"); continue
    if pd.isna(o) or o <= 0: drop("no_open"); continue
    gap = o / pc - 1
    if gap >= 0.095: drop("sealed_limit_up_open_not_buyable"); continue
    if gap <= -0.095: drop("sealed_limit_down_open"); continue
    if int(10000 // (o * 100)) * 100 <= 0: drop("lot0_1wan"); continue
    if en + 10 >= len(cal): drop("en+10_beyond_daily"); continue
    c5, c10 = close_ff(r.code, cal[en + 5]), close_ff(r.code, cal[en + 10])
    if pd.isna(c5) or pd.isna(c10): drop("no_close5_or_10"); continue
    rows.append(dict(code=r.code, cat=r.category, signal_date=r.signal_date,
                     month=r.signal_date[:7], year=r.signal_date[:4], en=en,
                     open=o, gap=gap, r5=c5 / o - 1, r10=c10 / o - 1,
                     week=pd.Timestamp(r.signal_date).strftime("%G-W%V")))
ev = pd.DataFrame(rows)
print("funnel_drops", funnel)
dedup_n = len(sub)
print(f"buyable_qualified={len(ev)} buyable_rate_of_dedup={len(ev)/dedup_n:.4%} "
      f"sealed_up_rate={funnel.get('sealed_limit_up_open_not_buyable',0)/dedup_n:.4%}")
print(f"qualified by_cat={ev.cat.value_counts().to_dict()} independent_weeks={ev.week.nunique()} "
      f"signal_days={ev.signal_date.nunique()}")

def wk_t(g, col):
    w = g.groupby("week")[col].mean()
    return (w.mean() / (w.std(ddof=1) / np.sqrt(len(w)))) if len(w) > 2 and w.std(ddof=1) > 0 else np.nan

def stats(g, label):
    if len(g) == 0: print(label, "n=0"); return
    s = f"{label} n={len(g)} weeks={g.week.nunique()}"
    for h in ("r5", "r10"):
        s += (f" | {h} gross_mean={g[h].mean():.4%} median={g[h].median():.4%} "
              f"p10={g[h].quantile(.1):.4%} p90={g[h].quantile(.9):.4%} win={(g[h]>0).mean():.4%}")
        for cost in (0.0025, 0.005, 0.01):
            s += f" net@{cost:.2%}mean={g[h].mean()-cost:.4%}"
        s += f" wk_t_net@0.5%={wk_t(g.assign(x=g[h]-0.005),'x'):.3f}"
    s += f" | hit10_+50%={int((g.r10>=0.5).sum())}/{len(g)}={(g.r10>=0.5).mean():.4%} gap_mean={g.gap.mean():.4%} gap_median={g.gap.median():.4%}"
    print(s)

stats(ev, "ALL_R2")
for cat, g in ev.groupby("cat"): stats(g, cat)
for y, g in ev.groupby("year"): stats(g, f"year_{y}")
for m, g in ev.groupby("month"): stats(g, f"month_{m}")
ev["parity"] = ev.code.str[-1].astype(int) % 2
for p, g in ev.groupby("parity"): stats(g, f"code_last_digit_{'odd' if p else 'even'}")

# Control: same signal dates, all qualified mainboard stock-days (same filters),
# equal-weight mean r5/r10 per date, then averaged over signal dates.
sig_dates = sorted(ev.signal_date.unique())
ctrl = []
for sd in sig_dates:
    en = cal_idx[sd]
    if en + 10 >= len(cal): continue
    day = d[d.date == sd]
    day = day[(day.isST == 0) & (day.prev_close >= 3) & (day.open > 0)]
    gap = day.open / day.prev_close - 1
    day = day[(gap > -0.095) & (gap < 0.095)]
    r5 = np.array([close_ff(c, cal[en+5]) for c in day.code]) / day.open.values - 1
    r10 = np.array([close_ff(c, cal[en+10]) for c in day.code]) / day.open.values - 1
    ok = np.isfinite(r5) & np.isfinite(r10)
    ctrl.append(dict(signal_date=sd, n=int(ok.sum()), r5=np.nanmean(r5[ok]), r10=np.nanmean(r10[ok]),
                     week=pd.Timestamp(sd).strftime("%G-W%V")))
ct = pd.DataFrame(ctrl)
print(f"CONTROL same-date qualified mainboard EW: dates={len(ct)} avg_names={ct.n.mean():.1f} "
      f"r5_mean={ct.r5.mean():.4%} r10_mean={ct.r10.mean():.4%} net@0.5% r5={ct.r5.mean()-0.005:.4%} r10={ct.r10.mean()-0.005:.4%}")
# Excess: event mean minus control mean on its date, weekly t
mrg = ev.merge(ct[["signal_date", "r5", "r10"]], on="signal_date", suffixes=("", "_ctrl"))
for h in ("r5", "r10"):
    mrg["x"] = mrg[h] - mrg[h + "_ctrl"]
    print(f"EXCESS {h} mean={mrg.x.mean():.4%} median={mrg.x.median():.4%} wk_t={wk_t(mrg,'x'):.3f}")

# Single-slot sequential basket, hold5 exit close(en+5), seeds 0-29 (prereg mechanics)
for cost in (0.0025, 0.005, 0.01):
    terms, dds, ntr = [], [], []
    by_day = {sd: g for sd, g in ev.groupby("signal_date")}
    for seed in range(30):
        rng = np.random.default_rng(seed); nav, peak, mdd, free_after, trades = 1.0, 1.0, 0.0, -1, 0
        for sd in sig_dates:
            g = by_day[sd]; en = int(g.en.iloc[0])
            if en <= free_after: continue
            pick = g.iloc[rng.integers(len(g))]
            f = int(10000 // (pick.open * 100)) * 100 * pick.open / 10000
            nav *= 1 + f * (pick.r5 - cost); trades += 1; free_after = en + 5
            peak = max(peak, nav); mdd = min(mdd, nav / peak - 1)
        terms.append(nav); dds.append(mdd); ntr.append(trades)
    terms, dds = np.array(terms), np.array(dds)
    print(f"BASKET hold5 cost={cost:.2%} seeds=30 trades_median={np.median(ntr):.0f} "
          f"terminal_median={np.median(terms):.4f} p10={np.quantile(terms,.1):.4f} p90={np.quantile(terms,.9):.4f} "
          f"maxDD_median={np.median(dds):.4%} maxDD_worst={dds.min():.4%}")

print("top5 r10"); print(ev.nlargest(5, "r10")[["code","cat","signal_date","gap","r5","r10"]].to_string(index=False))
print("bottom5 r10"); print(ev.nsmallest(5, "r10")[["code","cat","signal_date","gap","r5","r10"]].to_string(index=False))
print("formal_pass=0 (recent-year record; no 5-line pass claimed, halves above for reference)")
