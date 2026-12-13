#!/usr/bin/env python3
"""2192 filled_verified 明示0 与 None 判据落点复核（自包含干跑，不联网不下单）。

源裁定（PAT 拉取 status 200 核实，见 report.md）：
- 2185：三前置（P1逐行分类明示 / P2 main_counted明示 / P3对账PASS+不等式）
  齐备才可记 filled_verified（含明示0）；缺任一恒 None 不填0，
  落 NO_GO_REFUSE_DENOM；8组合x4行集=32例。
- 2175：裸分母改限定名三元组 (denom_issued, denom_attempts,
  denom_main_filled_verified)，有序首命中矩阵，132组合每组唯一结论
  (66/44/10/10/1/1)；A源版 (6,3,None) 被拒 NO_GO_REFUSE_DENOM。
- 2179：A源版 filled_verified=None 不可记（非0非2）；明示0（如2167降级分区）
  与缺失None落点不同。

本项：把 2185 的「0可记 / None不可记」入 2175 限定名矩阵重枚举，
验收明示0与None落点不得同码：
  * 可判语境（守恒完好+对账PASS）：0 继续判定落 GO_* 码，None 落
    NO_GO_REFUSE_DENOM，码必不同；
  * 高优先停机语境（守恒破 row1 / 对账FAIL row2）：主码可同（停机优先，
    与 fv 取值无关），但完整落点 (code,row,reasons pinpoint) 必不同——
    None 恒多带 fv_none pinpoint，0 不带；不得以同主码掩盖缺失。
另加 bool/字符串"0"/0.0 等混淆负测试：类型非精确 int 一律拒绝，
不得被 ==0 / 真值判断吞成明示0。
"""
from collections import Counter
from itertools import product

CHECKS = []


def check(name, ok, detail=""):
    CHECKS.append((name, bool(ok)))
    print(f"CHECK {name}: {'PASS' if ok else 'FAIL'}" + (f" {detail}" if detail else ""))


# ---------------- 2175 限定名矩阵（有序首命中，落点含 pinpoint） ----------------
def judge(gap, recon_pass, triple, conservation_ok):
    """返回 (code, row, reasons_tuple)。reasons 收集全部适用拒绝 pinpoint，
    即使高优先行先命中也不丢——保证 0 与 None 完整落点可区分。"""
    issued, attempts, fv = triple
    reasons = []
    # 类型纪律：分母三元组每元须为 None 或精确 int（bool 是 int 子类，须排除；
    # "0"/0.0/False 等混淆值不得冒充明示0）
    for label, v in (("issued", issued), ("attempts", attempts), ("filled_verified", fv)):
        if v is not None and type(v) is not int:
            reasons.append(f"invalid_type:{label}={type(v).__name__}")
    if fv is None:
        reasons.append("fv_none")
    if issued is None:
        reasons.append("issued_none")
    if attempts is None:
        reasons.append("attempts_none")
    if not recon_pass:
        reasons.append("recon_fail")
    if not conservation_ok:
        reasons.append("conservation_broken")
    type_ok = not any(r.startswith("invalid_type") for r in reasons)
    hierarchy_ok = (
        type_ok
        and None not in triple
        and issued >= attempts >= fv >= 0
    )
    if type_ok and None not in triple and not hierarchy_ok:
        reasons.append("hierarchy_broken_or_negative")

    # 有序首命中（2175 行1/2/2b/3/4/5/6a/6b；类型非法并入行2拒绝）
    if not conservation_ok:
        return ("NO_GO_STOP_BOOKING", "row1", tuple(reasons))
    if (not recon_pass) or (None in triple) or (not type_ok):
        return ("NO_GO_REFUSE_DENOM", "row2", tuple(reasons))
    if not hierarchy_ok:
        return ("NO_GO_INCONSISTENT_DENOM_TRIPLE", "row2b", tuple(reasons))
    if gap and fv > 0:
        return ("NO_GO_INCONSISTENT", "row3", tuple(reasons))
    if gap and fv == 0:
        return ("GO_RECORD_ONLY", "row4", tuple(reasons))
    if fv > 0:
        return ("GO_PAPER_MAIN", "row5", tuple(reasons))
    if issued == 0 and attempts == 0:  # fv==0 已由上面分支保证
        return ("GO_PAPER_EMPTY_RECORD", "row6a", tuple(reasons))
    return ("GO_RECORD_ATTEMPTS_ONLY", "row6b", tuple(reasons))


