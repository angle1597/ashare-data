#!/usr/bin/env python3
"""2115干跑验收：模拟快照 -> 20字段记录。无网络、无真抓取、无工作流安装。
手算期望值独立写死在本文件，与recorder.py输出逐项比对。"""
import ast
import csv
import io
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import recorder
from recorder import FIELDS, build_leg, extract_first_min, summarize, write_csv

CHECKS = []


def check(name, ok, detail=""):
    CHECKS.append((name, bool(ok)))
    print(f"CHECK {name} {'PASS' if ok else 'FAIL'} {detail}".rstrip())


def close(a, b, tol=1e-9):
    return a is not None and abs(float(a) - b) <= tol


BASE = dict(trade_id="SIM-T1", strategy_id="W4", signal_date="2026-12-11",
            leg_date="2026-12-14", code="600000",
            auction_source="sim_snapshot 09:25:00",
            price_source="sim_daily_raw", notes="simulated dry-run only")

# ---- 模拟快照腿（全部为构造数，非真实行情）----
legs_in = [
    # 1 买腿有效：前收10.00 竞价9.65(0.965在W4带内) 首分钟bar09:31收9.70 收9.90
    dict(BASE, leg_id="SIM-T1-buy", side="buy", signal_price=10.00,
         auction_price=9.65, close_price=9.90,
         first_min={"definition": "bar_close", "bar_label": "end",
                    "bars": [{"time": "09:31", "close": 9.70},
                             {"time": "09:32", "close": 9.72}]}),
    # 2 卖腿有效：竞价10.00 首分钟9.95
    dict(BASE, leg_id="SIM-T1-sell", side="sell", signal_price=10.20,
         auction_price=10.00, close_price=9.80,
         first_min={"definition": "bar_close",
                    "bars": [{"time": "09:31:00", "close": 9.95}]}),
    # 3 买腿有利偏差（负滑点不截断）：竞价10.00 首分钟9.98
    dict(BASE, leg_id="SIM-T2-buy", trade_id="SIM-T2", side="buy",
         signal_price=10.00, auction_price=10.00, close_price=10.10,
         first_min_price=9.98, first_min_source="sim bar_close 09:31"),
    # 4 缺竞价价
    dict(BASE, leg_id="SIM-T3-buy", trade_id="SIM-T3", side="buy",
         signal_price=10.00, auction_price=None, close_price=10.00,
         first_min_price=9.99, first_min_source="sim bar_close 09:31"),
    # 5 缺首分钟（只有09:32 bar，不许拿相邻分钟冒充）
    dict(BASE, leg_id="SIM-T4-buy", trade_id="SIM-T4", side="buy",
         signal_price=10.00, auction_price=9.66, close_price=9.80,
         first_min={"definition": "bar_close", "bar_label": "end",
                    "bars": [{"time": "09:32", "close": 9.71}]}),
    # 6 封死涨停未成交
    dict(BASE, leg_id="SIM-T5-buy", trade_id="SIM-T5", side="buy",
         signal_price=10.00, auction_price=11.00, close_price=11.00,
         first_min_price=11.00, first_min_source="sim bar_close 09:31",
         status="sealed_limit"),
    # 7 停牌
    dict(BASE, leg_id="SIM-T6-sell", trade_id="SIM-T6", side="sell",
         signal_price=10.00, auction_price=None, close_price=None,
         status="suspended"),
    # 8 价格异常（首分钟价=0）
    dict(BASE, leg_id="SIM-T7-buy", trade_id="SIM-T7", side="buy",
         signal_price=10.00, auction_price=9.65, close_price=9.90,
         first_min_price=0, first_min_source="sim bar_close 09:31"),
    # 9 last_trade：取09:31:00前最后一笔09:30:59=9.69，09:31:01的9.99不取
    dict(BASE, leg_id="SIM-T8-buy", trade_id="SIM-T8", side="buy",
         signal_price=10.00, auction_price=9.65, close_price=9.90,
         first_min={"definition": "last_trade",
                    "ticks": [{"time": "09:30:01", "price": 9.66},
                              {"time": "09:30:59", "price": 9.69},
                              {"time": "09:31:01", "price": 9.99}]}),
    # 10 bar_label=start显式声明：09:30标记bar即首分钟
    dict(BASE, leg_id="SIM-T9-buy", trade_id="SIM-T9", side="buy",
         signal_price=10.00, auction_price=9.65, close_price=None,
         first_min={"definition": "bar_close", "bar_label": "start",
                    "bars": [{"time": "09:30", "close": 9.68},
                             {"time": "09:31", "close": 9.75}]}),
]
rows = [build_leg(x) for x in legs_in]
by_id = {r["leg_id"]: r for r in rows}

