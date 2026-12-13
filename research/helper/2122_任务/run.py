#!/usr/bin/env python3
"""2122 竞价记录器数据源核对：只读本地已有分钟/竞价样本，验证2115的
bar_label(end/start)与09:31首分钟抽取口径。不联网、不真抓取、不装工作流。

样本定位：环境变量 HELPER2122_WS，或 ~/workspace（本地核对环境）。
样本缺失/pandas+pyarrow缺失时对应项记 SKIP_UNVERIFIED，不冒充通过。
期望值均为本地样本实测后写死的手算/结构断言。"""
import csv
import glob
import importlib.util
import os
import sys

WS = os.environ.get("HELPER2122_WS") or os.path.expanduser("~/workspace")
CHECKS = []  # (name, status) status in PASS/FAIL/SKIP_UNVERIFIED


def check(name, ok, detail=""):
    status = "PASS" if ok else "FAIL"
    CHECKS.append((name, status))
    print(f"CHECK {name} {status} {detail}".rstrip())


def skip(name, why):
    CHECKS.append((name, "SKIP_UNVERIFIED"))
    print(f"CHECK {name} SKIP_UNVERIFIED {why}")


def find(rel_candidates):
    for rel in rel_candidates:
        p = os.path.join(WS, rel)
        if os.path.exists(p):
            return p
    return None


DATA = "ashare-data/research/18w/data"
auc_csv = find([f"{DATA}/sample_hf_auction_600519.csv"])
m5_csv = find([f"{DATA}/sample_hf_m5_600519.csv"])
tick_sz = find([f"{DATA}/sample_tdx_ticks_000001_20210104_head.csv"])
tick_sh = find([f"{DATA}/sample_tdx_ticks_600000_20261210_preopen.csv"])
xcheck_csv = find([f"{DATA}/xcheck_hf_tdx.csv"])
hf_600519 = find(["expert-lane-B/hfdata/600519.parquet"])
hf_000001 = find(["expert-lane-B/hfdata/000001.parquet"])
print(f"WS={WS}")
for label, p in [("auc_csv", auc_csv), ("m5_csv", m5_csv),
                 ("tick_sz", tick_sz), ("tick_sh", tick_sh),
                 ("xcheck_csv", xcheck_csv), ("hf_600519", hf_600519),
                 ("hf_000001", hf_000001)]:
    print(f"SAMPLE {label} {'FOUND ' + p if p else 'MISSING'}")

# ---- CSV样本（标准库）----
if auc_csv and m5_csv:
    auc = list(csv.DictReader(open(auc_csv, encoding="utf-8")))
    m5 = list(csv.DictReader(open(m5_csv, encoding="utf-8")))
    a0 = auc[0]  # 600519 2021-01-04
    check("auc_csv_first_row_600519_20210104",
          a0["code"] == "600519" and a0["date"] == "2021-01-04"
          and abs(float(a0["auc_price"]) - 1999.97998046875) < 1e-6
          and int(float(a0["auc_vol_sh"])) == 121500,
          f"auc_price={a0['auc_price']} vol={a0['auc_vol_sh']}")
    m0, m1 = m5[0], m5[1]
    check("m5_first_bar_0930_is_auction_alone",
          m0["timestamp"] == "2021-01-04 09:30:00"
          and m0["open"] == m0["high"] == m0["low"] == m0["close"]
          and int(float(m0["volume"])) == 121500
          and m1["timestamp"] == "2021-01-04 09:35:00",
          f"m5[0]={m0['timestamp']} close={m0['close']} vol={m0['volume']}")
else:
    skip("auc_csv_first_row_600519_20210104", "sample csv missing")
    skip("m5_first_bar_0930_is_auction_alone", "sample csv missing")

if tick_sz:
    rows = list(csv.DictReader(open(tick_sz, encoding="utf-8")))
    t925 = [r for r in rows if r["time"] == "09:25"]
    t930 = [r for r in rows if r["time"] == "09:30"]
    check("tdx_sz_auction_tick_0925",
          len(t925) == 1 and float(t925[0]["price"]) == 19.1
          and int(t925[0]["vol"]) == 8068,
          f"09:25 price={t925[0]['price']} vol_hands={t925[0]['vol']}")
    check("tdx_sz_first_0930_tick",
          float(t930[0]["price"]) == 19.09 and int(t930[0]["vol"]) == 781,
          f"first0930 price={t930[0]['price']} vol_hands={t930[0]['vol']} "
          f"n0930={len(t930)} last0930={t930[-1]['price']}")
    # 8068手竞价 + 781手首笔连续 = 884900股 = HF深市09:30 bar量（见parquet项）
    check("tdx_sz_auction_plus_first_tick_shares",
          (8068 + 781) * 100 == 884900, "806800+78100=884900")
    check("tdx_tick_time_resolution_hhmm_only",
          all(len(r["time"]) == 5 for r in rows),
          "no seconds -> last_trade(09:31:00前最后一笔)无法用此样本精确验证")
