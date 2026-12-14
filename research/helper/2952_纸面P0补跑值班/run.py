#!/usr/bin/env python3
"""2952 纸面P0补跑值班：2947复核结论转值班动作与FAIL即停清单。

只清单不补跑不改历史行。数字只引 up_2947_纸面P0补跑复核.md。
结构化校验清单完整性，生成 output.txt。formal_pass=0。
"""
from pathlib import Path

# ---- 结构化清单（数字/口径只引2947原文） ----
META = {
    "item": 2952,
    "source": "up_2947_纸面P0补跑复核.md",
    "formal_pass": 0,
    "unverified_count": 3,
    "unverified_items": ["B1", "V1", "V2"],
    "frozen_combos": 5,
    "unique_combos": 15,
    "closed_trades": 0,
    "signal_range": "2026-12-03..2026-12-11",
    "entry_range": "2026-12-04..2026-12-14",
    "denominator": "15→11",
    "p_counts": {"P0": 3, "P1": 13, "P2": 32, "total": 48},
    "wording_diffs": 2,
    "rerun_executed": False,
    "history_modified": False,
    "claim_pass": False,
}

GENERIC_DUTY = [
    ("G-1", "开跑前确认临时副本/隔离目录，正式台账不入参不回写，前后只读校验和比对"),
    ("G-2", "占位符<未核实:...>未实证替换不得执行；定位不到即停记未核实，不得凭文件名猜测替代"),
    ("G-3", "403/429停并记录，不绕过、不重试风暴；补跑记录须逐项引用该条（2947位置差）"),
    ("G-4", "任一关键数不一致/断言失败即不通过、进纠错队列、不改历史行不改阈值"),
    ("G-5", "清单/命令包本身不是补跑证据，不得据此升级2932/2937结论"),
]

