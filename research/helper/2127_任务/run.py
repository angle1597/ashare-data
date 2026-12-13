#!/usr/bin/env python3
"""2127 干跑验收：实际执行 recorder_patched.py 的 HF 口径硬闸。

构造数（引用2122样本值作形状：竞价1999.98/09:30竞价bar收1999.98/
09:31首分钟收1988.00），非真实抓取、不联网、不装工作流。
期望值手算写死；任一 check 失败 exit 1。
"""
import json
import os
import subprocess
import sys
import tempfile
import warnings

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import recorder_patched as rp

CHECKS = []


def check(name, ok, detail=""):
    CHECKS.append((name, bool(ok)))
    print(f"{'PASS' if ok else 'FAIL'} {name} {detail}".rstrip())


def raises(fn):
    try:
        fn()
    except ValueError as e:
        return str(e)
    return None


# HF形状bars：09:30竞价bar + 09:31首根连续bar（2122样本值，构造干跑）
HF_BARS = [{"time": "09:30", "close": 1999.98},
           {"time": "09:31", "close": 1988.00},
           {"time": "09:32", "close": 1985.00}]


def spec(**kw):
    d = {"definition": "bar_close", "source": "hf_1min", "bars": HF_BARS}
    d.update(kw)
    return d


def leg(**kw):
    d = {"trade_id": "T1", "leg_id": "L1", "strategy_id": "W4",
         "signal_date": "2026-12-11", "leg_date": "2026-12-14",
         "side": "buy", "code": "600519", "signal_price": 2000.0,
         "auction_price": 1999.98, "auction_source": "hf_1min 09:30 bar",
         "close_price": 1950.0, "price_source": "constructed",
         "first_min": spec()}
    d.update(kw)
    return d


# 1 默认end：不声明bar_label取09:31，不误取09:30竞价bar
p, s = rp.extract_first_min(spec())
check("default_end_picks_0931", p == 1988.00 and "bar_label=end" in s, f"p={p}")
# 2 显式end同果
p2, _ = rp.extract_first_min(spec(bar_label="end"))
check("explicit_end_picks_0931", p2 == 1988.00, f"p={p2}")
# 3 HF+start硬拒绝（报错含forbidden，非missing）
err = raises(lambda: rp.extract_first_min(spec(bar_label="start")))
check("hf_start_refused", err and "forbidden" in err, str(err)[:80])
# 4 HF别名全拒：vessel888 / 全名 / 腿级source
for alias in ("vessel888", "china-a-share-1min-ohlcv", "HF"):
    e = raises(lambda a=alias: rp.extract_first_min(
        spec(bar_label="start", source=a)))
    check(f"hf_alias_{alias}_start_refused", e and "forbidden" in e)
e = raises(lambda: rp.build_leg(leg(
    data_source="hf_1min",
    first_min={"definition": "bar_close", "bar_label": "start",
               "bars": HF_BARS})))
check("leg_level_hf_source_start_refused", e and "forbidden" in e)
# 5 HF+start即使声明verified仍拒（证据优先于声明）
e = raises(lambda: rp.extract_first_min(
    spec(bar_label="start", bar_label_verified=True)))
check("hf_start_verified_still_refused", e and "forbidden" in e)
# 6 非HF start无核实声明拒；有verified才取09:30
e = raises(lambda: rp.extract_first_min(
    spec(bar_label="start", source="sina")))
check("nonhf_start_unverified_refused", e and "verified" in e)
p3, s3 = rp.extract_first_min(spec(
    bar_label="start", source="sina", bar_label_verified=True))
check("nonhf_start_verified_picks_0930", p3 == 1999.98, f"p={p3}")
# 7 未知源start拒；未知源默认end允许+警告+留痕
e = raises(lambda: rp.extract_first_min(
    {"definition": "bar_close", "bar_label": "start", "bars": HF_BARS}))
