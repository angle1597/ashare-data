#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
2933 门关台账归档模板自检：2928的12项归档字段做空模板+哈希规则自检
只模板不回测。空模板应判未判定，不得判通过。formal_pass=0。
合成示例明确标注合成/DRYRUN，非真实数据，不作任何判定。
"""
import hashlib
import json
import re
import copy

# 12项归档字段，字段名照2928原文，顺序照2928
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

NODE_IDS = {
    "2027_midterm", "2028_review", "2029_final",
    "2027_midterm_deferred1", "2028_review_deferred1", "2029_final_deferred1",
}
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
# 空值标记：None / 空串 / 纯空白 / 未核实 / 待填 均视为未填
EMPTY_MARKERS = {"", "未核实", "待填", "TBD", "null", "None"}


def empty_template():
    """空模板：12字段全空串。"""
    return {f: "" for f in FIELDS}


def normalize(value):
    """空值处理：None->''；字符串去首尾空白；其余转字符串后去空白。缺字段在canonical时补''。"""
    if value is None:
        return ""
    return str(value).strip()


def is_empty(value):
    return normalize(value) in EMPTY_MARKERS


def canonical_bytes(record):
    """
    哈希覆盖：全部12字段（缺字段补空串、多余字段忽略并在校验中报错）。
    规范化：每值 normalize 后，按FIELDS顺序构造dict，json.dumps(sort_keys=True,
    ensure_ascii=False, separators=(',',':'))，UTF-8编码。
    """
    canon = {f: normalize(record.get(f, "")) for f in FIELDS}
    return json.dumps(canon, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":")).encode("utf-8")


def record_sha256(record):
    """统一sha256（照2928哈希规则），64位小写十六进制。"""
    return hashlib.sha256(canonical_bytes(record)).hexdigest()


def validate(record):
    """
    模板校验。返回 (判定, 问题列表)。
    判定取值只有两种：'未判定' / '模板完整-待判定'。
    本函数只查模板完整性，永不判策略通过，formal_pass恒为0。
    任一字段空/未核实、格式错、多余字段 -> 未判定。
    """
    problems = []
    extra = sorted(set(record.keys()) - set(FIELDS))
    if extra:
        problems.append(f"多余字段: {extra}")
    for f in FIELDS:
        if f not in record:
            problems.append(f"缺字段: {f}")
        elif is_empty(record[f]):
            problems.append(f"空/未核实: {f}")
    if problems:
        return "未判定", problems
    # 全填后才查格式（格式错同样未判定，不降级为通过）
    if normalize(record["node_id"]) not in NODE_IDS:
        problems.append(f"node_id不在枚举内: {record['node_id']!r}")
    if not DATE_RE.match(normalize(record["judge_date"])):
        problems.append(f"judge_date非YYYY-MM-DD: {record['judge_date']!r}")
    # seed_list_sha256 本身应为单个64位小写hex；其余含哈希字段至少含一个64位hex
    if not SHA256_RE.match(normalize(record["seed_list_sha256"])):
        problems.append("seed_list_sha256非64位小写十六进制")
    for f in ("input_files_and_sha256", "script_and_version_sha256"):
        if not re.search(r"[0-9a-f]{64}", normalize(record[f])):
            problems.append(f"{f}未含64位小写十六进制sha256")
    if "formal_pass=0" not in normalize(record["verdict_and_branch"]):
        problems.append("verdict_and_branch未含formal_pass=0")
    if problems:
        return "未判定", problems
    return "模板完整-待判定", []


def synthetic_filled():
    """填满的合成示例：明确标注合成/DRYRUN，非真实数据，不作判定。哈希值为对合成字符串的sha256。"""
    def h(s):
        return hashlib.sha256(("SYNTHETIC-DRYRUN-" + s).encode("utf-8")).hexdigest()
    return {
        "node_id": "2027_midterm",
        "judge_date": "2027-12-31",
        "window_start_end": "合成/DRYRUN 非真实数据 2027-01-01..2027-12-31",
        "data_cutoff_and_source": "合成/DRYRUN 非真实数据 cutoff=2027-12-31 source=SYNTHETIC rows=0",
        "input_files_and_sha256": f"合成/DRYRUN synthetic_input.csv {h('input')} rows=0",
        "script_and_version_sha256": f"合成/DRYRUN synthetic_script.py {h('script')}",
        "seed_list_sha256": h("seeds"),
        "frozen_params": "合成/DRYRUN 成本0.5% FULL/奇/偶 符号线>0 集中度>50% 暴露>=30日 顺延<=1次",
        "results_full_odd_even": "合成/DRYRUN 非真实数据 FULL=0.0000 ODD=0.0000 EVEN=0.0000",
        "exposure_and_concentration": "合成/DRYRUN 非真实数据 空仓日中位年均=0",
        "verdict_and_branch": "合成/DRYRUN 非真实数据 分支=未判定示例 formal_pass=0",
        "operator_time_and_next_node": "合成/DRYRUN operator=SYNTHETIC reviewer=SYNTHETIC time=2027-12-31 next=2028-12-31",
    }


def main():
    print("2933 门关归档模板自检（只模板不回测，formal_pass=0）")
    print(f"字段数={len(FIELDS)} 字段={FIELDS}")
    print("哈希规则: sha256, 覆盖全部12字段, canonical JSON(sort_keys,ensure_ascii=False,separators=(',',':')), UTF-8; 空值: None/缺字段->'', 字符串strip")
    print()

    failures = []

    # 自检1：空模板 -> 未判定，不得判通过
    empty = empty_template()
    verdict, problems = validate(empty)
    print(f"[自检1] 空模板判定={verdict} 问题数={len(problems)}")
    for p in problems:
        print(f"  - {p}")
    print(f"[自检1] 空模板sha256={record_sha256(empty)}")
    if verdict != "未判定":
        failures.append("空模板未判未判定")
    if verdict == "通过":
        failures.append("空模板误判通过")

    # 自检2：缺字段 / 未核实 -> 未判定
    partial = synthetic_filled()
    partial["results_full_odd_even"] = "未核实"
    v2, p2 = validate(partial)
    print(f"[自检2] 一字段未核实判定={v2} 问题={p2}")
    if v2 != "未判定":
        failures.append("未核实字段未判未判定")

    missing = synthetic_filled()
    del missing["node_id"]
    v2b, p2b = validate(missing)
    print(f"[自检2b] 缺node_id判定={v2b} 问题={p2b}")
    if v2b != "未判定":
        failures.append("缺字段未判未判定")

    # 自检3：填满的合成示例 -> 模板完整-待判定（非通过），哈希可复现
    filled = synthetic_filled()
    v3, p3 = validate(filled)
    h1 = record_sha256(filled)
    h2 = record_sha256(copy.deepcopy(filled))
    print(f"[自检3] 合成/DRYRUN填满判定={v3} 问题={p3}")
    print(f"[自检3] 合成示例sha256(第1次)={h1}")
    print(f"[自检3] 合成示例sha256(第2次)={h2} 可复现={h1 == h2}")
    if v3 != "模板完整-待判定":
        failures.append("合成填满未判模板完整-待判定")
    if h1 != h2:
        failures.append("哈希不可复现")
    if not SHA256_RE.match(h1):
        failures.append("哈希非64位小写十六进制")

    # 自检4：改一字段 -> 哈希变化
    changed = copy.deepcopy(filled)
    changed["judge_date"] = "2028-01-01"
    h3 = record_sha256(changed)
    print(f"[自检4] 改judge_date后sha256={h3} 与原不同={h3 != h1}")
    if h3 == h1:
        failures.append("改一字段哈希未变化")

    # 自检5：字段顺序不影响哈希（canonical sort_keys）；首尾空白不影响（normalize strip）
    reordered = {f: filled[f] for f in reversed(FIELDS)}
    padded = copy.deepcopy(filled)
    padded["node_id"] = "  " + filled["node_id"] + "  "
    print(f"[自检5] 逆序字段sha256相同={record_sha256(reordered) == h1} 首尾空白sha256相同={record_sha256(padded) == h1}")
    if record_sha256(reordered) != h1 or record_sha256(padded) != h1:
        failures.append("canonical规范化不一致")

    # 自检6：hashes.txt行格式（照2928：<sha256>  <相对文件名>，两空格）
    line = f"{h1}  results.json"
    ok6 = bool(re.match(r"^[0-9a-f]{64}  \S+$", line))
    print(f"[自检6] hashes.txt行格式示例={line!r} 格式OK={ok6}（合成示例，非真实归档）")
    if not ok6:
        failures.append("hashes.txt行格式不符")

    print()
    print("formal_pass=0（本项只模板不回测，不作过线判定；合成示例非真实数据）")
    if failures:
        print(f"自检结果=FAIL 失败项={failures}")
        raise SystemExit(1)
    print("自检结果=PASS（空模板=未判定；合成填满=模板完整-待判定；哈希可复现且改字段即变）")


if __name__ == "__main__":
    main()
