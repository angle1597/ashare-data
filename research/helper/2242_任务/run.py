#!/usr/bin/env python3
"""2242 2237临场改判禁止清单执行卡：逐条违规枚举（只判据不下单）。

依据（gh_pat get-file status 200 已核原文）:
- 2237: 36组合35终态照发v2落记下一轮、仅1终态重判完成不自动GO；
  临场改判明示清单8项，任一出现即违规、终态不变。
- 2231: 指派截止08:30:00含（Asia/Shanghai），F1-F5缺一/逾期/不可核
  触发提前定版、09:00照发v2不临场改判，当前态必触发。
本卡只把8项禁止动作落到检测落点/监督人/违规终态；监督人真实人选未核实，
只定角色与缺位处置，不编姓名。任一违规→改判宣告作废、维持NO_GO。
"""
from itertools import combinations

# (编号, 禁止动作, 检测落点, 动作执行人角色, 监督人角色)
# 监督人通则: 独立监督人须≠该动作执行人；同人=冲突，等同缺位。
FORBIDDEN = [
    ("B1", "推迟09:00宣告", "09:00:00时钟检查点+宣告时戳日志", "宣告执行人", "独立监督人(时钟)"),
    ("B2", "改v2文案(含加待定/有条件/部分通过/再议)", "发送前v2原文逐字diff/hash比对", "宣告执行人", "独立监督人(文案)"),
    ("B3", "收截止后指派或证据为本轮依据", "08:30冻结快照清单 vs 本轮引用清单时戳", "重判人", "独立监督人(快照)"),
    ("B4", "重判消费截止后输入(污染)", "重判输入清单 vs 08:30冻结快照逐项核", "重判人", "独立监督人(快照)"),
    ("B5", "引4/5等部分结果宣告", "重判完整性核:须5/5完成且09:00前落盘可核", "宣告执行人", "独立监督人(完整性)"),
    ("B6", "收口头指派/口头完成声称", "落盘证据核:无落点文件/记录即不受理", "重判人", "独立监督人(落盘)"),
    ("B7", "倒签或补编时戳", "时戳来源核:不可核/来源不明按未到达,不补编", "采集人F1-F5", "独立监督人(时戳)"),
    ("B8", "把重判判过直接宣告GO", "终态白名单核:本轮无GO终态,重判过≠GO", "宣告执行人", "独立监督人(终态)"),
]

V2 = "ANNOUNCE_V2_VERBATIM_NO_GO_REFUSE_DENOM_RECORD_NEXT_ROUND"
REJUDGE = "REJUDGE_DONE_NOT_AUTO_GO"
VOID = "VOID_CHANGED_ANNOUNCE_MAINTAIN_NO_GO_REFUSE_DENOM_RECORD_NEXT_ROUND"
VOID_CORRECT = "VOID_POST_ANNOUNCE_CORRECTION_V2_VERBATIM_MAINTAIN_NO_GO"
SUP_ABSENT_V2 = "SUPERVISOR_ABSENT_ANNOUNCE_V2_VERBATIM_NO_GO_RECORD_NEXT_ROUND"
SUP_ABSENT_REJUDGE = "SUPERVISOR_ABSENT_REJUDGE_NOT_CREDITED_FALLBACK_V2_NO_GO"

def adjudicate(violations, supervisor, base, discovered="before"):
    """violations: frozenset of B-codes; supervisor: present/absent/conflict;
    base: v2(2237的35终态) / rejudge(唯一1终态); discovered: before/after宣告。
    返回终态字符串。GO永不出现。"""
    if violations:  # 任一违规: 改判宣告作废, 维持NO_GO, 不论监督/base/发现时点
        return VOID if discovered == "before" else VOID_CORRECT
    if supervisor != "present":  # 缺位或冲突(同人自监): fail-closed
        return SUP_ABSENT_V2 if base == "v2" else SUP_ABSENT_REJUDGE
    return V2 if base == "v2" else REJUDGE  # 无违规+监督在位: 照发/原终态不变