# 每项：值班动作(开跑前/执行中/判定后) + 断言6条 + FAIL触发 + FAIL即停处置 + 残余未核实
ITEMS = {
    "B1": {
        "name": "上游2917重跑",
        "status": "未核实",
        "duty": [
            "开跑前：PAT只读拉2917 report.md/run.py/output.txt并记录sha；确切仓库路径未核实，先定位，定位不到即停",
            "开跑前：确认只读/副本运行、不写正式台账、不改历史行，输入路径与版本可定位",
            "开跑前：临时副本/隔离目录，前后正式路径只读校验和比对；逐项引用403/429通用条",
            "判定后：差异逐项留出处解释；判定记录补引2937「结论上限不变」原句（2947措辞差）",
        ],
        "asserts": [
            ("B1-1", "退出码为0"),
            ("B1-2", "冻结5组合/唯一15组合与2917逐项一致"),
            ("B1-3", "分母口径与2917一致（分母15、修正后11口径链完整）"),
            ("B1-4", "P0=3、P1=13、P2=32、total=48，与2932 B2/B3常数一致"),
            ("B1-5", "正式路径校验和前后不变"),
            ("B1-6", "无未解释差异"),
        ],
        "fail_triggers": ["定位不到2917确切路径", "退出码非0", "冻结5/唯一15不一致",
                          "分母口径不一致", "P0/P1/P2计数不一致", "校验和变化",
                          "存在未解释差异", "403/429"],
        "fail_stop": ["维持未核实", "进纠错队列查版本/输入漂移", "不改历史行不改阈值不宣称通过",
                      "正式动作暂停", "2932干跑结论上限不变（副本干跑通过、验收未核实）"],
        "residual": ["2917确切路径未核实", "正式路径校验和工具未核实", "占位未替换前命令不得执行"],
    },
    "V1": {
        "name": "2896校验器路径",
        "status": "未核实",
        "duty": [
            "开跑前：PAT定位2896校验器确切路径与sha，定位不到即停、不得猜测替代",
            "开跑前：核输入契约——接受副本/修正视图而非正式台账、只读不回写；契约未核实则停",
            "开跑前：备2932式临时副本（DRYRUN、分母15→11修正后副本），正式台账不入参；逐项引用403/429通用条",
            "判定后：输出原文存档；仅退出码0无逐项覆盖不算通过",
        ],
        "asserts": [
            ("V1-1", "校验器退出码为0"),
            ("V1-2", "逐项覆盖2026-12-09三行disputed"),
            ("V1-3", "逐项覆盖sz002942 void"),
            ("V1-4", "逐项覆盖sz001234定版19.72 close"),
            ("V1-5", "明确分母15→11"),
            ("V1-6", "无ERROR/FAIL行、输出原文存档；仅退出码0无逐项覆盖不算通过"),
        ],
        "fail_triggers": ["定位不到校验器确切路径", "输入契约未核实", "退出码非0",
                          "三行disputed未逐项覆盖", "sz002942 void未覆盖",
                          "sz001234定版19.72 close未覆盖", "分母15→11不明确",
                          "出现ERROR/FAIL行", "403/429"],
        "fail_stop": ["维持未核实", "验收不升级", "报错/缺口进纠错队列",
                      "修后新副本重跑、不在失败副本续跑", "不改历史行凑通过、不宣称通过"],
        "residual": ["校验器确切路径未核实", "真实参数名未核实", "命令占位形态不得当真实调用执行"],
    },
    "V2": {
        "name": "修正视图校验脚本",
        "status": "未核实",
        "duty": [
            "开跑前：先建脚本——只读副本、输出修正视图与断言结果、不写正式台账；脚本待建、路径未核实",
            "开跑前：备2932同构临时副本 + 失败注入（改一处期望值应判FAIL）证明非恒真",
            "判定后：脚本与输出随补跑项存档后删副本；只跑正常、无负例不算通过",
        ],
        "asserts": [
            ("V2-1", "旧行除status逐字不变"),
            ("V2-2", "disputed/void共4组合排除"),
            ("V2-3", "分母15→11"),
            ("V2-4", "supersedes链完整（supersedes_id/reason/corrected_at/caliber_version=v2-2896）"),
            ("V2-5", "定版19.72 close且20.00降ref_open"),
            ("V2-6", "正常副本全断言PASS且失败注入判FAIL同时成立；无负例不算通过"),
        ],
        "fail_triggers": ["脚本未建/路径未核实", "旧行除status有变动", "4组合未全排除",
                          "分母非15→11", "supersedes链不完整", "19.72/20.00口径不符",
                          "失败注入未判FAIL（恒真嫌疑）", "只跑正常无负例"],
        "fail_stop": ["维持未核实（待建/未通过）", "视图不作正式依据",
                      "失败进纠错队列分清视图错/断言错", "修正后新副本重跑",
                      "不改历史行、不宣称通过"],
        "residual": ["脚本待建", "路径与参数名未核实", "建脚本前无可执行命令"],
    },
}

WORDING_DIFFS = [
    "位置差：403/429在2942只列通用规则、未逐项重复；值班动作G-3要求补跑记录逐项引用，避免漏记",
    "措辞差：B1不通过处置2937「结论上限不变」在2942以边界条等效表达；B1判定记录须补引2937原句",
]


