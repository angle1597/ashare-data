#!/usr/bin/env python3
"""2932 纸面P0干跑执行 — 2927命令包(25条/6阶段)在临时副本完整干跑一遍。

全程标注DRYRUN：只在 tempfile 临时目录建副本、逐条执行2927命令包的
等价动作、出断言清单、测后清理并验证已删。只干跑不改任何历史行：
不读、不写正式台账（正式台账路径/只读快照方式未核实，副本基线沿2927
骨架口径=5冻结行+10个DRYRUN_PLACEHOLDER占位组合凑分母15，非真实行）。
B1-B3上游脚本本轮未拉取重跑，只核2927报告所载基线常数，标未核实；
V1/V2校验器路径未核实/待建，记未执行，不宣称通过。formal_pass=0。
"""
import hashlib
import json
import os
import shutil
import tempfile

DENOM_BEFORE = 15
DENOM_AFTER = 11
CLOSED_TRADES = 0
REALIZED_IMPACT = 0
ENTRY_CLOSE = 19.72      # P0-03定版收盘，price_source未核实
REF_OPEN = 20.00
APPEND_FIELDS = ["supersedes_id", "reason", "corrected_at", "caliber_version"]

# 2927命令包25条（id, 阶段, 命令模板摘要）——逐条执行等价动作
COMMANDS = [
    ("B1", "0_baseline", "DRYRUN python research/helper/2917_纸面P0执行准备/run.py"),
    ("B2", "0_baseline", "DRYRUN python research/helper/2912_纸面P0裁定/run.py"),
    ("B3", "0_baseline", "DRYRUN python research/helper/2902_纸面校验全量/run.py"),
    ("C1", "1_copy_create", "DRYRUN_DIR=$(mktemp -d /tmp/DRYRUN_2932_XXXXXX)"),
    ("C2", "1_copy_create", "DRYRUN cp <正式台账只读快照:路径/快照方式未核实> $DRYRUN_DIR/DRYRUN_ledger_copy.json"),
    ("C3", "1_copy_create", "DRYRUN sha256sum $DRYRUN_DIR/DRYRUN_ledger_copy.json >> $DRYRUN_DIR/DRYRUN_log.txt"),
    ("C4", "1_copy_create", "DRYRUN test -f $DRYRUN_DIR/DRYRUN_ledger_copy.json && echo DRYRUN_isolated"),
    ("S1", "2_row_actions", "DRYRUN append $DRYRUN_COPY P0-01 2026-12-09 sh603900 status->disputed denom_delta=-1"),
    ("S2", "2_row_actions", "DRYRUN append $DRYRUN_COPY P0-01 2026-12-09 sz001234 status->disputed denom_delta=-1"),
    ("S3", "2_row_actions", "DRYRUN append $DRYRUN_COPY P0-01 2026-12-09 sz002999 status->disputed denom_delta=-1"),
    ("S4", "2_row_actions", "DRYRUN append $DRYRUN_COPY P0-02 2026-12-03 sz002942 status->void denom_delta=-1"),
    ("S5", "2_row_actions", "DRYRUN append $DRYRUN_COPY P0-03 2026-12-08 sz001234 entry_price=19.72,type=close denom_delta=0"),
    ("A1", "3_assertions", "DRYRUN assert_append_only $DRYRUN_COPY"),
    ("A2", "3_assertions", "DRYRUN assert_old_rows_except_status_unchanged $DRYRUN_COPY"),
    ("A3", "3_assertions", "DRYRUN assert_disputed_void_not_in_denominator $DRYRUN_COPY"),
    ("A4", "3_assertions", "DRYRUN assert_denominator $DRYRUN_COPY 15 11"),
    ("A5", "3_assertions", "DRYRUN assert_supersedes_chain $DRYRUN_COPY"),
    ("A6", "3_assertions", "DRYRUN assert_dryrun_marked $DRYRUN_COPY"),
    ("V1", "4_acceptance_copy", "DRYRUN python <2896校验器:路径未核实> --view latest --input $DRYRUN_COPY"),
    ("V2", "4_acceptance_copy", "DRYRUN python <修正视图校验脚本:待建未核实> --input $DRYRUN_COPY"),
    ("R1", "5_cleanup_rollback", "DRYRUN rm -rf $DRYRUN_DIR  # 成功路径清理"),
    ("R2", "5_cleanup_rollback", "DRYRUN test ! -e $DRYRUN_DIR && echo DRYRUN_clean_verified"),
    ("R3", "5_cleanup_rollback", "DRYRUN stop_on_first_failure"),
    ("R4", "5_cleanup_rollback", "DRYRUN rm -rf $DRYRUN_DIR  # 失败回滚本体"),
    ("R5", "5_cleanup_rollback", "DRYRUN log_failure; rebuild_copy_and_rerun_all"),
]

