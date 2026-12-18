#!/usr/bin/env python3
"""6525 aucseries matched_vol unit check vs auc_vol_lots (lots, per 6520).

Same-month same-shard pair from Release tag `auction`:
  bf_s0_auc_202611.parquet        (09:25 formal match, auc_vol_lots in lots)
  bf_s0_aucseries_202611.parquet  (auction process snapshots, matched_vol raw)
Last snapshot with time<=09:25:00 per (date,code); ratio=matched_vol/auc_vol_lots.
ratio ~1 => matched_vol in lots; ratio ~100 => in shares.
Downloads the two assets (<2MB each) if absent. Needs pandas+pyarrow.
"""
import os, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = "https://github.com/angle1597/ashare-data/releases/download/auction/"
FILES = ["bf_s0_auc_202611.parquet", "bf_s0_aucseries_202611.parquet"]


def main():
    import pandas as pd

    lines = []
    for name in FILES:
        path = os.path.join(HERE, name)
        if not os.path.exists(path):
            urllib.request.urlretrieve(BASE + name, path)
            lines.append(f"downloaded={name} bytes={os.path.getsize(path)}")
        else:
            lines.append(f"local={name} bytes={os.path.getsize(path)}")

    auc = pd.read_parquet(os.path.join(HERE, FILES[0]))
    ser = pd.read_parquet(os.path.join(HERE, FILES[1]))
    lines.append(f"auc_rows={len(auc)} auc_dates={auc['date'].min()}..{auc['date'].max()} "
                 f"n_days={auc['date'].nunique()} n_codes={auc['code'].nunique()}")
    lines.append(f"series_rows={len(ser)} series_dates={ser['date'].min()}..{ser['date'].max()} "
                 f"n_days={ser['date'].nunique()} n_codes={ser['code'].nunique()}")

    # Funnel: truncate snapshots to <=09:25:00 (rows after are 14:57-15:00 closing auction)
    n_after = int((ser["time"] > "09:25:00").sum())
    lines.append(f"funnel_series_total={len(ser)} dropped_time_gt_092500={n_after} "
                 f"kept={len(ser) - n_after}")
    if n_after:
        hhmm = ser.loc[ser["time"] > "09:25:00", "time"].str[:5]
        lines.append("dropped_time_hhmm_top=" +
                     ",".join(f"{k}:{v}" for k, v in hhmm.value_counts().head(4).items()))

    s2 = ser[ser["time"] <= "09:25:00"].sort_values(["date", "code", "time"])
    last = s2.groupby(["date", "code"], as_index=False).tail(1)
    lines.append(f"funnel_last_snapshot_pairs={len(last)} "
                 f"last_time_mode={last['time'].mode().iat[0]} "
                 f"last_time_max={last['time'].max()}")

    m = last.merge(auc, on=["date", "code"], how="inner")
    lines.append(f"funnel_merged_same_day_code={len(m)} auc_unmatched={len(auc) - len(m)}")
    m = m[m["auc_vol_lots"] > 0].copy()
    m["ratio"] = m["matched_vol"] / m["auc_vol_lots"]
    weeks = pd.to_datetime(m["date"]).dt.strftime("%G-W%V").nunique()
    lines.append(f"sample_pairs={len(m)} independent_iso_weeks={weeks}")

    q = m["ratio"].quantile([0.01, 0.05, 0.10, 0.25, 0.50, 0.75, 0.90, 0.95, 0.99])
    lines.append("ratio_quantiles=" + " ".join(f"p{int(k*100)}={v:.4f}" for k, v in q.items()))
    lines.append(f"ratio_min={m['ratio'].min():.4f} ratio_max={m['ratio'].max():.4f} "
                 f"ratio_mean={m['ratio'].mean():.4f}")
    lines.append(f"share_ratio_eq_1={(m['ratio'] == 1).mean():.4f} "
                 f"share_ratio_in_0.9_1.1={m['ratio'].between(0.9, 1.1).mean():.4f} "
                 f"share_ratio_in_90_110={m['ratio'].between(90, 110).mean():.4f} "
                 f"share_ratio_gt_1={(m['ratio'] > 1).mean():.4f}")
    lines.append(f"matched_vol_mod100_eq0_share={(ser['matched_vol'] % 100 == 0).mean():.4f} "
                 f"unmatched_vol_mod100_eq0_share={(ser['unmatched_vol'] % 100 == 0).mean():.4f}")
    pdiff = (m["price"] - m["auc_price"]).abs()
    lines.append(f"last_snap_price_vs_auc_price_absdiff_median={pdiff.median():.4f} "
                 f"share_within_0.005={(pdiff < 0.005).mean():.4f}")

    verdict = ("lots" if m["ratio"].max() <= 1.1 and m["ratio"].median() > 0.5
               else "shares" if m["ratio"].between(90, 110).mean() > 0.5 else "UNVERIFIED")
    lines.append(f"matched_vol_unit={verdict} (ratio<=1, median~0.89: last snapshot ~09:24:57 "
                 f"precedes final 09:25 match, so matched_vol<=auc_vol_lots in same unit)")
    lines.append("formal_pass=0")

    out = "\n".join(lines) + "\n"
    with open(os.path.join(HERE, "output.txt"), "w", encoding="utf-8") as f:
        f.write(out)
    print(out, end="")


if __name__ == "__main__":
    main()
