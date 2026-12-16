#!/usr/bin/env python3
"""5670 腾讯 amount/turnover 全量可行性实证：小批 10 只串行计时探活。

样本口径沿用 5660+5665：5660 大盘 5 只 + 5665 冷门/ST 5 只，共 10 只；
同源 akshare.stock_zh_a_hist_tx（腾讯 proxy.finance.qq.com），同区间
20261208..20261216（12-08 本地已知值对照 + 缺口 6 日），串行、间隔 1.2s。
并发仅在 report 中做设计估算，本脚本不并发、不轰源。
守卫：包装 akshare.utils.http.get 记录每次 HTTP 的 host/状态码/耗时/字节，
403/429 立即抛错停整批（akshare 本身不查状态码，须外层守卫），不重试、
不换源、不绕过。只读探活：不全量、不回填、不解冻、不下单、不推仓库。
"""
import inspect
import statistics
import time
from urllib.parse import urlsplit

import akshare as ak
import pandas as pd
from akshare.utils import http as ak_http

START, END = "20261208", "20261216"
GAP = ["2026-12-09", "2026-12-10", "2026-12-11",
       "2026-12-14", "2026-12-15", "2026-12-16"]
SAMPLES = [  # (symbol, 来源组)
    ("sh600000", "5660大盘"), ("sh600519", "5660大盘"),
    ("sz000001", "5660大盘"), ("sz002594", "5660大盘"),
    ("sh601318", "5660大盘"),
    ("sh600107", "5665ST"), ("sh603557", "5665ST"), ("sz002694", "5665ST"),
    ("sz001279", "5665冷门"), ("sh600182", "5665冷门"),
]
MAIN = "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
SLEEP_S = 1.2

HTTP_LOG = []  # (seq, host, status, elapsed_s, nbytes)
_orig_get = ak_http.get


def guarded_get(url, params=None, **kwargs):
    """记录状态/耗时；403/429 立停（抛错由 main 捕获后整批停止）。"""
    t0 = time.perf_counter()
    r = _orig_get(url, params=params, **kwargs)
    dt = time.perf_counter() - t0
    host = urlsplit(url).hostname or "?"
    HTTP_LOG.append((len(HTTP_LOG) + 1, host, r.status_code, dt, len(r.content)))
    print(f"  http#{len(HTTP_LOG)} host={host} status={r.status_code} "
          f"elapsed_s={dt:.2f} bytes={len(r.content)}")
    if r.status_code in (403, 429):
        raise RuntimeError(f"HTTP {r.status_code} from {host}: 立停")
    return r


def local_rows():
    """一遍 chunk 扫主表：12-08 宇宙计数 + 10 只 12-08..12-16 行。"""
    codes = [s[2:] for s, _ in SAMPLES]
    universe_1208 = 0
    parts = []
    for ch in pd.read_csv(MAIN, chunksize=300000, dtype={"code": str}):
        universe_1208 += int((ch["date"] == "2026-12-08").sum())
        m = ch[ch["code"].isin(codes)
               & (ch["date"] >= "2026-12-08") & (ch["date"] <= "2026-12-16")]
        if len(m):
            parts.append(m)
    main = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
    return universe_1208, main


