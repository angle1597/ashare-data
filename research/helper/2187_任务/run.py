#!/usr/bin/env python3
"""2187 停记矩阵入执行卡一致性枚举。

背景(父任务给定,本脚本不复核原文,未核实部分在 report 标注):
- 2183 停记矩阵(384 枚举唯一停/不停):A/B/盲区不停;C 首 FAIL 不停回退重跑;
  二次 FAIL 停分母/汇总/判停。
- 2184 加注卡(假设复验通过的加注文本):首 FAIL 停汇总 + 回退 <=1 次,二次 FAIL 才终态。
- 2176 单状态机(198 枚举恰一终态):二次 FAIL 落 NO_GO_REFUSE_DENOM。

合并语义(本项对表的前提,写明以便证伪):
  「首 FAIL 停汇总」= 暂停汇总待回退重跑(非终态停记);
  「停记」= 终态停分母/汇总/判停。两者若混为一义,表面冲突数单独计数(见 literal_surface)。
FAIL 指 C 区门 FAIL;A/B/盲区带 FAIL 计数、以及回退次数 >1 的组合为不可达/被卡禁止,
枚举中列出并排除出冲突判定,但单独计数,不静默丢弃。
"""
from itertools import product

ZONES = ["A", "B", "BLIND", "C"]          # BLIND = 盲区
FAILS = [0, 1, 2]                          # FAIL 计数(2 = 二次 FAIL)
TARGETS = ["DENOM", "SUMMARY", "JUDGE"]    # 分母 / 汇总 / 判停
ROLLBACKS = [0, 1, 2]                      # 已用回退次数(卡上限 1)


def reachable(zone, fail, rollback):
    """FAIL 只发生在 C 区门;回退上限 1 次,>1 被卡禁止。"""
    if zone != "C" and fail > 0:
        return False
    if rollback > 1:
        return False
    # 非 C / 未 FAIL 时不应已消耗回退
    if not (zone == "C" and fail >= 1) and rollback > 0:
        return False
    return True


def matrix_terminal_stop(zone, fail, target):
    """2183:仅 C 二次 FAIL 终态停记(分母/汇总/判停全停);其余不停。"""
    return zone == "C" and fail == 2


def card(zone, fail, target, rollback):
    """2184 加注卡动作。返回 (pause_summary, terminal, rollback_allowed)。"""
    pause_summary = zone == "C" and fail == 1 and target == "SUMMARY"
    terminal = zone == "C" and fail == 2
    rollback_allowed = zone == "C" and fail == 1 and rollback < 1
    return pause_summary, terminal, rollback_allowed


def machine(zone, fail, target):
    """2176:二次 FAIL 恰落 NO_GO_REFUSE_DENOM 终态;其余非该终态。
    返回 (is_no_go_terminal, refuse_denom)。"""
    is_no_go = zone == "C" and fail == 2
    refuse_denom = is_no_go and target == "DENOM"
    return is_no_go, refuse_denom


def disposition(zone, fail, target, rollback):
    """合并后唯一处置:CONTINUE / PAUSE_SUMMARY_ROLLBACK / TERMINAL_STOP。"""
    pause, terminal, _ = card(zone, fail, target, rollback)
    if terminal:
        return "TERMINAL_STOP"
    if pause:
        return "PAUSE_SUMMARY_ROLLBACK"
    return "CONTINUE"


