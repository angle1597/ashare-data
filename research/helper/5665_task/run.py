#!/usr/bin/env python3
"""5665 腾讯 amount/turnover 扩样探活：5660 源扩至冷门/ST 样本 5 只。

选样（本地数据确定性规则，脚本内复算打印）：
  以本地主表 2026-12-08（缺口前最后已知 amount/turnover/isST 日）为准，
  ST 组（isST=1）按 amount 升序取前 3，非 ST 组（isST=0，冷门）按 amount
  升序取前 2。预期：sh600107/sh603557/sz002694 + sz001279/sh600182。
  注：isST 为 12-08 时点值，缺口期 isST 本地未知（正是缺口），不外推。
源：akshare stock_zh_a_hist_tx（腾讯，5660 同源同法），区间 20261208..20261216。
克制：每只间隔 >=1.2s；403/429/限流立停，不重试、不换源、不绕过。
只读探活：不回填、不解冻、不下单、不推仓库。
"""
import glob
import inspect
import time

import akshare as ak
import pandas as pd

START, END = "20261208", "20261216"
GAP = ["2026-12-09", "2026-12-10", "2026-12-11",
       "2026-12-14", "2026-12-15", "2026-12-16"]
MAIN = "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
GAP_GLOB = "/home/hatch/workspace/data-3y/gap_202612*.csv"


def local_frames():
    """扫主表取 12-08 全截面（选样）+ 样本 12-08..12-16 行 + gap 文件行。"""
    d8_parts, sample_parts = [], []
    # 先扫一遍拿 12-08 截面定样本，再扫样本行（同一遍先存 12-08..16 候选太重，
    # 故两遍 chunk 扫，本地 IO 可接受）
    for ch in pd.read_csv(MAIN, chunksize=300000, dtype={"code": str}):
        m = ch[ch["date"] == "2026-12-08"]
        if len(m):
            d8_parts.append(m)
    d8 = pd.concat(d8_parts, ignore_index=True)
    st = d8[d8["isST"] == 1].sort_values("amount").head(3)
    cold = d8[d8["isST"] == 0].sort_values("amount").head(2)
    samples = list(st["symbol"]) + list(cold["symbol"])
    print(f"selection date=2026-12-08 universe={len(d8)} "
          f"isST1={(d8['isST'] == 1).sum()} isST0={(d8['isST'] == 0).sum()}")
    print("ST lowest-amount top3:")
    print(st[["symbol", "close", "volume", "amount", "turnover", "isST"]]
          .to_string(index=False))
    print("nonST cold lowest-amount top2:")
    print(cold[["symbol", "close", "volume", "amount", "turnover", "isST"]]
          .to_string(index=False))
    print(f"samples={samples}")
    codes = [s[2:] for s in samples]
    for ch in pd.read_csv(MAIN, chunksize=300000, dtype={"code": str}):
        m = ch[ch["code"].isin(codes)
               & (ch["date"] >= "2026-12-08") & (ch["date"] <= "2026-12-16")]
        if len(m):
            sample_parts.append(m)
    main = pd.concat(sample_parts, ignore_index=True) if sample_parts else pd.DataFrame()
    grows = []
    for fn in sorted(glob.glob(GAP_GLOB)):
        g = pd.read_csv(fn, dtype={"symbol": str})
        grows.append(g[g["symbol"].isin(samples)])
    gap = pd.concat(grows, ignore_index=True) if grows else pd.DataFrame()
    return samples, main, gap


