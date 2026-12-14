#!/usr/bin/env python3
"""2922 纸面P0验收干跑设计 — 自包含校验 + 临时目录模拟断言逻辑。

只设计不改历史行：模拟全部在 tempfile.TemporaryDirectory() 内，
不读、不写正式台账（正式台账路径未核实，本脚本不引用任何正式路径）。
数字只引 2917 报告或标未核实。formal_pass=0。
DRYRUN 标注贯穿模拟产物。
"""
import hashlib
import json
import os
import shutil
import tempfile

# ---- 设计要素（沿 2917，逐字引用其口径） ----
# 5 冻结组合逐行干跑顺序：先证据后写入（2917 执行顺序第1条）；
# P0-01 整日三行同裁同走向，不单独挑行；P0-03 与该行 P1 合并只追加一行。
DRYRUN_ORDER = [
    # (step, p0, row_id, default_branch, denominator_delta)
    (1, "P0-01", "2026-12-09 sh603900", "disputed整日排除(默认)", -1),
    (2, "P0-01", "2026-12-09 sz001234", "disputed整日排除(默认)", -1),
    (3, "P0-01", "2026-12-09 sz002999", "disputed整日排除(默认)", -1),
    (4, "P0-02", "2026-12-03 sz002942", "void排除(默认)", -1),
    (5, "P0-03", "2026-12-08 sz001234", "定版19.72收盘(entry_price=19.72,type=close)", 0),
]
DENOM_BEFORE = 15          # 唯一15组合（沿2917）
DENOM_AFTER_DEFAULT = 11   # 全默认走向 15->11（沿2917）
CLOSED_TRADES = 0          # 已平仓0笔（沿2917）
REALIZED_IMPACT = 0        # 已实现影响0（沿2917）
ENTRY_CLOSE = 19.72        # P0-03 定版收盘，price_source未核实（沿2917）
REF_OPEN = 20.00           # 20.00 降 ref_open（沿2917）
APPEND_FIELDS = ["supersedes_id", "reason", "corrected_at", "caliber_version=v2-2896"]
# 验收重跑 5 条在干跑中的位置（沿2917 清单，命令原文照引）
ACCEPTANCE = [
    (1, "python research/helper/2917_纸面P0执行准备/run.py", "干跑前基线:CHECKS全True、formal_pass=0"),
    (2, "python research/helper/2912_纸面P0裁定/run.py", "干跑前基线:复核P0=3/P1=13/P2=32/total=48"),
    (3, "python research/helper/2902_纸面校验全量/run.py", "干跑前基线:48错(实质16+字段缺口32);干跑后与最新视图对照"),
    (4, "python <2896校验器:路径未核实> --view latest", "干跑后对副本最新视图:P0三类错误=0或disputed/void已排除并留证据"),
    (5, "python <修正视图校验脚本:待建未核实>", "干跑后对副本:未建成前不得宣称修复完成"),
]
ROLLBACK = [
    "任一步断言失败:立即停,不继续后续行,不把副本任何行拷回正式台账",
    "删除整个临时副本目录(含DRYRUN产物),正式台账零写入、零status变更",
    "失败原因+失败步号+断言名写入干跑日志(DRYRUN),修正设计后从副本重建全量重跑,不在失败副本上续跑",
    "证据缺失不算干跑失败:按2917默认disputed/void走向继续,分支留痕",
]
ISOLATION = [
    "副本建立:正式台账只读快照拷入临时目录(快照方式/正式路径未核实,执行轮定),副本文件名加DRYRUN_前缀",
    "隔离:干跑进程只打开副本路径;正式路径不出现在干跑写操作中;副本与正式目录不同文件系统位置(临时目录)",
    "每行追加行含DRYRUN标记字段 dry_run=true,防误入正式台账后可识别剔除",
    "干跑结束无论成败删除副本;结论只留日志/报告,不留可误用的修正行文件",
]


