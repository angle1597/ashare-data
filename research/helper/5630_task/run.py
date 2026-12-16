#!/usr/bin/env python3
"""5630 滑点采集落表实证: 按 5625 字段建模板 CSV + 历史代理示例行.

只读本地日线 ~/workspace/data-3y/ 主板日线 gz, 写同目录 slippage_template.csv.
示例行全部 EXAMPLE_NOT_MEASURED / 示例非实测, count_in_30leg=0, 不计入 >=30 腿判读,
纸面 0/30 不变. 不下单、不动真钱、不推仓库.

5625 核心口径:
- 执行滑点 slip_exec (kill 线判读对象, 中位单边 >0.15% 降级, >=30 腿且买/卖各>=10):
  买腿 sim_fill/bench_mid-1, 卖腿 1-sim_fill/bench_mid; bench_mid=(bid1+ask1)/2 @09:32:00,
  sim_fill=ask1(买)/bid1(卖).
- 时点漂移 drift (只诊断, 不判 kill): bench/sig_close-1, bench/open-1, day_close/bench-1.
  历史漂移 sd 为 kill 线 7-16 倍 (5625), 两者必须分开记账.

历史代理的局限 (示例行如实标注):
- 本地只有日线, 无 09:32 快照/盘口: snap_time/last_px/bid1/ask1/bid1_vol/ask1_vol/
  cum_vol/cum_amt/open_vol 一律留空 (missing, 不补、不前填、不以收盘价冒充 09:32 价).
- bench_mid 代理 = 入场日开盘价 open_px (bench_source=PROXY_ENTRY_OPEN_NOT_0932_MID),
  故 drift_vs_open 恒为 0 是代理构造产物, 不是实测; drift_vs_sigclose 即 5625 的 gap,
  drift_close_vs_bench 即 5625 的 intra.
- sim_fill 占位 = bench_mid +/- 一档 0.01 元 (买加卖减), slip_exec 占位 = 0.01/bench_mid,
  只演示公式与量级, 不是实测价差 (sim_fill_source=ASSUMED_ONE_TICK_PLACEHOLDER).
- sealed_open 示例用日线代理 O=H=L=C 且开盘涨幅>=9.8% 判定; 当日有成交量,
  排队是否买得进未核实, 该行 slip_exec/sim_fill 留空、不计判读 (沿 5625).
"""
import csv
import gzip
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = Path.home() / "workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
OUT_CSV = HERE / "slippage_template.csv"
TICK = 0.01  # A股最小价位, 仅作占位假设

# 5625 原文字段 (顺序照抄), 后 7 列为落表必需的附加列 (5625 正文另有提及/防误计)
FIELDS_5625 = [
    "leg_id", "code", "side", "signal_date", "entry_date", "cand_count_prev",
    "burst_skip", "sig_close", "open_px", "open_vol", "snap_time", "last_px",
    "bid1", "ask1", "bid1_vol", "ask1_vol", "cum_vol", "cum_amt",
    "bench_mid", "sim_fill", "slip_exec", "drift_vs_sigclose",
    "drift_vs_open", "day_close", "drift_close_vs_bench", "sealed_open",
    "suspended", "isST_entry", "amount_day", "note",
]
FIELDS_EXTRA = [
    "notional", "participation_rate",  # 5625 仓位口径: 单槽名义额与参与率 notional/cum_amt
    "record_type", "count_in_30leg",   # EXAMPLE_NOT_MEASURED 防误计入 30 腿判读
    "bench_source", "sim_fill_source", "valid_status",
]
FIELDS = FIELDS_5625 + FIELDS_EXTRA

# 示例腿: (code, entry_date, side, 用途) —— 价格全部从本地日线实读, signal_date 取该股上一交易行
EXAMPLES = [
    ("600000", "2026-12-08", "buy", "普通买腿"),
    ("000001", "2026-12-08", "buy", "普通买腿"),
    ("002415", "2026-12-08", "sell", "卖腿同构(entry_date=离场日)"),
    ("600519", "2026-12-08", "buy", "高价股一档占位滑点量级对照"),
    ("600261", "2026-11-02", "buy", "开盘封板代理示例(买不进单独统计)"),
]


