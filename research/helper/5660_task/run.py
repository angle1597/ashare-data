#!/usr/bin/env python3
"""5660 amount/turnover 替代源小闭环探活：akshare 腾讯系 stock_zh_a_hist_tx。

只探活 5 只主板样本（沪 600000/600519/601318 + 深 000001/002594），
区间 2026-12-08..12-16（12-08 为本地已知值对照，12-09..12-16 为缺口期）。
调用克制：每只间隔 >=1.2s；403/429/限流立停，不重试、不换源、不绕过。
只读探活：不回填、不解冻、不下单。
"""
import glob
import inspect
import time

import akshare as ak
import pandas as pd

SAMPLES = ["sh600000", "sh600519", "sz000001", "sz002594", "sh601318"]
START, END = "20261208", "20261216"
GAP = ["2026-12-09", "2026-12-10", "2026-12-11",
       "2026-12-14", "2026-12-15", "2026-12-16"]
MAIN = "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
GAP_GLOB = "/home/hatch/workspace/data-3y/gap*.csv"


def local_frames():
    codes = [s[2:] for s in SAMPLES]
    rows = []
    for ch in pd.read_csv(MAIN, chunksize=300000, dtype={"code": str}):
        m = ch[ch["code"].isin(codes)
               & (ch["date"] >= "2026-12-08") & (ch["date"] <= "2026-12-16")]
        if len(m):
            rows.append(m)
    main = pd.concat(rows, ignore_index=True) if rows else pd.DataFrame()
    grows = []
    for f in sorted(glob.glob(GAP_GLOB)):
        g = pd.read_csv(f, dtype={"symbol": str})
        grows.append(g[g["symbol"].isin(SAMPLES)])
    gap = pd.concat(grows, ignore_index=True) if grows else pd.DataFrame()
    return main, gap


def main():
    print(f"akshare {ak.__version__}")
    f = ak.stock_zh_a_hist_tx
    print(f"chosen source: akshare.stock_zh_a_hist_tx module={f.__module__}")
    print(f"signature: {inspect.signature(f)}")
    src = inspect.getsource(f)
    for kw in ["proxy.finance.qq.com", "_TX_COLUMNS", '"turnover"', '"amount"']:
        print(f"  source contains {kw!r}: {kw in src}")
    mod = __import__(f.__module__, fromlist=["x"])
    print(f"  _TX_COLUMNS={getattr(mod, '_TX_COLUMNS', '未核实')}")
    print("  note: each call also hits get_tx_start_year (web.ifzq.gtimg.cn) once;"
          " kline loop = 1 request for year 2026")
    print(f"samples={SAMPLES} range={START}..{END} gap={GAP}")

    main_df, gap_df = local_frames()
    print(f"\nlocal main rows(5 codes,12-08..12-16)={len(main_df)} "
          f"gap rows={len(gap_df)}")
    if len(main_df):
        print(main_df[["date", "code", "close", "volume", "amount",
                       "turnover", "isST"]].to_string(index=False))

    stopped = None
    for i, sym in enumerate(SAMPLES):
        if i:
            time.sleep(1.2)
        print(f"\n=== {sym} ===")
        try:
            df = f(symbol=sym, start_date=START, end_date=END, adjust="")
        except Exception as e:  # noqa: BLE001 - record and decide stop
            msg = f"{type(e).__name__}: {e}"
            print(f"ERROR {msg}")
            if any(k in msg for k in ["403", "429", "限流", "rate"]):
                stopped = msg
                print("STOP: 403/429/限流，立停，不重试不换源")
                break
            continue
        print(f"rows={len(df)} cols={list(df.columns)}")
        if df.empty:
            continue
        df = df.copy()
        df["date"] = df["date"].astype(str)
        print(df.to_string(index=False))
        g = df[df["date"].isin(GAP)]
        for col in ["amount", "turnover"]:
            if col in df.columns:
                print(f"gap {col}: rows={len(g)} nonnull={g[col].notna().sum()} "
                      f"positive={(g[col] > 0).sum()}")
            else:
                print(f"gap {col}: COLUMN MISSING")
        # 一致性 1: 12-08 与本地主表 amount/turnover/close/volume
        code = sym[2:]
        loc = main_df[(main_df["code"] == code)
                      & (main_df["date"] == "2026-12-08")]
        tx08 = df[df["date"] == "2026-12-08"]
        if len(loc) and len(tx08):
            l, t = loc.iloc[0], tx08.iloc[0]
            print(f"12-08 local close={l['close']} vol={l['volume']} "
                  f"amount={l['amount']} turnover={l['turnover']}")
            print(f"12-08 tx    close={t['close']} vol={t['volume']} "
                  f"amount={t['amount']} turnover={t['turnover']} "
                  f"turnover*100={t['turnover'] * 100}")
            if pd.notna(l["amount"]) and l["amount"]:
                print(f"12-08 amount rel.diff tx/local-1="
                      f"{t['amount'] / l['amount'] - 1:+.6f}")
            if pd.notna(l["turnover"]) and l["turnover"]:
                print(f"12-08 turnover ratio (tx*100)/local="
                      f"{t['turnover'] * 100 / l['turnover']:.6f} "
                      f"tx/local={t['turnover'] / l['turnover']:.6f}")
        # 一致性 2: 缺口期 OHLC/volume 与本地 gap 文件
        lg = gap_df[gap_df["symbol"] == sym].set_index("date")
        for _, t in g.iterrows():
            if t["date"] in lg.index:
                l = lg.loc[t["date"]]
                print(f"{t['date']} close tx={t['close']} gap={l['close']} "
                      f"diff={t['close'] - l['close']:+.3f} "
                      f"vol tx={t['volume']} gap={l['volume_shares']} "
                      f"ratio={t['volume'] / l['volume_shares']:.6f}")
    print(f"\nstopped={stopped}")
    print("done: probe only, no backfill/unfreeze/order")


if __name__ == "__main__":
    main()
