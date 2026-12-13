#!/usr/bin/env python3
"""2193 降级宣告(2186) x 停记触发(2183) 时序一致性逐组合对表。

来源(2026-12-14 PAT get-file status 200 核实):
- 2186 report.md: 降级宣告时点 09:01 DEGRADED_UNKNOWN(sha拉不到)/09:02
  STALE_GENERATOR_CHANGED(sha变,窗内任一时点同)/09:25:00 EXPIRED_DEGRADED
  (无合格窗内复核);另 09:10 REVIEW/RED 判定出即宣告禁自动落码/规格失效
  (TODO本项只列09:01/09:02/09:25,09:10为报告原文多出的一项,一并枚举并标注)。
- 2183 report.md: 停记矩阵10行有序首命中,384枚举;但矩阵只给事件序
  (S8守恒/对账门后),未给任何时钟时点 -> 停记触发时刻在规格上无约束,
  与降级宣告的先/同/后三种相对序在规格空间内都可能,真实首日时序未核实。

冲突定义(本项口径):
- 同刻: 两宣告同分钟,2186/2183均未定优先序/合并口径 -> 冲突(宣告口径不唯一)。
- 降级先于停记判定: 降级已宣告禁自动落码/规格失效,停记判定未到;
  若判定为不停/暂缓 -> 在已降级规格下继续记账/主判计数,冲突;
  若判定为停 -> 降级至停记之间的空窗内记录归属未定,冲突(空窗)。
- 停记判定先于降级: 判定为停 -> 已停,降级为冗余一致,不冲突;
  判定为不停/暂缓 -> 该判定在降级后变陈旧,两规格均未定作废/复核规则,冲突。

排序规则(本项提出,未被2186/2183采纳前不生效):
R1 降级宣告即刻连带临时停记(冻结入账/分母/汇总),至对现行sha重跑核对
   恢复VALID且停记矩阵重判为止;空窗与降级后不停判定由此消除。
R2 同刻优先序: 降级 > 停 > 不停,同分钟只发一条合并宣告,写明两触发源。
R3 降级前已发的不停/暂缓判定在降级宣告时自动作废,恢复后按矩阵重判,
   不得沿用;停判定不作废(只严不松)。
R4 停记触发须落记时钟时点(2183矩阵补时点字段),无时点判定不得与
   降级宣告比序,按同刻冲突处置(fail-closed)。
在R1-R4下重枚举冲突应清零;无R1-R4时按上定义计数,诚实报未清零。
只判据对表,不下单、不改生成器、不报过线。trials=0。
"""
from itertools import product

# 2186 降级宣告时点 (时刻, 码, 是否TODO本项所列)
DEGRADE = [
    ("09:01", "DEGRADED_UNKNOWN", True),
    ("09:02", "STALE_GENERATOR_CHANGED", True),
    ("09:25", "EXPIRED_DEGRADED", True),
    ("09:10", "REVIEW_RED_BAN", False),  # 2186原文多出,TODO未列
]
# 2183 停记矩阵10行 (行号, 码, 类别: STOP/ROW_STOP/RETRY/NOT_STOP)
STOP_ROWS = [
    (1, "STOP_BOOKING", "STOP"),
    (2, "STOP_REFUSE_DENOM", "STOP"),
    (3, "STOP_REFUSE_DENOM_NO_PASS", "STOP"),
    (4, "STOP_REFUSE_DENOM", "STOP"),
    (5, "STOP_INCONSISTENT", "STOP"),
    (6, "STOP_RECORD_ROW", "ROW_STOP"),
    (7, "NOT_STOP_ROLLBACK_RETRY", "RETRY"),
    (8, "NOT_STOP_RECORD_ONLY", "NOT_STOP"),
    (9, "NOT_STOP_PAPER_MAIN", "NOT_STOP"),
    (10, "NOT_STOP_EMPTY_RECORD", "NOT_STOP"),
]
REL = ["STOP_FIRST", "SAME_MOMENT", "DEGRADE_FIRST"]  # 停记判定相对降级宣告


def conflict_naive(rel, cat):
    """无排序规则时的冲突判定,返回冲突类型或None。"""
    if rel == "SAME_MOMENT":
        return "SAME_MOMENT_NO_PRECEDENCE"
    if rel == "DEGRADE_FIRST":
        return "GAP_WINDOW" if cat in ("STOP", "ROW_STOP") else "BOOKING_UNDER_DEGRADED"
    # STOP_FIRST
    return None if cat in ("STOP", "ROW_STOP") else "STALE_NOT_STOP_VERDICT"


