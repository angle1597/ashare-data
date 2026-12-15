#!/usr/bin/env python3
"""HELPER_TODO 4793: main-board equal-weight benchmark, yearly terminal & drawdown.

Frozen definition (no parameter search):
- Universe: rows in the main-board daily file (incl. since-delisted codes while
  they have rows), unadjusted closes.
- Fail-closed on isST: rows with missing isST are dropped; a date whose isST
  is entirely missing contributes no return and truncates the usable tail.
- Daily equal-weight close-to-close return on date t:
    mean over codes with isST_t == 0, close_t > 0 and prev_close > 0 of
    (close_t / prev_close - 1),
  where prev_close is that code's previous available row in the usable data
  (prev-day ST status unrestricted; gap/suspension returns are attributed to
  the resumption date and counted in the funnel).
- Index starts at 1.0 on the first usable date (no return that day) and
  compounds daily. Yearly terminal = product of (1+r) over return dates in
  that calendar year (2023 and 2026 are partial). Halves = first/second half
  of return days by count.
- Cost sensitivity: turnover assumption = one full replacement per 252
  return days, total cost c per replacement (not per side), applied as a
  smooth daily drag factor (1-c)**(1/252). This is NOT the cost of literally
  rebalancing equal-weight every day (that turnover is unmeasured here);
  it is an annual-turnover sensitivity allowance only.
- Weekly t: ISO year-week compounded returns, t = mean/(sd/sqrt(n)).
Caveats printed, not hidden: unadjusted prices (ex-dividend drops count as
losses), delisted codes included only to their last row (no terminal -100%
assumed), ST-entry day excluded but ST-exit day included (asymmetry).
"""
import math
from pathlib import Path

import numpy as np
import pandas as pd

SRC = Path.home() / "workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
COSTS = [0.0025, 0.005, 0.01]


def max_dd(index: pd.Series):
    """index: cumulative level series. Returns (max_dd, peak_date, trough_date)."""
    peak = index.cummax()
    dd = index / peak - 1.0
    trough = dd.idxmin()
    peak_date = index.loc[:trough].idxmax()
    return float(dd.min()), peak_date, trough


def weekly_t(daily: pd.Series):
    """daily: returns indexed by date. ISO-week compounded t-stat."""
    iso = daily.index.isocalendar()
    key = iso["year"].astype(int) * 100 + iso["week"].astype(int)
    wk = daily.groupby(key.values).apply(lambda s: float(np.prod(1.0 + s) - 1.0))
    n = len(wk)
    if n < 2 or wk.std(ddof=1) == 0:
        return n, float("nan"), float("nan")
    t = wk.mean() / (wk.std(ddof=1) / math.sqrt(n))
    return n, float(wk.mean()), float(t)