print("== simulated legs (constructed numbers, not market data) ==")
buf = io.StringIO()
w = csv.DictWriter(buf, fieldnames=FIELDS)
w.writeheader()
w.writerows(rows)
print(buf.getvalue(), end="")

# ---- 字段齐全性 ----
check("fields_20_exact_order",
      FIELDS == ("trade_id,leg_id,strategy_id,signal_date,leg_date,side,"
                 "code,signal_price,auction_price,auction_source,"
                 "first_min_price,first_min_source,close_price,price_source,"
                 "dev_auction_signal_pct,dev_close_first_pct,slippage_pct,"
                 "valid_flag,missing_reason,notes").split(","),
      f"n_fields={len(FIELDS)}")
check("every_row_20_keys_in_order",
      all(list(r.keys()) == FIELDS for r in rows), f"n_rows={len(rows)}")
check("strategy_id_W4_separate_stratum",
      all(r["strategy_id"] == "W4" for r in rows))

# ---- 滑点/偏差手算 ----
r1 = by_id["SIM-T1-buy"]
check("buy_slippage_handcalc", close(r1["slippage_pct"], (9.70-9.65)/9.65*100),
      f"slippage_pct={float(r1['slippage_pct']):.4f} expect=0.5181")
check("dev_auction_signal_1665_formula",
      close(r1["dev_auction_signal_pct"], 9.65/10.00-1),
      f"dev={r1['dev_auction_signal_pct']}")
check("dev_close_first_1665_formula",
      close(r1["dev_close_first_pct"], 9.90/9.70-1))
r2 = by_id["SIM-T1-sell"]
check("sell_slippage_handcalc", close(r2["slippage_pct"], (10.00-9.95)/10.00*100),
      f"slippage_pct={float(r2['slippage_pct']):.4f} expect=0.5000")
r3 = by_id["SIM-T2-buy"]
check("favorable_negative_not_truncated",
      close(r3["slippage_pct"], (9.98-10.00)/10.00*100)
      and float(r3["slippage_pct"]) < 0,
      f"slippage_pct={float(r3['slippage_pct']):.4f} expect=-0.2000")
check("valid_rows_reason_none",
      all(r["missing_reason"] == "none" for r in rows if r["valid_flag"] == 1))

# ---- 缺失/异常处理 ----
expect_reason = {"SIM-T3-buy": "missing_auction",
                 "SIM-T4-buy": "missing_first_min",
                 "SIM-T5-buy": "sealed_limit",
                 "SIM-T6-sell": "suspended",
                 "SIM-T7-buy": "anomaly_price"}
for leg_id, reason in expect_reason.items():
    r = by_id[leg_id]
    check(f"missing_handling[{leg_id}]",
          r["valid_flag"] == 0 and r["missing_reason"] == reason
          and r["slippage_pct"] == "",
          f"valid={r['valid_flag']} reason={r['missing_reason']}")
check("missing_auction_price_blank_not_faked",
      by_id["SIM-T3-buy"]["auction_price"] == "")
check("missing_first_min_price_blank_not_adjacent_bar",
      by_id["SIM-T4-buy"]["first_min_price"] == ""
      and "not_found" in by_id["SIM-T4-buy"]["first_min_source"],
      by_id["SIM-T4-buy"]["first_min_source"])

# ---- 首分钟抽取定义 ----
r9 = by_id["SIM-T8-buy"]
check("last_trade_before_093100",
      close(r9["first_min_price"], 9.69)
      and "last_trade" in r9["first_min_source"]
      and close(r9["slippage_pct"], (9.69-9.65)/9.65*100),
      f"first={r9['first_min_price']} src={r9['first_min_source']}")
r10 = by_id["SIM-T9-buy"]
check("bar_label_start_explicit_0930",
      close(r10["first_min_price"], 9.68) and r10["valid_flag"] == 1
      and "bar_label=start" in r10["first_min_source"])
p, src = extract_first_min({"definition": "bar_close",
                            "bars": [{"time": "09:30", "close": 9.68}]})
check("bar_label_end_default_rejects_0930_only", p is None,
      "09:30-labeled bar not silently taken as 09:31 end-labeled")
p, src = extract_first_min({"definition": "last_trade",
                            "ticks": [{"time": "09:31:00", "price": 9.99}]})
check("last_trade_at_093100_excluded", p is None, src)
p, src = extract_first_min(None)
check("extract_none_spec", p is None and src == "")
check("close_missing_valid_but_dev_blank",
      r10["valid_flag"] == 1 and r10["dev_close_first_pct"] == ""
      and "close_price missing" in r10["notes"])

