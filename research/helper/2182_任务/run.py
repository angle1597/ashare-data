#!/usr/bin/env python3
# 2182 锚点GREEN有效期判据干跑: 只规格不改生成器, 纯本地构造, 不联网不下单.
# 基线(2177, PAT status200核对): 2129生成器 research/helper/2129_任务/run.py
#   blob sha=1f77c24c1b761660e37f705ebbaaf385f1ba8c6d, 三锚310/314/315全GREEN,
#   UNVERIFIED总数4, 2177完成2026-12-14 03:24(+08). 2172补丁规格P1-P4.
# 本规格设定(非源事实): 首日=2026-12-14(2178开盘前执行卡同日);
#   首日前最后一次复核窗 W=[2026-12-14T09:00,09:25)+08:00
#   (09:00盘前/09:25竞价责任时点, 沿2178时点); 过期界 E=09:25.
#   窗内复核GREEN/AMBER且复核sha==现行生成器sha -> 首日当日有效;
#   生成器文件sha任一变化(任一触及该文件的提交) -> 立即STALE, 不论改动大小;
#   不触及该文件的提交sha不变 -> 不触发; sha未知/拉取失败/时间无时区 -> fail-closed降级.
# 自动降级: EXPIRED/STALE/UNKNOWN -> 2172规格降为观察, 禁自动落码、禁引旧GREEN作有效证据,
#   须重跑2177式逐锚核对; 复核REVIEW->禁自动落码人工复核; RED->规格失效须重出(沿2177).
#   E后补复核只恢复后续使用, 不追溯首日资格.
from datetime import datetime, timezone, timedelta
from itertools import product

TZ = timezone(timedelta(hours=8))
SHA0 = "1f77c24c1b761660e37f705ebbaaf385f1ba8c6d"  # 2177核对时2129 run.py blob sha
T0 = datetime(2026, 12, 14, 3, 24, tzinfo=TZ)       # 2177 GREEN时点
W0 = datetime(2026, 12, 14, 9, 0, tzinfo=TZ)        # 最后复核窗起
E = datetime(2026, 12, 14, 9, 25, tzinfo=TZ)        # 过期界(窗止, 不含)
DAY_END = datetime(2026, 12, 14, 15, 0, tzinfo=TZ)  # 首日有效止(窗内复核后)

# 输入: now(datetime|None), cur_sha(str|None未知), verified_sha(最近一次GREEN/AMBER复核所对sha,
#   初始=SHA0), recheck=None|dict(t, result in GREEN/AMBER/REVIEW/RED, sha)
# 有序首命中 -> 唯一状态. 返回 (state, action)
def judge(now, cur_sha, verified_sha=SHA0, recheck=None):
    # 1 未知输入 fail-closed: 不假设未变
    if now is None or now.tzinfo is None or not cur_sha or not verified_sha:
        return "DEGRADED_UNKNOWN", "no_auto_apply_rerun_2177"
    # 2 最近复核结论优先: RED/REVIEW 不恢复
    if recheck is not None:
        if recheck.get("t") is None or recheck["t"].tzinfo is None or not recheck.get("sha"):
            return "DEGRADED_UNKNOWN", "no_auto_apply_rerun_2177"
        if recheck["result"] == "RED":
            return "INVALID_RED", "spec_invalid_reissue_no_fuzzy_no_global_replace"
        if recheck["result"] == "REVIEW":
            return "REVIEW_NO_AUTO_APPLY", "manual_review_context_then_rejudge"
        if recheck["result"] not in ("GREEN", "AMBER"):
            return "DEGRADED_UNKNOWN", "no_auto_apply_rerun_2177"
        # GREEN/AMBER 但对的不是现行sha -> 对现行文本无效(旧sha复核不算)
        if recheck["sha"] != cur_sha:
            return "STALE_GENERATOR_CHANGED", "no_auto_apply_rerun_2177_on_current_sha"
        if W0 <= recheck["t"] < E:  # 窗内合格最后复核
            if now < DAY_END:
                return ("VALID_GREEN_FIRST_DAY" if recheck["result"] == "GREEN"
                        else "VALID_AMBER_RELOCATE_FIRST_DAY"), "spec_valid_apply_by_exact_text"
            return "EXPIRED_DEGRADED", "no_auto_apply_first_day_validity_ended_rerun_2177"
        if recheck["t"] >= E:  # 迟到复核: 只恢复后续, 不追溯首日
            return "VALID_NEXT_USE_ONLY", "spec_valid_for_next_use_first_day_missed"
        # 窗前复核(GREEN/AMBER且sha合): 更新verified基线, 继续走时点判据
        verified_sha = recheck["sha"]
    # 3 生成器变更触发: sha与最近验证sha不一致 -> 立即STALE(哪怕只改注释)
    if cur_sha != verified_sha:
        return "STALE_GENERATOR_CHANGED", "no_auto_apply_rerun_2177_on_current_sha"
    # 4 时点触发: 过期未复核 -> 自动降级; 窗内未复核 -> 到期必复核, 复核前禁落码
    if now >= E:
        return "EXPIRED_DEGRADED", "no_auto_apply_rerun_2177_final_recheck_missed"
    if now >= W0:
        return "DUE_FINAL_RECHECK", "recheck_now_no_apply_until_green_or_amber"
    # 5 未过期且sha未变
    return "VALID_GREEN", "spec_valid_until_sha_change_or_final_window"

