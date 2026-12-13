#!/usr/bin/env python3
"""1672 纸面滑点记录器骨架（按1665预注册20字段）。

只记录、不判定：本脚本校验逐腿记录、计算1665预先固定的滑点公式、
汇总中位/p75/p90/缺失率并报告是否达到判定门槛；不输出降级/通过结论。
默认运行 = MOCK dry-run（临时文件，跑完即删，不写任何真实记录文件）。

用法:
  python3 run.py                      # MOCK dry-run + 校验checks
  python3 run.py template <csv路径>   # 生成只有表头的CSV模板
  python3 run.py append <csv路径> <json路径>  # 校验后append一笔（json为单条记录dict）
  python3 run.py summary <csv路径>    # 汇总（只报状态，不判定）
"""
import csv
import json
import math
import os
import statistics
import sys
import tempfile

# 1665字段表，顺序固定，共20字段
FIELDS = [
    "trade_id", "leg_id", "strategy_id", "signal_date", "leg_date",
    "side", "code", "signal_price", "auction_price", "auction_source",
    "first_min_price", "first_min_source", "close_price", "price_source",
    "dev_auction_signal_pct", "dev_close_first_pct", "slippage_pct",
    "valid_flag", "missing_reason", "notes",
]
PRICE_FIELDS = ["signal_price", "auction_price", "first_min_price", "close_price"]
DERIVED_FIELDS = ["dev_auction_signal_pct", "dev_close_first_pct", "slippage_pct"]
REQUIRED_NONEMPTY = ["trade_id", "leg_id", "strategy_id", "signal_date",
                     "leg_date", "side", "code", "valid_flag", "missing_reason"]
MISSING_REASONS = {"none", "missing_auction", "missing_first_min", "sealed_limit",
                   "suspended", "anomaly_price", "not_executed"}
# 1665判定门槛（只用于报告状态，本脚本不据此判定降级与否）
MIN_VALID, MIN_BUY, MIN_SELL, MAX_MISSING_RATE = 30, 10, 10, 0.30


def _num(v):
    """空->None；否则转float，失败抛ValueError。"""
    if v is None or (isinstance(v, str) and v.strip() == ""):
        return None
    return float(v)


def compute_derived(rec):
    """按1665公式计算派生字段（%）；缺价时对应项为None。"""
    sig, auc = _num(rec.get("signal_price")), _num(rec.get("auction_price"))
    fst, cls = _num(rec.get("first_min_price")), _num(rec.get("close_price"))
    out = {}
    out["dev_auction_signal_pct"] = (auc / sig - 1) * 100 if sig and auc else None
    out["dev_close_first_pct"] = (cls / fst - 1) * 100 if fst and cls else None
    if auc and fst:
        if rec["side"] == "buy":
            out["slippage_pct"] = (fst - auc) / auc * 100
        else:  # sell 反号
            out["slippage_pct"] = (auc - fst) / auc * 100
    else:
        out["slippage_pct"] = None
    return out