# ---- 输入校验 ----
for name, bad in [("bad_side_rejected", dict(BASE, leg_id="X", side="hold",
                                             code="600000")),
                  ("bad_code_rejected", dict(BASE, leg_id="X", side="buy",
                                             code="60000")),
                  ("bad_status_rejected", dict(BASE, leg_id="X", side="buy",
                                               code="600000",
                                               status="whatever"))]:
    try:
        build_leg(bad)
        check(name, False, "no ValueError")
    except ValueError:
        check(name, True)

# ---- CSV写出/追加/防重 ----
with tempfile.TemporaryDirectory() as td:
    path = os.path.join(td, "legs.csv")
    write_csv(rows, path)
    with open(path, newline="", encoding="utf-8") as f:
        rd = list(csv.DictReader(f))
        header_ok = rd and list(rd[0].keys()) == FIELDS
    check("csv_roundtrip_header_and_rows", header_ok and len(rd) == len(rows),
          f"rows={len(rd)}")
    try:
        write_csv(rows[:1], path)
        check("csv_duplicate_leg_id_refused", False, "no ValueError")
    except ValueError:
        check("csv_duplicate_leg_id_refused", True)
    # CLI干跑：JSON进 -> CSV出（本地临时文件）
    snap = os.path.join(td, "snapshot.json")
    out_csv = os.path.join(td, "cli_legs.csv")
    with open(snap, "w", encoding="utf-8") as f:
        json.dump({"legs": legs_in[:2]}, f)
    rc = recorder.main(["--input", snap, "--output", out_csv])
    with open(out_csv, newline="", encoding="utf-8") as f:
        cli_rows = list(csv.DictReader(f))
    check("cli_json_to_csv", rc == 0 and len(cli_rows) == 2
          and cli_rows[0]["leg_id"] == "SIM-T1-buy")

# ---- 汇总（手算：有效5腿滑点 0.5181/0.5/-0.2/0.4145/0.3109）----
s = summarize(rows)
slips = sorted([(9.70-9.65)/9.65*100, 0.5, -0.2,
                (9.69-9.65)/9.65*100, (9.68-9.65)/9.65*100])
print("SUMMARY_JSON " + json.dumps(s, ensure_ascii=False))
check("summarize_counts",
      s["n_legs"] == 10 and s["n_valid"] == 5 and s["n_missing"] == 5
      and s["n_buy_valid"] == 4 and s["n_sell_valid"] == 1
      and close(s["missing_rate"], 0.5),
      f"valid={s['n_valid']}/10 missing_rate={s['missing_rate']}")
check("summarize_median_handcalc", close(s["slippage_median"], slips[2]),
      f"median={s['slippage_median']:.4f} expect={slips[2]:.4f}")
check("summarize_p75_p90_linear_interp",
      close(s["slippage_p75"], slips[3])  # pos=0.75*4=3
      and close(s["slippage_p90"], slips[3] + (slips[4]-slips[3])*0.6),
      f"p75={s['slippage_p75']:.4f} p90={s['slippage_p90']:.4f}")
check("summarize_shares_and_abs_median",
      close(s["share_gt_0.10pct"], 4/5) and close(s["share_gt_0.20pct"], 4/5)
      and close(s["abs_median"], sorted(abs(x) for x in slips)[2]))
check("summarize_no_verdict_no_62_kill_line",
      s["verdict"] == "record_only_no_w4_kill_line_in_1665_unverified")

# ---- 无网络/无工作流：源码AST查import ----
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "recorder.py"), encoding="utf-8").read()
imports = set()
for node in ast.walk(ast.parse(src)):
    if isinstance(node, ast.Import):
        imports.update(a.name.split(".")[0] for a in node.names)
    elif isinstance(node, ast.ImportFrom) and node.module:
        imports.add(node.module.split(".")[0])
banned = {"requests", "urllib", "socket", "http", "akshare", "tushare",
          "mootdx", "subprocess"}
check("recorder_no_network_imports", not (imports & banned),
      f"imports={sorted(imports)}")
check("recorder_no_workflow_or_order_tokens",
      ".github/workflows" not in src and "place_order" not in src)

n_pass = sum(1 for _, ok in CHECKS if ok)
print(f"SUMMARY checks={len(CHECKS)} pass={n_pass} fail={len(CHECKS)-n_pass}")
print("READINESS first_min_extractor=YES(bar_close_end/start+last_trade) "
      "w4_leg_recorder_20fields=YES live_workflow_installed=NO "
      "real_fetch=NO w4_own_kill_line_in_1665=NO_unverified")
print("VERDICT recorder_dry_run_only simulated_snapshot no_verdict no_pass_claim")
sys.exit(0 if n_pass == len(CHECKS) else 1)