def T(h, m, s=0):
    return datetime(2026, 12, 14, h, m, s, tzinfo=TZ)

SHA1 = "0" * 40  # 构造的变更后sha(非真实提交)
cases = []  # (name, got_state, want_state)
def case(name, want, *a, **k):
    got, act = judge(*a, **k)
    cases.append((name, got, want, act))
    print(f"{'PASS' if got==want else 'FAIL'} {name} got={got} want={want} action={act}")

print(f"BASE2182 sha0={SHA0} t0={T0.isoformat()} window=[{W0.isoformat()},{E.isoformat()})")
# 主矩阵: 未过期 / 生成器变更 / 过期未复核 / 复核后恢复
case("M1_unexpired_sha_same_before_window", "VALID_GREEN", T(8, 0), SHA0)
case("M2_generator_changed_before_window", "STALE_GENERATOR_CHANGED", T(8, 0), SHA1)
case("M3_in_window_no_recheck_yet", "DUE_FINAL_RECHECK", T(9, 10), SHA0)
case("M4_expired_no_final_recheck", "EXPIRED_DEGRADED", T(9, 25), SHA0)
case("M5_recheck_green_in_window_restores", "VALID_GREEN_FIRST_DAY", T(9, 26), SHA0,
     recheck=dict(t=T(9, 10), result="GREEN", sha=SHA0))
case("M6_recheck_after_change_new_sha_restores", "VALID_GREEN_FIRST_DAY", T(9, 26), SHA1,
     recheck=dict(t=T(9, 10), result="GREEN", sha=SHA1))
# 负测试/边界
case("N1_comment_only_change_still_stale", "STALE_GENERATOR_CHANGED", T(4, 0), SHA1)  # sha变即触发, 不判语义大小
case("N2_commit_not_touching_generator_no_trigger", "VALID_GREEN", T(8, 59, 59), SHA0)  # sha不变=未触及该文件
case("N3_unknown_sha_fetch_failed_fail_closed", "DEGRADED_UNKNOWN", T(8, 0), None)
case("N4_naive_time_fail_closed", "DEGRADED_UNKNOWN", datetime(2026, 12, 14, 8, 0), SHA0)
case("N5_recheck_on_old_sha_not_count", "STALE_GENERATOR_CHANGED", T(9, 26), SHA1,
     recheck=dict(t=T(9, 10), result="GREEN", sha=SHA0))
case("N6_recheck_review_no_restore", "REVIEW_NO_AUTO_APPLY", T(9, 26), SHA0,
     recheck=dict(t=T(9, 10), result="REVIEW", sha=SHA0))
case("N7_recheck_red_invalid", "INVALID_RED", T(9, 26), SHA0,
     recheck=dict(t=T(9, 10), result="RED", sha=SHA0))