def validate_record(rec):
    """校验一条记录，返回补齐派生字段后的新dict；不合法抛ValueError并说明原因。"""
    rec = dict(rec)
    unknown = set(rec) - set(FIELDS)
    if unknown:
        raise ValueError(f"未知字段: {sorted(unknown)}")
    for f in REQUIRED_NONEMPTY:
        if rec.get(f) is None or (isinstance(rec.get(f), str) and rec[f].strip() == ""):
            raise ValueError(f"必填字段为空: {f}")
    if rec["side"] not in ("buy", "sell"):
        raise ValueError(f"side不合法: {rec['side']!r}（须buy/sell）")
    code = str(rec["code"])
    if not (len(code) == 6 and code.isdigit()):
        raise ValueError(f"code须6位数字: {code!r}")
    for f in ("signal_date", "leg_date"):
        d = str(rec[f])
        if len(d) != 10 or d[4] != "-" or d[7] != "-":
            raise ValueError(f"{f}须YYYY-MM-DD: {d!r}")
    if str(rec["valid_flag"]) not in ("0", "1"):
        raise ValueError(f"valid_flag须0/1: {rec['valid_flag']!r}")
    rec["valid_flag"] = int(rec["valid_flag"])
    if rec["missing_reason"] not in MISSING_REASONS:
        raise ValueError(f"missing_reason不在1665枚举内: {rec['missing_reason']!r}")
    prices = {}
    for f in PRICE_FIELDS:
        prices[f] = _num(rec.get(f))  # 非数字在此抛错
        if prices[f] is not None and prices[f] <= 0:
            raise ValueError(f"{f}须为正: {prices[f]}")
    # 缺价与valid_flag/missing_reason一致性（1665缺失处理）
    if prices["auction_price"] is None or prices["first_min_price"] is None:
        if rec["valid_flag"] == 1:
            raise ValueError("auction_price/first_min_price缺失时valid_flag必须为0")
        if rec["missing_reason"] == "none":
            raise ValueError("缺价腿missing_reason必填（不得为none）")
    if rec["valid_flag"] == 1 and rec["missing_reason"] != "none":
        raise ValueError("valid_flag=1时missing_reason须为none")
    # 派生字段：计算填充；若调用方已填且不一致则拒绝（防手算错位）
    derived = compute_derived(rec)
    for f in DERIVED_FIELDS:
        given = _num(rec.get(f))
        if given is not None and (derived[f] is None or abs(given - derived[f]) > 1e-9):
            raise ValueError(f"{f}与1665公式计算值不一致: 给定{given} 计算{derived[f]}")
        rec[f] = derived[f]
    # 其余字段补空串，保证20字段齐全
    for f in FIELDS:
        if rec.get(f) is None:
            rec[f] = ""
    return rec


def write_template(path):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        csv.DictWriter(fh, fieldnames=FIELDS).writeheader()


def read_records(path):
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames != FIELDS:
            raise ValueError(f"表头与1665的20字段不一致: {reader.fieldnames}")
        return [validate_record(r) for r in reader]


