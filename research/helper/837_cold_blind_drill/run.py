#!/usr/bin/env python3
"""837 冷门校验真盲区处置演练：832 真盲区 12 例逐例人工复核标注示例。

832 真盲区 12 例 = D5-D10（formal_nav_1pct=nan/inf/-1.0/0/1_0/全角１.０）
+ E1-E6（其他列坏值/第2数据行坏值），822 check_first_row.py 全部放行。
本项逐例写假设 2026-12-14 首记当日的人工复核标注示例（演练、非真实首记），
实跑两件事：(1) 内嵌 822 check() 原文（同 832，git sha bff6b889…）复核
12 例确实仍被放行；(2) 核每例标注字段齐全、观测值与实构造坏值一致、
处置含「保留原始/不得…/未核实」防补造要素，并以删字段/空处置/错观测值
3 个负例证明字段校验本身能抓缺失。不改 822 原文件，不改任何原始记录：
标注一律保留原始坏值、更正值写「未核实」，回源核对后另行留痕更正。
verdict=PASS 只表示 12 例标注齐全且与实跑一致，不表示盲区已被校验拦截。
"""
import csv
import os
import sys
import tempfile

# ---- 822 check_first_row.py 内嵌原文（EXPECTED + check，同 832）----
EXPECTED = [
    "entry_date", "signal_date", "signal_gate_open", "entry_gate_open",
    "and_gate_open", "signal_index_level", "signal_ma20",
    "entry_index_level", "entry_ma20", "formal_candidates", "formal_buys",
    "shadow_and_buys", "shadow_entry_buys_descriptive", "blocked_by_and",
    "exits_due_today", "formal_nav_0.5pct", "formal_nav_1pct",
    "shadow_and_nav_0.5pct", "shadow_and_nav_1pct",
    "data_source_and_timestamp", "notes",
]
assert len(EXPECTED) == 21 and EXPECTED.index("formal_nav_1pct") == 16


def check(path):
    """返回 (ok, [消息...])。"""
    msgs = []
    try:
        with open(path, newline="", encoding="utf-8-sig") as f:
            rows = list(csv.reader(f))
    except OSError as e:
        return False, [f"FAIL 无法读取 {path}: {e}"]
    if not rows:
        return False, ["FAIL 文件为空，无表头"]
    header = [c.strip() for c in rows[0]]
    if len(header) == 20:
        msgs.append(
            "FAIL 表头只有20列（疑似误用792旧模板，缺 formal_nav_1pct）。"
            "处置：当日用 mislabel_20col_template.md 标注（写明误用事实与日期），"
            "不得事后补造 formal_nav_1pct、不得事后改表头冒充21列首记；"
            "次日起改用812的21列模板 cold_shadow_template21.csv。")
        return False, msgs
    if len(header) != 21:
        return False, [f"FAIL 表头 {len(header)} 列，须恰21列"]
    if header != EXPECTED:
        for i, (got, exp) in enumerate(zip(header, EXPECTED)):
            if got != exp:
                msgs.append(f"FAIL index{i} 列名 {got!r} != 模板 {exp!r}")
        return False, msgs or ["FAIL 列名顺序与812模板不一致"]
    msgs.append("OK 表头恰21列且列名顺序与812模板一致")
    if header.index("formal_nav_1pct") != 16:
        return False, msgs + ["FAIL formal_nav_1pct 不在 index16"]
    msgs.append("OK formal_nav_1pct 在 index16")

    if len(rows) < 2 or not rows[1] or not rows[1][0].startswith("CONVENTION"):
        return False, msgs + ["FAIL 第2行 CONVENTION 行不存在（须保留模板 CONVENTION_FROZEN 行）"]
    if len(rows[1]) != 21:
        return False, msgs + [f"FAIL CONVENTION 行 {len(rows[1])} 字段，须21字段"]
    msgs.append("OK CONVENTION 行存在且21字段")

    data = [r for r in rows[2:] if any(c.strip() for c in r)]
    if not data:
        return False, msgs + ["FAIL 无首数据行（第3行起逐日一行，首记当日须有行）"]
    first = data[0]
    if len(first) != 21:
        return False, msgs + [f"FAIL 首数据行 {len(first)} 字段，须21字段"]
    msgs.append("OK 首数据行21字段")
    raw = first[16].strip()
    try:
        val = float(raw)
    except ValueError:
        return False, msgs + [f"FAIL 首数据行 formal_nav_1pct={raw!r} 不可解析为浮点"]
    msgs.append(f"OK 首数据行 formal_nav_1pct 可解析为浮点: {val}")
    return True, msgs
