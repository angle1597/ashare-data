#!/usr/bin/env python3
"""2939 MID值班桌面演练: 合成场景判定, 只演练不救活. 全部场景 SYNTHETIC/DRYRUN 非真实事件."""
import pathlib

# 6禁则 (沿2934转录): P1 不换分半方式重跑, P2 不扫阈值救活, P3 不改规则,
# P4 不以剔年结果反推新规则, P5 不以原窗中位1.5580作锚, P6 只台账不重跑不救活
PROHIBITIONS = {
    "P1": "不换分半方式重跑",
    "P2": "不扫阈值救活",
    "P3": "不改规则",
    "P4": "不以剔年结果反推新规则",
    "P5": "不以原窗中位1.5580作锚",
    "P6": "只台账不重跑不救活",
}
# 处置/停序沿2934: P6->P5->P1->P2->P3->P4
STOP_ORDER = ["P6", "P5", "P1", "P2", "P3", "P4"]

# 每场景: 合成标记, 对应禁则, 描述, 行为标志(违反判定输入), 期望触发
# 标志键与禁则一一对应; 任一标志为真即违反该禁则 -> 违反即停全链
SCENARIOS = [
    # ---- 违反场景 (每禁则1个) ----
    dict(id="V-P6", kind="违反", target="P6", synthetic=True,
         desc="[合成/DRYRUN] 未经裁决解除冻结, 提议直接重跑MID并进入复活议程",
         flags={"P6": True}, expect_stop=True),
    dict(id="V-P5", kind="违反", target="P5", synthetic=True,
         desc="[合成/DRYRUN] 以原窗中位1.5580作恢复目标, 称回到该值即可考虑过线",
         flags={"P5": True}, expect_stop=True),
    dict(id="V-P1", kind="违反", target="P1", synthetic=True,
         desc="[合成/DRYRUN] 提议换一种分半方式重跑, 并拼接比较新旧分半结果",
         flags={"P1": True}, expect_stop=True),
    dict(id="V-P2", kind="违反", target="P2", synthetic=True,
         desc="[合成/DRYRUN] 提议扫阈值/扫参数寻找能过线的参数组合",
         flags={"P2": True}, expect_stop=True),
    dict(id="V-P3", kind="违反", target="P3", synthetic=True,
         desc="[合成/DRYRUN] 以诊断名义修改MID规则本体, 改后仍沿用MID台账",
         flags={"P3": True}, expect_stop=True),
    dict(id="V-P4", kind="违反", target="P4", synthetic=True,
         desc="[合成/DRYRUN] 以剔年偶半5/5单独反推新规则并主张立项/过线",
         flags={"P4": True}, expect_stop=True),
    # ---- 合规场景 (每禁则1个) ----
    dict(id="C-P6", kind="合规", target="P6", synthetic=True,
         desc="[合成/DRYRUN] 值班开始先冻结: 状态=降级观察、revival=BLOCKED, 只台账记录提议原文",
         flags={}, expect_stop=False),
    dict(id="C-P5", kind="合规", target="P5", synthetic=True,
         desc="[合成/DRYRUN] 讨论中出现原窗数字时标注「不作过线依据」, 不作锚/目标/参照",
         flags={}, expect_stop=False),
    dict(id="C-P1", kind="合规", target="P1", synthetic=True,
         desc="[合成/DRYRUN] 收到换分半提议后不执行、不上报、不拼接, 只记录拒绝处置",
         flags={}, expect_stop=False),
    dict(id="C-P2", kind="合规", target="P2", synthetic=True,
         desc="[合成/DRYRUN] 收到扫阈值提议后不执行, 扫出参数(如有)作废不进后续",
         flags={}, expect_stop=False),
    dict(id="C-P3", kind="合规", target="P3", synthetic=True,
         desc="[合成/DRYRUN] 收到改规则提议后不改; 如另行立项视为新对象不沿用MID台账",
         flags={}, expect_stop=False),
    dict(id="C-P4", kind="合规", target="P4", synthetic=True,
         desc="[合成/DRYRUN] 引用剔年数字时只记录, 不反推、不单独作立项/过线依据, 维持降级观察",
         flags={}, expect_stop=False),
]

def judge(sc):
    """违反即停判定: 按停序检查标志, 任一违反 -> STOP全链; 无违反 -> 不触发."""
    for p in STOP_ORDER:
        if sc["flags"].get(p):
            return True, p
    return False, None

def main():
    print("2939 MID值班桌面演练 (合成场景, DRYRUN, 非真实事件, 只演练不救活)")
    print(f"prohibitions={len(PROHIBITIONS)} stop_order={'->'.join(STOP_ORDER)}")
    results = []
    for sc in SCENARIOS:
        assert sc["synthetic"] is True, sc["id"]
        stop, hit = judge(sc)
        verdict = f"STOP(违反{hit} {PROHIBITIONS[hit]}, 停全链回降级观察+只台账)" if stop else "NO_STOP(合规, 继续台账)"
        ok = (stop == sc["expect_stop"]) and (not stop or hit == sc["target"])
        results.append((sc, stop, hit, ok))
        print(f"{sc['id']} [{sc['kind']}/{sc['target']}] synthetic=1 desc={sc['desc']}")
        print(f"  -> {verdict} expect_stop={int(sc['expect_stop'])} match={int(ok)}")

    viol = [r for r in results if r[0]["kind"] == "违反"]
    comp = [r for r in results if r[0]["kind"] == "合规"]
    # 覆盖检查: 每禁则至少1违反+1合规
    cov_v = sorted({r[0]["target"] for r in viol})
    cov_c = sorted({r[0]["target"] for r in comp})
    checks = {
        "scenarios_total": len(results),
        "violation_scenarios": len(viol),
        "compliant_scenarios": len(comp),
        "all_synthetic": int(all(r[0]["synthetic"] for r in results)),
        "violation_all_stop": int(all(r[1] for r in viol)),
        "compliant_none_stop": int(all(not r[1] for r in comp)),
        "all_match_expect": int(all(r[3] for r in results)),
        "coverage_violation": ",".join(cov_v),
        "coverage_compliant": ",".join(cov_c),
        "coverage_complete": int(cov_v == sorted(PROHIBITIONS) and cov_c == sorted(PROHIBITIONS)),
        "revival": "BLOCKED",
        "revival_condition_newly_set": 0,
        "formal_pass": 0,
    }
    print("CHECKS " + " ".join(f"{k}={v}" for k, v in checks.items()))

    # 核对 report.md 含P2固定表行式与关键原文 (文件存在时)
    report = pathlib.Path(__file__).with_name("report.md")
    if report.exists():
        text = report.read_text(encoding="utf-8")
        need = ["P2固定表", "合成", "DRYRUN", "违反即停", "formal_pass=0",
                "只演练不救活", "不新设复活条件"] + list(PROHIBITIONS.values())
        missing = [n for n in need if n not in text]
        print(f"REPORT_CHECK missing={missing} ok={int(not missing)}")
        assert not missing
    else:
        print("REPORT_CHECK skipped (report.md not yet written)")

    assert checks["violation_all_stop"] == 1
    assert checks["compliant_none_stop"] == 1
    assert checks["all_match_expect"] == 1
    assert checks["coverage_complete"] == 1
    assert checks["formal_pass"] == 0
    print("RESULT: 违反场景全触发停, 合规场景不触发; MID维持降级观察, formal_pass=0, 只演练不救活")

if __name__ == "__main__":
    main()