def main():
    t_all = time.perf_counter()
    print(f"akshare {ak.__version__}")
    f = ak.stock_zh_a_hist_tx
    print(f"chosen source: akshare.stock_zh_a_hist_tx module={f.__module__}")
    print(f"signature: {inspect.signature(f)}")
    src = inspect.getsource(f)
    for kw in ["proxy.finance.qq.com", "_TX_COLUMNS", '"turnover"', '"amount"']:
        print(f"  source contains {kw!r}: {kw in src}")
    print(f"range={START}..{END} gap={GAP}")

    samples, main_df, gap_df = local_frames()
    print(f"\nlocal main rows(5 codes,12-08..12-16)={len(main_df)} "
          f"gap-file rows={len(gap_df)}")
    if len(main_df):
        print(main_df[["date", "symbol", "close", "volume", "amount",
                       "turnover", "isST"]].to_string(index=False))

    stopped = None
    timings = {}
    summary = []
    for i, sym in enumerate(samples):
        if i:
            time.sleep(1.2)
        print(f"\n=== {sym} ===")
        t0 = time.perf_counter()
        try:
            df = f(symbol=sym, start_date=START, end_date=END, adjust="")
        except Exception as e:  # noqa: BLE001 - record and decide stop
            dt = time.perf_counter() - t0
            timings[sym] = dt
            msg = f"{type(e).__name__}: {e}"
            print(f"ERROR elapsed_s={dt:.2f} {msg}")
            summary.append((sym, "ERROR", dt, msg))
            if any(k in msg for k in ["403", "429", "限流", "rate"]):
                stopped = msg
                print("STOP: 403/429/限流，立停，不重试不换源不回填不解冻")
                break
            continue
        dt = time.perf_counter() - t0
        timings[sym] = dt
        print(f"rows={len(df)} cols={list(df.columns)} elapsed_s={dt:.2f}")
        if df.empty:
            summary.append((sym, "EMPTY", dt, "rows=0"))
            continue
        df = df.copy()
        df["date"] = df["date"].astype(str)
        print(df.to_string(index=False))
        g = df[df["date"].isin(GAP)]
        line = {}
        for col in ["amount", "turnover"]:
            if col in df.columns:
                nn = int(g[col].notna().sum())
                pos = int((g[col] > 0).sum())
                zero = int((g[col] == 0).sum())
                line[col] = (len(g), nn, pos, zero)
                print(f"gap {col}: rows={len(g)} nonnull={nn} positive={pos} zero={zero}")
            else:
                line[col] = None
                print(f"gap {col}: COLUMN MISSING")
        summary.append((sym, f"gap_rows={len(g)} amount={line['amount']} "
                              f"turnover={line['turnover']}", dt, ""))
        # 一致性 1: 12-08 与本地主表
        loc = main_df[(main_df["symbol"] == sym)
                      & (main_df["date"] == "2026-12-08")]
        tx08 = df[df["date"] == "2026-12-08"]
        if len(loc) and len(tx08):
            l, t = loc.iloc[0], tx08.iloc[0]
            print(f"12-08 local close={l['close']} vol={l['volume']} "
                  f"amount={l['amount']} turnover={l['turnover']} isST={l['isST']}")
            print(f"12-08 tx    close={t['close']} vol={t['volume']} "
                  f"amount={t['amount']} turnover={t['turnover']} "
                  f"turnover*100={t['turnover'] * 100}")
            if pd.notna(l["amount"]) and l["amount"]:
                print(f"12-08 amount rel.diff tx/local-1="
                      f"{t['amount'] / l['amount'] - 1:+.6f}")
            if pd.notna(l["turnover"]) and l["turnover"]:
                print(f"12-08 turnover ratio (tx*100)/local="
                      f"{t['turnover'] * 100 / l['turnover']:.6f}")
        # 一致性 2: 缺口期 close/volume 与本地 gap 文件（有则比）
        if len(gap_df):
            lg = gap_df[gap_df["symbol"] == sym].set_index("date")
            for _, t in g.iterrows():
                if t["date"] in lg.index:
                    l = lg.loc[t["date"]]
                    if isinstance(l, pd.DataFrame):
                        l = l.iloc[0]
                    ratio = (t["volume"] / l["volume_shares"]
                             if l["volume_shares"] else float("nan"))
                    print(f"{t['date']} close tx={t['close']} gap={l['close']} "
                          f"diff={t['close'] - l['close']:+.3f} "
                          f"vol tx={t['volume']} gap={l['volume_shares']} "
                          f"ratio={ratio:.6f}")
    print("\n=== SUMMARY ===")
    for sym, res, dt, extra in summary:
        print(f"{sym} elapsed_s={dt:.2f} {res} {extra}".rstrip())
    if timings:
        vals = list(timings.values())
        print(f"timing_s n={len(vals)} min={min(vals):.2f} max={max(vals):.2f} "
              f"mean={sum(vals)/len(vals):.2f} sum_calls={sum(vals):.2f}")
    print(f"stopped={stopped}")
    print(f"total_elapsed_s={time.perf_counter() - t_all:.2f}")
    print("done: probe only, no backfill/unfreeze/order; formal_pass=0")


if __name__ == "__main__":
    main()
