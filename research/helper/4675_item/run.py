#!/usr/bin/env python3
"""4675: 退市股纳入与否对结果影响量化 (local subsample, diagnostic only).

Proxy: codes whose last row date < 2026-12-01 (delisted / long-suspended proxy;
true delisting list unverified). Excluding them uses future information and is
NOT tradable -- shown only to size survivorship bias.
Universe: isST == 0 only (point-in-time; NaN fail-closed).
A) Equal-weight daily return index: per date mean(close/prev_close-1) across
   codes present that date, compounded. Gross, daily-rebalanced, no costs.
B) 10-day +50% hit rate: entry code-days (isST==0, close>0) where the code's
   own 10th subsequent trading row close / entry close - 1 >= 0.50.
formal_pass=0 always: diagnostic, not a strategy candidate.
"""
import os
import numpy as np
import pandas as pd

PATH = os.environ.get(
    "ASHARE_DAILY",
    "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz",
)
CUTOFF = pd.Timestamp("2026-12-01")
CUTOFF2 = pd.Timestamp("2026-01-01")


def eqw_stats(df, label):
    """df: rows with date, ret. Returns dict of equal-weight daily index stats."""
    daily = df.groupby("date")["ret"].mean().sort_index()
    n_per_day = df.groupby("date")["ret"].size()
    if len(daily) == 0:
        print(f"{label}: no rows")
        return None
    equity = (1.0 + daily).cumprod()
    terminal = float(equity.iloc[-1])
    dd = float((equity / equity.cummax() - 1.0).min())
    print(f"{label}: days={len(daily)} {daily.index.min().date()}~{daily.index.max().date()} "
          f"avg_codes_per_day={n_per_day.mean():.1f} "
          f"mean_daily_ret={daily.mean()*100:.4f}% median_daily_ret={daily.median()*100:.4f}% "
          f"terminal={terminal:.4f}x total_ret={(terminal-1)*100:.2f}% max_drawdown={dd*100:.2f}%")
    # yearly compounded from daily means
    yr = daily.groupby(daily.index.year).apply(lambda s: float((1.0 + s).prod()))
    print(f"{label}_yearly_terminal: " + " ".join(f"{y}={v:.4f}x" for y, v in yr.items()))
    return {"daily": daily, "terminal": terminal, "mean_daily": float(daily.mean()),
            "median_daily": float(daily.median()), "max_dd": dd, "days": len(daily)}


def hit_stats(df, label):
    """df sorted by code,date with close; forward 10th own-row return."""
    d = df.copy()
    d["fwd10_close"] = d.groupby("code")["close"].shift(-10)
    d = d[d["fwd10_close"].notna() & (d["close"] > 0)]
    d["fwd10_ret"] = d["fwd10_close"] / d["close"] - 1.0
    hits = int((d["fwd10_ret"] >= 0.50).sum())
    n = len(d)
    rate = hits / n if n else float("nan")
    print(f"{label}: n_obs={n} hits={hits} hit_rate={rate*100:.4f}% "
          f"mean_fwd10_ret={d['fwd10_ret'].mean()*100:.3f}% median_fwd10_ret={d['fwd10_ret'].median()*100:.3f}%")
    return {"n": n, "hits": hits, "rate": rate}


