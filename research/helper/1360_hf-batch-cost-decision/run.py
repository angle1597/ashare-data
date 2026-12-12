#!/usr/bin/env python3
"""1360 HF分钟批量下载成本决策核算（纯本地算术，不下载HF数据、不联网）。

输入：1349 manifest_stocks_with_hf_size.csv（929票逐票hf_file_bytes）
      + manifest_stockdays.csv（11077股日，算每票信号日期跨度→多行组命中风险）
口径：1355单票603538实测比例外推——
      整文件100% / footer+命中1行组全9列46.1800% / footer+命中1行组ts+ohlcv列裁剪34.2111%
      （1355 output.txt: COLPRUNE all9cols fetch_frac=46.1800%, ts+ohlcv fetch_frac=34.2111%）
注意：46.1800%/34.2111%是「每票只命中1个行组」的乐观下界；信号股日跨年分散时
      命中2-3个行组，真实比例更高，见K_SCENARIO（上限用1355三行组列字节算）。
"""
import csv
import math
import os
import statistics
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
M1349 = Path(os.environ.get(
    "M1349_DIR",
    HERE.parent.parent / "helper-0557-1213" / "1349_hf-minute-manifest"))
STOCKS_CSV = M1349 / "manifest_stocks_with_hf_size.csv"
STOCKDAYS_CSV = M1349 / "manifest_stockdays.csv"

# 1355实测常量（output.txt原样）
FRAC_ALL9_1RG = 0.461800     # footer+RG1全9列 3411070/7386468
FRAC_TSOHLCV_1RG = 0.342111  # footer+RG1 ts+ohlcv 2526991/7386468
FOOTER_BYTES_1355 = 3844      # footer本体（metadata_len3836+8）
TOTAL_1355 = 7386468
# 1355三行组ts+ohlcv列chunk压缩字节（output.txt逐列comp相加），算列裁剪全行组上限
RG_TSOHLCV = [768522 + 323295 + 311178 + 310336 + 322662 + 454931,   # RG0
              768514 + 307800 + 296875 + 294404 + 309713 + 545841,   # RG1
              143440 + 68460 + 66850 + 66392 + 68742 + 112192]       # RG2
CAP_TSOHLCV = (sum(RG_TSOHLCV) + FOOTER_BYTES_1355) / TOTAL_1355    # 命中全部行组时列裁剪比例上限
SHARD_CAP = 40_000_000        # 40MB分片上限（十进制，与1346/1349口径一致）
# 留存估算锚（1346经1355引用：240根/日、24.75/34.10 B/行）
ROWS_PER_DAY = 240
RETAIN_B_PER_ROW = (24.75, 34.10)

CALIBERS = [("full100", 1.0), ("rg_all9_46.1800pct", FRAC_ALL9_1RG),
            ("rg_tsohlcv_34.2111pct", FRAC_TSOHLCV_1RG)]


def gb(b):
    return b / 1e9


def shards(b):
    return math.ceil(b / SHARD_CAP)


