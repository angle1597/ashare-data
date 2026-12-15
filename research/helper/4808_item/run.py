#!/usr/bin/env python3
"""4808: 冷门池v2近似口径 周快照重合率/换手率与换仓成本拖累（描述性，formal_pass=0）"""
import os
import numpy as np
import pandas as pd

PATH = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
COSTS = [0.0025, 0.005, 0.01]  # 单边成本率假设

def q(s, p):
    return float(np.quantile(s, p)) if len(s) else float("nan")

def main():
    df = pd.read_csv(PATH, usecols=["date", "code", "close", "isST", "turnover"],
                     dtype={"code": str})
    df["date"] = pd.to_datetime(df["date"])
    df["code"] = df["code"].str.zfill(6)
    df = df.sort_values(["code", "date"]).reset_index(drop=True)
    print(f"rows={len(df)} codes={df.code.nunique()} date_min={df.date.min().date()} date_max={df.date.max().date()}")
    print(f"missing: isST={df.isST.isna().sum()} turnover={df.turnover.isna().sum()} close={df.close.isna().sum()}")
    miss = df[df.isST.isna() | df.turnover.isna()]
    if len(miss):
        print(f"missing_isST_or_turnover_date_range={miss.date.min().date()}..{miss.date.max().date()} rows={len(miss)}")

    # 近20个交易行平均换手率（要求20个非缺失）
    g = df.groupby("code")["turnover"]
    df["turn20"] = g.transform(lambda s: s.rolling(20, min_periods=20).mean())

    # 每ISO周最后交易日（全市场交易日历）
    cal = pd.DataFrame({"date": sorted(df.date.unique())})
    iso = cal.date.dt.isocalendar()
    cal["iso_year"], cal["iso_week"] = iso.year.astype(int), iso.week.astype(int)
    form_dates = cal.groupby(["iso_year", "iso_week"])["date"].max().tolist()
    print(f"iso_weeks_attempted={len(form_dates)} first={form_dates[0].date()} last={form_dates[-1].date()}")

    snapshots, funnel = [], []
    for d in form_dates:
        day = df[df.date == d]
        n0 = len(day)
        s1 = day[day.isST == 0]                       # isST已知且=0，缺失fail-closed
        s2 = s1[s1.close >= 3]
        s3 = s2[s2.turn20.notna()]
        if len(s3) == 0:
            funnel.append((d, n0, len(s1), len(s2), len(s3), 0))
            continue
        thr = s3.turn20.quantile(0.20)
        pool = s3[s3.turn20 <= thr]
        funnel.append((d, n0, len(s1), len(s2), len(s3), len(pool)))
        snapshots.append((d, set(pool.code)))
    fun = pd.DataFrame(funnel, columns=["date", "rows", "isST0", "close_ge3", "has_turn20", "pool"])
    ok = fun[fun.pool > 0]
    print(f"weeks_with_snapshot={len(snapshots)} weeks_empty_failclosed={len(fun)-len(ok)}")
    if len(fun) > len(ok):
        print("empty_weeks:", [str(d.date()) for d in fun[fun.pool == 0].date])
    print("funnel_median_per_formation_day:")
    print(ok[["rows", "isST0", "close_ge3", "has_turn20", "pool"]].median().to_string())
    print(f"pool_size: median={ok.pool.median():.1f} min={ok.pool.min()} max={ok.pool.max()} "
          f"first_snapshot={snapshots[0][0].date()}({len(snapshots[0][1])}) last_snapshot={snapshots[-1][0].date()}({len(snapshots[-1][1])})")

    rows = []
    for (d0, a), (d1, b) in zip(snapshots, snapshots[1:]):
        inter, new, exit_ = a & b, b - a, a - b
        traded_frac = len(exit_) / len(a) + len(new) / len(b)  # 等权卖出+买入名义占比
        r = dict(prev_date=d0, date=d1, gap_days=(d1 - d0).days,
                 prev_n=len(a), curr_n=len(b), inter=len(inter), new=len(new), exit=len(exit_),
                 jaccard=len(inter) / len(a | b), retention=len(inter) / len(a),
                 retention_curr=len(inter) / len(b),
                 turnover_rate=(len(new) + len(exit_)) / len(a),
                 traded_frac=traded_frac)
        for c in COSTS:
            r[f"drag_{c}"] = c * traded_frac
        rows.append(r)
    m = pd.DataFrame(rows)
    print(f"\nadjacent_pairs={len(m)} gap_days_median={m.gap_days.median():.0f} gap_days_max={m.gap_days.max()}")
    cols = ["jaccard", "retention", "retention_curr", "turnover_rate", "traded_frac", "new", "exit"]
    print("\noverall (median / mean / p10 / p90):")
    for c in cols:
        print(f"{c}: median={m[c].median():.4f} mean={m[c].mean():.4f} p10={q(m[c],.1):.4f} p90={q(m[c],.9):.4f}")

    print("\nweekly cost drag (单边成本率 x (卖出占比+买入占比)，等权):")
    for c in COSTS:
        w = m[f"drag_{c}"]
        print(f"cost={c:.2%}: weekly_median={w.median():.4%} weekly_mean={w.mean():.4%} "
              f"annualized_median_compound={(1-w.median())**52-1:.2%} annualized_mean_compound={(1-w.mean())**52-1:.2%}")

    m["year"] = m.date.dt.year
    print("\nby_year (curr snapshot year):")
    print(m.groupby("year").agg(pairs=("date", "size"), jaccard_med=("jaccard", "median"),
          retention_med=("retention", "median"), turnover_med=("turnover_rate", "median"),
          drag_0p5_med=("drag_0.005", "median")).round(4).to_string())

    half = len(m) // 2
    print(f"\ntwo_halves: first_pairs={half} ({m.date.iloc[0].date()}..{m.date.iloc[half-1].date()}) "
          f"second_pairs={len(m)-half} ({m.date.iloc[half].date()}..{m.date.iloc[-1].date()})")
    for name, part in [("first_half", m.iloc[:half]), ("second_half", m.iloc[half:])]:
        print(f"{name}: jaccard_med={part.jaccard.median():.4f} retention_med={part.retention.median():.4f} "
              f"turnover_med={part.turnover_rate.median():.4f} drag_0.5%_med={part['drag_0.005'].median():.4%} "
              f"pool_curr_med={part.curr_n.median():.0f}")

    # 操作频率：每周新进/退出只数
    print(f"\nops_per_week: new_median={m.new.median():.0f} exit_median={m.exit.median():.0f} "
          f"total_trades_median={(m.new+m.exit).median():.0f} total_trades_mean={(m.new+m.exit).mean():.1f}")
    m.to_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pairs.csv"), index=False)
    fun.to_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "funnel.csv"), index=False)
    print("formal_pass=0 (描述性，不作买信号，不扫参)")

if __name__ == "__main__":
    main()
