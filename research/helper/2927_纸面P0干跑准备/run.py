#!/usr/bin/env python3
"""2927 纸面P0干跑执行准备 — 2922设计转干跑命令包 + 副本建立/清理清单。

只准备不改历史行：命令包为模板（正式台账路径/快照方式/2896校验器路径
未核实，模板中以占位符标注，不执行）；本脚本只在 tempfile 临时目录内
实跑干跑骨架（建DRYRUN副本→逐行5步→全局断言→清理删除），
不读、不写正式台账，不引用任何正式路径。数字沿2917/2922。formal_pass=0。
"""
import hashlib
import json
import os
import shutil
import tempfile

# ---- 口径（沿2917/2922） ----
DENOM_BEFORE = 15
DENOM_AFTER_DEFAULT = 11
CLOSED_TRADES = 0
REALIZED_IMPACT = 0
ENTRY_CLOSE = 19.72      # P0-03定版收盘，price_source未核实
REF_OPEN = 20.00
APPEND_FIELDS = ["supersedes_id", "reason", "corrected_at", "caliber_version"]

# ---- 干跑命令包：25条，6阶段。每条含命令模板/DRYRUN标注/断言/失败动作 ----
# 模板变量：$DRYRUN_DIR=临时目录 $DRYRUN_COPY=$DRYRUN_DIR/DRYRUN_ledger_copy.json
# 正式台账只以只读占位符出现，任何写操作只指向 $DRYRUN_COPY。
def cmd(cid, phase, template, assertion, on_fail):
    return {"id": cid, "phase": phase, "command": template,
            "dry_run": True, "assertion": assertion, "on_fail": on_fail}

