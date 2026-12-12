#!/usr/bin/env python3
"""868: W4 drawdown segment 2026-04-24..2026-07-29 market context (descriptive only).
Data: ~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz
Limit-up approx: close/prev_close-1 >= 0.098 (prev_close = prior close, not official preclose).
Daily amount total: sum(amount) only for days with amount coverage >=0.90 of rows that day.
"""
import hashlib, os
import numpy as np
import pandas as pd

PATH = os.path.expanduser(os.environ.get(
    "DATA_3Y", "~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"))

h = hashlib.sha256()
with open(PATH, "rb") as f:
    for chunk in iter(lambda: f.read(1 << 20), b""):
        h.update(chunk)
print(f"MANIFEST868 file={PATH} sha256={h.hexdigest()} bytes={os.path.getsize(PATH)}")

df = pd.read_csv(PATH, usecols=["date", "symbol", "close", "amount", "prev_close", "isST"],
                 dtype={"date": str, "symbol": str})
print(f"ROWS868 rows={len(df)} symbols={df.symbol.nunique()} dates={df.date.min()}..{df.date.max()} "
      f"trading_days={df.date.nunique()}")
df["ret"] = df["close"] / df["prev_close"] - 1.0
valid = df["close"].notna() & df["prev_close"].notna() & (df["prev_close"] > 0)
df["valid_ret"] = valid
df["is_limit"] = valid & (df["ret"] >= 0.098)
df["is_up"] = valid & (df["close"] > df["prev_close"])
df["is_down"] = valid & (df["close"] < df["prev_close"])
# non-ST limit where isST known (secondary)
df["is_limit_nonst"] = df["is_limit"] & (df["isST"] == 0)

g = df.groupby("date")
daily = pd.DataFrame({
    "n_rows": g.size(),
    "n_valid": g["valid_ret"].sum(),
    "limit_cnt": g["is_limit"].sum(),
    "limit_nonst_cnt": g["is_limit_nonst"].sum(),
    "up_cnt": g["is_up"].sum(),
    "down_cnt": g["is_down"].sum(),
    "amt_sum": g["amount"].sum(min_count=1),
    "amt_n": g["amount"].count(),
    "amt_stock_med": g["amount"].median(),
    "ret_med": g["ret"].median(),
    "ret_mean": g["ret"].mean(),
}).reset_index()
daily["up_ratio"] = daily["up_cnt"] / daily["n_valid"]
daily["limit_ratio"] = daily["limit_cnt"] / daily["n_valid"]
daily["amt_cov"] = daily["amt_n"] / daily["n_rows"]
daily.loc[daily["amt_cov"] < 0.90, "amt_sum"] = np.nan
daily = daily.sort_values("date").reset_index(drop=True)
# lag1 (prior trading day) market stats, aligned to entry day t
for c in ["limit_cnt", "up_ratio", "amt_sum"]:
    daily[c + "_lag1"] = daily[c].shift(1)

def stats(name, mask):
    d = daily[mask]
    pooled = df[df["date"].isin(set(d["date"]))]
    amt_days = d["amt_sum"].dropna()
    def q(s, f):
        s = s.dropna()
        return float(f(s)) if len(s) else float("nan")
    print(
        f"GROUP868 {name} days={len(d)} range={d.date.min() if len(d) else 'NA'}..{d.date.max() if len(d) else 'NA'} "
        f"n_valid_med={q(d.n_valid, np.median):.0f} "
        f"limit_med={q(d.limit_cnt, np.median):.1f} limit_mean={q(d.limit_cnt, np.mean):.4f} "
        f"limit_p10={q(d.limit_cnt, lambda s: s.quantile(0.10)):.1f} limit_p90={q(d.limit_cnt, lambda s: s.quantile(0.90)):.1f} "
        f"limit_min={q(d.limit_cnt, np.min):.0f} limit_max={q(d.limit_cnt, np.max):.0f} "
        f"limit_nonst_mean={q(d.limit_nonst_cnt, np.mean):.4f} "
        f"limit_ratio_med={q(d.limit_ratio, np.median):.4f} limit_ratio_mean={q(d.limit_ratio, np.mean):.4f} "
        f"up_ratio_med={q(d.up_ratio, np.median):.4f} up_ratio_mean={q(d.up_ratio, np.mean):.4f} "
        f"up_cnt_med={q(d.up_cnt, np.median):.0f} "
        f"amt_days={len(amt_days)} amt_total_med_yi={q(amt_days, np.median)/1e8:.2f} "
        f"amt_total_mean_yi={q(amt_days, np.mean)/1e8:.2f} "
        f"amt_stock_pooled_med_wan={pooled.amount.median()/1e4:.2f} amt_stock_pooled_mean_wan={pooled.amount.mean()/1e4:.2f} "
        f"amt_stock_daily_med_of_med_wan={q(d.amt_stock_med, np.median)/1e4:.2f} "
        f"ret_med_of_daily_med={q(d.ret_med, np.median):.4f} "
        f"limit_lag1_med={q(d.limit_cnt_lag1, np.median):.1f} limit_lag1_mean={q(d.limit_cnt_lag1, np.mean):.4f} "
        f"up_ratio_lag1_med={q(d.up_ratio_lag1, np.median):.4f} "
        f"amt_lag1_med_yi={q(d.amt_sum_lag1, np.median)/1e8:.2f}")
    return d