def main():
    df = pd.read_csv(SRC, usecols=["date", "code", "close", "isST"], dtype={"code": str})
    print("=== FUNNEL ===")
    print(f"source={SRC}")
    print(f"rows_total={len(df)} codes_total={df['code'].nunique()} "
          f"dates_total={df['date'].nunique()} range={df['date'].min()}..{df['date'].max()}")

    miss = df["isST"].isna()
    print(f"rows_isST_missing_dropped={int(miss.sum())} "
          f"dates_with_missing_isST={df.loc[miss, 'date'].nunique()} "
          f"missing_range={df.loc[miss, 'date'].min() if miss.any() else 'none'}"
          f"..{df.loc[miss, 'date'].max() if miss.any() else 'none'}")
    usable = df.loc[~miss].copy()
    print(f"rows_usable={len(usable)} dates_usable={usable['date'].nunique()} "
          f"usable_range={usable['date'].min()}..{usable['date'].max()} "
          f"codes_usable={usable['code'].nunique()}")
    print(f"rows_isST1_usable={int((usable['isST'] == 1).sum())} "
          f"rows_close_nonpos_or_na={int(((usable['close'] <= 0) | usable['close'].isna()).sum())}")

    usable = usable.sort_values(["code", "date"]).reset_index(drop=True)
    g = usable.groupby("code", sort=False)
    usable["prev_close"] = g["close"].shift(1)
    usable["prev_date"] = g["date"].shift(1)
    usable["prev_isST"] = g["isST"].shift(1)

    elig = usable[(usable["isST"] == 0) & (usable["close"] > 0) & (usable["prev_close"] > 0)].copy()
    print(f"return_observations={len(elig)} codes_with_returns={elig['code'].nunique()}")
    all_dates = sorted(usable["date"].unique())
    prev_trading = {all_dates[i]: all_dates[i - 1] for i in range(1, len(all_dates))}
    gap = elig["prev_date"] != elig["date"].map(prev_trading)
    print(f"gap_returns_prev_row_not_immediate_prior_trading_day={int(gap.sum())} "
          f"({gap.mean():.4%} of return obs)")
    print(f"returns_with_prev_day_ST={int((elig['prev_isST'] == 1).sum())}")
    # delisting tail accounting
    last = usable.groupby("code")["date"].max()
    final_date = usable["date"].max()
    ended = last[last < final_date]
    print(f"codes_last_row_before_final_date={len(ended)} final_date={final_date} "
          f"(included to last row only; no terminal value assumed)")
    print("codes_ending_by_year=" + ",".join(
        f"{y}:{n}" for y, n in ended.str[:4].value_counts().sort_index().items()))

    elig["ret"] = elig["close"] / elig["prev_close"] - 1.0
    daily = elig.groupby("date")["ret"].mean()
    counts = elig.groupby("date")["ret"].size()
    daily.index = pd.to_datetime(daily.index)
    counts.index = pd.to_datetime(counts.index)
    print(f"return_days={len(daily)} first_return_date={daily.index.min().date()} "
          f"last_return_date={daily.index.max().date()}")
    print(f"eligible_per_day min={counts.min()} median={counts.median():.0f} "
          f"mean={counts.mean():.1f} max={counts.max()}")
    print(f"daily_ret mean={daily.mean():.6f} sd={daily.std(ddof=1):.6f} "
          f"min={daily.min():.4f} max={daily.max():.4f}")

    def net_daily(c):
        return (1.0 + daily) * (1.0 - c) ** (1.0 / 252.0) - 1.0

    def summarise(label, rets):
        idx = (1.0 + rets).cumprod()
        # prepend 1.0 anchor the day before the segment for DD purposes
        anchored = pd.concat([pd.Series([1.0], index=[rets.index[0] - pd.Timedelta(days=1)]), idx])
        dd, pk, tr = max_dd(anchored)
        n_wk, wk_mean, t = weekly_t(rets)
        print(f"{label}: days={len(rets)} {rets.index.min().date()}..{rets.index.max().date()} "
              f"terminal_gross={idx.iloc[-1]:.4f} maxDD_gross={dd:.4f} "
              f"peak={pk.date()} trough={tr.date()} weeks={n_wk} wk_mean={wk_mean:.5f} weekly_t={t:.3f}")
        for c in COSTS:
            nidx = (1.0 + net_daily(c).loc[rets.index]).cumprod()
            nanch = pd.concat([pd.Series([1.0], index=[rets.index[0] - pd.Timedelta(days=1)]), nidx])
            ndd, _, _ = max_dd(nanch)
            print(f"  cost={c:.2%}/yr-turnover: terminal_net={nidx.iloc[-1]:.4f} maxDD_net={ndd:.4f}")
        return idx

    print("\n=== FULL PERIOD ===")
    full_idx = summarise("FULL", daily)
    print(f"full_terminal_gross_check={full_idx.iloc[-1]:.6f}")
    print(f"full_index_peak_level={full_idx.max():.4f} peak_date={full_idx.idxmax().date()}")
    for y in sorted(set(daily.index.year)):
        seg = full_idx[full_idx.index.year == y]
        print(f"index_level_last_day_{y}={seg.iloc[-1]:.4f} on {seg.index[-1].date()}")

    print("\n=== YEARLY (within-year compounding; 2023/2026 partial) ===")
    for y, rets in daily.groupby(daily.index.year):
        c_y = counts[counts.index.year == y]
        print(f"-- {y}: eligible/day min={c_y.min()} median={c_y.median():.0f} max={c_y.max()}")
        summarise(f"YEAR {y}", rets)

    print("\n=== HALVES (by return-day count) ===")
    half = len(daily) // 2
    summarise("HALF1", daily.iloc[:half])
    summarise("HALF2", daily.iloc[half:])

    print("\n=== K2 RECONCILIATION INPUT ===")
    print("K2_reference_range_given=1.41-1.44 (definition/interval not in this script; "
          "see report for local verification status)")
    print(f"this_benchmark_full_gross={full_idx.iloc[-1]:.4f} "
          f"net@0.5%={(1.0 + net_daily(0.005)).prod():.4f} "
          f"interval={daily.index.min().date()}..{daily.index.max().date()} "
          f"(index anchored {all_dates[0]})")
    print("formal_pass=0 (benchmark, not a strategy); trials=1 frozen definition, no scan")


if __name__ == "__main__":
    main()