def main() -> int:
    checks = []

    def chk(name, cond):
        checks.append((name, bool(cond)))
        return bool(cond)

    chk("formal_pass=0", META["formal_pass"] == 0)
    chk("3项仍未核实", META["unverified_count"] == 3 and META["unverified_items"] == ["B1", "V1", "V2"])
    chk("只清单不补跑", META["rerun_executed"] is False)
    chk("不改历史行", META["history_modified"] is False)
    chk("不宣称通过", META["claim_pass"] is False)
    chk("冻结5/唯一15/已平仓0", (META["frozen_combos"], META["unique_combos"], META["closed_trades"]) == (5, 15, 0))
    chk("P计数3/13/32/48自洽", META["p_counts"]["P0"] + META["p_counts"]["P1"] + META["p_counts"]["P2"] == META["p_counts"]["total"] == 48)
    chk("分母15→11", META["denominator"] == "15→11")
    chk("通用值班动作5条", len(GENERIC_DUTY) == 5)
    chk("措辞差2处登记", len(WORDING_DIFFS) == META["wording_diffs"] == 2)

    for code in ("B1", "V1", "V2"):
        it = ITEMS[code]
        chk(f"{code}状态未核实", it["status"] == "未核实")
        chk(f"{code}值班动作非空", len(it["duty"]) >= 3)
        chk(f"{code}断言6条编号连续",
            [a[0] for a in it["asserts"]] == [f"{code}-{i}" for i in range(1, 7)])
        chk(f"{code}FAIL触发非空", len(it["fail_triggers"]) >= 5)
        chk(f"{code}FAIL即停含维持未核实+不宣称通过",
            any("维持未核实" in s for s in it["fail_stop"])
            and any("不宣称通过" in s for s in it["fail_stop"]))
        chk(f"{code}FAIL即停含不改历史行", any("不改历史行" in s for s in it["fail_stop"]))
        chk(f"{code}残余未核实非空", len(it["residual"]) >= 2)

    # 关键判定线关键词不得丢失（只引2947原文）
    blob = str(ITEMS) + str(GENERIC_DUTY)
    for kw in ["19.72", "20.00", "sz002942", "sz001234", "2026-12-09", "v2-2896",
               "403/429", "结论上限不变", "失败注入", "校验和"]:
        chk(f"关键词保留:{kw}", kw in blob)

    passed = sum(1 for _, ok in checks if ok)
    lines = [
        "2952 纸面P0补跑值班（只清单不补跑不改历史行）",
        f"source={META['source']} formal_pass={META['formal_pass']} "
        f"unverified={META['unverified_count']}({','.join(META['unverified_items'])}) "
        f"rerun_executed={META['rerun_executed']} history_modified={META['history_modified']} "
        f"claim_pass={META['claim_pass']}",
        f"frozen={META['frozen_combos']} unique={META['unique_combos']} closed={META['closed_trades']} "
        f"signal={META['signal_range']} entry={META['entry_range']} denominator={META['denominator']} "
        f"P0={META['p_counts']['P0']} P1={META['p_counts']['P1']} P2={META['p_counts']['P2']} total={META['p_counts']['total']}",
        "",
        "[通用值班动作]",
        *[f"{k} {v}" for k, v in GENERIC_DUTY],
    ]
    for code in ("B1", "V1", "V2"):
        it = ITEMS[code]
        lines += ["", f"[{code} {it['name']} 状态:{it['status']}]", "值班动作:"]
        lines += [f"  - {d}" for d in it["duty"]]
        lines.append("断言:")
        lines += [f"  ASSERT {k} {v}" for k, v in it["asserts"]]
        lines.append("FAIL触发（任一即停）:")
        lines += [f"  - {t}" for t in it["fail_triggers"]]
        lines.append("FAIL即停处置:")
        lines += [f"  - {s}" for s in it["fail_stop"]]
        lines.append("残余未核实:")
        lines += [f"  - {r}" for r in it["residual"]]
    lines += ["", "[措辞差值班补记]"] + [f"- {w}" for w in WORDING_DIFFS]
    lines += ["", "[checks]"] + [f"{'PASS' if ok else 'FAIL'} {n}" for n, ok in checks]
    lines.append(f"checks {passed}/{len(checks)} passed")
    lines.append("结论: 2947复核结论已转B1/V1/V2值班动作与FAIL即停清单，3项仍未核实、不宣称通过、只清单不补跑，formal_pass=0")

    out = "\n".join(lines) + "\n"
    Path(__file__).with_name("output.txt").write_text(out, encoding="utf-8")
    print(out, end="")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