def main():
    print(f"path={PATH}")
    raw = pd.read_csv(PATH, usecols=["date", "code", "open", "close", "prev_close", "isST", "amount"],
                      dtype={"code": str})
    raw["date"] = pd.to_datetime(raw["date"])
    raw["code"] = raw["code"].str.zfill(6)
    print(f"raw_rows={len(raw)} raw_codes={raw['code'].nunique()} "
          f"date_range={raw['date'].min().date()}~{raw['date'].max().date()}")
    nan_st = raw[raw["isST"].isna()]
    if len(nan_st):
        print(f"isST_NaN_rows={len(nan_st)} isST_NaN_date_range={nan_st['date'].min().date()}~{nan_st['date'].max().date()}")
    print(f"isST_eq1_rows={int((raw['isST'] == 1).sum())} isST_eq0_rows={int((raw['isST'] == 0).sum())}")

    last = raw.groupby("code")["date"].max()
    tail88 = set(last[last < CUTOFF].index)
    tail70 = set(last[last < CUTOFF2].index)
    print(f"codes_last_lt_2026-12-01={len(tail88)} codes_last_lt_2026-01-01={len(tail70)}")
    if tail88:
        print(f"tail_last_date_range={last.loc[list(tail88)].min().date()}~{last.loc[list(tail88)].max().date()}")
    print("NOTE tail proxy = delisted/long-suspended/data-truncation; true delisting list unverified")
    print("NOTE excluding tail uses future information (last date known only ex post); NOT tradable")

    # Universe: point-in-time non-ST, fail-closed on NaN isST
    df = raw[raw["isST"] == 0].copy()
    df = df[(df["close"] > 0) & (df["prev_close"] > 0)]
    df["ret"] = df["close"] / df["prev_close"] - 1.0
    df = df[np.isfinite(df["ret"])]
    df["is_tail"] = df["code"].isin(tail88)
    print(f"universe_rows_isST0={len(df)} universe_codes={df['code'].nunique()} "
          f"tail_codes_in_universe={df.loc[df['is_tail'], 'code'].nunique()} "
          f"date_range={df['date'].min().date()}~{df['date'].max().date()}")
    print(f"ret_outliers_abs_gt_30pct_rows={int((df['ret'].abs() > 0.30).sum())} "
          f"ret_min={df['ret'].min()*100:.2f}% ret_max={df['ret'].max()*100:.2f}%")

    print("\n== A) equal-weight daily return index (gross, daily rebalanced, no costs) ==")
    a_all = eqw_stats(df, "A_all_incl_tail")
    a_ex = eqw_stats(df[~df["is_tail"]], "A_excl_tail88_future_info")
    a_tail = eqw_stats(df[df["is_tail"]], "A_tail88_only")
    if a_all and a_ex:
        print(f"A_diff_excl_minus_incl: terminal_diff={a_ex['terminal']-a_all['terminal']:+.4f}x "
              f"terminal_ratio_excl/incl={a_ex['terminal']/a_all['terminal']:.4f} "
              f"mean_daily_diff={(a_ex['mean_daily']-a_all['mean_daily'])*100:+.4f}pp/day")
    if a_tail:
        pooled = df.loc[df["is_tail"], "ret"]
        print(f"A_tail88_pooled_code_day: n={len(pooled)} mean_ret={pooled.mean()*100:.4f}% "
              f"median_ret={pooled.median()*100:.4f}%")

    print("\n== B) 10-day +50% hit rate (entry isST==0; fwd = own 10th subsequent row close) ==")
    sdf = df.sort_values(["code", "date"])
    b_all = hit_stats(sdf, "B_all_incl_tail")
    b_ex = hit_stats(sdf[~sdf["is_tail"]], "B_excl_tail88_future_info")
    b_tail = hit_stats(sdf[sdf["is_tail"]], "B_tail88_only")
    print(f"B_diff_excl_minus_incl: hit_rate_diff={(b_ex['rate']-b_all['rate'])*100:+.4f}pp "
          f"hit_rate_ratio_excl/incl={b_ex['rate']/b_all['rate']:.4f}" if b_all["rate"] else "B_diff: n/a")
    # sensitivity: standing discipline entry price >= 3
    print("-- sensitivity entry close>=3 --")
    sdf3 = sdf[sdf["close"] >= 3]
    hit_stats(sdf3, "B_all_incl_tail_pxge3")
    hit_stats(sdf3[~sdf3["is_tail"]], "B_excl_tail88_pxge3")
    hit_stats(sdf3[sdf3["is_tail"]], "B_tail88_only_pxge3")

    print("\nformal_pass=0 (diagnostic of survivorship bias; exclusion arm uses future info, not a strategy)")


if __name__ == "__main__":
    main()
