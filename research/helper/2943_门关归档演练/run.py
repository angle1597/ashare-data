#!/usr/bin/env python3
"""2943 门关归档接入桌面演练 (SYNTHETIC / DRYRUN, 非真实数据, 不回测).

依据 2938 接入清单: 12字段, 接入8步 A1-A8, FAIL分支 F1-F4,
哈希规则 (canonical JSON sha256), 校验规则 (validate 两取值).
只演练合成场景, 不读真实数据, 不作判定, formal_pass=0.
"""
import hashlib
import json
import re
from copy import deepcopy
from datetime import datetime

FIELDS = [
    "node_id", "judge_date", "window_start_end", "data_cutoff_and_source",
    "input_files_and_sha256", "script_and_version_sha256", "seed_list_sha256",
    "frozen_params", "results_full_odd_even", "exposure_and_concentration",
    "verdict_and_branch", "operator_time_and_next_node",
]
NODE_IDS = {"2027_midterm", "2028_review", "2029_final"}
EMPTY_SHA256 = "9ed30a0353ff240acaef6ac333ebc5644ad8ff4e6c202592299ce7f66a41f32f"
HEX64 = re.compile(r"[0-9a-f]{64}")
LABEL = "SYNTHETIC-DRYRUN 非真实数据"


def canonical_hash(record):
    """记录层哈希: 覆盖全部12字段, None/缺字段补空串, strip,
    sort_keys, ensure_ascii=False, 分隔符(',',':'), UTF-8 sha256."""
    norm = {}
    for f in FIELDS:
        v = record.get(f, "")
        if v is None:
            v = ""
        norm[f] = str(v).strip()
    blob = json.dumps(norm, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def validate(record):
    """校验 (照2938/2933): 返回 (判定, 问题列表).
    判定只有两种: 未判定 / 模板完整-待判定, 永不判策略通过."""
    problems = []
    extra = sorted(set(record) - set(FIELDS))
    if extra:
        problems.append(f"多余字段:{extra}")
    for f in FIELDS:
        v = record.get(f, None)
        if v is None or str(v).strip() == "":
            problems.append(f"{f}:缺失/为空")
        elif str(v).strip() in ("未核实", "待填"):
            problems.append(f"{f}:{str(v).strip()}")
    if problems:
        return "未判定", problems
    # 全填后查格式
    node = str(record["node_id"]).strip()
    base = node[:-len("_deferred1")] if node.endswith("_deferred1") else node
    if base not in NODE_IDS:
        problems.append(f"node_id枚举错:{node}")
    try:
        datetime.strptime(str(record["judge_date"]).strip(), "%Y-%m-%d")
    except ValueError:
        problems.append("judge_date非YYYY-MM-DD")
    if not re.fullmatch(r"[0-9a-f]{64}", str(record["seed_list_sha256"]).strip()):
        problems.append("seed_list_sha256非单个64位小写十六进制")
    for f in ("input_files_and_sha256", "script_and_version_sha256"):
        if not HEX64.search(str(record[f])):
            problems.append(f"{f}未含64位小写十六进制")
    if "formal_pass=0" not in str(record["verdict_and_branch"]):
        problems.append("verdict_and_branch未含formal_pass=0")
    if problems:
        return "未判定", problems
    return "模板完整-待判定", []


def synthetic_filled():
    """合成填满示例: 全部构造字符串, 非真实数据."""
    h = "a" * 64
    return {
        "node_id": "2027_midterm",
        "judge_date": "2027-12-31",
        "window_start_end": f"SYNTHETIC 2027-01-01..2027-12-31 ({LABEL})",
        "data_cutoff_and_source": f"SYNTHETIC cutoff/source/rows=0 ({LABEL})",
        "input_files_and_sha256": f"SYNTHETIC input.csv {h} rows=0",
        "script_and_version_sha256": f"SYNTHETIC judge.py {h}",
        "seed_list_sha256": h,
        "frozen_params": "SYNTHETIC cost=0.5% FULL/odd/even sign>0 conc>50% exposure>=30 defer<=1",
        "results_full_odd_even": "SYNTHETIC FULL=0.01 odd=0.01 even=0.01 (构造值)",
        "exposure_and_concentration": "SYNTHETIC exposure_median=40 (构造值)",
        "verdict_and_branch": f"SYNTHETIC 全过维持暂定观察 formal_pass=0 ({LABEL})",
        "operator_time_and_next_node": f"SYNTHETIC operator/reviewer next=2028 ({LABEL})",
    }


def fail_branch(metrics):
    """F1-F4 合成触发判定 (照2938阈值, 只演练分支处置).
    metrics 为合成构造值. 返回 (分支, 处置) 或 (None, ...)."""
    stop = "停/人工核/不出信号 formal_pass=0"
    if metrics.get("hash_mismatch") or metrics.get("evidence_inconsistent"):
        return "F4", f"证据/口径不一致 -> {stop}"
    if min(metrics.get("full", 1), metrics.get("odd", 1), metrics.get("even", 1)) <= 0:
        return "F1", f"符号线FAIL -> {stop}"
    if metrics.get("max_year_share", 0) > 0.50 or metrics.get("residual_ex_max", 1) <= 0:
        return "F2", f"集中度FAIL -> {stop}"
    if metrics.get("exposure_median", 999) < 30:
        return "F3", f"暴露不足 -> {stop} (顺延只一次)"
    return None, "未触发FAIL (合成) -> 只维持暂定观察/不出信号 formal_pass=0"


def main():
    checks = []
    def check(name, ok, detail):
        checks.append(ok)
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")

    print(f"2943 门关归档接入桌面演练 ({LABEL}, 只演练不回测, formal_pass=0)")
    print("依据: 2938接入8步A1-A8 / 12字段 / F1-F4 / canonical哈希规则")
    print()

    # 场景1 空模板 -> 未判定 + 哈希与2938一致
    empty = {f: "" for f in FIELDS}
    verdict, probs = validate(empty)
    eh = canonical_hash(empty)
    check("S1 空模板判定", verdict == "未判定" and len(probs) == 12,
          f"判定={verdict} 问题={len(probs)}项 (不得判通过)")
    check("S1 空模板哈希", eh == EMPTY_SHA256, f"sha256={eh} 与2938一致={eh == EMPTY_SHA256}")
    check("S1 空模板哈希可复现", canonical_hash({}) == eh and canonical_hash({f: None for f in FIELDS}) == eh,
          "缺字段/None补空串哈希相同")

    # 场景2 合成填满 -> 模板完整-待判定 (非通过)
    filled = synthetic_filled()
    verdict, probs = validate(filled)
    fh = canonical_hash(filled)
    check("S2 合成填满判定", verdict == "模板完整-待判定" and not probs,
          f"判定={verdict} (非通过/不出信号) sha256={fh}")

    # 场景3 任一字段未核实/待填/空/多余/格式错 -> 未判定 (逐字段扫未核实)
    bad = []
    for f in FIELDS:
        r = deepcopy(filled); r[f] = "未核实"
        if validate(r)[0] != "未判定":
            bad.append(f)
    check("S3 任一字段未核实", not bad, f"12字段逐一置未核实均判未判定, 异常={bad}")
    r = deepcopy(filled); r["judge_date"] = "待填"
    check("S3 待填", validate(r)[0] == "未判定", "judge_date=待填 -> 未判定")
    r = deepcopy(filled); r["extra_field"] = "x"
    check("S3 多余字段", validate(r)[0] == "未判定", "多余字段 -> 未判定")
    r = deepcopy(filled); r["seed_list_sha256"] = "XYZ"
    check("S3 格式错", validate(r)[0] == "未判定", "seed哈希格式错 -> 未判定")

    # 场景4 F1-F4 各一合成触发 -> 停/人工核/不出信号
    scenarios = [
        ("F1", {"full": -0.01, "odd": 0.02, "even": 0.02}, "FULL=-0.01<=0 (合成)"),
        ("F2", {"full": 0.05, "odd": 0.05, "even": 0.05,
                "max_year_share": 0.62, "residual_ex_max": 0.01}, "最大单年占比62%>50% (合成)"),
        ("F3", {"full": 0.05, "odd": 0.05, "even": 0.05,
                "exposure_median": 12}, "空仓日中位年均12<30 (合成)"),
        ("F4", {"hash_mismatch": True}, "记录层哈希对不上 (合成)"),
    ]
    for expect, metrics, desc in scenarios:
        branch, action = fail_branch(metrics)
        ok = (branch == expect and "停" in action and "人工核" in action
              and "不出信号" in action and "formal_pass=0" in action)
        check(f"S4 {expect}合成触发", ok, f"{desc} -> {branch} {action}")
    # F4 另一触发: 12字段不齐 (空模板) 已在S1覆盖
    check("S4 F4字段不齐", validate(empty)[0] == "未判定",
          "空模板/字段不齐 -> F4 未判定/停/人工核/不出信号")

    # 场景5 改一字段哈希变; 字段顺序不影响哈希
    changed = deepcopy(filled); changed["judge_date"] = "2027-12-30"
    ch = canonical_hash(changed)
    check("S5 改一字段哈希变", ch != fh, f"原={fh[:16]}... 改judge_date后={ch[:16]}... 不同={ch != fh}")
    reordered = dict(reversed(list(filled.items())))
    check("S5 字段顺序不影响哈希", canonical_hash(reordered) == fh,
          "sort_keys canonical, 顺序无关")
    padded = deepcopy(filled); padded["node_id"] = "  2027_midterm  "
    check("S5 strip规范化", canonical_hash(padded) == fh, "首尾空白strip后哈希相同")

    print()
    print(f"接入步骤演练覆盖: A1-A8 (开单空模板->冻结核对->填结果->落分支->"
          f"完整性校验->算哈希->双签验算->台账登记), 本演练覆盖校验/哈希/FAIL三段")
    print(f"CHECKS: {sum(checks)}/{len(checks)} PASS" if all(checks)
          else f"CHECKS: {sum(checks)}/{len(checks)} FAIL")
    print("结论: 合成演练通过, 空模板未判定/填满待判定/F1-F4停人工核不出信号, "
          f"formal_pass=0 ({LABEL})")
    assert all(checks), "演练自检失败"


if __name__ == "__main__":
    main()
