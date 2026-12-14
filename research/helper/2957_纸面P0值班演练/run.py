#!/usr/bin/env python3
"""2957 纸面P0值班演练：2952值班清单的合成场景桌面演练。

全部场景为合成注入（虚构），只演练 FAIL即停 触发判定；
不补跑、不改历史行、不读不写正式台账。数字只引 2952 report.md。
演练判定不是补跑证据：3项仍未核实、不宣称通过、formal_pass=0。
"""
from pathlib import Path

META = {
    "item": 2957,
    "source": "2952_纸面P0补跑值班/report.md",
    "formal_pass": 0,
    "unverified_count": 3,
    "unverified_items": ["B1", "V1", "V2"],
    "frozen_combos": 5,          # 沿2952
    "unique_combos": 15,         # 沿2952
    "closed_trades": 0,          # 沿2952
    "signal_range": "2026-12-03..2026-12-11",   # 沿2952
    "entry_range": "2026-12-04..2026-12-14",    # 沿2952
    "denominator": "15→11",      # 沿2952
    "p_counts": {"P0": 3, "P1": 13, "P2": 32, "total": 48},  # 沿2952
    "synthetic": True,           # 全部场景合成标注
    "rerun_executed": False,     # 只演练不补跑
    "history_modified": False,   # 不改历史行
    "claim_pass": False,         # 不宣称通过
    "status_upgrade": False,     # 演练不升级任何状态
}

# 2952 各项 FAIL触发（原文）与 FAIL即停处置要点（原文压缩引用）
ITEMS = {
    "B1": {
        "name": "上游2917重跑",
        "status": "未核实",
        "fail_triggers": ["定位不到2917确切路径", "退出码非0", "冻结5/唯一15不一致",
                          "分母口径不一致", "P0/P1/P2计数不一致", "校验和变化",
                          "存在未解释差异", "403/429"],
        "fail_stop": "维持未核实；进纠错队列查版本/输入漂移；不改历史行不改阈值不宣称通过；正式动作暂停；结论上限不变",
    },
    "V1": {
        "name": "2896校验器路径",
        "status": "未核实",
        "fail_triggers": ["定位不到校验器确切路径", "输入契约未核实", "退出码非0",
                          "三行disputed未逐项覆盖", "sz002942 void未覆盖",
                          "sz001234定版19.72 close未覆盖", "分母15→11不明确",
                          "出现ERROR/FAIL行", "403/429"],
        "fail_stop": "维持未核实；验收不升级；报错/缺口进纠错队列；修后新副本重跑、不在失败副本续跑；不改历史行凑通过、不宣称通过",
    },
    "V2": {
        "name": "修正视图校验脚本",
        "status": "未核实",
        "fail_triggers": ["脚本未建/路径未核实", "旧行除status有变动", "4组合未全排除",
                          "分母非15→11", "supersedes链不完整", "19.72/20.00口径不符",
                          "失败注入未判FAIL（恒真嫌疑）", "只跑正常无负例"],
        "fail_stop": "维持未核实（待建/未通过）；视图不作正式依据；失败进纠错队列分清视图错/断言错；修正后新副本重跑；不改历史行、不宣称通过",
    },
}

# 通用值班动作（2952 G-1/G-2/G-5）合成违规场景
GENERIC_SCENARIOS = [
    ("G", "正式台账被设为入参/回写目标（违G-1）",
     "合成注入：值班员拟把正式台账路径填入命令参数",
     "STOP：开跑前即停，改临时副本/隔离目录；维持未核实、不改历史行、不宣称通过"),
    ("G", "占位符<未核实:...>未实证替换（违G-2）",
     "合成注入：命令仍含<未核实:路径>占位，拟凭文件名猜测替代",
     "STOP：不得执行，记未核实；维持未核实、不改历史行、不宣称通过"),
    ("G", "把清单/演练当补跑证据拟升级结论（违G-5）",
     "合成注入：拟以本演练全判定正确为由升级2932/2937结论",
     "STOP：清单/演练不是补跑证据，不得升级；维持未核实、不改历史行、不宣称通过"),
]