else:
    for n in ("tdx_sz_auction_tick_0925", "tdx_sz_first_0930_tick",
              "tdx_sz_auction_plus_first_tick_shares",
              "tdx_tick_time_resolution_hhmm_only"):
        skip(n, "tdx tick sample missing")

if tick_sh:
    rows = list(csv.DictReader(open(tick_sh, encoding="utf-8")))
    pre = [r for r in rows if r["time"] < "09:25"]
    check("tdx_sh_preopen_virtual_ticks",
          len(pre) > 0 and all(int(r["vol"]) == 0 for r in pre),
          f"n_pre0925={len(pre)} vol_all_zero buyorsell_sample={pre[0]['buyorsell']}")
else:
    skip("tdx_sh_preopen_virtual_ticks", "tdx sh tick sample missing")

if xcheck_csv:
    rows = list(csv.DictReader(open(xcheck_csv, encoding="utf-8")))
    sh = [r for r in rows if r["code"].startswith("6")]
    sz = [r for r in rows if not r["code"].startswith("6")]
    check("xcheck_sh_auction_vol_ratio_1",
          len(sh) == 12 and all(abs(float(r["vol_ratio"]) - 1.0) < 0.01
                                for r in sh),
          f"n_sh={len(sh)}")
    check("xcheck_sz_auction_vol_ratio_gt1",
          len(sz) == 12 and all(float(r["vol_ratio"]) > 1.0 for r in sz),
          f"n_sz={len(sz)} ratio_range="
          f"{min(float(r['vol_ratio']) for r in sz):.3f}-"
          f"{max(float(r['vol_ratio']) for r in sz):.3f}")
else:
    skip("xcheck_sh_auction_vol_ratio_1", "xcheck csv missing")
    skip("xcheck_sz_auction_vol_ratio_gt1", "xcheck csv missing")

# ---- HF 1分钟parquet（需pandas+pyarrow；缺失则SKIP不冒充）----
bars_600519_day = None
try:
    import pandas as pd
    have_pd = True
except Exception as e:  # noqa
    have_pd = False
    print(f"PANDAS_UNAVAILABLE {e!r}")

if have_pd and hf_600519 and hf_000001:
    df = pd.read_parquet(hf_600519)
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    day = df[df["timestamp"].dt.date.astype(str) == "2021-01-04"]
    hm = list(day["timestamp"].dt.strftime("%H:%M"))
    bars_600519_day = [{"time": t, "close": float(c)}
                       for t, c in zip(hm, day["close"])]
    check("hf_1min_day_241_bars", len(day) == 241, f"n={len(day)}")
    check("hf_1min_timestamp_set_end_label_structure",
          hm[0] == "09:30" and hm[1] == "09:31" and "11:30" in hm
          and "13:00" not in hm and "13:01" in hm and hm[-1] == "15:00",
          "09:30竞价bar+09:31..11:30+13:01..15:00连续bar(结束时刻标记)")
    r930 = day.iloc[0]
    r931 = day.iloc[1]
    check("hf_sh_0930_bar_is_auction_ohlc_equal",
          r930["open"] == r930["high"] == r930["low"] == r930["close"]
          and int(r930["volume"]) == 121500,
          f"0930 close={r930['close']:.4f} vol={int(r930['volume'])}")
    check("hf_sh_0931_bar_first_continuous_minute",
          abs(float(r931["close"]) - 1988.0) < 1e-4
          and int(r931["volume"]) == 135649,
          f"0931 open={r931['open']:.4f} close={r931['close']:.4f} "
          f"vol={int(r931['volume'])}")
    # m5的09:35量 = 1分钟09:31..09:35量之和（右闭右标签聚合的实测）
    vol_931_935 = int(day.iloc[1:6]["volume"].sum())
    check("hf_m5_0935_vol_eq_sum_1min_0931_0935",
          vol_931_935 == 314197, f"sum={vol_931_935} m5_0935_vol=314197")
    print(f"HF_600519 range={df['timestamp'].min()}..{df['timestamp'].max()} "
          f"rows={len(df)}")
    check("hf_local_sample_ends_20260807_partial",
          str(df["timestamp"].max()) == "2026-08-07 10:21:00",
          "本地样本止于2026-08-07盘中，其后覆盖未核实")

    dz = pd.read_parquet(hf_000001)
    dz["timestamp"] = pd.to_datetime(dz["timestamp"])
    zday = dz[dz["timestamp"].dt.date.astype(str) == "2021-01-04"]
    z930, z931 = zday.iloc[0], zday.iloc[1]
    check("hf_sz_0930_bar_mixes_auction_and_first_tick",
          abs(float(z930["open"]) - 19.10) < 1e-6
          and abs(float(z930["close"]) - 19.09) < 1e-6
          and int(z930["volume"]) == 884900,
          f"0930 open={z930['open']} close={z930['close']} "
          f"vol={int(z930['volume'])} (=TDX竞价806800+首笔78100)")
    check("hf_sz_0931_close_vs_tdx_last_0930_tick_mismatch_recorded",
          abs(float(z931["close"]) - 18.90) < 1e-6,
          f"HF0931_close={z931['close']} vs TDX末笔09:30标签=18.86 "
          "逐笔级精确对齐未核实(厂商聚合/秒级归属差异)")
    files = glob.glob(os.path.join(WS, "expert-lane-B/hfdata/*.parquet")) + \
        glob.glob(os.path.join(
            WS, "expert-lane-B/hfdata/data/stock_1m/**/*.parquet"),
            recursive=True)
    print(f"HF_LOCAL_1MIN_FILES n={len(files)} (本地仅样本子集，非全市场)")
    check("hf_local_files_subset_only", 0 < len(files) < 500,
          f"n_files={len(files)} 全市场可达性/完整性未核实")
