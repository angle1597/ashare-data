#!/usr/bin/env python3
"""2164 B案跨账对账器R1-R4规格定版：可执行规格 + 四腿12行干跑 + 负测试。

原文依据（2026-12-14 PAT拉取，status 200）：
- 2160 B对账器规格R1-R4：R1版本矩阵对齐（shadow48=48-v2150/W4=2145-v1/
  正式·恐慌=probe-v0，任一不符报错）；R2 signal_id跨账唯一（重复报双账名）；
  R3逐腿守恒（当日终类计数62=1/W4=3/正式=1/恐慌=1与账内行数对账）；
  R4总行数守恒（=12）。官方汇总只走对账器入口，禁手写UNION判停。
- 2154 B案：4 schema（48+20+探针5+5）、字段定义78、类型格126、48/2145零改动；
  代价为跨账对账器（signal_id跨腿唯一、填充守恒、版本对齐）+版本矩阵。
- 2160同日12行：月检6/62逐笔1/W4信号3/正式探针1/恐慌探针1；三分母3/1/2。

本项只定版规格并干跑，不改现行账本、不联网、不真抓取、不下单、不算收益。
正式/恐慌仍为probe-v0身份探针，其完整字段规格与判停分母未核实（沿2160/2154）。
"""
import copy

# ---- 规格定版（冻结常量，改动须升版并重跑全部负测试） ----
SPEC_VERSION = "reconciler-2164-v1"
VERSION_MATRIX = {          # R1：账名 -> 期望版本（2160原文）
    "shadow48": "48-v2150",
    "w4": "2145-v1",
    "formal": "probe-v0",
    "panic": "probe-v0",
}
# R3：当日终类计数（2160构造日口径；真实日由上游终类计数供给，缺失即报错不猜）
EXPECTED_TERMINAL = {"62": 1, "w4": 3, "formal": 1, "panic": 1}
EXPECTED_TOTAL = 12         # R4（2160构造日；真实日=各账行数之和的期望值供给）
# 终类计数在各账内的落点：62终类行在shadow48内（row_kind=TRADE_EXIT），
# 其余三腿终类行即本账全部行；月检行不计入终类计数。
TERMINAL_SELECTOR = {
    "62": ("shadow48", lambda r: r.get("row_kind") == "TRADE_EXIT"),
    "w4": ("w4", lambda r: True),
    "formal": ("formal", lambda r: True),
    "panic": ("panic", lambda r: True),
}
ERROR_CODES = ("R1_VERSION_MISMATCH", "R2_DUPLICATE_SIGNAL",
               "R3_LEG_COUNT_MISMATCH", "R4_TOTAL_MISMATCH",
               "R0_MISSING_INPUT", "SUMMARY_REQUIRES_PASS")


def reconcile(ledgers, expected_terminal, expected_total):
    """对账器唯一入口。ledgers: {账名: {"version": str, "rows": [dict]}}。

    返回 {"pass": bool, "token": "PASS"|None, "errors": [(code, detail)],
          "denominators": {...}|None}。
    规则：任一规则失败都响亮报错（不静默修正、不丢行）；多规则可同时报错；
    只有四规则全过才发PASS令牌，官方汇总（判停分母）只在PASS时给出——
    忘跑/跑失败时分母缺席是显性缺口而非静默错数（2160 G2口径）。
    signal_id为None的行（如月检行）不参与R2唯一性，其余非空signal_id
    必须跨四账全局唯一，重复时报错须含双账名（2160原文）。
    expected_terminal/expected_total缺失或账缺失 -> R0报错，不以0冒充。
    """
    errors = []
    if not isinstance(ledgers, dict) or set(ledgers) != set(VERSION_MATRIX):
        return {"pass": False, "token": None,
                "errors": [("R0_MISSING_INPUT",
                            f"ledgers={sorted(ledgers) if isinstance(ledgers, dict) else type(ledgers).__name__} "
                            f"expected={sorted(VERSION_MATRIX)}")],
                "denominators": None}
    if not expected_terminal or expected_total is None:
        return {"pass": False, "token": None,
                "errors": [("R0_MISSING_INPUT", "expected_terminal/expected_total缺失，不猜")],
                "denominators": None}
    # R1 版本矩阵对齐
    for name, want in VERSION_MATRIX.items():
        got = ledgers[name].get("version")
        if got != want:
            errors.append(("R1_VERSION_MISMATCH", f"{name}: got={got} want={want}"))
    # R2 signal_id跨账唯一（重复报双账名）
    seen = {}
    for name in VERSION_MATRIX:
        for row in ledgers[name]["rows"]:
            sid = row.get("signal_id")
            if sid is None:
                continue
            if sid in seen:
                errors.append(("R2_DUPLICATE_SIGNAL",
                               f"signal_id={sid} in {seen[sid]} and {name}"))
            else:
                seen[sid] = name
    # R3 逐腿守恒：终类计数 vs 账内行数
    for leg, want in expected_terminal.items():
        ledger_name, pred = TERMINAL_SELECTOR[leg]
        got = sum(1 for r in ledgers[ledger_name]["rows"] if pred(r))
        if got != want:
            errors.append(("R3_LEG_COUNT_MISMATCH",
                           f"leg={leg} ledger={ledger_name} got={got} want={want}"))
    # R4 总行数守恒
    total = sum(len(ledgers[n]["rows"]) for n in VERSION_MATRIX)
    if total != expected_total:
        errors.append(("R4_TOTAL_MISMATCH", f"total got={total} want={expected_total}"))
    if errors:
        return {"pass": False, "token": None, "errors": errors, "denominators": None}
    # 官方汇总唯一出口：三分母只在此处、只在PASS后给出（禁手写UNION判停）
    shadow = ledgers["shadow48"]["rows"]
    denominators = {
        "month_counted": sum(1 for r in shadow
                             if r.get("row_kind") == "MONTH_CHECK" and r.get("counted")),
        "breaker62_base": sum(1 for r in shadow if r.get("row_kind") == "TRADE_EXIT"),
        "w4_primary_counted": sum(1 for r in ledgers["w4"]["rows"]
                                  if r.get("is_primary_counted")),
    }
    return {"pass": True, "token": "PASS", "errors": [], "denominators": denominators}


