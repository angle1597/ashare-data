"""HELPER TODO #3 full run (NOT executed in the pilot session).

Sharded streaming run for the full main-board universe (~3446 stocks):
download one HF 1-min file -> compute daily metrics (same frozen
definitions as 34_hf_intraday_pilot.py) -> delete the raw file.
Run as: SHARD=i NSHARD=20 python3 full_run_shard.py
Each shard writes hf_intraday_daily_sXX.parquet (~19 MB, under the 40 MB
Contents API limit). Designed for GitHub Actions (20 parallel jobs) or
for background runs; do NOT run all shards sequentially in one sandbox
command (a single command is interrupted after ~20 min; one shard of
~172 stocks takes roughly 25-35 min at ~7 s download + ~8 s compute
per file).

Data note: vessel888/china-a-share-1min-ohlcv ends 2026-08-07, so the
full run covers 2021-01-01..2026-08-06 only. 2026-08-08..2026-11-30
is NOT in this source.
"""
import os, time, urllib.request
import numpy as np
import pandas as pd

REPO = "vessel888/china-a-share-1min-ohlcv"
URL = ("https://huggingface.co/datasets/" + REPO +
       "/resolve/main/data/stock_1m/{ex}/{code}.parquet")
START = pd.Timestamp("2021-01-01")
END = pd.Timestamp("2026-08-07 23:59")
TMP = "/tmp/hfx_full"
OUTDIR = os.environ.get("OUTDIR", "hf_intraday_shards")
os.makedirs(TMP, exist_ok=True)
os.makedirs(OUTDIR, exist_ok=True)

MAIN_PREFIX = ("600", "601", "603", "605", "000", "001", "002", "003")


def is_main(code):
    return len(code) == 6 and code[:3] in MAIN_PREFIX


def process_df(code, df):
    df = df[(df.timestamp >= START) & (df.timestamp <= END)].copy()
    if df.empty:
        return None
    df["date"] = df.timestamp.dt.date
    df["hm"] = df.timestamp.dt.strftime("%H:%M")
    rows = []
    for date, g in df.groupby("date", sort=True):
        g = g.sort_values("timestamp")
        b0930 = g[g.hm == "09:30"]
        b1500 = g[g.hm == "15:00"]
        b0934 = g[g.hm == "09:34"]
        b1430 = g[g.hm == "14:30"]
        if b0930.empty or b1500.empty or b0934.empty or b1430.empty:
            continue
        open_px = float(b0930.iloc[0]["open"])
        close_px = float(b1500.iloc[0]["close"])
        m5 = g[g.hm.isin(["09:30", "09:31", "09:32", "09:33", "09:34"])]
        t30 = g[(g.hm >= "14:30") & (g.hm <= "15:00")]
        vol_day = float(g["volume"].sum())
        hi_idx = g["high"].idxmax()
        lo_idx = g["low"].idxmin()
        rows.append({
            "code": code, "date": pd.Timestamp(date),
            "open_px": open_px, "close_px": close_px,
            "day_ret": close_px / open_px - 1,
            "open5_ret": float(b0934.iloc[0]["close"]) / open_px - 1,
            "open5_vol": float(m5["volume"].sum()),
            "open5_amt": float(m5["turnover"].sum()),
            "open5_vol_share": float(m5["volume"].sum()) / vol_day if vol_day else np.nan,
            "tail30_ret": close_px / float(b1430.iloc[0]["open"]) - 1,
            "tail30_vol": float(t30["volume"].sum()),
            "tail30_amt": float(t30["turnover"].sum()),
            "tail30_vol_share": float(t30["volume"].sum()) / vol_day if vol_day else np.nan,
            "day_high": float(g["high"].max()),
            "high_time": g.loc[hi_idx, "timestamp"].strftime("%H:%M"),
            "day_low": float(g["low"].min()),
            "low_time": g.loc[lo_idx, "timestamp"].strftime("%H:%M"),
            "n_bars": len(g), "day_vol": vol_day,
        })
    return pd.DataFrame(rows) if rows else None


def list_codes():
    from huggingface_hub import HfApi
    api, out = HfApi(), []
    for ex in ("SH", "SZ"):
        for f in api.list_repo_tree(REPO, path_in_repo=f"data/stock_1m/{ex}",
                                   repo_type="dataset"):
            code = f.path.rsplit("/", 1)[-1].split(".")[0]
            if is_main(code):
                out.append(code)
    return sorted(set(out))


def main():
    i = int(os.environ.get("SHARD", "0"))
    n = int(os.environ.get("NSHARD", "20"))
    codes = list_codes()
    print("main-board files:", len(codes), flush=True)
    codes = codes[i::n]
    frames, errs = [], []
    for k, code in enumerate(codes):
        ex = "SH" if code.startswith("6") else "SZ"
        p = f"{TMP}/{code}.parquet"
        try:
            for attempt in range(4):
                try:
                    urllib.request.urlretrieve(URL.format(ex=ex, code=code), p)
                    break
                except Exception:
                    time.sleep(5)
            else:
                raise RuntimeError("download failed after 4 attempts")
            df = pd.read_parquet(p)
            os.remove(p)
            out = process_df(code, df)
            if out is not None:
                frames.append(out)
        except Exception as e:
            errs.append((code, repr(e)[:100]))
        if (k + 1) % 20 == 0:
            print(f"shard {i}: {k + 1}/{len(codes)} done, errs={len(errs)}", flush=True)
    all_df = pd.concat(frames, ignore_index=True).sort_values(["code", "date"]) \
        if frames else pd.DataFrame()
    out_p = os.path.join(OUTDIR, f"hf_intraday_daily_s{i:02d}.parquet")
    all_df.to_parquet(out_p, index=False)
    print(f"shard {i}: rows={len(all_df)} stocks={all_df.code.nunique() if len(all_df) else 0} "
          f"errs={len(errs)} -> {out_p}", flush=True)
    for c, e in errs:
        print("ERR", c, e, flush=True)


if __name__ == "__main__":
    main()