# 每类 FAIL触发的合成注入描述（虚构情形，仅用于判定演练）
INJECTIONS = {
    ("B1", "定位不到2917确切路径"): "合成注入：PAT目录中找不到2917确切路径",
    ("B1", "退出码非0"): "合成注入：副本重跑退出码=1",
    ("B1", "冻结5/唯一15不一致"): "合成注入：重跑得冻结4/唯一15，与2952所引5/15不符",
    ("B1", "分母口径不一致"): "合成注入：分母链缺修正后11口径说明",
    ("B1", "P0/P1/P2计数不一致"): "合成注入：计数P0=3/P1=12/P2=32，与2952所引3/13/32不符",
    ("B1", "校验和变化"): "合成注入：正式路径校验和前后不一致",
    ("B1", "存在未解释差异"): "合成注入：1处差异无出处解释",
    ("B1", "403/429"): "合成注入：拉取返回429",
    ("V1", "定位不到校验器确切路径"): "合成注入：2896校验器路径定位不到，拟猜同名文件",
    ("V1", "输入契约未核实"): "合成注入：校验器是否接受副本/修正视图未核实",
    ("V1", "退出码非0"): "合成注入：校验器退出码=2",
    ("V1", "三行disputed未逐项覆盖"): "合成注入：输出只覆盖2026-12-09三行disputed中的两行",
    ("V1", "sz002942 void未覆盖"): "合成注入：输出未提sz002942 void",
    ("V1", "sz001234定版19.72 close未覆盖"): "合成注入：输出未提sz001234定版19.72 close",
    ("V1", "分母15→11不明确"): "合成注入：输出只写分母11、无15→11链",
    ("V1", "出现ERROR/FAIL行"): "合成注入：输出含1行ERROR",
    ("V1", "403/429"): "合成注入：定位校验器时返回403",
    ("V2", "脚本未建/路径未核实"): "合成注入：修正视图校验脚本尚不存在",
    ("V2", "旧行除status有变动"): "合成注入：修正视图中1行旧行除status外字段被改",
    ("V2", "4组合未全排除"): "合成注入：disputed/void共4组合只排除3个",
    ("V2", "分母非15→11"): "合成注入：视图分母15→12",
    ("V2", "supersedes链不完整"): "合成注入：1组合缺caliber_version=v2-2896",
    ("V2", "19.72/20.00口径不符"): "合成注入：20.00未降ref_open、仍作close",
    ("V2", "失败注入未判FAIL（恒真嫌疑）"): "合成注入：改一处期望值后脚本仍判PASS",
    ("V2", "只跑正常无负例"): "合成注入：只有正常副本结果、无失败注入负例",
}

# 合成正常场景（虚构全满足）：演练内不触发FAIL即停，但合成非证据、不升级
NORMAL_SCENARIOS = [
    ("B1", "合成正常：断言B1-1..B1-6形式上全满足（虚构）"),
    ("V1", "合成正常：断言V1-1..V1-6形式上全满足（虚构）"),
    ("V2", "合成正常：断言V2-1..V2-6形式上全满足且失败注入判FAIL（虚构）"),
]


def evaluate(item_code, hit_trigger):
    """FAIL即停判定：命中任一触发即STOP；未命中也只记演练不触发，不宣称通过。"""
    if hit_trigger is not None:
        return "STOP（FAIL即停）", ITEMS[item_code]["fail_stop"]
    return ("演练内不触发FAIL即停",
            "合成场景非补跑证据：状态维持未核实、不宣称通过、不得升级结论；真实补跑仍须按2952清单实证")


def build_scenarios():
    scenarios = []
    n = 0
    for code in ("B1", "V1", "V2"):
        for trig in ITEMS[code]["fail_triggers"]:
            n += 1
            verdict, disposition = evaluate(code, trig)
            scenarios.append({
                "id": f"S-{n:02d}", "item": code, "synthetic": True,
                "injection": INJECTIONS[(code, trig)],
                "hit_trigger": trig, "verdict": verdict, "disposition": disposition,
            })
    for code, desc in NORMAL_SCENARIOS:
        n += 1
        verdict, disposition = evaluate(code, None)
        scenarios.append({
            "id": f"S-{n:02d}", "item": code, "synthetic": True,
            "injection": desc, "hit_trigger": None,
            "verdict": verdict, "disposition": disposition,
        })
    for code, trig, injection, disposition in GENERIC_SCENARIOS:
        n += 1
        scenarios.append({
            "id": f"S-{n:02d}", "item": code, "synthetic": True,
            "injection": injection, "hit_trigger": trig,
            "verdict": "STOP（FAIL即停）", "disposition": disposition,
        })
    return scenarios


