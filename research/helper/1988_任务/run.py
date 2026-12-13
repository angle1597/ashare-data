#!/usr/bin/env python3
"""1988: 1983翻转率附表嵌入1973七门报告 —— 结构校验与缺表拦截演练。

只设计不改判定:
- 七门 AND (G0-G6) 判定只由各门 pass/fail 决定;
- 贴门槛 (任一门 |边距| <= 0.005) 时报告必须附单样本翻转率固定附表,
  缺表/错位/缺字段/半填/篡改(算术不一致等)一律拦截 (报告不合格);
- 非贴门槛可无表;
- 附表只报告口径, 附表有无/内容不改变七门判定结论。
附表固定位置: 七门判定表之后、结论句之前。
附表固定字段: 门/边距/扰动类型/翻转数/总数/翻转率/连锁门。
示例 (1978): 边距全零, 24 扰动 21 翻转, 翻转率 21/24 = 0.8750。
"""
import copy

NEAR = 0.005
GATES = [f"G{i}" for i in range(7)]  # 1973 七门 G0-G6
APPENDIX_FIELDS = ["门", "边距", "扰动类型", "翻转数", "总数", "翻转率", "连锁门"]
# 报告固定段落顺序 (附表槽位在七门判定表与结论句之间)
SECTION_ORDER = ["P2固定表", "七门判定表", "翻转率附表", "结论句"]


def verdict(gates):
    """七门 AND 判定: 只看各门 pass, 与附表无关。"""
    return all(gates[g]["pass"] for g in GATES)


def is_near_threshold(gates):
    return any(abs(gates[g]["边距"]) <= NEAR for g in GATES)


def validate_report(report):
    """校验一份合并报告结构。返回 (ok, reasons)。拦截 = ok False。

    report = {
      "gates": {G0..G6: {"pass": bool, "边距": float}},
      "sections": [段落名, ...],          # 实际出现顺序
      "appendix": [ {字段: 值, ...}, ... ] or None,
      "结论": bool,                        # 报告声称的判定
    }
    """
    reasons = []
    gates = report["gates"]
    sections = report["sections"]
    appendix = report.get("appendix")

    # 0) 七门齐全
    if sorted(gates) != GATES:
        reasons.append(f"七门不齐: {sorted(gates)}")

    # 1) 判定不因附表改变: 报告结论必须等于七门 AND 本身
    if report["结论"] != verdict(gates):
        reasons.append("结论与七门AND不一致(附表不得改判定)")

    near = is_near_threshold(gates)

    # 2) 贴门槛缺表拦截 / 非贴门槛可无表
    if near and not appendix:
        reasons.append("贴门槛(任一门|边距|<=0.005)缺翻转率附表")
        return False, reasons
    if not appendix:
        # 非贴门槛无表: 只要段落里也没有附表槽位残留即放行
        if "翻转率附表" in sections:
            reasons.append("段落含附表但附表为空(半填)")
        return (not reasons), reasons

    # 3) 附表位置: 七门判定表后、结论句前 (且只出现一次)
    for name in ("七门判定表", "翻转率附表", "结论句"):
        if sections.count(name) != 1:
            reasons.append(f"段落{name}出现{sections.count(name)}次(须恰1次)")
    if not reasons:
        i_gate = sections.index("七门判定表")
        i_app = sections.index("翻转率附表")
        i_conc = sections.index("结论句")
        if not (i_gate < i_app < i_conc):
            reasons.append(
                f"附表位置错误: 七门判定表@{i_gate} 附表@{i_app} 结论句@{i_conc},"
                "须七门判定表后、结论句前")

    # 4) 附表字段完整 / 半填 / 篡改
    for row in appendix:
        for f in APPENDIX_FIELDS:
            if f not in row:
                reasons.append(f"附表缺字段:{f}")
            elif row[f] is None or (isinstance(row[f], str) and not row[f].strip()):
                reasons.append(f"附表半填:{f}为空")
        if reasons:
            continue
        gate = row["门"]
        if gate not in GATES:
            reasons.append(f"附表门名非法:{gate}")
            continue
        # 边距须与七门判定表一致 (防篡改/抄错)
        if abs(row["边距"] - gates[gate]["边距"]) > 1e-9:
            reasons.append(f"附表边距与判定表不一致:{gate} {row['边距']}!={gates[gate]['边距']}")
        # 翻转数/总数合法 + 翻转率算术一致
        flips, total, rate = row["翻转数"], row["总数"], row["翻转率"]
        if not (isinstance(flips, int) and isinstance(total, int) and total > 0
                and 0 <= flips <= total):
            reasons.append(f"翻转数/总数非法:{flips}/{total}")
        elif abs(rate - flips / total) > 5e-5:  # 允许四位小数舍入
            reasons.append(f"翻转率算术不一致:{flips}/{total}={flips/total:.4f}!={rate}")
        # 连锁门须为合法门名集合 (可为空集, 不可缺字段/乱填)
        chain = row["连锁门"]
        if not isinstance(chain, (list, tuple)) or any(c not in GATES for c in chain):
            reasons.append(f"连锁门非法:{chain}")

    # 5) 贴门槛的门必须在附表中有行 (只附无关门 = 变相缺表)
    if near:
        covered = {r.get("门") for r in appendix}
        for g in GATES:
            if abs(gates[g]["边距"]) <= NEAR and g not in covered:
                reasons.append(f"贴门槛门{g}在附表中无行")

    return (not reasons), reasons