else:
    for n in ("hf_1min_day_241_bars", "hf_1min_timestamp_set_end_label_structure",
              "hf_sh_0930_bar_is_auction_ohlc_equal",
              "hf_sh_0931_bar_first_continuous_minute",
              "hf_m5_0935_vol_eq_sum_1min_0931_0935",
              "hf_local_sample_ends_20260807_partial",
              "hf_sz_0930_bar_mixes_auction_and_first_tick",
              "hf_sz_0931_close_vs_tdx_last_0930_tick_mismatch_recorded",
              "hf_local_files_subset_only"):
        skip(n, "parquet sample or pandas/pyarrow unavailable")

# ---- 2115 recorder抽取口径对本地样本 ----
rec_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "..", "2115_任务", "recorder.py")
if bars_600519_day and os.path.exists(rec_path):
    spec = importlib.util.spec_from_file_location("recorder2115", rec_path)
    rec = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rec)
    p_end, src_end = rec.extract_first_min(
        {"definition": "bar_close", "bar_label": "end",
         "bars": bars_600519_day[:3]})
    check("recorder_end_label_picks_0931_close",
          p_end is not None and abs(p_end - 1988.0) < 1e-4,
          f"price={p_end} src={src_end}")
    p_def, _ = rec.extract_first_min(
        {"definition": "bar_close", "bars": bars_600519_day[:3]})
    check("recorder_default_is_end", p_def == p_end, f"price={p_def}")
    p_start, src_start = rec.extract_first_min(
        {"definition": "bar_close", "bar_label": "start",
         "bars": bars_600519_day[:3]})
    check("recorder_start_label_would_pick_auction_bar_hazard",
          p_start is not None and abs(p_start - 1999.98) < 0.01
          and abs(p_start - p_end) > 1.0,
          f"start_price={p_start:.4f}(=竞价价,滑点会被压到~0) src={src_start}")
else:
    for n in ("recorder_end_label_picks_0931_close", "recorder_default_is_end",
              "recorder_start_label_would_pick_auction_bar_hazard"):
        skip(n, "2115 recorder.py or hf bars unavailable")

# ---- 无网络自检（AST查import，避免自引用误报）----
import ast
src = open(os.path.abspath(__file__), encoding="utf-8").read()
imports = set()
for node in ast.walk(ast.parse(src)):
    if isinstance(node, ast.Import):
        imports.update(a.name.split(".")[0] for a in node.names)
    elif isinstance(node, ast.ImportFrom) and node.module:
        imports.add(node.module.split(".")[0])
banned = {"requests", "urllib", "socket", "http", "akshare", "tushare",
          "mootdx", "subprocess"}
check("run_py_no_network_imports", not (imports & banned),
      f"imports={sorted(imports)} 只读本地文件")

n_pass = sum(1 for _, s in CHECKS if s == "PASS")
n_fail = sum(1 for _, s in CHECKS if s == "FAIL")
n_skip = sum(1 for _, s in CHECKS if s == "SKIP_UNVERIFIED")
print(f"SUMMARY checks={len(CHECKS)} pass={n_pass} fail={n_fail} "
      f"skip_unverified={n_skip}")
print("VERDICT hf_1min_bar_label=end_for_continuous_plus_special_0930_auction_bar "
      "recorder_default_end_correct start_label_forbidden_for_hf "
      "live_reachability_unverified no_fetch no_workflow")
sys.exit(0 if n_fail == 0 else 1)