seg = (daily.date >= "2026-04-24") & (daily.date <= "2026-07-29")
print("NOTE868 base_pool_863 seg=22.3077/day full2021_2026=9.0924/day y2026_rest=11.7124/day (863引用,本项未重算W4基础池)")
stats("SEG_20260424_20260729", seg)
stats("FULL_3Y_20231212_20261211", daily.date >= "2023-12-12")
stats("Y2024_2026", (daily.date >= "2024-01-01") & (daily.date <= "2026-12-11"))
stats("Y2021_2023_PARTIAL_ONLY_20231212_20231231", (daily.date >= "2021-01-01") & (daily.date <= "2023-12-31"))
print("MISSING868 Y2021_2023 2021-01-01..2023-12-11 not in 3y file = 未核实")
stats("Y2026_ALL_TO_20261211", daily.date >= "2026-01-01")
stats("Y2026_REST_EX_SEG", (daily.date >= "2026-01-01") & ~seg)
stats("PRE2026_20231212_20251231", daily.date <= "2025-12-31")
for y in ["2024", "2025", "2026"]:
    stats(f"YEAR{y}", daily.date.str.startswith(y))

# ratios seg vs baselines (from daily, recomputed)
def med(mask, col): return float(daily.loc[mask, col].median())
def mean(mask, col): return float(daily.loc[mask, col].mean())
full = daily.date >= "2023-12-12"
y2426 = (daily.date >= "2024-01-01")
rest26 = (daily.date >= "2026-01-01") & ~seg
for label, base in [("FULL3Y", full), ("Y2024_2026", y2426), ("Y2026_REST", rest26)]:
    print(f"RATIO868 SEG_vs_{label} limit_mean_ratio={mean(seg,'limit_cnt')/mean(base,'limit_cnt'):.4f} "
          f"limit_med_ratio={med(seg,'limit_cnt')/med(base,'limit_cnt'):.4f} "
          f"limit_lag1_mean_ratio={mean(seg,'limit_cnt_lag1')/mean(base,'limit_cnt_lag1'):.4f} "
          f"amt_total_med_ratio={med(seg,'amt_sum')/med(base,'amt_sum'):.4f} "
          f"amt_total_mean_ratio={mean(seg,'amt_sum')/mean(base,'amt_sum'):.4f} "
          f"up_ratio_med_diff_pp={(med(seg,'up_ratio')-med(base,'up_ratio'))*100:.2f} "
          f"up_ratio_mean_diff_pp={(mean(seg,'up_ratio')-mean(base,'up_ratio'))*100:.2f}")

# segment daily extremes + monthly within segment
d = daily[seg]
print(f"SEG_DETAIL868 limit_max_day={d.loc[d.limit_cnt.idxmax(),'date']} limit_max={int(d.limit_cnt.max())} "
      f"limit_min_day={d.loc[d.limit_cnt.idxmin(),'date']} limit_min={int(d.limit_cnt.min())} "
      f"days_limit_ge100={int((d.limit_cnt>=100).sum())} days_limit_ge50={int((d.limit_cnt>=50).sum())} "
      f"days_up_ratio_lt0.3={int((d.up_ratio<0.3).sum())} days_up_ratio_gt0.7={int((d.up_ratio>0.7).sum())}")
for m, sub in d.groupby(d.date.str[:7]):
    print(f"SEG_MONTH868 {m} days={len(sub)} limit_med={sub.limit_cnt.median():.1f} limit_mean={sub.limit_cnt.mean():.4f} "
          f"up_ratio_med={sub.up_ratio.median():.4f} amt_total_med_yi={sub.amt_sum.median()/1e8:.2f}")

# coverage / funnel
print(f"FUNNEL868 rows={len(df)} valid_ret={int(valid.sum())} invalid_ret={int((~valid).sum())} "
      f"amount_missing_rows={int(df.amount.isna().sum())} isST_missing_rows={int(df.isST.isna().sum())} "
      f"days_amt_cov_lt0.90={int((daily.amt_cov<0.90).sum())} "
      f"low_cov_days={','.join(daily.loc[daily.amt_cov<0.90,'date'])}")
print("CALIBER868 limit=ret>=9.8%近似(close/prev_close-1, prev_close=上一交易日close非官方preclose,除权日差异未核实;含ST行,ST 5%板一般达不到9.8%;未核封板) "
      "amt_total=当日主板amount求和(元→亿元),覆盖<90%日剔除; up_ratio=close>prev_close/valid")
