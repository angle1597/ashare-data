#!/usr/bin/env python3
"""2938 门关归档模板值班接入自检：只清单不回测。

把2933的12字段空模板+哈希规则接入2928值班归档步骤与FAIL分支，
自检字段齐全、接入步骤与FAIL分支计数、空模板判未判定、formal_pass=0。
不读新数据、不回测、不填真实判定值。
"""
import hashlib
import json
import re

FORMAL_PASS = 0

# 12字段（字段名照2928/2933原文，顺序照原文）
FIELDS = [
    "node_id",
    "judge_date",
    "window_start_end",
    "data_cutoff_and_source",
    "input_files_and_sha256",
    "script_and_version_sha256",
    "seed_list_sha256",
    "frozen_params",
    "results_full_odd_even",
    "exposure_and_concentration",
    "verdict_and_branch",
    "operator_time_and_next_node",
]

# 接入步骤：(编号, 对应2928动作, 何时填/做什么, 谁填, 涉及字段或哈希落点)
ACCESS_STEPS = [
    ("A1", "D27-1/D28-1/D29-1 开单核窗口",
     "开单即建空模板（12字段全空串）并先填node_id/judge_date/window_start_end/data_cutoff_and_source；空模板在此阶段判未判定",
     "值班人填，复核人核窗口",
     "node_id,judge_date,window_start_end,data_cutoff_and_source"),
    ("A2", "D27-2/D28-2/D29-2 冻结口径核对",
     "核对通过后填frozen_params/seed_list_sha256/input_files_and_sha256/script_and_version_sha256；任一不一致走F4，不继续填结果",
     "值班人填，复核人核哈希与冻结口径",
     "frozen_params,seed_list_sha256,input_files_and_sha256,script_and_version_sha256"),
    ("A3", "D27-3/4,D28-3/4,D29-3/4/5 算符号线/暴露/集中度",
     "计算完成后填results_full_odd_even/exposure_and_concentration实值；缺项写未核实则整表判未判定",
     "值班人填，复核人复算核对",
     "results_full_odd_even,exposure_and_concentration"),
    ("A4", "D27-5/D28-5/D29-6 落判定分支",
     "落分支时填verdict_and_branch（F1/F2/F3/F4或全过维持+结论一句+formal_pass=0）",
     "值班人填，复核人核分支编号",
     "verdict_and_branch"),
    ("A5", "D27-6/D28-6/D29-7 归档前完整性校验",
     "归档落盘前跑2933 validate：任一字段空/缺失/未核实/待填或多余字段或格式错，一律判未判定、走F4，不得判通过、不得落判定分支",
     "值班人跑校验，复核人看校验输出",
     "全部12字段"),
    ("A6", "D27-6/D28-6/D29-7 哈希计算",
     "校验为模板完整-待判定后算哈希：记录层canonical JSON覆盖全部12字段存入results.json同目录记录；文件层hashes.txt登记evidence.md/results.json及输入清单",
     "值班人算，复核人独立重算",
     "记录层sha256存results.json旁；hashes.txt存evidence目录内"),
    ("A7", "D27-6/D28-6/D29-7 复核验算与双签",
     "复核人在evidence目录跑sha256sum -c hashes.txt全OK且记录层重算一致才填operator_time_and_next_node双签；任一对不上走F4",
     "复核人验算，值班人+复核人双签",
     "operator_time_and_next_node"),
    ("A8", "D27-6/D28-6/D29-7 台账更新",
     "归档完成后hashes.txt自身sha256只记入台账更新行（不写回自身）；登记下一节点，2029终判记无下一判定节点、只观察",
     "值班人登记，复核人核台账行",
     "hashes.txt自身sha256存台账更新行"),
]

# FAIL分支：(编号, 触发含模板/哈希情形, 停, 人工核, 信号)
FAIL_BRANCHES = [
    ("F1", "符号线FAIL：累计FULL/奇/偶任一组<=0",
     "停用门关躲跌作62支撑证据，后续只记录不复活",
     "只核数据/计算错误，不得改门规则/窗口/种子救活",
     "不出信号、不进选股理由，formal_pass=0"),
    ("F2", "集中度FAIL：2029最大单年占比>50%或剔最大年残差<=0",
     "停用支撑证据",
     "只核逐年分解与残差，不得换分母/剔年份/扫50%阈值",
     "不出信号、不进选股理由，formal_pass=0"),
    ("F3", "暴露不足：门关空仓日中位年均<30日",
     "停本次判定，顺延一年只一次",
     "核空仓日计数口径，不得换口径凑暴露",
     "不出判定信号，顺延后仍不足记未核实/无结论，formal_pass=0"),
    ("F4", "证据/口径不一致：空模板或12字段不齐/未核实、哈希对不上、seeds/门规则/会计分解不一致、数据未齐",
     "停判定，结论暂记未核实，空模板判未判定不得判通过",
     "逐项人工核来源与差异；确属计算错误只许按原冻结口径纠错重跑一次、新旧两版都归档、禁挑种子",
     "不出信号，核清前不落判定不升级，formal_pass=0"),
]

HASH_RULES = [
    "统一sha256，64位小写十六进制",
    "文件层hashes.txt每行<sha256>加两空格加相对文件名，sha256sum -c全OK才算归档完成",
    "hashes.txt自身sha256只记台账更新行，不写回自身",
    "记录层canonical JSON覆盖全部12字段：sort_keys、ensure_ascii=False、分隔符(',',':')、UTF-8后sha256",
    "空值处理：None/缺字段补空串、字符串strip后参与哈希；空模板哈希可复现不等于可判定",
    "改任一字段哈希必变；重算不一致走F4停/人工核/不出信号",
]


