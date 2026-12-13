#!/usr/bin/env python3
"""2186 锚点复核窗首日演练表干跑：2182 [09:00,09:25) 复核窗逐分钟动作 + 三情形唯一动作。
纯本地构造，不联网、不改生成器、不下单。基线沿 2177/2182。"""
from datetime import datetime, time, timedelta, timezone

TZ = timezone(timedelta(hours=8))
DAY = "2026-12-14"
SHA0 = "1f77c24c1b761660e37f705ebbaaf385f1ba8c6d"  # 2177 时 2129 生成器 blob sha
WIN_START = datetime.fromisoformat(f"{DAY}T09:00:00+08:00")
WIN_END = datetime.fromisoformat(f"{DAY}T09:25:00+08:00")  # 窗 [09:00,09:25)，09:25 整已出窗

# 逐分钟动作表：(时刻, 责任, 动作, 若未完成/异常的唯一处置)
SCHEDULE = [
    ("09:00", "主执行", "进窗宣告 DUE_FINAL_RECHECK；冻结基线 sha0/三锚310·314·315/UNVERIFIED=4；窗前复核不顶替", "未宣告也已进窗，禁落码"),
    ("09:01", "主执行", "PAT get-file 拉现行生成器 blob sha 并记录拉取时点", "拉不到/status非200 -> DEGRADED_UNKNOWN 立即宣告、禁落码"),
    ("09:02", "复核者", "现行 sha 与 sha0 比对", "任一不同 -> STALE_GENERATOR_CHANGED 立即宣告（不等09:25）、禁自动落码"),
    ("09:03", "复核者", "锚A1：310行落点调用精确文本唯一命中+行/上下文哈希", "缺失/重复/文本变=RED；仅行号移=AMBER；上下文变=REVIEW"),
    ("09:04", "复核者", "锚A1 判定落记（行号/哈希/等级）", "未落记视为未复核，仍 DUE、禁落码"),
    ("09:05", "复核者", "锚A3：314行打印字面 check_date=UNVERIFIED 精确唯一+哈希", "同09:03分级"),
    ("09:06", "复核者", "锚A3 判定落记", "未落记视为未复核，仍 DUE、禁落码"),
    ("09:07", "复核者", "锚A2：315行模板调用精确文本唯一命中+行/上下文哈希", "同09:03分级"),
    ("09:08", "复核者", "锚A2 判定落记", "未落记视为未复核，仍 DUE、禁落码"),
    ("09:09", "复核者", "全文件 UNVERIFIED 计数须=4", "≠4 -> RED，规格失效须重出"),
    ("09:10", "复核者", "汇总总判定 GREEN/AMBER/REVIEW/RED（取最重一级）", "判定不出 -> 仍 DUE、禁落码，不猜"),
    ("09:11", "主执行", "写复核记录：完成时点+所对 sha+总判定+三锚哈希", "无记录=无合格复核，09:25 照常降级"),
    ("09:12", "宣告", "按总判定宣告唯一状态（见判定函数）", "GREEN/AMBER且sha合才解除禁落码；其余维持禁止"),
    ("09:13", "主执行", "若已 VALID：落码前再拉一次 sha 防窗内变更；未 VALID：补跑缺项", "sha 再变 -> 立即 STALE，VALID 作废"),
    ("09:14", "复核者", "未完成项续跑/复核记录补全", "仍 DUE、禁落码"),
    ("09:15", "主执行", "进度自检：sha/三锚/计数/记录四项齐否，缺项点名", "缺任一 -> 仍 DUE、禁落码"),
    ("09:16", "复核者", "缺项补跑（只补缺，不重判已记项）", "仍 DUE、禁落码"),
    ("09:17", "主执行", "若 REVIEW：人工看邻行语义；若 RED/STALE：停自动路径", "REVIEW 未重判前禁自动落码；RED 须重出规格"),
    ("09:18", "复核者", "REVIEW 重判或维持；其余情形续补缺项", "无新合格判定 -> 状态不变"),
    ("09:19", "主执行", "二次 sha 拉取与比对（防窗内提交）", "变化 -> 立即 STALE 宣告"),
    ("09:20", "宣告", "未 VALID 则升级提醒：距降级宣告剩5分钟，点名缺项", "仍 DUE、禁落码，不延期"),
    ("09:21", "复核者", "最后补跑窗口：只做能在一分钟内落记的缺项", "做不完不算合格，不预支"),
    ("09:22", "主执行", "复核记录完整性终检（时点在窗内+sha合+判定合法）", "任一不合 -> 不合格，09:25 降级"),
    ("09:23", "宣告", "预宣告：合格则 VALID 持续至15:00或sha变；不合格则09:25降级", "预宣告不改变状态"),
    ("09:24", "主执行", "窗内最后一分钟：合格记录须在此分钟内完成落记（<09:25:00）", "09:25:00 起完成的一律迟到，不追溯首日"),
    ("09:25", "宣告", "出窗判定：有合格窗内复核 -> VALID 持续；无 -> EXPIRED_DEGRADED 降级宣告", "降级即禁自动落码；迟到复核只恢复后续 VALID_NEXT_USE_ONLY"),
]

