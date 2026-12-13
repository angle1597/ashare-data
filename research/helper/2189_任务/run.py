#!/usr/bin/env python3
"""2189 加注卡原文暂停语义定版:2187条件性判定落字验收(只定版不改状态机)。

原文核实(PAT status 200,2026-12-14拉取):
- 2184 report.md sha 799757bef45a0c4721e01f9d198bfea442ab4a05
- 2187 report.md sha db74c6ec353bccdf256c7e5c5003a399ffbdeea6
- 2183 report.md sha 7b25807ce84fad38aa8af4ebeff9252eec8f8c71
以下常量为原文逐字摘录,供机检;定版句为本项落字,不改2176状态机/2183矩阵/2184语义。
"""
import itertools

# --- 2184 原文摘录(逐字) ---
ANNOT_SHORT_2184 = "首FAIL停汇总+回退≤1次、二次FAIL才终态"
LANDING_2184 = ("首FAIL只进中间态`INTERIM:STOP_SUMMARY_ROLLBACK->责任步:NO_DENOM_NO_S9`"
                "（停官方汇总/分母/判停，不给终态码、不入S9）")
# --- 2183 原文摘录(逐字):首FAIL行 ---
ROW7_2183 = "对账首FAIL（无更高序触发） | 不停（暂缓） | `NOT_STOP_ROLLBACK_RETRY`回退S6/S7重跑≤1次，重跑前不定终态、不出官方分母"
ROW2_2183 = "对账二次FAIL | 停 | `STOP_REFUSE_DENOM`停官方汇总/分母/判停，分母None，不入S9"
# --- 2187 原文摘录(逐字):2组表面冲突 ---
SURFACE_2187 = ["C/fail1/SUMMARY/rb0", "C/fail1/SUMMARY/rb1"]

# --- 本项定版句(落字,明示暂停语义) ---
FINAL_SENTENCE = "停汇总=暂停待回退≠终态停记（首FAIL停汇总仅暂停官方汇总待回退≤1次重跑，不给终态码、不入S9；终态停记仅二次FAIL落NO_GO_REFUSE_DENOM）"

checks = []
def chk(name, cond, detail=""):
    checks.append((name, bool(cond)))
    print(f"{'PASS' if cond else 'FAIL'} {name} {detail}".rstrip())

# 1) 原文实质已区分暂停vs终态(2187条件性前提核实)
chk("orig_2184_short_has_rollback_and_second_terminal",
    "回退≤1次" in ANNOT_SHORT_2184 and "二次FAIL才终态" in ANNOT_SHORT_2184, ANNOT_SHORT_2184)
chk("orig_2184_landing_interim_no_terminal_code",
    "中间态" in LANDING_2184 and "不给终态码" in LANDING_2184 and "不入S9" in LANDING_2184)
chk("orig_2184_short_alone_lacks_explicit_pause_ne_terminal",
    "暂停" not in ANNOT_SHORT_2184 and "≠终态停记" not in ANNOT_SHORT_2184,
    "短句本身未明示,须定版句补明(实质区分在落地语义段)")
chk("orig_2183_first_fail_not_stop_rollback",
    "不停（暂缓）" in ROW7_2183 and "重跑前不定终态" in ROW7_2183)
chk("orig_2183_second_fail_terminal_stop", "二次FAIL | 停" in ROW2_2183)
chk("final_sentence_explicit_pause_ne_terminal",
    FINAL_SENTENCE.startswith("停汇总=暂停待回退≠终态停记") and "二次FAIL" in FINAL_SENTENCE
    and "NO_GO_REFUSE_DENOM" in FINAL_SENTENCE, FINAL_SENTENCE)

# 2) 枚举重演2187可达24组口径中的相关格:区×FAIL×目标×已用回退,聚焦2组表面冲突
# 矩阵终态停记(2183):仅C且二次FAIL;首FAIL不停暂缓。
def matrix_terminal_stop(zone, fail):
    return zone == "C" and fail == 2

def card_terminal_stop(zone, fail, target, rb, with_final_sentence):
    """加注卡终态停记判定。有定版句:首FAIL停汇总=暂停,非终态;无定版句且误读:首FAIL/SUMMARY=终态停记。"""
    if zone != "C":
        return False
    if fail == 2:
        return True
    if fail == 1 and target == "SUMMARY" and not with_final_sentence:
        return True  # 误读为终态停记
    return False

# 2组表面冲突逐组重演:有句清零 / 无句真冲突对照
for combo in SURFACE_2187:
    zone, f, target, r = combo.split("/")
    fail, rb = int(f[-1]), int(r[-1])
    m = matrix_terminal_stop(zone, fail)
    with_s = card_terminal_stop(zone, fail, target, rb, True)
    without_s = card_terminal_stop(zone, fail, target, rb, False)
    print(f"COMBO {combo} matrix_terminal={m} card_with_sentence={with_s} card_without={without_s}")
    chk(f"surface_{combo}_cleared_with_sentence", m == with_s == False)
    chk(f"surface_{combo}_true_conflict_without_sentence", m != without_s)

# 3) 全可达24组复核(2187口径:A/B/盲区/C×fail0/1/2×3目标×rb0/1/2,可达=C任意fail合法rb + 非C fail0 rb0)
reachable = []
for zone, fail, target, rb in itertools.product(["A", "B", "盲区", "C"], [0, 1, 2],
                                                ["DENOM", "SUMMARY", "JUDGE"], [0, 1, 2]):
    if zone != "C" and (fail != 0 or rb != 0):
        continue
    if rb > 1 or (fail == 0 and rb != 0):
        continue
    reachable.append((zone, fail, target, rb))
print(f"REACHABLE n={len(reachable)}")
chk("reachable_24", len(reachable) == 24)
conf_with = [c for c in reachable if matrix_terminal_stop(c[0], c[1]) != card_terminal_stop(*c, True)]
conf_without = [c for c in reachable if matrix_terminal_stop(c[0], c[1]) != card_terminal_stop(*c, False)]
print(f"CONFLICTS with_sentence={len(conf_with)} {conf_with}")
print(f"CONFLICTS without_sentence={len(conf_without)} {conf_without}")
chk("conflicts_zero_with_sentence", len(conf_with) == 0)
chk("conflicts_exactly_2_without_sentence",
    len(conf_without) == 2 and {f"{z}/fail{f}/{t}/rb{r}" for z, f, t, r in conf_without} == set(SURFACE_2187))
# 二次FAIL终态不变(定版不改状态机):6组全终态停记
sec = [c for c in reachable if c[0] == "C" and c[1] == 2]
chk("second_fail_terminal_unchanged_6", len(sec) == 6 and all(
    card_terminal_stop(*c, True) and matrix_terminal_stop(c[0], c[1]) for c in sec))
# 首FAIL回退≤1且非终态(有句)
first = [c for c in reachable if c[0] == "C" and c[1] == 1]
chk("first_fail_pause_rollback_le1", len(first) == 6 and all(
    not card_terminal_stop(*c, True) and c[3] <= 1 for c in first))

passed = sum(1 for _, ok in checks if ok)
print(f"SUMMARY checks={len(checks)} pass={passed} fail={len(checks)-passed}")
print(f"checks {passed}/{len(checks)}")
assert passed == len(checks), "有check失败,不得报清零"