def load_rows(wanted):
    """单遍扫描 gz, 取 wanted={(code, entry_date)} 的入场行及各自上一交易行."""
    entry, prev = {}, {}
    last_by_code = {}
    codes = {c for c, _ in wanted}
    with gzip.open(DATA, "rt", newline="") as f:
        for row in csv.DictReader(f):
            code = row["code"]
            if code not in codes:
                continue
            if (code, row["date"]) in wanted:
                entry[(code, row["date"])] = row
                prev[(code, row["date"])] = last_by_code.get(code)
            last_by_code[code] = row
    return entry, prev


def fmt(x, nd=6):
    return "" if x is None else f"{x:.{nd}f}"


def main():
    if not DATA.exists():
        print(f"MISSING_DATA {DATA}")
        return 1
    wanted = {(c, d) for c, d, _, _ in EXAMPLES}
    entry, prev = load_rows(wanted)
    missing = [k for k in wanted if k not in entry or prev.get(k) is None]
    if missing:
        print(f"MISSING_EXAMPLE_ROWS {missing}")
        return 1

    rows = []
    for i, (code, edate, side, purpose) in enumerate(EXAMPLES, 1):
        e, p = entry[(code, edate)], prev[(code, edate)]
        sig_close = float(p["close"])
        open_px, day_close = float(e["open"]), float(e["close"])
        high, low = float(e["high"]), float(e["low"])
        prev_close = float(e["prev_close"])
        # 一致性: 入场行 prev_close 应等于信号行收盘 (除权日可能不等, 只报告不改数)
        pc_match = abs(prev_close - sig_close) < 1e-9
        sealed = 1 if (open_px == high == low == day_close
                       and prev_close > 0 and open_px / prev_close - 1 >= 0.098) else 0
        bench = open_px  # 代理, 非 09:32 中间价
        if sealed:
            sim_fill, slip = None, None  # 买不进不计 slip_exec (5625)
        elif side == "buy":
            sim_fill = bench + TICK
            slip = sim_fill / bench - 1
        else:
            sim_fill = bench - TICK
            slip = 1 - sim_fill / bench
        row = {k: "" for k in FIELDS}
        row.update(
            leg_id=f"EXAMPLE-{i:02d}", code=code, side=side,
            signal_date=p["date"], entry_date=edate,
            # cand_count_prev/burst_skip/open_vol/snap_time/last_px/bid1/ask1/
            # bid1_vol/ask1_vol/cum_vol/cum_amt/notional/participation_rate:
            # 历史日线无此数据, 留空待实测填 (missing 不补)
            sig_close=fmt(sig_close, 4), open_px=fmt(open_px, 4),
            bench_mid=fmt(bench, 4), sim_fill=fmt(sim_fill, 4),
            slip_exec=fmt(slip),
            drift_vs_sigclose=fmt(bench / sig_close - 1),
            drift_vs_open=fmt(bench / open_px - 1),  # 代理构造恒 0
            day_close=fmt(day_close, 4),
            drift_close_vs_bench=fmt(day_close / bench - 1),
            sealed_open=str(sealed), suspended="0",
            isST_entry=str(int(float(e["isST"]))) if e["isST"] not in ("", None) else "",
            amount_day=fmt(float(e["amount"]), 2),
            note=(f"EXAMPLE_NOT_MEASURED 示例非实测; {purpose}; "
                  f"bench=入场开盘代理非09:32中间价; "
                  + ("封板代理sim_fill/slip_exec留空不计判读; " if sealed
                     else "sim_fill=一档占位非实测成交; ")
                  + f"prev_close_match_sig_close={pc_match}"),
            record_type="EXAMPLE_NOT_MEASURED", count_in_30leg="0",
            bench_source="PROXY_ENTRY_OPEN_NOT_0932_MID",
            sim_fill_source=("SEALED_NO_FILL" if sealed
                             else "ASSUMED_ONE_TICK_PLACEHOLDER"),
            valid_status=("EXAMPLE_SEALED_PROXY_EXCLUDED" if sealed
                          else "EXAMPLE_NOT_MEASURED_EXCLUDED"),
        )
        rows.append(row)

    # 自检: 字段齐全 / 示例全标注 / 不计入判读 / 公式复算 / 封板行无滑点
    assert FIELDS[:len(FIELDS_5625)] == FIELDS_5625 and len(FIELDS) == 37
    for r in rows:
        assert r["record_type"] == "EXAMPLE_NOT_MEASURED"
        assert r["count_in_30leg"] == "0"
        assert "EXAMPLE_NOT_MEASURED" in r["note"] and "示例非实测" in r["note"]
        bench, sig = float(r["bench_mid"]), float(r["sig_close"])
        assert abs(float(r["drift_vs_sigclose"]) - (bench / sig - 1)) < 1e-6
        assert abs(float(r["drift_close_vs_bench"])
                   - (float(r["day_close"]) / bench - 1)) < 1e-6
        if r["sealed_open"] == "1":
            assert r["slip_exec"] == "" and r["sim_fill"] == ""
        else:
            assert abs(float(r["slip_exec"]) - TICK / bench) < 1e-6

    with OUT_CSV.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)

    slips = [float(r["slip_exec"]) for r in rows if r["slip_exec"] != ""]
    drifts = [float(r["drift_vs_sigclose"]) for r in rows]
    intra = [float(r["drift_close_vs_bench"]) for r in rows]
    print(f"DATA {DATA.name} (只读)")
    print(f"TEMPLATE {OUT_CSV.name} fields={len(FIELDS)} "
          f"(5625原文{len(FIELDS_5625)}+附加{len(FIELDS_EXTRA)}) example_rows={len(rows)}")
    print("FIELDS " + ",".join(FIELDS))
    for r in rows:
        print(f"EXAMPLE {r['leg_id']} {r['code']} {r['side']} "
              f"signal={r['signal_date']} entry={r['entry_date']} "
              f"sig_close={r['sig_close']} open={r['open_px']} "
              f"bench_proxy={r['bench_mid']} sim_fill_placeholder={r['sim_fill'] or 'NA'} "
              f"slip_exec_placeholder={r['slip_exec'] or 'NA'} "
              f"drift_vs_sigclose={r['drift_vs_sigclose']} "
              f"drift_vs_open={r['drift_vs_open']}(proxy_artifact) "
              f"drift_close_vs_bench={r['drift_close_vs_bench']} "
              f"sealed_open={r['sealed_open']} isST_entry={r['isST_entry']} "
              f"amount_day={r['amount_day']} count_in_30leg={r['count_in_30leg']}")
    print(f"SUMMARY_EXAMPLE_ONLY slip_placeholder n={len(slips)} "
          f"median={statistics.median(slips):.6f} min={min(slips):.6f} max={max(slips):.6f} "
          f"(一档/价占位, 非实测, 不与0.15%kill线判读)")
    print(f"SUMMARY_EXAMPLE_ONLY drift_vs_sigclose n={len(drifts)} "
          f"median={statistics.median(drifts):+.6f} range=[{min(drifts):+.6f},{max(drifts):+.6f}] "
          f"drift_close_vs_bench median={statistics.median(intra):+.6f} "
          f"range=[{min(intra):+.6f},{max(intra):+.6f}] (真实日线漂移, 只诊断)")
    print(f"SEALED_PROXY_ROWS {sum(1 for r in rows if r['sealed_open'] == '1')} "
          f"(slip留空单独统计买不进率, 沿5625)")
    print("MISSING_BY_DESIGN snap_time,last_px,bid1,ask1,bid1_vol,ask1_vol,"
          "cum_vol,cum_amt,open_vol,cand_count_prev,burst_skip,notional,"
          "participation_rate (日线无盘口/09:32数据, 留空待实测, 不补不前填)")
    print("COUNTED_LEGS 0 (示例不计入>=30腿判读; 纸面0/30不变; "
          "kill线中位单边>0.15%降级沿5625冻结, 本项不判读)")
    print("formal_pass=0")
    return 0


if __name__ == "__main__":
    sys.exit(main())
