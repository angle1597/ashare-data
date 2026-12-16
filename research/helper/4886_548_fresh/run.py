"""4886: 548 new-disclosure incremental check (continuing 4820).
Count only: local fin sources' latest pubDate and rows with pubDate > 2026-11-02
(the latest pubDate reported for 548 / verified in 4820), plus raw 548 signal
events (epsTTM neg->pos, statDate month in {3,6,9}, earliest pubDate per
code+statDate) disclosed after that date. No returns, no parameter scan.
"""
import os
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.expanduser("~/workspace/.pylibs"))
import pandas as pd

BASE = pd.Timestamp("2026-11-02")
SOURCES = [
    ("fin_bs_18w_parquet", "~/workspace/18w-work/data/fin_bs.parquet", "parquet"),
    ("fin_bs_cache_parquet", "~/workspace/ashare-data/research/data/cache_fin_bs.parquet", "parquet"),
    ("fin_bs_18w_csv_gz", "~/workspace/18w-work/data/fin_bs.csv.gz", "csv"),
]


def load(path, kind):
    p = os.path.expanduser(path)
    if kind == "parquet":
        return pd.read_parquet(p)
    return pd.read_csv(p, compression="gzip")


def main():
    print(f"run_at={datetime.now(ZoneInfo('Asia/Shanghai')).isoformat(timespec='seconds')}")
    print(f"baseline_pubDate={BASE.date()} (548 reported latest; 4820 verified increment 0)")
    main_df = None
    for name, path, kind in SOURCES:
        p = os.path.expanduser(path)
        if not os.path.exists(p):
            print(f"{name}: MISSING path={path}")
            continue
        mtime = datetime.fromtimestamp(os.path.getmtime(p)).isoformat(timespec="seconds")
        df = load(path, kind)
        df["pubDate"] = pd.to_datetime(df["pubDate"], errors="coerce")
        df["statDate"] = pd.to_datetime(df["statDate"], errors="coerce")
        after = df[df["pubDate"] > BASE]
        print(f"{name}: path={path} mtime={mtime} rows={len(df)} codes={df['code'].nunique()}")
        print(f"  pubDate_min={df['pubDate'].min().date()} pubDate_max={df['pubDate'].max().date()} "
              f"pubDate_null={int(df['pubDate'].isna().sum())}")
        print(f"  rows_pubDate_after_{BASE.date()}={len(after)}")
        print(f"  statDate_max={df['statDate'].max().date()} "
              f"rows_at_statDate_max={int((df['statDate'] == df['statDate'].max()).sum())}")
        if name == "fin_bs_18w_parquet":
            main_df = df

    # Raw 548 signal count after baseline (count only; no low-cold filter,
    # no buyability, no returns). Signal per frozen 548 spec: same code sorted
    # by statDate, prev epsTTM < 0, current > 0, statDate month in {3,6,9},
    # earliest pubDate per code+statDate.
    df = main_df.copy()
    df["epsTTM"] = pd.to_numeric(df["epsTTM"], errors="coerce")
    df = df.sort_values(["code", "statDate", "pubDate"])
    df = df.drop_duplicates(subset=["code", "statDate"], keep="first")
    df["prev_eps"] = df.groupby("code")["epsTTM"].shift(1)
    sig = df[(df["prev_eps"] < 0) & (df["epsTTM"] > 0)
             & (df["statDate"].dt.month.isin([3, 6, 9]))]
    sig_after = sig[sig["pubDate"] > BASE]
    print(f"548_raw_signal_all_history={len(sig)}")
    print(f"548_raw_signal_pubDate_after_{BASE.date()}={len(sig_after)}")
    if len(sig_after):
        print(sig_after[["code", "pubDate", "statDate", "prev_eps", "epsTTM"]].to_string(index=False))
    print("paper_ledger_548=0/30 (no new disclosure to book)" if len(sig_after) == 0
          else "paper_ledger_548=record_only_not_booked")
    print("formal_pass=0")
    print("verdict=HOLD_no_new_disclosure" if len(sig_after) == 0 else "verdict=new_disclosure_record_only")


if __name__ == "__main__":
    main()