check("unknown_source_start_refused", e is not None)
with warnings.catch_warnings(record=True) as w:
    warnings.simplefilter("always")
    p4, s4 = rp.extract_first_min(
        {"definition": "bar_close", "bars": HF_BARS})
check("unknown_source_end_warns_and_traces",
      p4 == 1988.00 and len(w) == 1
      and "source_label_unverified" in s4, f"p={p4} warn={len(w)}")
# 8 坏bar_label抛错（不再伪装missing）
e = raises(lambda: rp.extract_first_min(spec(bar_label="middle")))
check("bad_bar_label_raises", e and "bad bar_label" in e)
# 9 HF end无09:31 bar -> missing说明，不拿09:30冒充
p5, s5 = rp.extract_first_min(spec(bars=HF_BARS[:1]))
check("hf_end_missing_0931_not_auction_bar",
      p5 is None and "not_found" in s5, s5)
# 10 build_leg全链：20字段、滑点手算 (1988-1999.98)/1999.98*100
row = rp.build_leg(leg())
exp_slip = (1988.00 - 1999.98) / 1999.98 * 100
check("build_leg_20fields", list(row.keys()) == rp.FIELDS
      and len(row) == 20)
check("build_leg_slippage_handcalc",
      abs(float(row["slippage_pct"]) - exp_slip) < 1e-12
      and row["valid_flag"] == 1, f"slip={row['slippage_pct']}")
check("build_leg_first_min_not_auction",
      float(row["first_min_price"]) == 1988.00
      and abs(exp_slip) > 0.5, "start误取时滑点≈0，本闸防之")
# 11 直给价格绕闸拒绝
e = raises(lambda: rp.build_leg(leg(
    first_min=None, first_min_price=1999.98,
    first_min_source="hf_1min bar_close bar_label=start")))
check("direct_price_hf_start_bypass_refused", e is not None)
# 12 last_trade定义不变（09:31:00整不取）
p6, _ = rp.extract_first_min({"definition": "last_trade", "ticks": [
    {"time": "09:30:59", "price": 1988.5},
    {"time": "09:31:00", "price": 1900.0}]})
check("last_trade_unchanged", p6 == 1988.5, f"p={p6}")
# 13 summarize只记录不判定（沿2115）
summ = rp.summarize([row])
check("summarize_no_verdict",
      summ["verdict"] == "record_only_no_w4_kill_line_in_1665_unverified")
# 14 无网络import
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "recorder_patched.py"), encoding="utf-8").read()
check("no_network_imports", not any(
    m in src for m in ("import requests", "import urllib",
                       "import socket", "import http")))
# 15 CLI：HF+start exit2且零落盘；默认end exit0落盘1腿
with tempfile.TemporaryDirectory() as td:
    bad = os.path.join(td, "bad.json")
    out = os.path.join(td, "legs.csv")
    json.dump({"legs": [leg(first_min=spec(bar_label="start"))]},
              open(bad, "w"))
    r = subprocess.run([sys.executable, rp.__file__, "--input", bad,
                        "--output", out], capture_output=True, text=True)
    check("cli_hf_start_exit2_no_file",
          r.returncode == 2 and "REFUSED" in r.stderr
          and not os.path.exists(out), f"rc={r.returncode}")
    good = os.path.join(td, "good.json")
    json.dump({"legs": [leg()]}, open(good, "w"))
    r = subprocess.run([sys.executable, rp.__file__, "--input", good,
                        "--output", out], capture_output=True, text=True)
    lines = open(out, encoding="utf-8").read().strip().splitlines()
    check("cli_default_end_ok", r.returncode == 0 and len(lines) == 2
          and "1988.0" in lines[1], f"rc={r.returncode}")

n, ok = len(CHECKS), sum(1 for _, v in CHECKS if v)
print(f"SUMMARY checks={n} pass={ok} fail={n - ok}")
print("VERDICT recorder_patched_default_end hf_start_hard_refused "
      "nonhf_start_requires_verified unknown_end_warns "
      "live_reachability_unverified no_fetch no_workflow")
sys.exit(0 if ok == n else 1)