case("N8_late_recheck_no_retroactive_first_day", "VALID_NEXT_USE_ONLY", T(10, 0), SHA0,
     recheck=dict(t=T(9, 40), result="GREEN", sha=SHA0))
case("N9_pre_window_recheck_does_not_satisfy_final", "EXPIRED_DEGRADED", T(9, 25), SHA0,
     recheck=dict(t=T(8, 30), result="GREEN", sha=SHA0))
case("N10_amber_in_window_valid_relocate", "VALID_AMBER_RELOCATE_FIRST_DAY", T(9, 26), SHA1,
     recheck=dict(t=T(9, 5), result="AMBER", sha=SHA1))
case("N11_boundary_0900_window_start_due", "DUE_FINAL_RECHECK", T(9, 0), SHA0)
case("N12_boundary_092459_still_due_not_expired", "DUE_FINAL_RECHECK", T(9, 24, 59), SHA0)
case("N13_first_day_validity_ends_1500", "EXPIRED_DEGRADED", T(15, 0), SHA0,
     recheck=dict(t=T(9, 10), result="GREEN", sha=SHA0))
case("N14_bogus_recheck_result_fail_closed", "DEGRADED_UNKNOWN", T(9, 26), SHA0,
     recheck=dict(t=T(9, 10), result="MAYBE", sha=SHA0))

# 全枚举唯一性: phase x sha x recheck种类, 每组合恰一状态且在已知集内
KNOWN = {"VALID_GREEN", "VALID_GREEN_FIRST_DAY", "VALID_AMBER_RELOCATE_FIRST_DAY",
         "VALID_NEXT_USE_ONLY", "DUE_FINAL_RECHECK", "EXPIRED_DEGRADED",
         "STALE_GENERATOR_CHANGED", "REVIEW_NO_AUTO_APPLY", "INVALID_RED", "DEGRADED_UNKNOWN"}
nows = [T(8, 0), T(9, 10), T(9, 26), T(16, 0)]
shas = [SHA0, SHA1, None]
rechecks = [None,
            dict(t=T(8, 30), result="GREEN", sha=SHA0),
            dict(t=T(9, 10), result="GREEN", sha=SHA0),
            dict(t=T(9, 10), result="GREEN", sha=SHA1),
            dict(t=T(9, 10), result="AMBER", sha=SHA1),
            dict(t=T(9, 40), result="GREEN", sha=SHA0),
            dict(t=T(9, 10), result="REVIEW", sha=SHA0),
            dict(t=T(9, 10), result="RED", sha=SHA0)]
enum = [judge(n, s, SHA0, r)[0] for n, s, r in product(nows, shas, rechecks)]
from collections import Counter
print(f"ENUM2182 combos={len(enum)} states={dict(sorted(Counter(enum).items()))}")

checks = []
def ck(name, cond):
    checks.append(bool(cond)); print(f"{'PASS' if cond else 'FAIL'} {name}")
ck("main_matrix_6_of_6", all(g == w for _, g, w, _ in cases[:6]))
ck("negatives_14_of_14", all(g == w for _, g, w, _ in cases[6:]) and len(cases) == 20)
ck("enum_all_single_known_state", len(enum) == 96 and set(enum) <= KNOWN)
ck("enum_no_valid_when_sha_unknown", all(
    judge(n, None, SHA0, r)[0] == "DEGRADED_UNKNOWN" for n in nows for r in rechecks))
ck("expired_and_stale_actions_forbid_auto_apply", all(
    "no_auto_apply" in a or "reissue" in a or "manual" in a
    for _, g, _, a in cases if g in ("EXPIRED_DEGRADED", "STALE_GENERATOR_CHANGED",
                                     "DEGRADED_UNKNOWN", "INVALID_RED", "REVIEW_NO_AUTO_APPLY")))
ck("valid_states_only_with_matching_sha", all(
    not judge(n, SHA1, SHA0, r)[0].startswith("VALID") or (r and r.get("sha") == SHA1)
    for n in nows for r in rechecks))
print(f"SUMMARY checks={len(checks)} pass={sum(checks)} fail={len(checks)-sum(checks)}")
assert all(checks) and all(g == w for _, g, w, _ in cases)