def append_record(path, rec):
    """校验后append一笔；文件不存在则先写表头；leg_id重复拒绝。"""
    rec = validate_record(rec)
    if os.path.exists(path) and os.path.getsize(path) > 0:
        existing = read_records(path)
        if any(r["leg_id"] == rec["leg_id"] for r in existing):
            raise ValueError(f"leg_id重复，拒绝append: {rec['leg_id']}")
        mode = "a"
    else:
        mode = "w"
    with open(path, mode, newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        if mode == "w":
            w.writeheader()
        w.writerow({f: rec[f] for f in FIELDS})
    return rec


def _percentile(sorted_vals, q):
    """线性插值分位数（numpy默认法，1665预先固定）。"""
    if not sorted_vals:
        return None
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    pos = q * (len(sorted_vals) - 1)
    lo, hi = math.floor(pos), math.ceil(pos)
    if lo == hi:
        return sorted_vals[int(pos)]
    return sorted_vals[lo] * (hi - pos) + sorted_vals[hi] * (pos - lo)


def threshold_status(n_valid, n_buy, n_sell, missing_rate):
    """只报状态，不判定降级与否（判定按1665在门槛满足后另行做）。"""
    if n_valid >= MIN_VALID and n_buy >= MIN_BUY and n_sell >= MIN_SELL \
            and missing_rate <= MAX_MISSING_RATE:
        return "达到判定门槛（有效腿>=30且买卖各>=10且缺失率<=30%），待按1665判定；本脚本不判定"
    return "未达门槛只记录（不判定）"


def summarize(records, strategy_id="62"):
    """汇总主判层（默认strategy_id=62；W4等分层不并入）。只输出状态不判定。"""
    main = [r for r in records if str(r["strategy_id"]) == str(strategy_id)]
    valid = [r for r in main if r["valid_flag"] == 1]
    slips = sorted(r["slippage_pct"] for r in valid)
    buy = [r["slippage_pct"] for r in valid if r["side"] == "buy"]
    sell = [r["slippage_pct"] for r in valid if r["side"] == "sell"]
    n_attempt = len(main)
    missing_rate = (n_attempt - len(valid)) / n_attempt if n_attempt else 0.0
    return {
        "strategy_id": str(strategy_id),
        "attempt_legs": n_attempt,
        "valid_legs": len(valid),
        "buy_legs": len(buy),
        "sell_legs": len(sell),
        "missing_legs": n_attempt - len(valid),
        "missing_rate": missing_rate,
        "slippage_median_pct": statistics.median(slips) if slips else None,
        "slippage_p75_pct": _percentile(slips, 0.75),
        "slippage_p90_pct": _percentile(slips, 0.90),
        "slippage_mean_pct": statistics.fmean(slips) if slips else None,
        "buy_median_pct": statistics.median(buy) if buy else None,
        "sell_median_pct": statistics.median(sell) if sell else None,
        "abs_median_pct": statistics.median([abs(x) for x in slips]) if slips else None,
        "gt_0.10_share": (sum(x > 0.10 for x in slips) / len(slips)) if slips else None,
        "gt_0.20_share": (sum(x > 0.20 for x in slips) / len(slips)) if slips else None,
        "status": threshold_status(len(valid), len(buy), len(sell), missing_rate),
    }


# ---------------- MOCK dry-run（明确标MOCK，临时文件，用后删除） ----------------
MOCK_RECORDS = [
    {  # MOCK买腿：竞价10.00 -> 首分钟10.02，滑点=(10.02-10.00)/10.00=+0.2000%
        "trade_id": "MOCK001", "leg_id": "MOCK001-buy", "strategy_id": "62",
        "signal_date": "2026-12-11", "leg_date": "2026-12-14", "side": "buy",
        "code": "000000", "signal_price": 9.90, "auction_price": 10.00,
        "auction_source": "MOCK", "first_min_price": 10.02,
        "first_min_source": "MOCK bar_close", "close_price": 10.10,
        "price_source": "MOCK", "valid_flag": 1, "missing_reason": "none",
        "notes": "MOCK dry-run，非真实记录",
    },
    {  # MOCK卖腿：竞价10.00 -> 首分钟9.99，滑点=(10.00-9.99)/10.00=+0.1000%
        "trade_id": "MOCK001", "leg_id": "MOCK001-sell", "strategy_id": "62",
        "signal_date": "2026-12-23", "leg_date": "2026-12-24", "side": "sell",
        "code": "000000", "signal_price": 10.05, "auction_price": 10.00,
        "auction_source": "MOCK", "first_min_price": 9.99,
        "first_min_source": "MOCK bar_close", "close_price": 9.95,
        "price_source": "MOCK", "valid_flag": 1, "missing_reason": "none",
        "notes": "MOCK dry-run，非真实记录",
    },
]


def _expect_error(fn):
    try:
        fn()
    except ValueError:
        return True
    return False


def dry_run():
    checks = []

    def check(name, ok):
        checks.append((name, bool(ok)))
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}")

    print("== 1672 纸面滑点记录器骨架 MOCK dry-run（只记录不判定）==")
    print(f"字段数={len(FIELDS)} 表头={','.join(FIELDS)}")
    check("1665字段恰20个且无重复", len(FIELDS) == 20 and len(set(FIELDS)) == 20)

    with tempfile.TemporaryDirectory(prefix="mock1672_") as td:
        path = os.path.join(td, "MOCK_slippage.csv")  # 临时文件，绝非真实记录
        write_template(path)
        with open(path, encoding="utf-8") as fh:
            header = fh.read().strip()
        check("CSV模板表头=20字段", header == ",".join(FIELDS))

        appended = [append_record(path, r) for r in MOCK_RECORDS]
        for r in appended:
            print(f"  MOCK append {r['leg_id']} side={r['side']} "
                  f"dev_auction_signal={r['dev_auction_signal_pct']:.4f}% "
                  f"dev_close_first={r['dev_close_first_pct']:.4f}% "
                  f"slippage={r['slippage_pct']:.4f}% valid={r['valid_flag']}")
        check("MOCK买腿滑点=(10.02-10.00)/10.00=+0.2000%",
              abs(appended[0]["slippage_pct"] - 0.2) < 1e-9)
        check("MOCK卖腿滑点=(10.00-9.99)/10.00=+0.1000%（反号）",
              abs(appended[1]["slippage_pct"] - 0.1) < 1e-9)
        check("竞价偏差只记录=(10.00/9.90-1)=+1.0101%",
              abs(appended[0]["dev_auction_signal_pct"] - (10.00 / 9.90 - 1) * 100) < 1e-9)
        check("收盘偏差只记录=(10.10/10.02-1)=+0.7984%",
              abs(appended[0]["dev_close_first_pct"] - (10.10 / 10.02 - 1) * 100) < 1e-9)

        back = read_records(path)
        check("CSV回读2笔且leg_id/滑点不变",
              len(back) == 2 and back[0]["leg_id"] == "MOCK001-buy"
              and abs(back[1]["slippage_pct"] - 0.1) < 1e-9)
        check("重复leg_id拒绝append",
              _expect_error(lambda: append_record(path, MOCK_RECORDS[0])))

        s = summarize(back)
        print(f"  MOCK汇总: {json.dumps(s, ensure_ascii=False)}")
        check("MOCK汇总中位=(0.2+0.1)/2=0.1500%",
              abs(s["slippage_median_pct"] - 0.15) < 1e-9)
        check("MOCK汇总p75=0.1750%/p90=0.1900%（线性插值）",
              abs(s["slippage_p75_pct"] - 0.175) < 1e-9
              and abs(s["slippage_p90_pct"] - 0.19) < 1e-9)
        check("MOCK缺失率=0、买卖各1腿",
              s["missing_rate"] == 0 and s["buy_legs"] == 1 and s["sell_legs"] == 1)
        check("未满30腿状态=未达门槛只记录（不判定）",
              s["status"].startswith("未达门槛只记录"))
    check("MOCK临时文件已随TemporaryDirectory删除", not os.path.exists(path))

    # 校验函数负例（内存构造，不落盘）
    base = dict(MOCK_RECORDS[0])
    check("有利偏差记负值（买10.00->9.98=-0.2000%）",
          abs(validate_record({**base, "first_min_price": 9.98})["slippage_pct"] + 0.2) < 1e-9)
    check("side不合法拒绝", _expect_error(lambda: validate_record({**base, "side": "hold"})))
    check("价格<=0拒绝", _expect_error(lambda: validate_record({**base, "auction_price": 0})))
    check("code非6位拒绝", _expect_error(lambda: validate_record({**base, "code": "123"})))
    check("未知字段拒绝", _expect_error(lambda: validate_record({**base, "extra": 1})))
    check("手填滑点与公式不一致拒绝",
          _expect_error(lambda: validate_record({**base, "slippage_pct": 9.9})))
    missing = {**base, "leg_id": "MOCK002-buy", "auction_price": "",
               "valid_flag": 0, "missing_reason": "missing_auction"}
    mv = validate_record(missing)
    check("缺竞价价+valid0+missing_auction接受且滑点为空",
          mv["valid_flag"] == 0 and mv["slippage_pct"] == "")
    check("缺竞价价却valid1拒绝",
          _expect_error(lambda: validate_record({**missing, "valid_flag": 1,
                                                 "missing_reason": "none"})))
    check("门槛状态函数: 30腿/买卖各>=10/缺失率<=30%->达到门槛待判定",
          threshold_status(30, 15, 15, 0.30).startswith("达到判定门槛"))
    check("门槛状态函数: 缺失率>30%->未达门槛只记录",
          threshold_status(30, 15, 15, 0.31).startswith("未达门槛只记录"))
    check("门槛状态函数: 买腿<10->未达门槛只记录",
          threshold_status(30, 9, 21, 0.0).startswith("未达门槛只记录"))

    n_pass = sum(ok for _, ok in checks)
    print(f"checks: {n_pass}/{len(checks)} PASS")
    print("结论: 骨架dry-run完成，只记录不判定；MOCK数据未写入任何真实记录文件。")
    return 0 if n_pass == len(checks) else 1


def main(argv):
    if not argv:
        return dry_run()
    cmd = argv[0]
    if cmd == "template" and len(argv) == 2:
        write_template(argv[1])
        print(f"模板已生成: {argv[1]}（20字段表头）")
        return 0
    if cmd == "append" and len(argv) == 3:
        with open(argv[2], encoding="utf-8") as fh:
            rec = json.load(fh)
        out = append_record(argv[1], rec)
        print(f"已append {out['leg_id']} slippage_pct={out['slippage_pct']}")
        return 0
    if cmd == "summary" and len(argv) == 2:
        print(json.dumps(summarize(read_records(argv[1])), ensure_ascii=False, indent=2))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