def official_summary(result):
    """判停汇总入口：无PASS令牌一律拒绝，不给分母。"""
    if not result.get("pass") or result.get("token") != "PASS":
        raise ValueError("SUMMARY_REQUIRES_PASS: 对账未过，拒绝给出判停分母")
    return result["denominators"]


def build_baseline():
    """2160同日四腿12行构造：月检6（counted=3）/62逐笔1/W4信号3（主判计2）/
    正式探针1/恐慌探针1。signal_id为构造标识，非真实信号。"""
    shadow_rows = (
        [{"row_kind": "MONTH_CHECK", "signal_id": None, "counted": i < 3}
         for i in range(6)]
        + [{"row_kind": "TRADE_EXIT", "leg": "62", "signal_id": "sig-62-1"}]
    )
    return {
        "shadow48": {"version": "48-v2150", "rows": shadow_rows},
        "w4": {"version": "2145-v1", "rows": [
            {"signal_id": f"sig-w4-{i}", "is_primary_counted": i <= 2}
            for i in range(1, 4)]},
        "formal": {"version": "probe-v0",
                   "rows": [{"signal_id": "sig-formal-1", "terminal": True}]},
        "panic": {"version": "probe-v0",
                  "rows": [{"signal_id": "sig-panic-1", "terminal": True}]},
    }


CHECKS = []


def check(name, cond, detail=""):
    CHECKS.append((name, bool(cond)))
    print(f"{'PASS' if cond else 'FAIL'} {name} {detail}".rstrip())


def codes(result):
    return [c for c, _ in result["errors"]]