def main():
    combos = list(product(ZONES, FAILS, TARGETS, ROLLBACKS))
    reach = [c for c in combos if reachable(*[c[0], c[1], c[3]])]
    unreach = [c for c in combos if c not in reach]

    conflicts = []          # 合并语义下真冲突
    literal_surface = []    # 若「停汇总」误读为终态停记的表面冲突
    disp_counts = {}
    checks = {
        "matrix_stop_eq_card_terminal": 0,
        "card_terminal_eq_machine_no_go": 0,
        "second_fail_all_targets_stop": 0,
        "second_fail_denom_refused": 0,
        "first_fail_not_terminal_rollback_le1": 0,
        "ab_blind_never_stop": 0,
        "exactly_one_disposition": 0,
    }

    for zone, fail, target, rollback in reach:
        m_stop = matrix_terminal_stop(zone, fail, target)
        pause, c_term, rb_ok = card(zone, fail, target, rollback)
        m_no_go, refuse = machine(zone, fail, target)
        disp = disposition(zone, fail, target, rollback)
        disp_counts[disp] = disp_counts.get(disp, 0) + 1
        tag = f"{zone}/fail{fail}/{target}/rb{rollback}"

        # 1 矩阵终态停记 == 卡终态
        checks["matrix_stop_eq_card_terminal"] += 1
        if m_stop != c_term:
            conflicts.append(f"{tag}: matrix_stop={m_stop} card_terminal={c_term}")
        # 2 卡终态 == 状态机 NO_GO_REFUSE_DENOM
        checks["card_terminal_eq_machine_no_go"] += 1
        if c_term != m_no_go:
            conflicts.append(f"{tag}: card_terminal={c_term} machine_no_go={m_no_go}")
        # 3 二次 FAIL 三目标全停
        if zone == "C" and fail == 2:
            checks["second_fail_all_targets_stop"] += 1
            if not (m_stop and c_term and m_no_go):
                conflicts.append(f"{tag}: second FAIL not fully stopped")
        # 4 二次 FAIL 分母被拒(与终态名 REFUSE_DENOM 对齐)
        if zone == "C" and fail == 2 and target == "DENOM":
            checks["second_fail_denom_refused"] += 1
            if not refuse:
                conflicts.append(f"{tag}: DENOM not refused at NO_GO terminal")
        # 5 首 FAIL:非终态、矩阵不停、回退 <=1 且可回退(未用满时)
        if zone == "C" and fail == 1:
            checks["first_fail_not_terminal_rollback_le1"] += 1
            if m_stop or c_term or m_no_go:
                conflicts.append(f"{tag}: first FAIL already terminal/stopped")
            if rollback > 1:
                conflicts.append(f"{tag}: rollback exceeds card cap 1")
            if rollback == 0 and not rb_ok:
                conflicts.append(f"{tag}: first FAIL rollback not allowed")
        # 6 A/B/盲区永不停、永不落 NO_GO
        if zone in ("A", "B", "BLIND"):
            checks["ab_blind_never_stop"] += 1
            if m_stop or c_term or m_no_go or pause:
                conflicts.append(f"{tag}: A/B/BLIND stopped or paused")
        # 7 恰一处置,且处置与三方一致
        checks["exactly_one_disposition"] += 1
        expect = ("TERMINAL_STOP" if c_term else
                  "PAUSE_SUMMARY_ROLLBACK" if pause else "CONTINUE")
        if disp != expect:
            conflicts.append(f"{tag}: disposition {disp} != {expect}")
        if disp == "TERMINAL_STOP" and not (m_stop and m_no_go):
            conflicts.append(f"{tag}: TERMINAL_STOP without matrix+machine agree")
        if disp == "PAUSE_SUMMARY_ROLLBACK" and (m_stop or m_no_go):
            conflicts.append(f"{tag}: pause but matrix/machine terminal")
        if disp == "CONTINUE" and (m_stop or c_term or m_no_go):
            conflicts.append(f"{tag}: CONTINUE but some party stops")

        # 表面冲突:若把「首FAIL停汇总」读成终态停记,则与矩阵「首FAIL不停」冲突
        if pause and not m_stop:
            literal_surface.append(tag)

    # 不可达组合分类计数(不静默丢弃)
    unreach_non_c_fail = sum(1 for z, f, t, r in unreach if z != "C" and f > 0)
    unreach_rb_over = sum(1 for z, f, t, r in unreach if r > 1)
    unreach_rb_unused = sum(1 for z, f, t, r in unreach
                            if r == 1 and not (z == "C" and f >= 1))

    print("2187 stop-matrix x annotated-card x state-machine consistency")
    print(f"combos_total={len(combos)} reachable={len(reach)} unreachable={len(unreach)}")
    print(f"unreachable_breakdown nonC_with_fail={unreach_non_c_fail} "
          f"rollback_over_cap={unreach_rb_over} rollback_without_fail={unreach_rb_unused} "
          f"(categories overlap, sum may exceed unreachable)")
    print(f"dispositions={dict(sorted(disp_counts.items()))}")
    for k, v in checks.items():
        print(f"check {k}: n={v}")
    print(f"conflicts_merged_semantics={len(conflicts)}")
    for c in conflicts:
        print(f"  CONFLICT {c}")
    print(f"literal_surface_pause_vs_matrix_notstop={len(literal_surface)} "
          f"(only if pause-summary misread as terminal stop-record)")
    for s in literal_surface:
        print(f"  SURFACE {s}")
    valid = len(conflicts) == 0
    print(f"verdict={'VALID conflicts=0' if valid else 'INVALID conflicts>0'} "
          f"under merged semantics: pause-summary != terminal stop-record; "
          f"second FAIL = TERMINAL_STOP = NO_GO_REFUSE_DENOM")
    print("formal_pass_candidates=0 (consistency check only, no strategy claim)")
    return 0 if valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