# ---- 内嵌原文结束 ----

CONV = ["CONVENTION_FROZEN_NOT_DATA"] + [""] * 19 + \
    ["CONVENTION_FROZEN_2026-12-12_before_first_record_2026-12-14"]
ROW = ["2026-12-14", "2026-12-11", "1", "1", "1", "4000.0", "3950.0",
       "4010.0", "3955.0", "", "", "", "", "", "", "1.0", "1.0", "1.0",
       "1.0", "selftest_synthetic", "synthetic_no_candidate_day"]
assert len(CONV) == 21 and len(ROW) == 21


def base():
    return [EXPECTED[:], CONV[:], ROW[:]]


# 12 例构造（同 832 D5-D10/E1-E6）：(id, 行号, 列index, 坏值)
MUTATIONS = [
    ("D5", 2, 16, "nan"), ("D6", 2, 16, "inf"), ("D7", 2, 16, "-1.0"),
    ("D8", 2, 16, "0"), ("D9", 2, 16, "1_0"), ("D10", 2, 16, "１.０"),
    ("E1", 2, 15, "NA"), ("E2", 2, 18, ""), ("E3", 2, 5, "abc"),
    ("E4", 2, 0, "not-a-date"), ("E5", 2, 2, "9"),
]
# E6 单独构造：第2数据行 formal_nav_1pct=NA

REQUIRED_FIELDS = [
    "case_id", "assumed_record_date", "drill_flag", "location",
    "observed_raw", "checker822_result", "manual_finding", "disposition",
    "corrected_value", "impact_and_followup", "review_status",
]

COMMON = {
    "assumed_record_date": "2026-12-14（假设首记日）",
    "drill_flag": "演练标注示例，非真实首记",
    "checker822_result": "822校验放行（退出码0，真盲区）",
    "corrected_value": "未核实（回源核对前不填数）",
    "review_status": "人工复核示例，未签；真实发生时由当日复核人签注时间",
}