def main():
    with open(STOCKS_CSV, newline="") as f:
        stocks = list(csv.DictReader(f))
    sizes = [int(r["hf_file_bytes"]) for r in stocks]
    n = len(stocks)
    total = sum(sizes)
    n_sd = sum(int(r["n_stockdays"]) for r in stocks)
    ex = Counter(r["exchange"] for r in stocks)
    found = Counter(r["hf_found"] for r in stocks)
    srt = sorted(sizes)
    p90 = srt[math.ceil(0.90 * n) - 1]
    print(f"MANIFEST stocks={n} stockdays={n_sd} SH={ex['SH']} SZ={ex['SZ']} "
          f"found={dict(found)} total_bytes={total} total_GB={gb(total):.6f} "
          f"total_GiB={total / 2**30:.4f}")
    print(f"FILE_SIZE mean_MB={statistics.mean(sizes)/1e6:.4f} "
          f"median_MB={statistics.median(sizes)/1e6:.4f} p90_MB={p90/1e6:.4f} "
          f"max_MB={max(sizes)/1e6:.4f} min_MB={min(sizes)/1e6:.4f} "
          f"max_lt_40MB={max(sizes) < SHARD_CAP}")
    for e in ("SH", "SZ"):
        b = sum(int(r["hf_file_bytes"]) for r in stocks if r["exchange"] == e)
        c = sum(1 for r in stocks if r["exchange"] == e)
        print(f"EXCHANGE {e} stocks={c} bytes={b} GB={gb(b):.6f}")

    # 留存量（只留11077股日分钟）
    rows_ret = n_sd * ROWS_PER_DAY
    ret_lo, ret_hi = (rows_ret * RETAIN_B_PER_ROW[0], rows_ret * RETAIN_B_PER_ROW[1])
    print(f"RETAINED stockdays={n_sd} rows_est={rows_ret} "
          f"bytes_est={ret_lo:.0f}-{ret_hi:.0f} MB_est={ret_lo/1e6:.1f}-{ret_hi/1e6:.1f} "
          f"shards40MB={shards(ret_lo)}-{shards(ret_hi)}")

    # 三口径：逐票 size×比例 后求和
    results = {}
    for name, frac in CALIBERS:
        per = [round(s * frac) for s in sizes]
        b = sum(per)
        results[name] = b
        print(f"CALIBER {name} frac={frac:.6f} bytes={b} GB={gb(b):.6f} "
              f"GiB={b/2**30:.4f} shards40MB_if_stored={shards(b)} "
              f"per_stock_mean_MB={statistics.mean(per)/1e6:.4f} "
              f"per_stock_max_MB={max(per)/1e6:.4f} "
              f"amplification_vs_retained_hi={b/ret_hi:.1f}x "
              f"saving_vs_full_GB={gb(total-b):.6f} saving_x={total/b:.2f}x")

    # 请求数下限：逻辑请求 + HTTP跳数（1355实测每逻辑请求302→200/206共2跳）
    # 整文件/逐票流式：每票1 GET；Range：每票1 footer尾部 + 每命中行组1段
    # （ts..volume六列在行组内连续，1段Range可覆盖，未核实拼装）
    for label, logical in [("full_or_streaming", n),
                           ("range_hit1rg", n * 2),
                           ("range_hit2rg", n * 3),
                           ("range_hit3rg", n * 4),
                           ("range_footer2step_hit1rg", n * 3),
                           ("range_naive_6col_separate_hit1rg", n * 7)]:
        print(f"REQUESTS {label} logical_lb={logical} http_hops_lb={logical*2} "
              f"throttle_1req_per_s_floor_min={logical/60:.1f}")

    # footer先行成本（1355单票外推，未核实）
    print(f"FOOTER_FIRST per_stock_body_B={FOOTER_BYTES_1355} "
          f"total_body_MB={n*FOOTER_BYTES_1355/1e6:.2f} "
          f"tail64KB_total_MB={n*65536/1e6:.2f} tail16KB_total_MB={n*16384/1e6:.2f} "
          f"requests_logical={n} (1355单票外推,未核实)")

    # 命中k个行组情景（比例=min(k×单行组比例, 上限)，footer重复计入忽略<0.06%）
    print(f"CAP tsohlcv_all_rg_frac={CAP_TSOHLCV:.6f} "
          f"(1355三行组ts+ohlcv列字节和{sum(RG_TSOHLCV)}+footer{FOOTER_BYTES_1355})/{TOTAL_1355}")
    for k in (1, 2, 3):
        fa = min(1.0, k * FRAC_ALL9_1RG)
        fc = min(CAP_TSOHLCV, k * FRAC_TSOHLCV_1RG)
        print(f"K_SCENARIO hit_rg={k} all9_frac={fa:.6f} all9_GB={gb(total*fa):.6f} "
              f"tsohlcv_frac={fc:.6f} tsohlcv_GB={gb(total*fc):.6f} "
              f"tsohlcv_shards40MB={shards(total*fc)}")

    # 多行组命中风险：每票信号股日跨度（行组=250000行≈1042交易日≈4.2年，1355）
    days_by_code = defaultdict(list)
    with open(STOCKDAYS_CSV, newline="") as f:
        for r in csv.DictReader(f):
            y, m, d = map(int, r["date"].split("-"))
            days_by_code[r["code"]].append(date(y, m, d))
    assert sum(len(v) for v in days_by_code.values()) == n_sd
    assert len(days_by_code) == n
    spans = []
    year_counts = []
    for v in days_by_code.values():
        spans.append((max(v) - min(v)).days)
        year_counts.append(len({d.year for d in v}))
    for thr in (365, 1461, 2922):  # 1年/4年/8年
        c = sum(1 for s in spans if s > thr)
        print(f"SPAN gt_{thr}d stocks={c} frac={c/n:.4f}")
    for thr in (2, 3, 5):
        c = sum(1 for y in year_counts if y >= thr)
        print(f"SPAN distinct_years>={thr} stocks={c} frac={c/n:.4f}")
    print(f"SPAN median_days={statistics.median(spans):.0f} max_days={max(spans)} "
          f"single_stockday_stocks={sum(1 for v in days_by_code.values() if len(v)==1)}")

    # 敏感性A：小文件大概率只有1个行组（1355满行组压缩3274564-3407226B），
    # 对这类票「命中1行组」=整文件（全9列100%/列裁剪上限75.0560%），34.2111%低估。
    # 以<=3.5MB为单行组代理阈值（代理假设，未核实逐票行组数）。
    small = [s for s in sizes if s <= 3_500_000]
    print(f"SMALL_FILE le_3.5MB stocks={len(small)} frac={len(small)/n:.4f} "
          f"bytes={sum(small)} GB={gb(sum(small)):.6f} share={sum(small)/total:.4f}")
    for thr in (1_000_000, 3_500_000, 7_000_000):
        c = sum(1 for s in sizes if s <= thr)
        print(f"SMALL_FILE le_{thr}B stocks={c} frac={c/n:.4f}")
    adj_all9 = sum(s if s <= 3_500_000 else round(s * FRAC_ALL9_1RG) for s in sizes)
    adj_col = sum(round(s * CAP_TSOHLCV) if s <= 3_500_000
                  else round(s * FRAC_TSOHLCV_1RG) for s in sizes)
    print(f"ADJUSTED_SMALLFILE all9_bytes={adj_all9} all9_GB={gb(adj_all9):.6f} "
          f"tsohlcv_bytes={adj_col} tsohlcv_GB={gb(adj_col):.6f} "
          f"tsohlcv_shards40MB={shards(adj_col)} (单行组代理假设,未核实)")

    # 敏感性B：跨界概率模型（未核实）：行组日历跨度约250000/240个交易日≈4.2年≈1533自然日，
    # 信号跨度s天的票期望命中行组数≈1+s/1533（边界位置均匀假设），比例封顶同K_SCENARIO。
    rg_cal_days = 250000 / ROWS_PER_DAY / 243 * 365.25
    mean_span = statistics.mean(spans)
    print(f"SPAN mean_days={mean_span:.1f} rg_calendar_days_est={rg_cal_days:.0f} "
          f"expected_hit_rg_mean={1 + mean_span / rg_cal_days:.4f} (均匀边界模型,未核实)")
    span_by_code = {c: (max(v) - min(v)).days for c, v in days_by_code.items()}
    adj2_col = 0.0
    adj2_all9 = 0.0
    for r in stocks:
        s = int(r["hf_file_bytes"])
        k = 1 + span_by_code[r["code"]] / rg_cal_days
        if s <= 3_500_000:
            adj2_col += s * CAP_TSOHLCV
            adj2_all9 += s
        else:
            adj2_col += s * min(CAP_TSOHLCV, k * FRAC_TSOHLCV_1RG)
            adj2_all9 += s * min(1.0, k * FRAC_ALL9_1RG)
    print(f"ADJUSTED_SPAN_MODEL all9_GB={gb(adj2_all9):.6f} tsohlcv_GB={gb(adj2_col):.6f} "
          f"tsohlcv_shards40MB={shards(adj2_col)} (模型估算,未核实)")

    # 带宽情景：纯下载耗时（不含请求节流/解码，未核实实际吞吐）
    for mbps in (1, 5, 20):
        parts = " ".join(f"{name}_min={results[name]/1e6/mbps/60:.1f}"
                         for name, _ in CALIBERS)
        print(f"BANDWIDTH {mbps}MBps {parts}")
    # 盈亏平衡：Range多929个逻辑请求，若1请求/秒节流多花929秒；
    # 省下字节/929秒 = 吞吐高于此值时节流成本超过下载省时
    for name in ("rg_all9_46.1800pct", "rg_tsohlcv_34.2111pct"):
        saved = total - results[name]
        print(f"BREAKEVEN {name} saved_GB={gb(saved):.6f} extra_logical_req={n} "
              f"at_1req_per_s_extra_s={n} breakeven_MBps={saved/1e6/n:.4f} "
              f"at_0.2s_per_req_breakeven_MBps={saved/1e6/(n*0.2):.4f}")

    # 磁盘峰值：整文件全存 vs 逐票流式（下1票→过滤→删）vs Range段
    print(f"DISK full_store_GB={gb(total):.6f} shards40MB={shards(total)} "
          f"streaming_peak_MB={max(sizes)/1e6:.4f}+retained_hi_MB={ret_hi/1e6:.1f} "
          f"range_tsohlcv_peak_seg_MB={max(sizes)*FRAC_TSOHLCV_1RG/1e6:.4f}"
          f"+retained_hi_MB={ret_hi/1e6:.1f}")
    print("DONE1360 trials=1 arithmetic_only no_download no_network no_push")


if __name__ == "__main__":
    main()
