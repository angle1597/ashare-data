"""HELPER TODO #3 (pilot): HF vessel888 1-min -> daily intraday metrics.

Frozen definitions (written before running):
- Source: vessel888/china-a-share-1min-ohlcv, columns timestamp/open/high/low/
  close/volume/turnover. Bars are 1-min, 09:30-11:30 and 13:01-15:00
  (afternoon resumes 13:01; 15:00 bar is the closing-auction bar).
- Window: 2021-01-01 .. 2026-08-07 (dataset ends 2026-08-07; later dates
  are NOT in the source -- do not fabricate).
- Universe (pilot): the 72 main-board stocks with HF files already local in
  ~/workspace/expert-lane-B/hfdata plus 000002 (test-downloaded 2026-12-11).
  Full v2 universe (3446 stocks) is NOT done here: ~10 MB/stock x 3446
  ~= 35 GB raw; see report.md for the sharded full-run plan.
- Per stock-day, require BOTH a 09:30 bar and a 15:00 bar, else skip day.
  - open_px   = open of 09:30 bar
  - open5_ret = close(09:34) / open(09:30) - 1 ; vol/amt = sum 09:30-09:34
  - tail30_ret = close(15:00) / open(14:30) - 1 ; vol/amt = sum 14:30-15:00
  - day_high  = max(high); high_time = FIRST timestamp attaining day_high
  - day_low / low_time analogous; day_ret = close(15:00)/open(09:30) - 1
- No lookahead, no strategy, no backtest in this file: pure measurement.
"""
import glob, os, sys
import numpy as np
import pandas as pd

HF_DIR = "/home/hatch/workspace/expert-lane-B/hfdata"
EXTRA = ["/tmp/test_hf_000002.parquet"]  # test download, 2026-12-11
START = pd.Timestamp("2021-01-01")
END = pd.Timestamp("2026-08-07 23:59")
OUTDIR = "/home/hatch/workspace/helper-03-hf-intraday"
os.makedirs(OUTDIR, exist_ok=True)

def process_file(path):
    code = os.path.basename(path).replace(".parquet", "")
    df = pd.read_parquet(path)
    df = df[(df.timestamp >= START) & (df.timestamp <= END)].copy()
    if df.empty:
        return None, {"code": code, "days": 0, "skipped": 0}
    df["date"] = df.timestamp.dt.date
    df["hm"] = df.timestamp.dt.strftime("%H:%M")
    rows, skipped = [], 0
    for date, g in df.groupby("date", sort=True):
        g = g.sort_values("timestamp")
        b0930 = g[g.hm == "09:30"]
        b1500 = g[g.hm == "15:00"]
        if b0930.empty or b1500.empty:
            skipped += 1
            continue
        open_px = float(b0930.iloc[0]["open"])
        b0934 = g[g.hm == "09:34"]
        if b0934.empty:
            skipped += 1
            continue
        m5 = g[g.hm.isin(["09:30", "09:31", "09:32", "09:33", "09:34"])]
        t30 = g[(g.hm >= "14:30") & (g.hm <= "15:00")]
        day_high = float(g["high"].max())
        day_low = float(g["low"].min())
        hi_idx = g["high"].idxmax()
        lo_idx = g["low"].idxmin()
        close_px = float(b1500.iloc[0]["close"])
        vol_day = float(g["volume"].sum())
        rows.append({
            "code": code, "date": pd.Timestamp(date),
            "open_px": open_px, "close_px": close_px,
            "day_ret": close_px / open_px - 1,
            "open5_ret": float(b0934.iloc[0]["close"]) / open_px - 1,
            "open5_vol": float(m5["volume"].sum()),
            "open5_amt": float(m5["turnover"].sum()),
            "open5_vol_share": float(m5["volume"].sum()) / vol_day if vol_day else np.nan,
            "tail30_ret": close_px / float(g[g.hm == "14:30"].iloc[0]["open"]) - 1 if not g[g.hm == "14:30"].empty else np.nan,
            "tail30_vol": float(t30["volume"].sum()),
            "tail30_amt": float(t30["turnover"].sum()),
            "tail30_vol_share": float(t30["volume"].sum()) / vol_day if vol_day else np.nan,
            "day_high": day_high, "high_time": g.loc[hi_idx, "timestamp"].strftime("%H:%M"),
            "day_low": day_low, "low_time": g.loc[lo_idx, "timestamp"].strftime("%H:%M"),
            "n_bars": len(g), "day_vol": vol_day,
        })
    return (pd.DataFrame(rows) if rows else None,
            {"code": code, "days": len(rows), "skipped": skipped})

def main():
    paths = sorted(glob.glob(os.path.join(HF_DIR, "**", "*.parquet"), recursive=True))
    # dedupe by code (top-level files duplicate data/stock_1m copies)
    by_code = {}
    for p in paths:
        by_code.setdefault(os.path.basename(p), p)
    paths = [by_code[k] for k in sorted(by_code)] + EXTRA
    print("files:", len(paths), flush=True)
    frames, meta = [], []
    for p in paths:
        try:
            out, m = process_file(p)
        except Exception as e:
            print("FAIL", p, repr(e)[:120], flush=True)
            meta.append({"code": os.path.basename(p), "days": 0, "skipped": -1, "error": repr(e)[:120]})
            continue
        meta.append(m)
        if out is not None:
            frames.append(out)
        print(m["code"], "days", m["days"], "skipped", m["skipped"], flush=True)
    all_df = pd.concat(frames, ignore_index=True).sort_values(["code", "date"])
    all_df.to_parquet(os.path.join(OUTDIR, "hf_intraday_daily_pilot.parquet"), index=False)
    pd.DataFrame(meta).to_csv(os.path.join(OUTDIR, "per_stock_coverage.csv"), index=False)
    print("TOTAL rows", len(all_df), "stocks", all_df.code.nunique(),
          "dates", all_df.date.min(), "->", all_df.date.max(), flush=True)
    print(all_df.describe(include="all").to_string())

if __name__ == "__main__":
    main()