# ---------------- 1) 2175 原132组合复现 ----------------
# GAP代表类11（10类有GAP + 1类无GAP）x 对账2 x 分母档3 x 守恒2 = 132
gap_classes = [True] * 10 + [False]
denom_tiers_2175 = [(None, None, None), (6, 3, 0), (6, 3, 2)]
dist132 = Counter()
for gap, recon, triple, cons in product(gap_classes, [True, False], denom_tiers_2175, [True, False]):
    dist132[judge(gap, recon, triple, cons)[0]] += 1
print(f"ENUM2175 total={sum(dist132.values())} dist={dict(sorted(dist132.items()))}")
check("enum132_total", sum(dist132.values()) == 132)
check("enum132_dist_matches_2175",
      dist132 == Counter({"NO_GO_STOP_BOOKING": 66, "NO_GO_REFUSE_DENOM": 44,
                          "NO_GO_INCONSISTENT": 10, "GO_RECORD_ONLY": 10,
                          "GO_PAPER_MAIN": 1, "GO_RECORD_ATTEMPTS_ONLY": 1}),
      str(dict(sorted(dist132.items()))))

# ---------------- 2) 扩档重枚举：明示0档 vs None档并列入矩阵 ----------------
# 分母档5：全None / A源版(6,3,None) / 明示0(6,3,0) / 构造(6,3,2) / 空账明示0(0,0,0)
denom_tiers_ext = [(None, None, None), (6, 3, None), (6, 3, 0), (6, 3, 2), (0, 0, 0)]
dist_ext = Counter()
for gap, recon, triple, cons in product(gap_classes, [True, False], denom_tiers_ext, [True, False]):
    dist_ext[judge(gap, recon, triple, cons)[0]] += 1
print(f"ENUM_EXT total={sum(dist_ext.values())} dist={dict(sorted(dist_ext.items()))}")
check("enum_ext_total_220", sum(dist_ext.values()) == 220)
# A源版档(6,3,None)：守恒完好时恒拒绝（对账PASS/FAIL、GAP有无均然），守恒破落row1
a_src = [judge(g, r, (6, 3, None), True) for g, r in product([True, False], [True, False])]
check("a_source_none_always_refuse_when_conservation_ok",
      all(c == "NO_GO_REFUSE_DENOM" and "fv_none" in rs for c, _, rs in a_src),
      str(a_src))
# 明示0档(6,3,0)：守恒完好+对账PASS 时继续判定（GAP->只记录 / 无GAP->尝试只记录），不拒绝
z_gap = judge(True, True, (6, 3, 0), True)
z_nogap = judge(False, True, (6, 3, 0), True)
z_empty = judge(False, True, (0, 0, 0), True)
print(f"EXPLICIT0 gap={z_gap} nogap={z_nogap} empty={z_empty}")
check("explicit0_continues_judging",
      z_gap[0] == "GO_RECORD_ONLY" and z_nogap[0] == "GO_RECORD_ATTEMPTS_ONLY"
      and z_empty[0] == "GO_PAPER_EMPTY_RECORD"
      and all("fv_none" not in rs for _, _, rs in (z_gap, z_nogap, z_empty)))

# ---------------- 3) 0 vs None 逐对落点不得同码验收 ----------------
# 对 (6,3,0)vs(6,3,None) 与 (0,0,0)vs(0,0,None)，在 GAP类11 x 对账2 x 守恒2
# =44 语境逐对比较（两组共88对）。
pairs = 0
code_diff_decidable = 0   # 守恒完好+对账PASS：主码必不同
decidable = 0
landing_diff_all = 0      # 全部语境：完整落点(code,row,reasons)必不同
same_code_contexts = Counter()
for base in [(6, 3), (0, 0)]:
    for gap, recon, cons in product(gap_classes, [True, False], [True, False]):
        l0 = judge(gap, recon, (base[0], base[1], 0), cons)
        ln = judge(gap, recon, (base[0], base[1], None), cons)
        pairs += 1
        if l0 != ln and "fv_none" in ln[2] and "fv_none" not in l0[2]:
            landing_diff_all += 1
        if cons and recon:
            decidable += 1
            if l0[0] != ln[0] and ln[0] == "NO_GO_REFUSE_DENOM" and l0[0].startswith("GO_"):
                code_diff_decidable += 1
        elif l0[0] == ln[0]:
            same_code_contexts[(l0[0], "cons_broken" if not cons else "recon_fail")] += 1
print(f"PAIRS total={pairs} decidable={decidable} code_diff_decidable={code_diff_decidable} "
      f"landing_diff_all={landing_diff_all} same_code_only_under_stop={dict(same_code_contexts)}")