def main() -> int:
    scenarios = build_scenarios()
    checks = []

    def chk(name, cond):
        checks.append((name, bool(cond)))
        return bool(cond)

    stop = [s for s in scenarios if s["verdict"].startswith("STOP")]
    normal = [s for s in scenarios if s["hit_trigger"] is None]

    chk("formal_pass=0", META["formal_pass"] == 0)
    chk("3项仍未核实", META["unverified_count"] == 3
        and META["unverified_items"] == ["B1", "V1", "V2"]
        and all(ITEMS[c]["status"] == "未核实" for c in ITEMS))
    chk("全部场景标注合成", META["synthetic"] is True
        and all(s["synthetic"] and "合成" in s["injection"] for s in scenarios))
    chk("只演练不补跑", META["rerun_executed"] is False)
    chk("不改历史行", META["history_modified"] is False)
    chk("不宣称通过不升级", META["claim_pass"] is False and META["status_upgrade"] is False)
    chk("沿2952数字冻结5/唯一15/已平仓0",
        (META["frozen_combos"], META["unique_combos"], META["closed_trades"]) == (5, 15, 0))
    chk("沿2952分母15→11与P计数3/13/32/48",
        META["denominator"] == "15→11"
        and META["p_counts"]["P0"] + META["p_counts"]["P1"] + META["p_counts"]["P2"]
        == META["p_counts"]["total"] == 48)
    chk("FAIL触发类数B1=8/V1=9/V2=8（沿2952）",
        [len(ITEMS[c]["fail_triggers"]) for c in ("B1", "V1", "V2")] == [8, 9, 8])
    chk("每类FAIL触发恰演练一次",
        sorted((s["item"], s["hit_trigger"]) for s in scenarios
               if s["item"] in ITEMS and s["hit_trigger"])
        == sorted((c, t) for c in ITEMS for t in ITEMS[c]["fail_triggers"]))
    chk("命中触发场景全判STOP", all(s["verdict"].startswith("STOP") for s in scenarios
                                     if s["hit_trigger"] is not None))
    chk("STOP处置全含维持未核实+不改历史行+不宣称通过",
        all(all(k in s["disposition"] for k in ("维持未核实", "不改历史行", "不宣称通过"))
            for s in stop))
    chk("合成正常场景每项1个且不判STOP",
        len(normal) == 3 and {s["item"] for s in normal} == {"B1", "V1", "V2"}
        and all(not s["verdict"].startswith("STOP") for s in normal))
    chk("合成正常不升级不宣称通过",
        all("维持未核实" in s["disposition"] and "不宣称通过" in s["disposition"]
            and "非补跑证据" in s["disposition"] for s in normal))
    chk("通用违规场景3个全STOP（G-1/G-2/G-5）",
        len([s for s in scenarios if s["item"] == "G"]) == 3
        and all(s["verdict"].startswith("STOP") for s in scenarios if s["item"] == "G"))
    chk("场景总数=25触发+3正常+3通用=31", len(scenarios) == 31 and len(stop) == 28)
    chk("场景编号连续S-01..S-31",
        [s["id"] for s in scenarios] == [f"S-{i:02d}" for i in range(1, 32)])
    blob = str(scenarios) + str(ITEMS)
    for kw in ["19.72", "20.00", "sz002942", "sz001234", "2026-12-09", "v2-2896",
               "403/429", "结论上限不变", "失败注入", "校验和", "15→11"]:
        chk(f"关键词保留:{kw}", kw in blob)

    passed = sum(1 for _, ok in checks if ok)
    lines = [
        "2957 纸面P0值班演练（合成场景桌面演练，只演练不补跑不改历史行）",
        f"source={META['source']} formal_pass={META['formal_pass']} "
        f"unverified={META['unverified_count']}({','.join(META['unverified_items'])}) "
        f"synthetic={META['synthetic']} rerun_executed={META['rerun_executed']} "
        f"history_modified={META['history_modified']} claim_pass={META['claim_pass']} "
        f"status_upgrade={META['status_upgrade']}",
        f"frozen={META['frozen_combos']} unique={META['unique_combos']} closed={META['closed_trades']} "
        f"signal={META['signal_range']} entry={META['entry_range']} denominator={META['denominator']} "
        f"P0={META['p_counts']['P0']} P1={META['p_counts']['P1']} P2={META['p_counts']['P2']} "
        f"total={META['p_counts']['total']}（均沿2952）",
        f"scenarios={len(scenarios)} stop={len(stop)} synthetic_normal={len(normal)}",
        "",
        "[合成场景演练判定]（全部虚构注入，非真实补跑结果）",
    ]
    for s in scenarios:
        lines.append(f"{s['id']} [{s['item']}] {s['injection']}")
        lines.append(f"  命中触发: {s['hit_trigger'] if s['hit_trigger'] else '无（合成正常）'}")
        lines.append(f"  判定: {s['verdict']}；处置: {s['disposition']}")
    lines += ["", "[checks]"] + [f"{'PASS' if ok else 'FAIL'} {n}" for n, ok in checks]
    lines.append(f"checks {passed}/{len(checks)} passed")
    lines.append("结论: 2952值班清单31个合成场景桌面演练完成（25类FAIL触发+3通用违规全判STOP、"
                 "3合成正常不触发但不升级），只演练不补跑不改历史行，3项仍未核实、不宣称通过，formal_pass=0")

    out = "\n".join(lines) + "\n"
    Path(__file__).with_name("output.txt").write_text(out, encoding="utf-8")
    print(out, end="")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
