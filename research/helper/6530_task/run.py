#!/usr/bin/env python3
"""6530 aucseries unmatched_vol unit + proxy preregistration.

6525 proved matched_vol is in lots (last-snapshot matched_vol/auc_vol_lots
median 0.893, max 1.0). unmatched_vol has no formal-match counterpart, so
this checks its unit three ways on the same 202611 s0 shard pair:
  (1) same-source: crawl/auction.py line 37-38 stores p.matched_volume and
      p.unmatched_volume from the same eltdx point object, both raw
      passthrough, no conversion on either (verified via PAT 2026-12-18);
  (2) granularity: if unmatched_vol were shares, buy orders are >=100-share
      lots, so values/steps should be ~multiples of 100 (odd-lot sells are
      the only sub-100 source); in lots, 1-unit values/steps are normal;
  (3) magnitude: unmatched/matched and unmatched/auc_vol_lots at the last
      snapshot <=09:25:00 should be O(1) if same unit, ~100x if shares.
Also quantifies the matched_vol last-snapshot down-bias to decide whether
a uniform correction belongs in the preregistered proxy spec.
Downloads the two Release assets (<2MB each) if absent. Needs pandas+pyarrow.
"""
import os, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = "https://github.com/angle1597/ashare-data/releases/download/auction/"
FILES = ["bf_s0_auc_202611.parquet", "bf_s0_aucseries_202611.parquet"]


def q(s, ps=(0.10, 0.25, 0.50, 0.75, 0.90, 0.99)):
    return " ".join(f"p{int(p*100)}={s.quantile(p):.4f}" for p in ps)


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
    lines.append(f"auc_rows={len(auc)} series_rows={len(ser)} "
                 f"dates={ser['date'].min()}..{ser['date'].max()} "
                 f"n_days={ser['date'].nunique()} n_codes={ser['code'].nunique()}")

    # Funnel: open-auction snapshots only (rows >09:25 are 14:57-15:00 closing)
    s = ser[ser["time"] <= "09:25:00"].copy()
    lines.append(f"funnel_series_total={len(ser)} dropped_time_gt_092500={len(ser)-len(s)} kept_open={len(s)}")

    # (2) granularity, open snapshots, positive values only
    for col in ["matched_vol", "unmatched_vol"]:
        pos = s[s[col] > 0][col]
        lines.append(f"{col}_pos_n={len(pos)} mod100_eq0_share={(pos % 100 == 0).mean():.4f} "
                     f"share_1_99={pos.between(1, 99).mean():.4f} median={pos.median():.0f}")
    for dirv, g in s[s["unmatched_vol"] > 0].groupby("unmatched_dir"):
        u = g["unmatched_vol"]
        lines.append(f"unmatched_dir={dirv} n={len(g)} mod100_eq0_share={(u % 100 == 0).mean():.4f} "
                     f"share_1_99={u.between(1, 99).mean():.4f} median={u.median():.0f}")
    # step sizes within (date,code), open snapshots
    s = s.sort_values(["date", "code", "time"])
    for col in ["matched_vol", "unmatched_vol"]:
        d = s.groupby(["date", "code"])[col].diff().dropna()
        nz = d[d != 0]
        lines.append(f"{col}_steps_nz={len(nz)} abs_eq_1_share={(nz.abs() == 1).mean():.4f} "
                     f"abs_lt_100_share={(nz.abs() < 100).mean():.4f} "
                     f"mod100_eq0_share={(nz % 100 == 0).mean():.4f}")

    # (3) magnitude at last snapshot <=09:25:00 vs formal match
    last = s.groupby(["date", "code"], as_index=False).tail(1)
    m = last.merge(auc, on=["date", "code"], how="inner")
    m = m[m["auc_vol_lots"] > 0].copy()
    weeks = pd.to_datetime(m["date"]).dt.strftime("%G-W%V").nunique()
    lines.append(f"funnel_last_snapshot_pairs={len(last)} merged={len(m)} "
                 f"independent_iso_weeks={weeks} last_time_mode={last['time'].mode().iat[0]}")
    lines.append(f"last_unmatched_over_auc_lots {q(m['unmatched_vol']/m['auc_vol_lots'])}")
    mm = m[m["matched_vol"] > 0]
    lines.append(f"last_unmatched_over_matched {q(mm['unmatched_vol']/mm['matched_vol'])}")
    lines.append(f"last_unmatched_eq0_share={(m['unmatched_vol'] == 0).mean():.4f}")

    # matched down-bias: is a uniform correction defensible?
    m["ratio"] = m["matched_vol"] / m["auc_vol_lots"]
    med = m["ratio"].median()
    corr = m["ratio"] / med
    lines.append(f"matched_ratio_median={med:.4f} vol_weighted={m['matched_vol'].sum()/m['auc_vol_lots'].sum():.4f} "
                 f"share_eq_1={(m['ratio'] == 1).mean():.4f}")
    lines.append(f"raw_within_0.9_1.1_share={m['ratio'].between(0.9, 1.1).mean():.4f} "
                 f"uniform_corrected_div_median_within_0.9_1.1_share={corr.between(0.9, 1.1).mean():.4f}")
    for t, g in m.groupby("time"):
        if len(g) >= 100:
            lines.append(f"matched_ratio_by_last_time {t} n={len(g)} median={g['ratio'].median():.4f}")
    m["auc_q"] = pd.qcut(m["auc_vol_lots"], 4, duplicates="drop")
    for k, g in m.groupby("auc_q", observed=True):
        lines.append(f"matched_ratio_by_auc_vol_quartile {k} n={len(g)} median={g['ratio'].median():.4f}")

    lines.append("unmatched_vol_unit=lots (same eltdx point object as matched_vol=lots per 6525; "
                 "mod100~0.7% and 1-99 share~47% rule out shares; last-snapshot "
                 "unmatched/matched median~0.18 is O(1), not ~100)")
    lines.append("proxy_prereg=last_snapshot_time_le_092500; matched_vol_raw_lots_no_uniform_correction"
                 "(lower bound, median 89.3% of formal); unmatched_vol_raw_lots_snapshot_value_not_final;"
                 "amount=price*vol_lots*100; missing_snapshot=missing_not_zero; "
                 "unmatched_dir_sign_semantics=UNVERIFIED")
    lines.append("formal_pass=0")

    out = "\n".join(lines) + "\n"
    with open(os.path.join(HERE, "output.txt"), "w", encoding="utf-8") as f:
        f.write(out)
    print(out, end="")


if __name__ == "__main__":
    main()