def main():
    print(f"SPEC {SPEC_VERSION} matrix={VERSION_MATRIX}")
    print(f"EXPECTED terminal={EXPECTED_TERMINAL} total={EXPECTED_TOTAL}")
    base = build_baseline()
    funnel = {n: len(base[n]["rows"]) for n in VERSION_MATRIX}
    print(f"FUNNEL rows_by_ledger={funnel} total={sum(funnel.values())}")

    # 基线干跑
    r = reconcile(base, EXPECTED_TERMINAL, EXPECTED_TOTAL)
    print(f"BASELINE pass={r['pass']} token={r['token']} errors={r['errors']} "
          f"denominators={r['denominators']}")
    check("baseline_12rows_pass", r["pass"] and r["token"] == "PASS")
    check("baseline_denominators_3_1_2",
          r["denominators"] == {"month_counted": 3, "breaker62_base": 1,
                                "w4_primary_counted": 2},
          str(r["denominators"]))
    check("official_summary_via_pass", official_summary(r) == r["denominators"])

    # 负测试：每条规则至少1个负例被捕获
    # R1：W4版本不符
    m = copy.deepcopy(base); m["w4"]["version"] = "2145-v2"
    r1 = reconcile(m, EXPECTED_TERMINAL, EXPECTED_TOTAL)
    print(f"NEG R1 errors={r1['errors']}")
    check("neg_R1_version_mismatch_caught",
          not r1["pass"] and codes(r1) == ["R1_VERSION_MISMATCH"])
    # R1b：正式探针误报v1（规格未定版先升版须被拦）
    m = copy.deepcopy(base); m["formal"]["version"] = "formal-v1"
    r1b = reconcile(m, EXPECTED_TERMINAL, EXPECTED_TOTAL)
    check("neg_R1_probe_premature_v1_caught",
          codes(r1b) == ["R1_VERSION_MISMATCH"], str(r1b["errors"]))
    # R2：signal_id跨账重复（W4与正式同号），报错含双账名
    m = copy.deepcopy(base); m["formal"]["rows"][0]["signal_id"] = "sig-w4-1"
    r2 = reconcile(m, EXPECTED_TERMINAL, EXPECTED_TOTAL)
    print(f"NEG R2 errors={r2['errors']}")
    check("neg_R2_duplicate_signal_caught",
          codes(r2) == ["R2_DUPLICATE_SIGNAL"]
          and "w4" in r2["errors"][0][1] and "formal" in r2["errors"][0][1])
    # R2b：同账内重复同样捕获
    m = copy.deepcopy(base); m["w4"]["rows"][1]["signal_id"] = "sig-w4-1"
    check("neg_R2_within_ledger_duplicate_caught",
          codes(reconcile(m, EXPECTED_TERMINAL, EXPECTED_TOTAL))
          == ["R2_DUPLICATE_SIGNAL"])
    # R3：恐慌行缺失（终类计数1 vs 账内0；同时触发R4，双信号报错）
    m = copy.deepcopy(base); m["panic"]["rows"] = []
    r3 = reconcile(m, EXPECTED_TERMINAL, EXPECTED_TOTAL)
    print(f"NEG R3 errors={r3['errors']}")
    check("neg_R3_panic_missing_caught",
          "R3_LEG_COUNT_MISMATCH" in codes(r3) and "R4_TOTAL_MISMATCH" in codes(r3))
    # R3b：正式多一行（终类计数1 vs 账内2）
    m = copy.deepcopy(base)
    m["formal"]["rows"].append({"signal_id": "sig-formal-2", "terminal": True})
    r3b = reconcile(m, EXPECTED_TERMINAL, EXPECTED_TOTAL)
    check("neg_R3_formal_extra_caught",
          "R3_LEG_COUNT_MISMATCH" in codes(r3b), str(r3b["errors"]))
    # R3c：62逐笔行缺失（月检行顶替不得冒充终类）
    m = copy.deepcopy(base)
    m["shadow48"]["rows"] = [x for x in m["shadow48"]["rows"]
                             if x.get("row_kind") != "TRADE_EXIT"]
    m["shadow48"]["rows"].append({"row_kind": "MONTH_CHECK",
                                  "signal_id": None, "counted": False})
    r3c = reconcile(m, EXPECTED_TERMINAL, EXPECTED_TOTAL)
    check("neg_R3_62_missing_not_masked_by_month_row",
          codes(r3c) == ["R3_LEG_COUNT_MISMATCH"], str(r3c["errors"]))
    # R4：多一月检行，终类计数全对、仅总数破（隔离验证R4独立捕获）
    m = copy.deepcopy(base)
    m["shadow48"]["rows"].append({"row_kind": "MONTH_CHECK",
                                  "signal_id": None, "counted": False})
    r4 = reconcile(m, EXPECTED_TERMINAL, EXPECTED_TOTAL)
    print(f"NEG R4 errors={r4['errors']}")
    check("neg_R4_total_mismatch_isolated_caught",
          codes(r4) == ["R4_TOTAL_MISMATCH"])
    # R0：整账缺失 / 期望计数缺失不以0冒充
    m = copy.deepcopy(base); del m["panic"]
    check("neg_R0_missing_ledger_caught",
          codes(reconcile(m, EXPECTED_TERMINAL, EXPECTED_TOTAL))
          == ["R0_MISSING_INPUT"])
    check("neg_R0_missing_expected_caught",
          codes(reconcile(base, None, None)) == ["R0_MISSING_INPUT"])
    # 汇总门：对账失败时官方汇总拒绝给分母（无PASS令牌=显性缺口）
    try:
        official_summary(r2)
        refused = False
    except ValueError as e:
        refused = "SUMMARY_REQUIRES_PASS" in str(e)
    check("neg_summary_refused_without_pass", refused)
    check("failed_result_has_no_denominators",
          r2["denominators"] is None and r2["token"] is None)
    # 月检行signal_id=None不触发R2误报（基线已含6行None且PASS，显式复核）
    check("month_rows_none_signal_exempt_from_R2",
          sum(1 for x in base["shadow48"]["rows"] if x["signal_id"] is None) == 6
          and reconcile(base, EXPECTED_TERMINAL, EXPECTED_TOTAL)["pass"])

    n_pass = sum(1 for _, ok in CHECKS if ok)
    print(f"SUMMARY checks={len(CHECKS)} pass={n_pass} fail={len(CHECKS) - n_pass}")
    print("NOTE 规格定版干跑：不改现行账本，正式/恐慌probe-v0完整规格未核实，"
          "正式过线0，不报过线")
    return 0 if n_pass == len(CHECKS) else 1


if __name__ == "__main__":
    raise SystemExit(main())