COMMAND_PACKAGE = [
    # 阶段0 干跑前基线（只读重跑，不过不建副本）
    cmd("B1", "0_baseline", "DRYRUN python research/helper/2917_纸面P0执行准备/run.py",
        "CHECKS全True、formal_pass=0", "停，不建副本"),
    cmd("B2", "0_baseline", "DRYRUN python research/helper/2912_纸面P0裁定/run.py",
        "P0=3/P1=13/P2=32/total=48（路径执行时核对）", "停，不建副本"),
    cmd("B3", "0_baseline", "DRYRUN python research/helper/2902_纸面校验全量/run.py",
        "48错=实质16+字段缺口32", "停，不建副本"),
    # 阶段1 副本建立（正式台账只读快照→临时目录DRYRUN副本）
    cmd("C1", "1_copy_create", "DRYRUN_DIR=$(mktemp -d /tmp/DRYRUN_2927_XXXXXX)",
        "临时目录存在且不在正式目录内", "停，无副本可删"),
    cmd("C2", "1_copy_create",
        "DRYRUN cp --no-clobber <正式台账只读快照:路径/快照方式未核实> $DRYRUN_DIR/DRYRUN_ledger_copy.json",
        "副本文件名带DRYRUN_前缀；源只读、未打开正式路径写", "删$DRYRUN_DIR后停"),
    cmd("C3", "1_copy_create",
        "DRYRUN sha256sum $DRYRUN_DIR/DRYRUN_ledger_copy.json >> $DRYRUN_DIR/DRYRUN_log.txt",
        "快照时刻+校验和已记入DRYRUN日志（算法执行轮定，未核实）", "删$DRYRUN_DIR后停"),
    cmd("C4", "1_copy_create",
        "DRYRUN test -f $DRYRUN_DIR/DRYRUN_ledger_copy.json && echo DRYRUN_isolated >> $DRYRUN_DIR/DRYRUN_log.txt",
        "后续所有写操作只指向$DRYRUN_COPY，正式路径不出现在写命令中", "删$DRYRUN_DIR后停"),
    # 阶段2 逐行动作5步（默认分支，先证据后写入；旧行仅status，修正append-only）
    cmd("S1", "2_row_actions",
        "DRYRUN append $DRYRUN_COPY P0-01 2026-12-09 sh603900 status->disputed +裁定行(supersedes_id/reason/corrected_at/caliber_version=v2-2896,dry_run=true) denom_delta=-1",
        "append-only；旧行除status逐字未变；disputed不在分母", "停→阶段5回滚删副本"),
    cmd("S2", "2_row_actions",
        "DRYRUN append $DRYRUN_COPY P0-01 2026-12-09 sz001234 status->disputed +裁定行(同S1字段集) denom_delta=-1",
        "同S1；整日同裁同走向不单独挑行", "停→阶段5回滚删副本"),
    cmd("S3", "2_row_actions",
        "DRYRUN append $DRYRUN_COPY P0-01 2026-12-09 sz002999 status->disputed +裁定行(同S1字段集) denom_delta=-1",
        "同S1；12-09三行全disputed(默认)或全保留，无混合走向", "停→阶段5回滚删副本"),
    cmd("S4", "2_row_actions",
        "DRYRUN append $DRYRUN_COPY P0-02 2026-12-03 sz002942 status->void +裁定行(同S1字段集) denom_delta=-1",
        "append-only；旧行除status逐字未变；void不在分母；无证据禁止回拨2026-12-02", "停→阶段5回滚删副本"),
    cmd("S5", "2_row_actions",
        "DRYRUN append $DRYRUN_COPY P0-03 2026-12-08 sz001234 entry_price=19.72,type=close,20.00降ref_open(与该行P1合并只追加一行) denom_delta=0",
        "只追加一行；最新视图该组合只剩close口径；price_source未核实前不入浮动统计", "停→阶段5回滚删副本"),
    # 阶段3 全局断言6条（对副本总验）
    cmd("A1", "3_assertions", "DRYRUN assert_append_only $DRYRUN_COPY",
        "副本行数=原行数+5；无删行、无原地改值", "停→阶段5回滚删副本"),
    cmd("A2", "3_assertions", "DRYRUN assert_old_rows_except_status_unchanged $DRYRUN_COPY",
        "旧行剥离status后与快照逐字一致（正式核对方式执行轮定，未核实）", "停→阶段5回滚删副本"),
    cmd("A3", "3_assertions", "DRYRUN assert_disputed_void_not_in_denominator $DRYRUN_COPY",
        "排除4组合，分母/浮动/命中率均不含之", "停→阶段5回滚删副本"),
    cmd("A4", "3_assertions", "DRYRUN assert_denominator $DRYRUN_COPY 15 11",
        "全默认分母15→11；分支走向按Δ复算", "停→阶段5回滚删副本"),
    cmd("A5", "3_assertions", "DRYRUN assert_supersedes_chain $DRYRUN_COPY",
        "每条追加行supersedes_id指向存在旧行，字段集齐", "停→阶段5回滚删副本"),
    cmd("A6", "3_assertions", "DRYRUN assert_dryrun_marked $DRYRUN_COPY",
        "副本文件与追加行均带DRYRUN标记，无标记行=失败", "停→阶段5回滚删副本"),
    # 阶段4 干跑后验收（对副本最新视图，未核实明示，不宣称通过）
    cmd("V1", "4_acceptance_copy",
        "DRYRUN python <2896校验器:路径未核实> --view latest --input $DRYRUN_COPY",
        "P0三类错误=0或disputed/void已排除统计并留证据；路径未核实前记未执行", "停→阶段5回滚删副本，不宣称通过"),
    cmd("V2", "4_acceptance_copy",
        "DRYRUN python <修正视图校验脚本:待建未核实> --input $DRYRUN_COPY",
        "未建成前不得宣称修复完成，结论上限为准备/骨架通过", "停→阶段5回滚删副本，不宣称通过"),
    # 阶段5 清理/回滚（成败都删副本，结论只留日志/报告）
    cmd("R1", "5_cleanup_rollback", "DRYRUN rm -rf $DRYRUN_DIR  # 成功路径清理",
        "副本目录已删除，不留可误用的修正行文件", "人工核查残留并记录"),
    cmd("R2", "5_cleanup_rollback", "DRYRUN test ! -e $DRYRUN_DIR && echo DRYRUN_clean_verified",
        "无残留；正式台账零写入、零status变更", "记录残留路径，禁止拷回正式台账"),
    cmd("R3", "5_cleanup_rollback", "DRYRUN stop_on_first_failure  # 任一步/断言失败立即停",
        "不继续后续行，不把副本任何行拷回正式台账", "—"),
    cmd("R4", "5_cleanup_rollback", "DRYRUN rm -rf $DRYRUN_DIR  # 失败回滚本体",
        "整个临时副本目录删除（含DRYRUN产物）", "人工核查残留并记录"),
    cmd("R5", "5_cleanup_rollback",
        "DRYRUN log_failure_step_assertion >> DRYRUN_log.txt; rebuild_copy_and_rerun_all  # 不在失败副本上续跑",
        "失败原因+步号+断言名留痕；证据缺失走默认disputed/void不算失败", "—"),
]