def main():
    t_all = time.perf_counter()
    print(f"akshare {ak.__version__}")
    f = ak.stock_zh_a_hist_tx
    print(f"chosen source: akshare.stock_zh_a_hist_tx module={f.__module__}")
    print(f"signature: {inspect.signature(f)}")
    src = inspect.getsource(f)
    for kw in ["proxy.finance.qq.com", "get_tx_start_year", '"turnover"',
               '"amount"']:
        print(f"  source contains {kw!r}: {kw in src}")
    print(f"samples={[s for s, _ in SAMPLES]} range={START}..{END} gap={GAP}")
    print(f"mode=serial sleep_s={SLEEP_S} concurrency=design-only(not run)")

    universe, main_df = local_rows()
    print(f"\nlocal universe_2026-12-08={universe} "
          f"main rows(10 codes,12-08..12-16)={len(main_df)}")
    if len(main_df):
        gap_local = main_df[main_df["date"].isin(GAP)]
        print(f"local gap rows={len(gap_local)} "
              f"amount_nonnull={int(gap_local['amount'].notna().sum())} "
              f"turnover_nonnull={int(gap_local['turnover'].notna().sum())} "
              f"isST_nonnull={int(gap_local['isST'].notna().sum())}")

    ak_http.get = guarded_get  # 守卫生效范围：本进程后续全部 akshare HTTP
    stopped = None
    summary = []  # (sym, group, elapsed, rows, gap_amt, gap_turn, http_n)
    try:
        for i, (sym, grp) in enumerate(SAMPLES):
            if i:
                time.sleep(SLEEP_S)
            print(f"\n=== [{i + 1}/10] {sym} ({grp}) ===")
            http_before = len(HTTP_LOG)
            t0 = time.perf_counter()
            try:
                df = f(symbol=sym, start_date=START, end_date=END, adjust="")
            except Exception as e:  # noqa: BLE001 - record and decide stop
                dt = time.perf_counter() - t0
                msg = f"{type(e).__name__}: {e}"
                print(f"ERROR elapsed_s={dt:.2f} http_n={len(HTTP_LOG) - http_before} {msg}")
                summary.append((sym, grp, dt, -1, None, None,
                                len(HTTP_LOG) - http_before))
                if any(k in msg for k in ["403", "429", "限流", "rate"]):
                    stopped = msg
                    print("STOP: 403/429/限流，立停，不重试不换源不回填不解冻")
                    break
                continue
            dt = time.perf_counter() - t0
            http_n = len(HTTP_LOG) - http_before
            print(f"rows={len(df)} cols={list(df.columns)} "
                  f"elapsed_s={dt:.2f} http_n={http_n}")
            if df.empty:
                summary.append((sym, grp, dt, 0, None, None, http_n))
                continue
            df = df.copy()
            df["date"] = df["date"].astype(str)
            print(df.to_string(index=False))
            g = df[df["date"].isin(GAP)]
            line = {}
            for col in ["amount", "turnover"]:
                if col in df.columns:
                    line[col] = (len(g), int(g[col].notna().sum()),
                                 int((g[col] > 0).sum()),
                                 int((g[col] == 0).sum()))
                    print(f"gap {col}: rows={line[col][0]} nonnull={line[col][1]} "
                          f"positive={line[col][2]} zero={line[col][3]}")
                else:
                    line[col] = None
                    print(f"gap {col}: COLUMN MISSING")
            summary.append((sym, grp, dt, len(df), line["amount"],
                            line["turnover"], http_n))
            loc = main_df[(main_df["symbol"] == sym)
                          & (main_df["date"] == "2026-12-08")]
            tx08 = df[df["date"] == "2026-12-08"]
            if len(loc) and len(tx08):
                l, t = loc.iloc[0], tx08.iloc[0]
                print(f"12-08 local close={l['close']} amount={l['amount']} "
                      f"turnover={l['turnover']} isST={l['isST']}")
                print(f"12-08 tx    close={t['close']} amount={t['amount']} "
                      f"turnover={t['turnover']} turnover*100={t['turnover'] * 100}")
                if pd.notna(l["amount"]) and l["amount"]:
                    print(f"12-08 amount rel.diff tx/local-1="
                          f"{t['amount'] / l['amount'] - 1:+.6f}")
                if pd.notna(l["turnover"]) and l["turnover"]:
                    print(f"12-08 turnover ratio (tx*100)/local="
                          f"{t['turnover'] * 100 / l['turnover']:.6f}")
    finally:
        ak_http.get = _orig_get

    print("\n=== SUMMARY ===")
    for sym, grp, dt, rows, amt, turn, http_n in summary:
        print(f"{sym} {grp} elapsed_s={dt:.2f} rows={rows} "
              f"gap_amount={amt} gap_turnover={turn} http_n={http_n}")
    ok = [s for s in summary if s[3] > 0]
    print(f"attempted={len(summary)}/10 ok={len(ok)} "
          f"gap_amount_nonnull={sum(s[4][1] for s in ok if s[4])}/"
          f"{sum(s[4][0] for s in ok if s[4])} "
          f"gap_turnover_nonnull={sum(s[5][1] for s in ok if s[5])}/"
          f"{sum(s[5][0] for s in ok if s[5])}")
    if summary:
        vals = [s[2] for s in summary]
        print(f"timing_s n={len(vals)} min={min(vals):.2f} max={max(vals):.2f} "
              f"mean={statistics.mean(vals):.2f} "
              f"median={statistics.median(vals):.2f} "
              f"stdev={statistics.pstdev(vals):.2f} sum_calls={sum(vals):.2f}")
        if len(vals) >= 10:
            print(f"first5_mean={statistics.mean(vals[:5]):.2f} "
                  f"last5_mean={statistics.mean(vals[5:]):.2f}")
    if HTTP_LOG:
        by_host = {}
        for _, host, status, dt, nb in HTTP_LOG:
            by_host.setdefault(host, []).append((status, dt, nb))
        for host, items in by_host.items():
            dts = [x[1] for x in items]
            print(f"http host={host} n={len(items)} "
                  f"statuses={sorted(set(x[0] for x in items))} "
                  f"elapsed_mean={statistics.mean(dts):.2f} "
                  f"min={min(dts):.2f} max={max(dts):.2f} "
                  f"bytes_mean={statistics.mean([x[2] for x in items]):.0f}")
        print(f"http_total n={len(HTTP_LOG)} "
              f"status_403={sum(1 for x in HTTP_LOG if x[2] == 403)} "
              f"status_429={sum(1 for x in HTTP_LOG if x[2] == 429)} "
              f"status_non200={sum(1 for x in HTTP_LOG if x[2] != 200)}")
    # 全量估算（设计估算，非实测）：串行含间隔；并发假定完美线性缩放（未核实）
    if summary and universe:
        mean_s = statistics.mean([s[2] for s in summary])
        per = mean_s + SLEEP_S
        print(f"\n=== FULL-SCALE ESTIMATE (design only, not run) ===")
        print(f"N_universe_1208={universe} mean_call_s={mean_s:.2f} "
              f"per_symbol_with_sleep_s={per:.2f}")
        print(f"serial_hours={universe * per / 3600:.2f}")
        for c in (2, 4, 8):
            print(f"concurrency={c} ideal_hours={universe * per / 3600 / c:.2f} "
                  f"(perfect scaling assumed, unverified)")
        for batch in (50, 100, 200):
            nbatch = -(-universe // batch)
            print(f"batch={batch} n_batches={nbatch} "
                  f"batch_serial_min={batch * per / 60:.1f}")
        for window_h in (4, 8):
            per_night = int(window_h * 3600 / per)
            print(f"window={window_h}h serial_symbols_per_window={per_night} "
                  f"windows_needed={-(-universe // per_night)}")
    print(f"stopped={stopped}")
    print(f"total_elapsed_s={time.perf_counter() - t_all:.2f}")
    print("done: probe only, no full-run/backfill/unfreeze/order; formal_pass=0")


if __name__ == "__main__":
    main()