check("pairs_88", pairs == 88)
check("zero_vs_none_code_differs_when_decidable",
      decidable == 22 and code_diff_decidable == decidable,
      f"{code_diff_decidable}/{decidable}")
check("zero_vs_none_full_landing_never_identical", landing_diff_all == pairs,
      f"{landing_diff_all}/{pairs}（同主码仅出现在守恒破/对账FAIL停机语境，pinpoint仍异）")

# ---------------- 4) 2185 三前置 -> fv 入矩阵（8组合 x 4行集 = 32例 x 4语境） ----------------
# 行集（2185）：齐备时期望 denom；缺任一前置 fv=None
rowsets = {  # name: (issued, attempts, denom_when_complete)
    "mixed": (5, 4, 2),
    "all_downgraded": (3, 2, 0),
    "verified_none_main": (2, 1, 0),
    "empty": (0, 0, 0),
}
cases = 0
complete_recordable = 0
missing_none_refused = 0
missing_total = 0
zero_cases_go = 0
zero_cases = 0
for (p1, p2, p3), (name, (iss, att, denom)) in product(product([0, 1], repeat=3), rowsets.items()):
    fv = denom if (p1 and p2 and p3) else None  # 2185：齐备才可记（含明示0），缺一恒None不填0
    cases += 1
    for gap, recon in product([True, False], [True, False]):  # 守恒完好4语境
        code, row, reasons = judge(gap, recon, (iss, att, fv), True)
        if fv is None:
            missing_total += 1
            if code == "NO_GO_REFUSE_DENOM" and "fv_none" in reasons:
                missing_none_refused += 1
        elif recon:
            if code.startswith("GO_") or code == "NO_GO_INCONSISTENT":
                complete_recordable += 1
            if fv == 0:
                zero_cases += 1
                if code.startswith("GO_"):
                    zero_cases_go += 1
print(f"2185x2175 cases={cases} missing_landings={missing_total} refused={missing_none_refused} "
      f"explicit0_landings={zero_cases} go={zero_cases_go}")
check("2185_cases_32", cases == 32)
check("2185_missing_any_none_always_refused_in_matrix",
      missing_total == 28 * 4 and missing_none_refused == missing_total,
      f"{missing_none_refused}/{missing_total}")
check("2185_explicit0_recordable_continues_in_matrix",
      zero_cases == 3 * 2 and zero_cases_go == zero_cases,  # 3个0行集 x GAP有无（对账PASS）
      f"{zero_cases_go}/{zero_cases}")

# ---------------- 5) 混淆负测试：bool/字符串"0"/0.0 等不得冒充明示0 ----------------
confusers = [False, True, "0", "None", "", 0.0, -0.0, [], {}, float("nan")]
neg_ok = 0
for bad in confusers:
    code, row, reasons = judge(False, True, (6, 3, bad), True)
    ok = (code == "NO_GO_REFUSE_DENOM"
          and any(r.startswith("invalid_type:filled_verified") for r in reasons))
    neg_ok += ok
    print(f"NEG fv={bad!r} -> {code} {row} {reasons}")
check("confuser_fv_all_refused_not_zero", neg_ok == len(confusers), f"{neg_ok}/{len(confusers)}")
# issued/attempts 侧混淆同样拒绝（明示0在场也不放行）
side_bad = [(True, 3, 0), (6, "3", 0), ("6", 3, 0), (6, 3.0, 0), (6, 3, 0.0)]
side_ok = sum(judge(False, True, t, True)[0] == "NO_GO_REFUSE_DENOM" for t in side_bad)
check("confuser_issued_attempts_refused", side_ok == len(side_bad), f"{side_ok}/{len(side_bad)}")
# 层级/负数与0/None落点亦不同码（row2b，非拒绝分母、非GO）
neg1 = judge(False, True, (6, 3, -1), True)
over = judge(False, True, (6, 3, 4), True)
print(f"NEG fv=-1 -> {neg1} fv=4>attempts -> {over}")
check("negative_or_over_attempts_row2b_distinct",
      neg1[0] == over[0] == "NO_GO_INCONSISTENT_DENOM_TRIPLE")
# 正对照：fv=1 明示正数继续判定落主判（防矩阵把一切都拒）
pos = judge(False, True, (6, 3, 1), True)
check("positive_control_fv1_go_paper_main", pos[0] == "GO_PAPER_MAIN", str(pos))

passed = sum(1 for _, ok in CHECKS if ok)
print(f"SUMMARY checks={len(CHECKS)} pass={passed} fail={len(CHECKS) - passed}")
raise SystemExit(0 if passed == len(CHECKS) else 1)