# 逐例标注：location / observed_raw / manual_finding / disposition / impact
ANNOTATIONS = [
    dict(case_id="D5", location="首数据行 formal_nav_1pct（index16）",
         observed_raw="nan",
         manual_finding="净值为 nan，非有限数，净值链当日断点",
         disposition="保留原始 nan 不改写；当日 formal 净值标无效、不得引用、不得以 1.0 或前值替代；回源重算后另行留痕更正",
         impact_and_followup="影响 formal 1% 净值链与后续逐日衔接；次日记录前先回源核对当日持仓估值"),
    dict(case_id="D6", location="首数据行 formal_nav_1pct（index16）",
         observed_raw="inf",
         manual_finding="净值为 inf，非有限数，不可能是真实净值",
         disposition="保留原始 inf 不改写；当日 formal 净值标无效、不得引用、不得截断或替代填数；回源重算后另行留痕更正",
         impact_and_followup="影响 formal 1% 净值链；排查估值程序除零/溢出后再续记"),
    dict(case_id="D7", location="首数据行 formal_nav_1pct（index16）",
         observed_raw="-1.0",
         manual_finding="负净值，与净值定义冲突（误填或口径错误，未核实）",
         disposition="保留原始 -1.0 不改写；当日 formal 净值标无效、不得取绝对值或改号引用；回源核对口径后另行留痕更正",
         impact_and_followup="影响 formal 1% 净值链及回撤计算；核对是否为收益口径误填净值列"),
    dict(case_id="D8", location="首数据行 formal_nav_1pct（index16）",
         observed_raw="0",
         manual_finding="零净值，全损或误填未核实，不得默认当真实 0",
         disposition="保留原始 0 不改写；当日 formal 净值标待核、不得按全损引用、不得改填 1.0；回源确认后另行留痕更正",
         impact_and_followup="影响 formal 1% 净值链与清盘判断；先核持仓市值是否为真零再续记"),
    dict(case_id="D9", location="首数据行 formal_nav_1pct（index16）",
         observed_raw="1_0",
         manual_finding="下划线数字，float 解析为 10.0，与字面疑似 1.0 歧义（未核实）",
         disposition="保留原始 1_0 不改写；不得按 10.0 入净值链、不得猜测改填 1.0；回源确认原值后半角重录并留痕",
         impact_and_followup="若误按 10.0 引用将虚增净值 9 倍；次日衔接前必须先定版当日值"),
    dict(case_id="D10", location="首数据行 formal_nav_1pct（index16）",
         observed_raw="１.０",
         manual_finding="全角数字，float 解析为 1.0，数值疑似无误但格式不合规（未核实）",
         disposition="保留原始全角值不改写；回源确认确为 1.0 后以半角重录并留痕，确认前不得直接当合规值引用",
         impact_and_followup="数值影响疑似为零但下游严格解析可能失败；排查录入法全角输入"),
    dict(case_id="E1", location="首数据行 formal_nav_0.5pct（index15）",
         observed_raw="NA",
         manual_finding="0.5% 成本对照列为 NA，822 不查该列",
         disposition="保留原始 NA 不改写；当日 0.5% 对照标无效、不得由 1% 列推算补填；回源重算后另行留痕更正",
         impact_and_followup="formal 1% 主列不受直接影响，但成本敏感性对照当日失效"),
    dict(case_id="E2", location="首数据行 shadow_and_nav_1pct（index18）",
         observed_raw="<空>",
         manual_finding="影子 AND 净值列为空，822 不查该列",
         disposition="保留原始空值不改写；当日影子对照标缺失、不得以 formal 值复制补填；回源重算后另行留痕更正",
         impact_and_followup="影子对照链当日断点；核对影子组合当日是否本应无候选（未核实）"),
    dict(case_id="E3", location="首数据行 signal_index_level（index5）",
         observed_raw="abc",
         manual_finding="信号日指数点位为非数字 abc，门控依据不可复核",
         disposition="保留原始 abc 不改写；当日门控判定标不可复核、不得凭记忆补点位；回源取指数收盘后另行留痕更正",
         impact_and_followup="影响 signal_gate_open 的可复核性；净值列本身不受直接影响"),
    dict(case_id="E4", location="首数据行 entry_date（index0）",
         observed_raw="not-a-date",
         manual_finding="入场日期非日期格式，时点对齐不可复核",
         disposition="保留原始 not-a-date 不改写；不得猜测改填 2026-12-14；回源核对当日记录日期后另行留痕更正",
         impact_and_followup="影响该行归属交易日的认定；日期定版前该行不得并入逐日序列"),
    dict(case_id="E5", location="首数据行 signal_gate_open（index2）",
         observed_raw="9",
         manual_finding="门控取值 9 超出 0/1 约定，门控判定无效",
         disposition="保留原始 9 不改写；当日门控标无效、不得按非零即开门解读；回源按指数与 MA20 重判后另行留痕更正",
         impact_and_followup="影响当日是否应开仓的认定；与 E3 类点位坏值叠加时须一并回源"),
    dict(case_id="E6", location="第2数据行 formal_nav_1pct（index16，假设 2026-12-15 行）",
         observed_raw="NA",
         manual_finding="第2数据行净值为 NA，822 只查首数据行故放行",
         disposition="保留原始 NA 不改写；该行 formal 净值标无效、不得沿用首行 1.0 补填；回源重算后另行留痕更正",
         impact_and_followup="首记日不受影响，次日起净值链断点；逐日续记须逐行人工核净值列"),
]
for a in ANNOTATIONS:
    for k, v in COMMON.items():
        a.setdefault(k, v)