def parse(hms):
    return datetime.fromisoformat(f"{DAY}T{hms}+08:00")

def decide(now, sha_state, recheck):
    """唯一动作判定（有序首命中，沿2182）。
    sha_state: same|changed|unknown；recheck: None 或 (完成时点datetime, 判定, 所对sha合bool)"""
    if sha_state == "unknown":
        return "DEGRADED_UNKNOWN", "announce_now_no_auto_apply_rerun_2177"
    if recheck is not None:
        done_at, verdict, sha_match = recheck
        if verdict not in ("GREEN", "AMBER", "REVIEW", "RED"):
            return "DEGRADED_UNKNOWN", "announce_now_no_auto_apply_rerun_2177"
        if verdict == "RED":
            return "INVALID_RED", "announce_now_spec_invalid_reissue"
        if verdict == "REVIEW":
            return "REVIEW_NO_AUTO_APPLY", "announce_now_manual_review_then_rejudge"
        if not sha_match or sha_state == "changed":
            return "STALE_GENERATOR_CHANGED", "announce_now_no_auto_apply_rerun_on_current_sha"
        if WIN_START <= done_at < WIN_END:
            s = "VALID_GREEN_FIRST_DAY" if verdict == "GREEN" else "VALID_AMBER_RELOCATE_FIRST_DAY"
            return s, "announce_valid_apply_by_exact_text_until_1500_or_sha_change"
        if done_at >= WIN_END:
            return "VALID_NEXT_USE_ONLY", "announce_late_no_retroactive_first_day"
        # 窗前复核不顶替最后复核：落到下面按时点判
    if sha_state == "changed":
        return "STALE_GENERATOR_CHANGED", "announce_now_no_auto_apply_rerun_on_current_sha"
    if now >= WIN_END:
        return "EXPIRED_DEGRADED", "announce_at_0925_no_auto_apply_final_recheck_missed"
    if now >= WIN_START:
        return "DUE_FINAL_RECHECK", "in_window_recheck_now_no_apply_until_green_or_amber"
    return "VALID_GREEN", "valid_until_sha_change_or_window_start"

checks = []
def chk(name, cond):
    checks.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name)

print(f"BASE2186 sha0={SHA0} anchors=310/314/315 unverified=4 window=[{WIN_START.isoformat()},{WIN_END.isoformat()})")
for t, who, act, fallback in SCHEDULE:
    print(f"SCHED {t} {who} {act} || {fallback}")