def empty_template():
    return {f: "" for f in FIELDS}


def validate(rec):
    """照2933：只有未判定 / 模板完整-待判定两种取值，永不判策略通过。"""
    problems = []
    if set(rec) - set(FIELDS):
        problems.append(f"多余字段:{sorted(set(rec) - set(FIELDS))}")
    for f in FIELDS:
        v = rec.get(f, "")
        if v is None or str(v).strip() in ("", "未核实", "待填"):
            problems.append(f"{f}为空/未核实")
    if problems:
        return "未判定", problems
    if not re.fullmatch(r"(2027_midterm|2028_review|2029_final)(_deferred1)?", rec["node_id"].strip()):
        problems.append("node_id不在枚举内")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", rec["judge_date"].strip()):
        problems.append("judge_date非YYYY-MM-DD")
    if not re.fullmatch(r"[0-9a-f]{64}", rec["seed_list_sha256"].strip()):
        problems.append("seed_list_sha256非64位小写十六进制")
    for f in ("input_files_and_sha256", "script_and_version_sha256"):
        if not re.search(r"[0-9a-f]{64}", rec[f]):
            problems.append(f"{f}无64位小写十六进制sha256")
    if "formal_pass=0" not in rec["verdict_and_branch"]:
        problems.append("verdict_and_branch缺formal_pass=0")
    if problems:
        return "未判定", problems
    return "模板完整-待判定", []


def record_sha256(rec):
    canon = {f: ("" if rec.get(f) is None else str(rec.get(f, "")).strip()) for f in FIELDS}
    blob = json.dumps(canon, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def main():
    print("2938 门关归档模板值班接入自检（只清单不回测）")
    print(f"formal_pass={FORMAL_PASS}")
    assert FORMAL_PASS == 0

    # 1) 12字段齐、唯一、顺序照2928/2933
    print(f"字段数={len(FIELDS)} 唯一数={len(set(FIELDS))}")
    for i, f in enumerate(FIELDS, 1):
        print(f"  {i}. {f}")
    assert len(FIELDS) == 12 and len(set(FIELDS)) == 12

    # 2) 接入步骤计数与覆盖：每步含何时/谁填/落点，且12字段全被某步覆盖
    print(f"接入步骤数={len(ACCESS_STEPS)} 编号={[s[0] for s in ACCESS_STEPS]}")
    assert len(ACCESS_STEPS) == 8
    covered = set()
    for sid, action, when, who, where in ACCESS_STEPS:
        assert action and when and who and where, sid
        print(f"  {sid} [{action}] 何时:{when} | 谁:{who} | 落点:{where}")
        for f in FIELDS:
            if f in where or "全部12字段" in where:
                covered.add(f)
    print(f"接入步骤覆盖字段数={len(covered)}/12 未覆盖={sorted(set(FIELDS) - covered)}")
    assert covered == set(FIELDS)

    # 3) FAIL分支计数：4项，每项含停/人工核/不出信号/formal_pass=0
    print(f"FAIL分支数={len(FAIL_BRANCHES)} 编号={[b[0] for b in FAIL_BRANCHES]}")
    assert len(FAIL_BRANCHES) == 4
    for bid, trig, stop, manual, signal in FAIL_BRANCHES:
        assert "停" in stop and manual and "不出" in signal and "formal_pass=0" in signal, bid
        print(f"  {bid} 触发:{trig} | 停:{stop} | 人工核:{manual} | 信号:{signal}")

    # 4) 哈希规则计数
    print(f"哈希规则数={len(HASH_RULES)}")
    assert len(HASH_RULES) == 6
    for r in HASH_RULES:
        print(f"  - {r}")

    # 5) 空模板判未判定，哈希可复现（与2933空模板哈希对照）
    empty = empty_template()
    verdict, problems = validate(empty)
    h1, h2 = record_sha256(empty), record_sha256(dict(reversed(list(empty.items()))))
    print(f"空模板判定={verdict} 问题数={len(problems)} sha256={h1} 复现一致={h1 == h2}")
    assert verdict == "未判定" and len(problems) == 12 and h1 == h2
    assert h1 == "9ed30a0353ff240acaef6ac333ebc5644ad8ff4e6c202592299ce7f66a41f32f", "与2933空模板哈希不一致"

    # 6) 任一字段未核实仍判未判定（合成示例，非真实数据）
    synth = {f: f"SYNTHETIC-DRYRUN-{f}" for f in FIELDS}
    synth.update({
        "node_id": "2027_midterm", "judge_date": "2027-12-31",
        "seed_list_sha256": "0" * 64,
        "input_files_and_sha256": "synthetic " + "1" * 64,
        "script_and_version_sha256": "synthetic " + "2" * 64,
        "verdict_and_branch": "SYNTHETIC-DRYRUN formal_pass=0",
    })
    v_full, _ = validate(synth)
    bad = dict(synth, results_full_odd_even="未核实")
    v_bad, _ = validate(bad)
    print(f"合成填满判定={v_full}（非通过） 一字段未核实判定={v_bad}")
    assert v_full == "模板完整-待判定" and v_bad == "未判定"

    print("结论: 12字段齐、接入步骤8项覆盖全部字段、FAIL分支4项均含停/人工核/不出信号、"
          "空模板判未判定且哈希与2933一致，formal_pass=0")
    print("PASS")


if __name__ == "__main__":
    main()