def validate(annotations, actual_observed):
    """返回问题列表；空=齐全。actual_observed: {case_id: 实构造坏值}"""
    problems = []
    ids = [a.get("case_id") for a in annotations]
    if ids != [c for c, *_ in MUTATIONS] + ["E6"]:
        problems.append(f"case_ids={ids} != 832真盲区12例顺序")
    for a in annotations:
        cid = a.get("case_id", "?")
        for f in REQUIRED_FIELDS:
            if f not in a or not str(a[f]).strip():
                problems.append(f"{cid} 缺字段或为空: {f}")
        obs = a.get("observed_raw", "")
        actual = actual_observed.get(cid, None)
        if actual is not None and obs != (actual if actual != "" else "<空>"):
            problems.append(f"{cid} observed_raw={obs!r} != 实构造坏值 {actual!r}")
        disp = a.get("disposition", "")
        for kw in ("保留原始", "不得", "留痕"):
            if kw not in disp:
                problems.append(f"{cid} disposition 缺防补造要素: {kw}")
        if "未核实" not in a.get("corrected_value", ""):
            problems.append(f"{cid} corrected_value 未标未核实")
        if "演练" not in a.get("drill_flag", "") or \
                "非真实首记" not in a.get("drill_flag", ""):
            problems.append(f"{cid} drill_flag 未标演练非真实首记")
        if "2026-12-14" not in a.get("assumed_record_date", ""):
            problems.append(f"{cid} assumed_record_date 非2026-12-14")
    return problems


def run_checker(rows):
    with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False,
                                     newline="", encoding="utf-8") as tf:
        path = tf.name
    try:
        with open(path, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerows(rows)
        ok, msgs = check(path)
        return (0 if ok else 1), msgs
    finally:
        os.unlink(path)


def main():
    print("item=837_cold_blind_drill drill=true real_first_record=false")
    print("source832_blind_cases=D5,D6,D7,D8,D9,D10,E1,E2,E3,E4,E5,E6 "
          "checker822_embedded_verbatim=true modify_822=false")
    print(f"required_fields={len(REQUIRED_FIELDS)}:{','.join(REQUIRED_FIELDS)}")

    actual_observed = {}
    n_blind_confirmed = 0
    for cid, r, c, bad in MUTATIONS:
        rows = base()
        rows[r][c] = bad
        actual_observed[cid] = rows[r][c]
        exit_code, _ = run_checker(rows)
        n_blind_confirmed += exit_code == 0
        print(f"case {cid} location_row={r} col_index={c} "
              f"col={EXPECTED[c]} bad_value={bad!r} "
              f"checker822_exit={exit_code} blind_confirmed={exit_code == 0}")
    rows = base()
    row2 = ROW[:]
    row2[0] = "2026-12-15"
    row2[16] = "NA"
    rows.append(row2)
    actual_observed["E6"] = row2[16]
    exit_code, _ = run_checker(rows)
    n_blind_confirmed += exit_code == 0
    print(f"case E6 location_row=3 col_index=16 col=formal_nav_1pct "
          f"bad_value='NA' checker822_exit={exit_code} "
          f"blind_confirmed={exit_code == 0}")
    print(f"blind_reconfirmed={n_blind_confirmed}/12")

    problems = validate(ANNOTATIONS, actual_observed)
    for a in ANNOTATIONS:
        print(f"annotation {a['case_id']}: " + " | ".join(
            f"{f}={a[f]}" for f in REQUIRED_FIELDS))
    print(f"annotations_total={len(ANNOTATIONS)} "
          f"fields_per_annotation={len(REQUIRED_FIELDS)} "
          f"validation_problems={len(problems)}")
    for p in problems:
        print(f"  PROBLEM {p}")

    # 负例：证明字段校验能抓缺失（各改一处，预期均被抓）
    import copy
    neg = []
    a1 = copy.deepcopy(ANNOTATIONS); del a1[0]["disposition"]; neg.append(("N1删disposition字段", a1))
    a2 = copy.deepcopy(ANNOTATIONS); a2[1]["corrected_value"] = "1.0"; neg.append(("N2更正值擅自填数", a2))
    a3 = copy.deepcopy(ANNOTATIONS); a3[2]["observed_raw"] = "1.0"; neg.append(("N3观测值与坏值不符", a3))
    n_neg_caught = 0
    for name, mutated in neg:
        probs = validate(mutated, actual_observed)
        caught = len(probs) > 0
        n_neg_caught += caught
        print(f"negative_control {name}: problems={len(probs)} caught={caught}")
    print(f"negative_controls_caught={n_neg_caught}/3")
    print("note=verdict_PASS_means_annotations_complete_and_blind_reconfirmed_"
          "not_that_checker_intercepts")
    verdict = (n_blind_confirmed == 12 and not problems and n_neg_caught == 3)
    print("verdict=" + ("PASS" if verdict else "FAIL"))
    return 0 if verdict else 1


if __name__ == "__main__":
    sys.exit(main())