# 三情形干跑
cases = [
    # S1 sha未变三锚GREEN：09:10判定、09:11落记 -> VALID
    ("S1_sha_same_anchors_green_in_window", parse("09:12:00"), "same",
     (parse("09:11:00"), "GREEN", True), "VALID_GREEN_FIRST_DAY"),
    # S2 sha变：09:02比对发现 -> 立即STALE，不等09:25
    ("S2_sha_changed_stale_immediate_0902", parse("09:02:00"), "changed",
     None, "STALE_GENERATOR_CHANGED"),
    # S3 窗内未复核：09:20仍DUE，09:25整降级
    ("S3a_no_recheck_0920_still_due", parse("09:20:00"), "same",
     None, "DUE_FINAL_RECHECK"),
    ("S3b_no_recheck_0925_expired", parse("09:25:00"), "same",
     None, "EXPIRED_DEGRADED"),
    # 边界时点
    ("B1_0900_exact_window_start_due", parse("09:00:00"), "same",
     None, "DUE_FINAL_RECHECK"),
    ("B2_092459_still_due_not_expired", parse("09:24:59"), "same",
     None, "DUE_FINAL_RECHECK"),
    ("B3_092500_exact_expired", parse("09:25:00"), "same",
     None, "EXPIRED_DEGRADED"),
    ("B4_recheck_done_092459_valid", parse("09:25:00"), "same",
     (parse("09:24:59"), "GREEN", True), "VALID_GREEN_FIRST_DAY"),
    ("B5_recheck_done_092500_late_next_use_only", parse("09:25:00"), "same",
     (parse("09:25:00"), "GREEN", True), "VALID_NEXT_USE_ONLY"),
    ("B6_pre_window_recheck_085959_not_satisfy", parse("09:25:00"), "same",
     (parse("08:59:59"), "GREEN", True), "EXPIRED_DEGRADED"),
    ("B7_sha_unknown_fail_closed", parse("09:01:00"), "unknown",
     None, "DEGRADED_UNKNOWN"),
    ("B8_amber_in_window_valid_relocate", parse("09:12:00"), "same",
     (parse("09:11:00"), "AMBER", True), "VALID_AMBER_RELOCATE_FIRST_DAY"),
    ("B9_review_in_window_no_auto_apply", parse("09:12:00"), "same",
     (parse("09:11:00"), "REVIEW", True), "REVIEW_NO_AUTO_APPLY"),
    ("B10_sha_changes_after_valid_stale", parse("09:13:00"), "changed",
     (parse("09:11:00"), "GREEN", False), "STALE_GENERATOR_CHANGED"),
]
results = {}
for name, now, sha_state, recheck, want in cases:
    got, action = decide(now, sha_state, recheck)
    results[name] = got
    print(f"CASE {name} now={now.strftime('%H:%M:%S')} got={got} want={want} action={action}")
    chk(name, got == want)

# 动作表完整性：09:00..09:25 每分钟恰一行、责任与降级时点齐
minutes = [t for t, *_ in SCHEDULE]
expect = [(datetime(2026, 12, 14, 9, 0) + timedelta(minutes=i)).strftime("%H:%M") for i in range(26)]
chk("schedule_covers_0900_to_0925_each_minute_once", minutes == expect)
chk("schedule_every_row_has_owner_action_fallback",
    all(who and act and fb for _, who, act, fb in SCHEDULE))
chk("degrade_announce_points_present",
    any("STALE" in fb and t == "09:02" for t, _, _, fb in SCHEDULE)
    and any("EXPIRED_DEGRADED" in act and t == "09:25" for t, _, act, _ in SCHEDULE)
    and any("DEGRADED_UNKNOWN" in fb and t == "09:01" for t, _, _, fb in SCHEDULE))
# 唯一动作：全枚举 时点×sha×复核情形 每组合恰一已知状态
known = {"VALID_GREEN", "VALID_GREEN_FIRST_DAY", "VALID_AMBER_RELOCATE_FIRST_DAY",
         "VALID_NEXT_USE_ONLY", "DUE_FINAL_RECHECK", "EXPIRED_DEGRADED",
         "STALE_GENERATOR_CHANGED", "DEGRADED_UNKNOWN", "REVIEW_NO_AUTO_APPLY", "INVALID_RED"}
combos = 0
for now in [parse("08:59:59"), parse("09:00:00"), parse("09:12:00"), parse("09:24:59"), parse("09:25:00")]:
    for sha_state in ["same", "changed", "unknown"]:
        for recheck in [None,
                        (parse("08:59:59"), "GREEN", True),
                        (parse("09:11:00"), "GREEN", True),
                        (parse("09:11:00"), "AMBER", True),
                        (parse("09:11:00"), "REVIEW", True),
                        (parse("09:11:00"), "RED", True),
                        (parse("09:11:00"), "GREEN", False),
                        (parse("09:25:00"), "GREEN", True)]:
            got, action = decide(now, sha_state, recheck)
            assert got in known and action, (now, sha_state, recheck, got)
            combos += 1
print(f"ENUM2186 combos={combos} all_single_known_state=True")
chk("enum_all_single_known_state", combos == 120)
chk("no_valid_when_sha_unknown_or_changed",
    all(decide(parse("09:12:00"), s, (parse("09:11:00"), "GREEN", s == "same"))[0].startswith("VALID") == (s == "same")
        for s in ["same", "changed", "unknown"]))

npass = sum(1 for _, ok in checks if ok)
print(f"SUMMARY checks={len(checks)} pass={npass} fail={len(checks)-npass}")
assert npass == len(checks)