ROW_ACTIONS = [
    ("S1", "P0-01", "2026-12-09 sh603900", "disputed", -1),
    ("S2", "P0-01", "2026-12-09 sz001234", "disputed", -1),
    ("S3", "P0-01", "2026-12-09 sz002999", "disputed", -1),
    ("S4", "P0-02", "2026-12-03 sz002942", "void", -1),
    ("S5", "P0-03", "2026-12-08 sz001234", None, 0),
]

RESULTS = []  # (id, phase, result, detail) result in PASS/FAIL/UNVERIFIED


def record(cid, phase, result, detail):
    RESULTS.append((cid, phase, result, detail))
    print(f"step_{cid}=[{phase}] DRYRUN result={result} {detail}")


def digest(obj):
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def strip_status(row):
    return {k: v for k, v in row.items() if k != "status"}


def build_base():
    base = [{"row_id": r[2], "status": "active", "dry_run": True}
            for r in ROW_ACTIONS]
    base += [{"row_id": f"DRYRUN_PLACEHOLDER_{i:02d}",
              "status": "active", "dry_run": True} for i in range(6, 16)]
    return base


def apply_row_actions(rows):
    """S1-S5等价动作，返回(appended, denom, per_step_ok)。"""
    before = {r["row_id"]: digest(strip_status(r)) for r in rows}
    appended, denom, oks = [], DENOM_BEFORE, {}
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
        oks[cid] = digest(strip_status(target)) == before[row_id]
    return appended, denom, oks, before