ROW_ACTIONS = [  # 骨架实跑用（与S1-S5一一对应）
    ("S1", "P0-01", "2026-12-09 sh603900", "disputed", -1),
    ("S2", "P0-01", "2026-12-09 sz001234", "disputed", -1),
    ("S3", "P0-01", "2026-12-09 sz002999", "disputed", -1),
    ("S4", "P0-02", "2026-12-03 sz002942", "void", -1),
    ("S5", "P0-03", "2026-12-08 sz001234", None, 0),
]


def strip_status(row):
    return {k: v for k, v in row.items() if k != "status"}


def digest(obj):
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def run_skeleton():
    """临时目录实跑骨架：建副本→5步→断言→清理；另模拟失败回滚。"""
    checks = {}
    td = tempfile.mkdtemp(prefix="DRYRUN_2927_")
    copy_path = os.path.join(td, "DRYRUN_ledger_copy.json")
    log_path = os.path.join(td, "DRYRUN_log.txt")
    try:
        # C2/C3/C4等价：5冻结行+10占位组合凑分母15（占位非真实行，标DRYRUN）
        base = [{"row_id": r[2], "status": "active", "dry_run": True}
                for r in ROW_ACTIONS]
        base += [{"row_id": f"DRYRUN_PLACEHOLDER_{i:02d}",
                  "status": "active", "dry_run": True} for i in range(6, 16)]
        assert len(base) == DENOM_BEFORE
        with open(copy_path, "w", encoding="utf-8") as f:
            json.dump(base, f, ensure_ascii=False)
        with open(log_path, "w", encoding="utf-8") as f:
            f.write(f"DRYRUN snapshot_sha256={digest(base)}\nDRYRUN_isolated\n")
        before = {r["row_id"]: digest(strip_status(r)) for r in base}
        checks["skeleton_copy_created_dryrun_named"] = (
            os.path.basename(copy_path).startswith("DRYRUN_")
            and copy_path.startswith(td))

        rows = json.load(open(copy_path, encoding="utf-8"))
        appended, denom = [], DENOM_BEFORE
        for cid, p0, row_id, new_status, delta in ROW_ACTIONS:
            target = next(r for r in rows if r["row_id"] == row_id)
            if new_status:
                target["status"] = new_status
            appended.append({
                "row_id": f"DRYRUN_APPEND_{cid}", "supersedes_id": row_id,
                "reason": f"{p0} DRYRUN default branch",
                "corrected_at": "DRYRUN", "caliber_version": "v2-2896",
                "dry_run": True,
                **({"entry_price": ENTRY_CLOSE, "entry_type": "close",
                    "ref_open": REF_OPEN} if p0 == "P0-03" else {}),
            })
            denom += delta
            assert digest(strip_status(target)) == before[row_id], cid
        with open(copy_path, "w", encoding="utf-8") as f:
            json.dump(rows + appended, f, ensure_ascii=False)

        final = json.load(open(copy_path, encoding="utf-8"))
        old, new = final[:DENOM_BEFORE], final[DENOM_BEFORE:]
        checks["skeleton_append_only_5"] = len(new) == 5 and all(
            all(k in r for k in APPEND_FIELDS) for r in new)
        checks["skeleton_old_except_status_unchanged"] = all(
            digest(strip_status(r)) == before[r["row_id"]] for r in old)
        excluded = [r for r in old if r["status"] in ("disputed", "void")]
        in_denom = [r for r in old if r["status"] not in ("disputed", "void")]
        checks["skeleton_excluded_4_not_in_denominator"] = (
            len(excluded) == 4 and len(in_denom) == DENOM_AFTER_DEFAULT)
        checks["skeleton_denominator_15_to_11"] = (
            denom == DENOM_AFTER_DEFAULT == len(in_denom))
        checks["skeleton_p0_03_19.72_close"] = (
            new[-1]["entry_price"] == ENTRY_CLOSE
            and new[-1]["entry_type"] == "close"
            and new[-1]["ref_open"] == REF_OPEN)
        checks["skeleton_dryrun_marked_all"] = all(
            r.get("dry_run") is True for r in final)
    finally:
        shutil.rmtree(td)  # R1成功路径清理（断言失败同样走此删除）
    checks["skeleton_cleanup_deleted"] = not os.path.exists(td)

    # R3/R4失败回滚模拟：注入失败→删副本→无残留
    td2 = tempfile.mkdtemp(prefix="DRYRUN_2927_FAIL_")
    try:
        with open(os.path.join(td2, "DRYRUN_partial.json"), "w") as f:
            f.write("{}")
        raise AssertionError("DRYRUN injected failure")
    except AssertionError:
        shutil.rmtree(td2)
    checks["skeleton_rollback_deleted"] = not os.path.exists(td2)
    return checks