def strip_status(row):
    return {k: v for k, v in row.items() if k != "status"}


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def simulate():
    """临时目录模拟：15组合占位台账 -> 5行干跑 -> 断言。返回 checks dict。"""
    checks = {}
    with tempfile.TemporaryDirectory(prefix="DRYRUN_2922_") as td:
        # 副本建立：5冻结行(沿2917) + 10占位组合(模拟占位,非真实行,标DRYRUN)
        base = [{"row_id": r[2], "status": "active", "dry_run": True} for r in DRYRUN_ORDER]
        base += [{"row_id": f"DRYRUN_PLACEHOLDER_{i:02d}", "status": "active", "dry_run": True}
                 for i in range(6, 16)]
        assert len(base) == DENOM_BEFORE
        copy_path = os.path.join(td, "DRYRUN_ledger_copy.json")
        with open(copy_path, "w", encoding="utf-8") as f:
            json.dump(base, f, ensure_ascii=False)
        before_hash = {r["row_id"]: digest(strip_status(r)) for r in base}

        # 逐行干跑（默认分支）：旧行仅改 status，修正行 append-only 追加
        rows = json.load(open(copy_path, encoding="utf-8"))
        appended = []
        denom = DENOM_BEFORE
        for step, p0, row_id, branch, delta in DRYRUN_ORDER:
            target = next(r for r in rows if r["row_id"] == row_id)
            if p0 == "P0-01":
                target["status"] = "disputed"
            elif p0 == "P0-02":
                target["status"] = "void"
            else:  # P0-03 定版，不改 status 走向，分母不变
                pass
            appended.append({
                "row_id": f"DRYRUN_APPEND_{step}", "supersedes_id": row_id,
                "reason": f"{p0} {branch}", "corrected_at": "DRYRUN",
                "caliber_version": "v2-2896", "dry_run": True,
                **({"entry_price": ENTRY_CLOSE, "entry_type": "close", "ref_open": REF_OPEN}
                   if p0 == "P0-03" else {}),
            })
            denom += delta
            # 每步断言
            assert digest(strip_status(target)) == before_hash[row_id], f"step{step}旧行除status被改"
        with open(copy_path, "w", encoding="utf-8") as f:
            json.dump(rows + appended, f, ensure_ascii=False)

        final = json.load(open(copy_path, encoding="utf-8"))
        old_rows, new_rows = final[:DENOM_BEFORE], final[DENOM_BEFORE:]
        checks["append_only_new_rows"] = len(new_rows) == 5 and all(
            all(k.split("=")[0] in r for k in APPEND_FIELDS) for r in new_rows)
        checks["old_rows_except_status_unchanged"] = all(
            digest(strip_status(r)) == before_hash[r["row_id"]] for r in old_rows)
        excluded = [r for r in old_rows if r["status"] in ("disputed", "void")]
        in_denom = [r for r in old_rows if r["status"] not in ("disputed", "void")]
        checks["disputed_void_not_in_denominator"] = (
            len(excluded) == 4 and all(r not in in_denom for r in excluded))
        checks["denominator_15_to_11"] = denom == DENOM_AFTER_DEFAULT == len(in_denom)
        checks["p0_01_whole_day_same_direction"] = all(
            next(r for r in old_rows if r["row_id"] == rid)["status"] == "disputed"
            for rid in ("2026-12-09 sh603900", "2026-12-09 sz001234", "2026-12-09 sz002999"))
        p003 = new_rows[-1]
        checks["p0_03_entry_19.72_close"] = (
            p003["entry_price"] == ENTRY_CLOSE and p003["entry_type"] == "close"
            and p003["ref_open"] == REF_OPEN)
        checks["dryrun_marked"] = all(r.get("dry_run") is True for r in final)
        checks["copy_isolated_in_tempdir"] = copy_path.startswith(td)
    checks["copy_deleted_after"] = not os.path.exists(td)

    # 失败回滚模拟：注入断言失败 -> 删副本 -> 无产物残留
    td2 = tempfile.mkdtemp(prefix="DRYRUN_2922_FAIL_")
    try:
        with open(os.path.join(td2, "DRYRUN_partial.json"), "w") as f:
            f.write("{}")
        raise AssertionError("DRYRUN injected failure")
    except AssertionError:
        shutil.rmtree(td2)  # 回滚=删副本,不入正式台账
    checks["rollback_deletes_copy"] = not os.path.exists(td2)
    return checks


def main():
    sim = simulate()
    diff_pct = (ENTRY_CLOSE / REF_OPEN - 1) * 100          # 沿2917: -1.40%
    coef = 1 / ENTRY_CLOSE - 1 / REF_OPEN                  # 沿2917: 0.000710/元
    checks = {
        "order_5_rows": len(DRYRUN_ORDER) == 5,
        "denom_math": DENOM_BEFORE + sum(r[4] for r in DRYRUN_ORDER) == DENOM_AFTER_DEFAULT,
        "acceptance_5": len(ACCEPTANCE) == 5,
        "rollback_listed": len(ROLLBACK) == 4,
        "isolation_listed": len(ISOLATION) == 4,
        "diff_-1.40pct": abs(diff_pct - (-1.40)) < 0.01,
        "coef_0.000710": abs(coef - 0.000710) < 1e-6,
        **sim,
    }
    print("task=2922_纸面P0干跑设计")
    print("mode=DRYRUN_design_only_no_formal_ledger_touched")
    print(f"dryrun_order_rows={len(DRYRUN_ORDER)}")
    for step, p0, row_id, branch, delta in DRYRUN_ORDER:
        print(f"step{step}={p0} {row_id} -> {branch} denom_delta={delta}")
    print(f"denominator_before={DENOM_BEFORE}")
    print(f"denominator_after_default={DENOM_AFTER_DEFAULT}")
    print(f"closed_trades={CLOSED_TRADES}")
    print(f"realized_impact={REALIZED_IMPACT}")
    print(f"p0_03_entry_close={ENTRY_CLOSE} ref_open={REF_OPEN} diff_pct={diff_pct:.2f} coef={coef:.6f} price_source=未核实")
    print(f"acceptance_rerun_items={len(ACCEPTANCE)}")
    for n, cmd, pos in ACCEPTANCE:
        print(f"acceptance{n}={cmd} | {pos}")
    print(f"rollback_rules={len(ROLLBACK)}")
    print(f"isolation_rules={len(ISOLATION)}")
    for k, v in checks.items():
        print(f"check_{k}={v}")
    print(f"CHECKS_all_true={all(checks.values())}")
    print("formal_pass=0")
    assert all(checks.values())


if __name__ == "__main__":
    main()