# ---------- 演练夹具 ----------
def gates_1978_example():
    """1978示例: 边距全零 (七门全贴门槛), 判定取全过以演练过门报告附表。"""
    return {g: {"pass": True, "边距": 0.0} for g in GATES}


def appendix_1978_example():
    """1978示例附表行: 24扰动21翻转=0.8750。扰动类型/连锁门为演练占位标注。"""
    return [{"门": g, "边距": 0.0, "扰动类型": "单样本扰动(1978示例)",
             "翻转数": 21, "总数": 24, "翻转率": 0.8750,
             "连锁门": [x for x in GATES if x != g]} for g in GATES]


def make_report(gates, sections, appendix):
    return {"gates": gates, "sections": sections,
            "appendix": appendix, "结论": verdict(gates)}


def main():
    checks = []

    def check(name, cond, detail=""):
        checks.append((name, bool(cond), detail))
        print(f"[{'PASS' if cond else 'FAIL'}] {name}" + (f" -- {detail}" if detail else ""))

    g_near = gates_1978_example()                       # 边距全零, 贴门槛
    app = appendix_1978_example()
    ok_sections = ["P2固定表", "七门判定表", "翻转率附表", "结论句"]

    # 1 贴门槛+附表位置正确+字段完整 -> 放行
    ok, why = validate_report(make_report(g_near, ok_sections, app))
    check("贴门槛有表且位置/字段正确放行", ok, ";".join(why))

    # 2 贴门槛缺表 -> 拦截
    ok, why = validate_report(make_report(g_near, ["P2固定表", "七门判定表", "结论句"], None))
    check("贴门槛缺表拦截", not ok and any("缺翻转率附表" in w for w in why), ";".join(why))

    # 3 附表在七门判定表之前 -> 拦截
    ok, why = validate_report(make_report(
        g_near, ["P2固定表", "翻转率附表", "七门判定表", "结论句"], app))
    check("附表错位(判定表前)拦截", not ok and any("位置错误" in w for w in why), ";".join(why))

    # 4 附表在结论句之后 -> 拦截
    ok, why = validate_report(make_report(
        g_near, ["P2固定表", "七门判定表", "结论句", "翻转率附表"], app))
    check("附表错位(结论句后)拦截", not ok and any("位置错误" in w for w in why), ";".join(why))

    # 5 非贴门槛可无表 -> 放行
    g_far = {g: {"pass": True, "边距": 0.02} for g in GATES}
    ok, why = validate_report(make_report(g_far, ["P2固定表", "七门判定表", "结论句"], None))
    check("非贴门槛无表放行", ok, ";".join(why))

    # 6 非贴门槛自愿附表(位置/字段正确) -> 放行
    app_far = [{"门": "G0", "边距": 0.02, "扰动类型": "单样本扰动",
                "翻转数": 0, "总数": 24, "翻转率": 0.0, "连锁门": []}]
    ok, why = validate_report(make_report(g_far, ok_sections, app_far))
    check("非贴门槛自愿附表放行", ok, ";".join(why))

    # 7 附表缺字段 -> 拦截
    bad = copy.deepcopy(app); del bad[0]["连锁门"]
    ok, why = validate_report(make_report(g_near, ok_sections, bad))
    check("附表缺字段拦截", not ok and any("缺字段" in w for w in why), ";".join(why))

    # 8 附表半填(空值) -> 拦截
    bad = copy.deepcopy(app); bad[1]["扰动类型"] = "  "
    ok, why = validate_report(make_report(g_near, ok_sections, bad))
    check("附表半填拦截", not ok and any("半填" in w for w in why), ";".join(why))

    # 9 翻转率篡改(算术不一致) -> 拦截: 21/24 声称 0.5000
    bad = copy.deepcopy(app); bad[0]["翻转率"] = 0.5000
    ok, why = validate_report(make_report(g_near, ok_sections, bad))
    check("翻转率篡改拦截", not ok and any("算术不一致" in w for w in why), ";".join(why))

    # 10 翻转率算术一致: 21/24=0.8750
    check("1978示例翻转率算术", abs(21 / 24 - 0.8750) < 5e-5, f"21/24={21/24:.4f}")

    # 11 翻转数>总数 -> 拦截
    bad = copy.deepcopy(app); bad[0]["翻转数"] = 25; bad[0]["翻转率"] = 25 / 24
    ok, why = validate_report(make_report(g_near, ok_sections, bad))
    check("翻转数>总数拦截", not ok and any("非法" in w for w in why), ";".join(why))

    # 12 附表边距与判定表不一致(篡改边距) -> 拦截
    bad = copy.deepcopy(app); bad[0]["边距"] = 0.003
    ok, why = validate_report(make_report(g_near, ok_sections, bad))
    check("附表边距篡改拦截", not ok and any("边距与判定表不一致" in w for w in why), ";".join(why))

    # 13 贴门槛门在附表中无行(只附一门) -> 拦截
    ok, why = validate_report(make_report(g_near, ok_sections, app[:1]))
    check("贴门槛门缺行拦截", not ok and any("无行" in w for w in why), ";".join(why))

    # 14 判定不因附表改变: 全过/一门不过, 有表无表结论相同
    g_fail = gates_1978_example(); g_fail["G3"]["pass"] = False
    same = (verdict(g_near) is True and verdict(g_fail) is False)
    r1 = make_report(g_fail, ok_sections, app)   # 不过门但附表齐全: 结论仍为不过
    ok1, why1 = validate_report(r1)
    check("附表不改判定(不过仍不过/过仍过)", same and ok1 and r1["结论"] is False,
          ";".join(why1))

    # 15 借附表改结论(声称过门) -> 拦截
    r2 = make_report(g_fail, ok_sections, app); r2["结论"] = True
    ok, why = validate_report(r2)
    check("借附表改结论拦截", not ok and any("不得改判定" in w for w in why), ";".join(why))

    # 16 贴门槛触发边界: |边距|=0.005 触发, 0.0051 不触发, -0.005 触发
    def near_with(margin):
        g = {x: {"pass": True, "边距": 0.02} for x in GATES}
        g["G0"]["边距"] = margin
        return is_near_threshold(g)
    check("贴门槛边界0.005触发/0.0051不触发/-0.005触发",
          near_with(0.005) and not near_with(0.0051) and near_with(-0.005))

    # 17 附表字段集恰为固定七字段
    check("附表固定七字段", APPENDIX_FIELDS ==
          ["门", "边距", "扰动类型", "翻转数", "总数", "翻转率", "连锁门"],
          "/".join(APPENDIX_FIELDS))

    # 18 段落顺序槽位: 附表在七门判定表与结论句之间
    check("段落槽位顺序", SECTION_ORDER.index("七门判定表")
          < SECTION_ORDER.index("翻转率附表") < SECTION_ORDER.index("结论句"),
          " > ".join(SECTION_ORDER))

    passed = sum(1 for _, c, _ in checks if c)
    print(f"checks: {passed}/{len(checks)} passed")
    assert passed == len(checks), "存在未通过的校验"
    print("结论: 附表嵌入七门判定表后、结论句前;贴门槛缺表/错位/缺字段/半填/篡改均拦截;"
          "非贴门槛可无表;附表只报告口径,不改七门AND判定。")


if __name__ == "__main__":
    main()