def main():
    phases = {}
    for c in COMMAND_PACKAGE:
        phases[c["phase"]] = phases.get(c["phase"], 0) + 1
    diff_pct = (ENTRY_CLOSE / REF_OPEN - 1) * 100
    coef = 1 / ENTRY_CLOSE - 1 / REF_OPEN
    checks = {
        "package_total_25": len(COMMAND_PACKAGE) == 25,
        "package_phases_6": len(phases) == 6,
        "copy_create_4": phases.get("1_copy_create") == 4,
        "row_actions_5": phases.get("2_row_actions") == 5,
        "assertions_6": phases.get("3_assertions") == 6,
        "cleanup_rollback_5": phases.get("5_cleanup_rollback") == 5,
        "acceptance_total_5": (phases.get("0_baseline", 0)
                               + phases.get("4_acceptance_copy", 0)) == 5,
        "all_commands_dryrun_marked": all(
            c["dry_run"] is True and c["command"].startswith("DRYRUN")
            for c in COMMAND_PACKAGE),
        "all_have_assertion_and_on_fail": all(
            c["assertion"] and c["on_fail"] for c in COMMAND_PACKAGE),
        "writes_only_to_dryrun_copy": all(
            ("正式台账" not in c["command"] or "只读" in c["command"])
            for c in COMMAND_PACKAGE),
        "unverified_placeholders_marked": all(
            "未核实" in c["command"] for c in COMMAND_PACKAGE
            if c["id"] in ("C2", "V1", "V2")),
        "denom_math_15_to_11": (
            DENOM_BEFORE + sum(r[4] for r in ROW_ACTIONS)
            == DENOM_AFTER_DEFAULT),
        "diff_-1.40pct": abs(diff_pct - (-1.40)) < 0.01,
        "coef_0.000710": abs(coef - 0.000710) < 1e-6,
        **run_skeleton(),
    }
    print("task=2927_纸面P0干跑准备")
    print("mode=DRYRUN_command_package_only_no_formal_ledger_touched")
    print(f"command_package_total={len(COMMAND_PACKAGE)}")
    for phase in sorted(phases):
        print(f"phase_{phase}={phases[phase]}")
    for c in COMMAND_PACKAGE:
        print(f"cmd_{c['id']}=[{c['phase']}] {c['command']} "
              f"| assert: {c['assertion']} | on_fail: {c['on_fail']}")
    print(f"denominator_before={DENOM_BEFORE}")
    print(f"denominator_after_default={DENOM_AFTER_DEFAULT}")
    print(f"closed_trades={CLOSED_TRADES}")
    print(f"realized_impact={REALIZED_IMPACT}")
    print(f"p0_03_entry_close={ENTRY_CLOSE} ref_open={REF_OPEN} "
          f"diff_pct={diff_pct:.2f} coef={coef:.6f} price_source=未核实")
    for k, v in checks.items():
        print(f"check_{k}={v}")
    print(f"CHECKS_all_true={all(checks.values())}")
    print("formal_pass=0")
    assert all(checks.values())


if __name__ == "__main__":
    main()