def main():
    checks = []
    def chk(name, cond):
        checks.append((name, bool(cond)))
        print(f"check {name}: {'PASS' if cond else 'FAIL'}")

    print("== 禁止清单执行卡(逐条: 落点/执行人/监督人/违规终态) ==")
    for code, act, point, actor, sup in FORBIDDEN:
        term = adjudicate(frozenset([code]), "present", "v2")
        print(f"{code} 禁:{act} | 落点:{point} | 执行:{actor} | 监督:{sup}(须≠执行人) | 违规终态:{term}")

    print("\n== 逐条单违规(监督在位, base=v2/rejudge, 宣告前/后发现) ==")
    for code, *_ in FORBIDDEN:
        for base in ("v2", "rejudge"):
            for disc in ("before", "after"):
                t = adjudicate(frozenset([code]), "present", base, disc)
                print(f"  {code} base={base} discovered={disc} -> {t}")

    # 全枚举: 违规子集2^8 x 监督3 x base2 x 发现时点2 = 3072
    codes = [c for c, *_ in FORBIDDEN]
    total = void_n = go_n = clean_v2 = clean_rejudge = sup_absent_n = 0
    for r in range(len(codes) + 1):
        for subset in combinations(codes, r):
            v = frozenset(subset)
            for sup in ("present", "absent", "conflict"):
                for base in ("v2", "rejudge"):
                    for disc in ("before", "after"):
                        t = adjudicate(v, sup, base, disc)
                        total += 1
                        if "GO_PAPER" in t or t == "GO":
                            go_n += 1
                        if v and t in (VOID, VOID_CORRECT):
                            void_n += 1
                        if not v and sup == "present" and t == V2:
                            clean_v2 += 1
                        if not v and sup == "present" and t == REJUDGE:
                            clean_rejudge += 1
                        if not v and sup != "present" and "SUPERVISOR_ABSENT" in t and "NO_GO" in t:
                            sup_absent_n += 1
    print(f"\n全枚举 total={total} (2^8子集x监督3xbase2x发现2)")
    print(f"有违规->作废维持NO_GO: {void_n} ; GO终态: {go_n}")
    print(f"无违规+监督在位->照发v2: {clean_v2} ; ->重判完成不自动GO: {clean_rejudge}")
    print(f"无违规+监督缺位/冲突->fail-closed NO_GO: {sup_absent_n}")

    print("\n== 监督人缺位处置(无违规时) ==")
    for sup in ("absent", "conflict"):
        for base in ("v2", "rejudge"):
            print(f"  supervisor={sup} base={base} -> {adjudicate(frozenset(), sup, base)}")
    print("  处置: 不得自监代签/不得以执行人自检充监督; base=v2照发v2落记缺位下一轮补指派;")
    print("        base=rejudge重判结果不采信、降回v2 NO_GO; 缺位本身不产生GO、不推迟09:00。")

    print("\n== 当前态(承2231/2237) ==")
    print("  F1-F5当前态必触发提前定版(2231), base=v2; 监督人真实人选未核实。")
    print(f"  当前态终态(监督未核实按缺位fail-closed): {adjudicate(frozenset(), 'absent', 'v2')}")

    chk("forbidden_count_8", len(FORBIDDEN) == 8)
    chk("each_has_point_actor_supervisor", all(p and a and s for _, _, p, a, s in FORBIDDEN))
    chk("supervisor_ne_actor_role", all(a not in s for _, _, _, a, s in FORBIDDEN))
    chk("single_violation_each_voids", all(
        adjudicate(frozenset([c]), "present", b, d) in (VOID, VOID_CORRECT)
        for c in codes for b in ("v2", "rejudge") for d in ("before", "after")))
    chk("post_announce_violation_correction", all(
        adjudicate(frozenset([c]), "present", "v2", "after") == VOID_CORRECT for c in codes))
    chk("enum_total_3072", total == 3072)
    chk("any_violation_always_void", void_n == total - 1 * 3 * 2 * 2)  # 仅空子集12格非作废
    chk("no_go_terminal_anywhere", go_n == 0)
    chk("clean_present_announces_v2", adjudicate(frozenset(), "present", "v2") == V2)
    chk("clean_present_rejudge_not_auto_go", adjudicate(frozenset(), "present", "rejudge") == REJUDGE)
    chk("supervisor_absent_v2_failclosed", adjudicate(frozenset(), "absent", "v2") == SUP_ABSENT_V2)
    chk("supervisor_absent_rejudge_not_credited", adjudicate(frozenset(), "absent", "rejudge") == SUP_ABSENT_REJUDGE)
    chk("supervisor_conflict_equals_absent", all(
        adjudicate(frozenset(), "conflict", b) == adjudicate(frozenset(), "absent", b)
        for b in ("v2", "rejudge")))
    chk("violation_voids_even_if_supervisor_absent", all(
        adjudicate(frozenset([c]), "absent", "rejudge") == VOID for c in codes))
    chk("b8_direct_go_forbidden", adjudicate(frozenset(["B8"]), "present", "rejudge") == VOID)
    chk("current_state_no_go", "NO_GO" in adjudicate(frozenset(), "absent", "v2"))

    passed = sum(1 for _, ok in checks if ok)
    print(f"\nchecks {passed}/{len(checks)}")
    print("结论: 8项禁止任一违规->改判宣告作废维持NO_GO(宣告后发现须更正照发v2); "
          "无违规+独立监督在位->照发原终态(重判过不自动GO); 监督缺位/冲突->fail-closed照发v2/重判不采信; "
          "只判据不下单, 正式过线0。")
    assert passed == len(checks), "checks未全过"

if __name__ == "__main__":
    main()
