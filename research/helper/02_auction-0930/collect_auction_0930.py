"""HELPER_TODO #2: daily 9:25 call-auction snapshot, run ~9:30 CST each trading day.

Source: Sina full-market spot (akshare stock_zh_a_spot_sina) -- Eastmoney push2
is rate-limited in sandbox (Push2RateLimitError), Sina verified 2026-12-11.
Fields captured: open (= 9:25 auction price), preclose, auction gap %,
volume/amount at snapshot time, turnover proxy is NOT available from Sina
spot (no turnover column) -> marked unmeasured, do not fabricate.
Auction matched volume: at 9:30:00-9:30:30 the cumulative volume is
essentially the auction matched volume + seconds of continuous trading;
documented as approximation. Unmatched auction volume: NOT available from
any public Sina/Eastmoney spot API found 2026-12-11 -> column left out,
recorded as gap (unverified), never filled with a made-up number.

Usage (workflow):  python collect_auction_0930.py --out research/data/auction
Usage (pipeline test, any time of day): python collect_auction_0930.py --test --out /tmp/auction_test
Exit 0 on non-trading day (no file written).
"""
import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

MAIN_PREFIX = ("600", "601", "603", "605", "000", "001", "002", "003")


def is_main_board(code: str) -> bool:
    c = str(code).strip()
    if c[:2] in ("sh", "sz", "bj"):
        c = c[2:]
    return c[:3] in MAIN_PREFIX


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--test", action="store_true",
                    help="pipeline test: write to --out with a _test suffix, do not claim it is a 9:30 snapshot")
    args = ap.parse_args()

    import akshare as ak
    df = ak.stock_zh_a_spot_sina()
    # columns: 代码 名称 最新价 涨跌额 涨跌幅 买入 卖出 昨收 今开 最高 最低 成交量 成交额 时间戳
    df["code6"] = df["代码"].astype(str).str[-6:]
    df = df[df["code6"].map(is_main_board)].copy()
    n_all = len(df)
    df = df[df["今开"].notna() & (df["今开"] > 0) & df["昨收"].notna() & (df["昨收"] > 0)]
    if len(df) < 1000:
        # Not a trading day (or market data unavailable): write nothing, exit 0.
        print(f"NOT_TRADING_DAY rows_after_filter={len(df)} rows_before={n_all}")
        return 0
    out = df.assign(
        date=pd.Timestamp.now(tz="Asia/Shanghai").strftime("%Y-%m-%d"),
        snapshot_time=df["时间戳"].astype(str),
        open=df["今开"].astype(float),
        preclose=df["昨收"].astype(float),
    )
    out["auction_gap_pct"] = (out["open"] / out["preclose"] - 1.0) * 100.0
    out = out.rename(columns={
        "code6": "code", "名称": "name", "成交量": "volume_at_snapshot",
        "成交额": "amount_at_snapshot", "最新价": "last_at_snapshot",
    })
    keep = ["date", "snapshot_time", "code", "name", "open", "preclose",
            "auction_gap_pct", "volume_at_snapshot", "amount_at_snapshot",
            "last_at_snapshot"]
    out = out[keep].sort_values("code").reset_index(drop=True)

    today = out["date"].iloc[0]
    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)
    suffix = "_test" if args.test else ""
    pq = outdir / f"auction_{today}{suffix}.parquet"
    out.to_parquet(pq, index=False)
    summary = {
        "date": today,
        "test_mode": bool(args.test),
        "snapshot_time": str(out["snapshot_time"].iloc[0]),
        "rows_main_board": int(len(out)),
        "rows_before_filter": int(n_all),
        "gap_pct_median": round(float(out["auction_gap_pct"].median()), 4),
        "gap_pct_mean": round(float(out["auction_gap_pct"].mean()), 4),
        "n_gap_gt_5pct": int((out["auction_gap_pct"] > 5).sum()),
        "n_gap_lt_minus_5pct": int((out["auction_gap_pct"] < -5).sum()),
        "n_open_eq_limit_up": int((out["open"] >= out["preclose"] * 1.099).sum()),
        "n_open_eq_limit_down": int((out["open"] <= out["preclose"] * 0.901).sum()),
        "file": str(pq),
        "unverified": ["auction_unmatched_volume", "turnover_at_0930"],
        "note": "volume_at_snapshot at 9:30 ~= auction matched volume + seconds of continuous trading; "
                "in test mode (after 9:30) it is intraday cumulative volume, NOT an auction snapshot.",
    }
    sj = outdir / f"auction_{today}{suffix}.json"
    sj.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