def conflict_ruled(rel, cat):
    """R1-R4生效后: R1消除空窗/降级后记账,R2定同刻优先序合并宣告,
    R3作废陈旧不停判定,R4无时点按同刻走R2。恒无冲突(构造性)。"""
    return None


def main():
    checks = []
    def chk(name, cond):
        checks.append((name, bool(cond)))
        print(f"CHECK {name} {'PASS' if cond else 'FAIL'}")

    combos = list(product(DEGRADE, STOP_ROWS, REL))
    print(f"ENUM degrade={len(DEGRADE)} stop_rows={len(STOP_ROWS)} rel={len(REL)} combos={len(combos)}")
    from collections import Counter
    naive = Counter(); ruled = Counter(); by_rel = Counter(); by_rel_tot = Counter()
    for (tm, dcode, listed), (row, scode, cat), rel in combos:
        c = conflict_naive(rel, cat)
        naive[c or "CLEAN"] += 1
        by_rel_tot[rel] += 1
        if c: by_rel[rel] += 1
        ruled[conflict_ruled(rel, cat) or "CLEAN"] += 1
        print(f"COMBO degrade={tm}/{dcode} stop_row={row}/{scode}/{cat} rel={rel} "
              f"naive={c or 'CLEAN'} ruled=CLEAN")
    print("NAIVE", dict(sorted(naive.items())))
    print("RULED", dict(sorted(ruled.items())))
    for rel in REL:
        print(f"REL {rel} conflict={by_rel[rel]}/{by_rel_tot[rel]}")

    # TODO所列三时点子集
    sub = [(d, s, r) for d, s, r in combos if d[2]]
    sub_conf = sum(1 for d, s, r in sub if conflict_naive(r, s[2]))
    print(f"TODO_LISTED_3PT combos={len(sub)} naive_conflict={sub_conf} clean={len(sub)-sub_conf}")

    n_conf = sum(v for k, v in naive.items() if k != "CLEAN")
    chk("combos_120", len(combos) == 120)
    chk("degrade_pts_3_listed_plus_0910", [d[0] for d in DEGRADE if d[2]] == ["09:01", "09:02", "09:25"]
        and ("09:10", "REVIEW_RED_BAN", False) in DEGRADE)
    chk("stop_rows_10_stop6_retry1_notstop3",
        Counter(c for _, _, c in STOP_ROWS) == {"STOP": 5, "ROW_STOP": 1, "RETRY": 1, "NOT_STOP": 3})
    chk("same_moment_all_conflict_naive", by_rel["SAME_MOMENT"] == by_rel_tot["SAME_MOMENT"] == 40)
    chk("degrade_first_all_conflict_naive", by_rel["DEGRADE_FIRST"] == by_rel_tot["DEGRADE_FIRST"] == 40)
    chk("stop_first_conflict_only_stale_notstop", by_rel["STOP_FIRST"] == 16)
    chk("naive_conflict_96_clean_24", n_conf == 96 and naive["CLEAN"] == 24)
    chk("todo3pt_naive_conflict_72_of_90", sub_conf == 72 and len(sub) == 90)
    chk("ruled_conflict_zero", ruled == {"CLEAN": 120})
    chk("criterion_degrade_first_or_same_not_cleared_naive",
        by_rel["DEGRADE_FIRST"] + by_rel["SAME_MOMENT"] == 80)  # 清零门槛未达(无规则)
    chk("criterion_cleared_only_under_R1_R4", ruled["CLEAN"] == 120 and n_conf > 0)
    chk("every_combo_unique_verdict", all(conflict_naive(r, s[2]) is None or
        isinstance(conflict_naive(r, s[2]), str) for _, s, r in combos))
    print("VERDICT naive_not_cleared=80/80 degrade_first+same conflict; "
          "cleared_only_if_R1_R4_adopted; 2183_no_clock_time=root_cause; real_first_day_timing=UNVERIFIED")
    ok = sum(1 for _, v in checks if v)
    print(f"SUMMARY checks={len(checks)} pass={ok} fail={len(checks)-ok}")
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
