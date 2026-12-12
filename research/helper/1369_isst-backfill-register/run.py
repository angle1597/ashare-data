#!/usr/bin/env python3
"""1369 isST补数登记表生成 + correction触发校验（1364流程落地）。

只登记不改规则；纸面only。21只名单与最近isST(2026-12-08)取自1359 report.md
逐只登记表；处置流程取自1364 report.md。不联网、不补数：补数值/来源/时间
留空待填，初始 correction触发=待定、处置=不提前剔除保持标记。
合成3例仅校验触发逻辑，不是真实补数结果。
"""
import csv
import os
import sys

# (代码, 候选层, 最近isST@2026-12-08) —— 1359逐只登记表原样
CANDIDATES = [
    ("sz001234", "eps", 0),
    ("sh600127", "W4", 0),
    ("sh600149", "W4", 0),
    ("sh600396", "W4", 0),
    ("sh600682", "W4", 0),
    ("sh600706", "W4", 0),
    ("sh600719", "W4", 0),
    ("sh601086", "W4", 0),
    ("sh603696", "W4", 0),
    ("sh603755", "W4", 0),
    ("sh603991", "W4", 0),
    ("sh605011", "W4", 0),
    ("sz000759", "W4", 0),
    ("sz001219", "W4", 0),
    ("sz001230", "W4", 0),
    ("sz002162", "W4", 0),
    ("sz002432", "W4", 0),
    ("sz002623", "W4", 0),
    ("sz003039", "W4", 0),
    ("sh600818", "W4", 1),
    ("sh603825", "W4", 1),
]

FIELDS = ["代码", "候选层", "最近isST", "补数值", "补数来源", "补数时间",
          "correction触发", "处置"]


def evaluate(backfill):
    """1364流程: 补数值 -> (correction触发, 处置)。只登记不改规则。"""
    if backfill is None or str(backfill).strip() == "":
        return ("待定", "未补数:保持标记,占位日不计数,不提前剔除")
    v = str(backfill).strip()
    if v == "1":
        return ("是", "证实ST:台账追加correction行(不改原行),候选计数修正,"
                      "已成事件则从事件层主计数剔除并顺延补满,判别线不变")
    if v == "0":
        return ("否", "证实非ST:清除嫌疑标记,计数不变")
    raise ValueError(f"补数值只许0/1/空,收到:{backfill!r}")


def build_register():
    rows = []
    for code, layer, last in CANDIDATES:
        trig, disp = evaluate("")  # 初始未补数
        rows.append({
            "代码": code,
            "候选层": layer,
            "最近isST": f"{last}@2026-12-08",
            "补数值": "",
            "补数来源": "",
            "补数时间": "",
            "correction触发": trig,
            "处置": disp,
        })
    return rows


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    out_csv = os.path.join(here, "register.csv")
    rows = build_register()
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)

    # ---- 登记表自校验(漏斗打印) ----
    n = len(rows)
    n_eps = sum(r["候选层"] == "eps" for r in rows)
    n_w4 = sum(r["候选层"] == "W4" for r in rows)
    n_last1 = sum(r["最近isST"].startswith("1@") for r in rows)
    n_last0 = sum(r["最近isST"].startswith("0@") for r in rows)
    n_pending = sum(r["correction触发"] == "待定" for r in rows)
    n_blank = sum(r["补数值"] == "" and r["补数来源"] == ""
                  and r["补数时间"] == "" for r in rows)
    codes = [r["代码"] for r in rows]
    print("REGISTER1369 funnel: candidates21 -> rows=%d eps=%d W4=%d "
          "last_isST_1=%d last_isST_0=%d pending=%d blank_backfill=%d "
          "unique_codes=%d" % (n, n_eps, n_w4, n_last1, n_last0,
                               n_pending, n_blank, len(set(codes))))
    assert (n, n_eps, n_w4, n_last1, n_last0) == (21, 1, 20, 2, 19), "与1359不符"
    assert n_pending == 21 and n_blank == 21, "初始须全待定/全空,不得预填补数"
    assert len(set(codes)) == 21, "代码重复"
    suspects = [r["代码"] for r in rows if r["最近isST"].startswith("1@")]
    print("REGISTER1369 suspects_last_isST_1=%s eps=%s" % (
        ",".join(suspects),
        ",".join(r["代码"] for r in rows if r["候选层"] == "eps")))

    # ---- correction触发逻辑校验: 合成3例(非真实补数) ----
    cases = [
        ("合成例A_证实ST", "1", "是"),
        ("合成例B_证实非ST", "0", "否"),
        ("合成例C_未补数", "", "待定"),
    ]
    passed = 0
    for name, val, expect in cases:
        trig, disp = evaluate(val)
        ok = trig == expect
        passed += ok
        print("CASE1369 %s backfill=%r trigger=%s expect=%s ok=%s disp=%s"
              % (name, val, trig, expect, ok, disp))
        assert ok, name
    # 非法补数值必须拒绝,不得静默归类
    try:
        evaluate("2")
        raise AssertionError("非法补数值2未被拒绝")
    except ValueError:
        print("CASE1369 合成例D_非法值2 trigger=拒绝 ok=True")
        passed += 1
    print("CASE1369 checks=%d/4" % passed)

    # ---- 计数影响情景(1364: 证实0/1/2只 -> W4候选20/19/18) ----
    for confirmed in (0, 1, 2):
        print("SCENARIO1369 confirmed_ST=%d W4_candidates=%d" % (
            confirmed, n_w4 - confirmed))
    print("NOTE1369 登记表非回测:0新参数/0搜索/0成交,补数值全空待填,"
          "真实isST(2026-12-09..11)未核实,不提前剔除任何候选")
    print("WROTE register.csv rows=%d fields=%s" % (n, "/".join(FIELDS)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