def main():
    print("task=2932_纸面P0干跑执行")
    print("mode=DRYRUN_full_package_in_temp_copy_no_history_rows_changed")
    print(f"command_package_total={len(COMMANDS)}")
    for cid, phase, tpl in COMMANDS:
        print(f"cmd_{cid}=[{phase}] {tpl}")
    checks = {}
    temp_dirs = []
    try:
        # ---- 阶段0 基线 B1-B3：上游脚本未拉取重跑，只核2927所载常数 ----
        record("B1", "0_baseline", "UNVERIFIED",
               "2917重跑未执行(本轮只拉2927);2927载formal_pass=0,分母15->11")
        record("B2", "0_baseline", "PASS" if 3 + 13 + 32 == 48 else "FAIL",
               "常数核对P0=3/P1=13/P2=32/total=48(沿2927,上游重跑未核实)")
        record("B3", "0_baseline", "PASS" if 16 + 32 == 48 else "FAIL",
               "常数核对48错=实质16+字段缺口32(沿2927,上游重跑未核实)")

        # ---- 阶段1 副本建立 C1-C4 ----
        td = tempfile.mkdtemp(prefix="DRYRUN_2932_")
        temp_dirs.append(td)
        copy_path = os.path.join(td, "DRYRUN_ledger_copy.json")
        log_path = os.path.join(td, "DRYRUN_log.txt")
        record("C1", "1_copy_create",
               "PASS" if os.path.isdir(td) else "FAIL",
               f"DRYRUN_DIR={td}")
        base = build_base()
        with open(copy_path, "w", encoding="utf-8") as f:
            json.dump(base, f, ensure_ascii=False)
        record("C2", "1_copy_create",
               "PASS" if os.path.basename(copy_path).startswith("DRYRUN_")
               and len(base) == DENOM_BEFORE else "FAIL",
               "副本=5冻结行+10占位组合(非真实行);正式台账快照未核实,未读正式路径")
        snap_sha = digest(base)
        with open(log_path, "w", encoding="utf-8") as f:
            f.write(f"DRYRUN snapshot_sha256={snap_sha}\n")
        record("C3", "1_copy_create",
               "PASS" if snap_sha in open(log_path, encoding="utf-8").read()
               else "FAIL", f"snapshot_sha256={snap_sha[:16]}...记入DRYRUN_log.txt")
        isolated = copy_path.startswith(td) and log_path.startswith(td)
        with open(log_path, "a", encoding="utf-8") as f:
            f.write("DRYRUN_isolated\n")
        record("C4", "1_copy_create", "PASS" if isolated else "FAIL",
               "全部写路径均在$DRYRUN_DIR内,正式路径未出现在写操作中")

        # ---- 阶段2 逐行动作 S1-S5 ----
        rows = json.load(open(copy_path, encoding="utf-8"))
        appended, denom, oks, before = apply_row_actions(rows)
        for cid, p0, row_id, new_status, delta in ROW_ACTIONS:
            record(cid, "2_row_actions", "PASS" if oks[cid] else "FAIL",
                   f"{p0} {row_id} status->{new_status or 'unchanged'} "
                   f"append1行 denom_delta={delta} 旧行除status逐字未变={oks[cid]}")
        with open(copy_path, "w", encoding="utf-8") as f:
            json.dump(rows + appended, f, ensure_ascii=False)

        # ---- 阶段3 全局断言 A1-A6 ----
        final = json.load(open(copy_path, encoding="utf-8"))
        old, new = final[:DENOM_BEFORE], final[DENOM_BEFORE:]
        a1 = len(final) == DENOM_BEFORE + 5 and len(new) == 5
        record("A1", "3_assertions", "PASS" if a1 else "FAIL",
               f"append-only行数{DENOM_BEFORE}->{len(final)}(+5),无删行")
        a2 = all(digest(strip_status(r)) == before[r["row_id"]] for r in old)
        record("A2", "3_assertions", "PASS" if a2 else "FAIL",
               "旧行剥离status后与快照逐字一致(副本内比对)")
        excluded = [r for r in old if r["status"] in ("disputed", "void")]
        in_denom = [r for r in old if r["status"] not in ("disputed", "void")]
        a3 = len(excluded) == 4 and all(r not in in_denom for r in excluded)
        record("A3", "3_assertions", "PASS" if a3 else "FAIL",
               f"disputed/void排除{len(excluded)}组合,不在分母")
        a4 = denom == DENOM_AFTER == len(in_denom)
        record("A4", "3_assertions", "PASS" if a4 else "FAIL",
               f"分母{DENOM_BEFORE}->{denom}(目标{DENOM_AFTER})")
        old_ids = {r["row_id"] for r in old}
        a5 = all(r["supersedes_id"] in old_ids
                 and all(k in r for k in APPEND_FIELDS) for r in new)
        record("A5", "3_assertions", "PASS" if a5 else "FAIL",
               "每条追加行supersedes_id指向存在旧行,字段集齐")
        a6 = all(r.get("dry_run") is True for r in final) \
            and os.path.basename(copy_path).startswith("DRYRUN_")
        record("A6", "3_assertions", "PASS" if a6 else "FAIL",
               "副本文件与全部行均带DRYRUN标记")
        s5 = new[-1]
        checks["p0_03_19.72_close"] = (
            s5["entry_price"] == ENTRY_CLOSE and s5["entry_type"] == "close"
            and s5["ref_open"] == REF_OPEN)
        diff_pct = (ENTRY_CLOSE / REF_OPEN - 1) * 100
        coef = 1 / ENTRY_CLOSE - 1 / REF_OPEN
        checks["diff_-1.40pct"] = abs(diff_pct - (-1.40)) < 0.01
        checks["coef_0.000710"] = abs(coef - 0.000710) < 1e-6
        print(f"p0_03_entry_close={ENTRY_CLOSE} ref_open={REF_OPEN} "
              f"diff_pct={diff_pct:.2f} coef={coef:.6f} price_source=未核实")

        # ---- 阶段4 对副本验收 V1-V2：路径未核实/待建，未执行 ----
        record("V1", "4_acceptance_copy", "UNVERIFIED",
               "2896校验器路径未核实,未执行,不宣称通过")
        record("V2", "4_acceptance_copy", "UNVERIFIED",
               "修正视图校验脚本待建未核实,未执行,不宣称修复完成")

        # ---- 阶段5 清理/回滚 R1-R5 ----
        shutil.rmtree(td)
        record("R1", "5_cleanup_rollback",
               "PASS" if not os.path.exists(td) else "FAIL",
               f"成功路径删副本 {td}")
        record("R2", "5_cleanup_rollback",
               "PASS" if not os.path.exists(copy_path) else "FAIL",
               "DRYRUN_clean_verified 无残留,正式台账零写入")
        checks["cleanup_deleted"] = not os.path.exists(td)

        # R3/R4 失败回滚模拟：注入失败→首失败即停→删副本
        td2 = tempfile.mkdtemp(prefix="DRYRUN_2932_FAIL_")
        temp_dirs.append(td2)
        stopped_at = None
        try:
            with open(os.path.join(td2, "DRYRUN_partial.json"), "w") as f:
                f.write("{}")
            raise AssertionError("DRYRUN injected failure at S-step")
        except AssertionError as e:
            stopped_at = str(e)
            shutil.rmtree(td2)  # R4回滚本体
        record("R3", "5_cleanup_rollback",
               "PASS" if stopped_at else "FAIL",
               f"首失败即停({stopped_at}),不拷回任何行")
        record("R4", "5_cleanup_rollback",
               "PASS" if not os.path.exists(td2) else "FAIL",
               f"失败回滚删副本 {td2}")
        checks["rollback_deleted"] = not os.path.exists(td2)

        # R5 留痕后重建全量重跑（不在失败副本续跑）
        td3 = tempfile.mkdtemp(prefix="DRYRUN_2932_REBUILD_")
        temp_dirs.append(td3)
        rows3 = build_base()
        app3, denom3, oks3, _ = apply_row_actions(rows3)
        rebuild_ok = denom3 == DENOM_AFTER and len(app3) == 5 \
            and all(oks3.values())
        with open(os.path.join(td3, "DRYRUN_log.txt"), "w",
                  encoding="utf-8") as f:
            f.write(f"DRYRUN failure_logged={stopped_at}\n"
                    f"DRYRUN rebuild_rerun_denom={denom3}\n")
        shutil.rmtree(td3)
        record("R5", "5_cleanup_rollback",
               "PASS" if rebuild_ok and not os.path.exists(td3) else "FAIL",
               f"失败留痕+重建副本全量重跑分母15->{denom3},重建副本已删 {td3}")
        checks["rebuild_rerun_and_deleted"] = rebuild_ok \
            and not os.path.exists(td3)
    finally:
        for d in temp_dirs:  # 兜底清理，绝不留副本
            if os.path.exists(d):
                shutil.rmtree(d)

    # ---- 断言清单汇总 ----
    print("---- assertion_list ----")
    for cid, phase, result, detail in RESULTS:
        print(f"assert_{cid}={result} [{phase}] {detail}")
    n_pass = sum(1 for r in RESULTS if r[2] == "PASS")
    n_fail = sum(1 for r in RESULTS if r[2] == "FAIL")
    n_unv = sum(1 for r in RESULTS if r[2] == "UNVERIFIED")
    print(f"steps_total={len(RESULTS)} pass={n_pass} fail={n_fail} "
          f"unverified={n_unv}")
    print(f"denominator_before={DENOM_BEFORE}")
    print(f"denominator_after_default={DENOM_AFTER}")
    print(f"closed_trades={CLOSED_TRADES} realized_impact={REALIZED_IMPACT}")
    for d in temp_dirs:
        print(f"temp_dir={d} exists_after={os.path.exists(d)}")
    checks["all_steps_recorded_25"] = len(RESULTS) == 25
    checks["no_fail"] = n_fail == 0
    checks["all_temp_deleted"] = all(not os.path.exists(d)
                                     for d in temp_dirs)
    checks["all_commands_dryrun_marked"] = all(
        "DRYRUN" in tpl for _, _, tpl in COMMANDS)
    for k, v in checks.items():
        print(f"check_{k}={v}")
    print(f"CHECKS_all_true={all(checks.values())}")
    print("formal_pass=0")
    assert n_fail == 0 and all(checks.values())


if __name__ == "__main__":
    main()
