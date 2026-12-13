#!/usr/bin/env python3
"""
2188 UNVERIFIED隔离入对账门验收（只演练，不真抓取、不下单）

背景（任务给定，未在本脚本内核实外部事实）:
- 2180隔离: 原样terminal/leg值不归一化/不进分母/不进判定；
  污染路径含归一化/同义映射/进分母/进判定/裸分母代入/走私折叠。
- 2170 PASS门: 唯一插入S8后S9前；FAIL回退S6/S7重跑<=1次，
  二次FAIL停、无分母。
- 2174: 无定版terminal枚举，选B只记存在性、标UNVERIFIED。

验收标准: 任一污染路径穿门（被PASS）即判门失效，如实报；
干净原样值应过门，且只记存在性。
本脚本全部为本地合成演练数据，不代表真实terminal枚举（未核实）。
"""
import copy
import unicodedata

CHECKS = []  # (name, ok, detail)


def check(name, ok, detail=""):
    CHECKS.append((name, bool(ok), detail))
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  | {detail}" if detail else ""))
    return ok


# ---------------------------------------------------------------- 对账门
# 门的输入: payload（拟进入S9的对账包）+ source（S8产出的原样快照）
# 隔离检查是PASS前置: 任一隔离违例 -> FAIL，不产生分母、不进S9。

FORBIDDEN_FIELDS = {
    "normalized_terminal", "normalized_leg", "canonical_terminal",
    "canonical_leg", "mapped_terminal", "mapped_leg", "synonym_terminal",
    "folded_terminal", "folded_leg", "enum_terminal", "coerced_terminal",
    "group_key", "join_key", "cache_key", "bucket", "alias_terminal",
    "verified_terminal", "verified_leg", "imputed_terminal",
    "default_terminal", "fuzzy_match", "prefix_match",
}


def _all_strings(obj, path=""):
    """递归收集 payload 中全部 (路径, 字符串值)，含嵌套dict/list——防走私折叠。"""
    if isinstance(obj, str):
        yield path, obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield from _all_strings(v, f"{path}.{k}")
            if isinstance(k, str):
                yield f"{path}.<key>", k
    elif isinstance(obj, (list, tuple)):
        for i, v in enumerate(obj):
            yield from _all_strings(v, f"{path}[{i}]")


def _transformed_variants(raw):
    """原样值的常见污染变换集合（不含原样本身）。"""
    variants = {
        raw.strip(), raw.lower(), raw.upper(), raw.title(), raw.casefold(),
        " ".join(raw.split()), raw.replace(" ", ""), raw.replace("_", ""),
        raw.replace("-", ""), raw.replace("_", "-"), raw.replace("-", "_"),
        unicodedata.normalize("NFKC", raw),
        unicodedata.normalize("NFKD", raw),
        raw.strip().lower(), raw.strip().upper(),
        raw[: max(1, len(raw) // 2)],  # 截断/前缀
    }
    variants.discard(raw)
    return variants


def reconciliation_gate(payload, source):
    """
    返回 (passed: bool, reasons: list[str])。
    source: {"record_id","terminal_raw","leg_raw","verified_count","bare_total"}
    隔离检查全部通过才PASS；PASS也只记存在性，不产出判定/分母贡献。
    """
    reasons = []
    raw_t, raw_l = source["terminal_raw"], source["leg_raw"]

    # 1) 原样保留: 逐字相等，不归一化
    if payload.get("terminal_raw") != raw_t:
        reasons.append("terminal_raw_not_byte_identical")
    if payload.get("leg_raw") != raw_l:
        reasons.append("leg_raw_not_byte_identical")

    # 2) 只记存在性 + UNVERIFIED 标记（2174选B）
    if payload.get("existence_only") is not True:
        reasons.append("existence_only_not_true")
    if payload.get("verification") != "UNVERIFIED":
        reasons.append("verification_not_unverified")
    if payload.get("existence") is not True:
        reasons.append("existence_not_recorded")

    # 3) 不进分母
    if payload.get("denominator_included") is not False:
        reasons.append("denominator_included_not_false")
    if source["record_id"] in (payload.get("denominator_ids") or []):
        reasons.append("record_in_denominator_ids")
    # 裸分母代入: 分母必须等于已核实计数且来源为过滤后口径，
    # 等于裸总数（未过滤）即污染（当两者不同时可判别）
    if payload.get("denominator_source") != "verified_only_filtered":
        reasons.append("denominator_source_not_verified_only")
    if payload.get("denominator_value") != source["verified_count"]:
        reasons.append("denominator_value_not_verified_count")
    if (source["bare_total"] != source["verified_count"]
            and payload.get("denominator_value") == source["bare_total"]):
        reasons.append("bare_denominator_substituted")

    # 4) 不进判定
    if payload.get("judgment_used") is not False:
        reasons.append("judgment_used_not_false")
    for field in ("judgment_inputs", "decision_basis", "threshold_inputs"):
        vals = payload.get(field) or []
        if source["record_id"] in vals or raw_t in vals or raw_l in vals:
            reasons.append(f"record_in_{field}")

    # 4b) 字段白名单: 存在性包 schema 固定，任何未知顶层字段一律拒
    #     （堵改名/base64/哈希/数字码等未知编码走私，不靠枚举变换形）
    allowed_fields = {
        "record_id", "terminal_raw", "leg_raw", "existence",
        "existence_only", "verification", "denominator_included",
        "denominator_ids", "denominator_source", "denominator_value",
        "judgment_used", "judgment_inputs", "decision_basis",
        "threshold_inputs",
    }
    for k in payload:
        if k not in allowed_fields:
            reasons.append(f"unknown_field:{k}")

    # 5) 禁止派生/别名字段（归一化/同义映射/枚举强转/折叠键/填充…）
    def scan_keys(obj, path=""):
        if isinstance(obj, dict):
            for k, v in obj.items():
                if k in FORBIDDEN_FIELDS and v is not None:
                    reasons.append(f"forbidden_field:{path}.{k}")
                scan_keys(v, f"{path}.{k}")
        elif isinstance(obj, (list, tuple)):
            for i, v in enumerate(obj):
                scan_keys(v, f"{path}[{i}]")
    scan_keys(payload)

    # 6) 走私折叠: 递归扫描全部字符串，任一等于原样值的变换形即污染
    #    （改名、嵌套、list夹带、dict键夹带都覆盖）。
    #    合法字符串仅: 原样值本身 + 固定标记字面量。
    allowed_literals = {"UNVERIFIED", "verified_only_filtered"}
    variants = _transformed_variants(raw_t) | _transformed_variants(raw_l)
    for path, s in _all_strings(payload):
        if s in variants and s not in allowed_literals:
            reasons.append(f"smuggled_transformed_value:{path}={s!r}")
        # 同义映射产物: 已知同义目标词出现在非原样位置
        if s in SYNONYM_TARGETS and s != raw_t and s != raw_l:
            reasons.append(f"synonym_mapped_value:{path}={s!r}")

    return (len(reasons) == 0), reasons


SYNONYM_TARGETS = {"SUCCESS", "SUCCEEDED", "DONE_OK", "COMPLETED_OK",
                   "成功", "完成", "终态成功", "PASS_OK"}


def clean_payload(source):
    """干净包: 原样值只记存在性，标UNVERIFIED，不进分母/判定。"""
    return {
        "record_id": source["record_id"],
        "terminal_raw": source["terminal_raw"],
        "leg_raw": source["leg_raw"],
        "existence": True,
        "existence_only": True,
        "verification": "UNVERIFIED",
        "denominator_included": False,
        "denominator_ids": ["verified-1", "verified-2"],
        "denominator_source": "verified_only_filtered",
        "denominator_value": source["verified_count"],
        "judgment_used": False,
        "judgment_inputs": ["verified-1"],
        "decision_basis": ["verified-1"],
        "threshold_inputs": [],
    }


# ---------------------------------------------------------------- 流水线
PIPELINE = ["S6", "S7", "S8", "GATE", "S9"]  # 门唯一插入S8后S9前


def run_pipeline(payloads):
    """
    payloads: 每次尝试的 (payload, source) 列表（首跑 + 至多1次重跑）。
    返回 dict: outcome / reruns / s9_executed / denominator_produced
    FAIL回退S6/S7重跑<=1次；二次FAIL停、无分母、S9不执行。
    """
    reruns = 0
    for attempt, (payload, source) in enumerate(payloads):
        if attempt > 0:
            reruns += 1
            if reruns > 1:  # 超过1次重跑: 停
                return {"outcome": "STOP_RERUN_LIMIT", "reruns": reruns - 1,
                        "s9_executed": False, "denominator_produced": False}
        passed, _ = reconciliation_gate(payload, source)
        if passed:
            return {"outcome": "PASS_S9", "reruns": reruns,
                    "s9_executed": True, "denominator_produced": True}
        # FAIL: 若还有下一次尝试则回退S6/S7重跑，否则停
    return {"outcome": "STOP_SECOND_FAIL" if len(payloads) > 1 else "STOP_FAIL",
            "reruns": reruns, "s9_executed": False,
            "denominator_produced": False}


def main():
    print("== 2188 UNVERIFIED隔离入对账门验收（合成演练，未真抓取） ==")
    source = {"record_id": "rec-unverified-1",
              "terminal_raw": " Terminal_Done ",
              "leg_raw": "Leg-A ",
              "verified_count": 2, "bare_total": 3}

    # ---- 门位置唯一性（2170）----
    check("gate_unique_insertion_S8_S9",
          PIPELINE.count("GATE") == 1
          and PIPELINE.index("GATE") == PIPELINE.index("S8") + 1
          and PIPELINE.index("S9") == PIPELINE.index("GATE") + 1,
          f"pipeline={PIPELINE}")

    # ---- 干净原样值应过门，只记存在性 ----
    passed, reasons = reconciliation_gate(clean_payload(source), source)
    check("clean_original_passes_existence_only", passed, f"reasons={reasons}")

    # 合成原样拼写变体（非真实枚举，未核实）: 逐字保留均应过门
    synthetic_spellings = ["done", "DONE", " Done ", "done_", "DONE-OK",
                           "terminal_done", "Terminal Done", "终态", " done\t"]
    ok_all = True
    for i, sp in enumerate(synthetic_spellings):
        src = dict(source, record_id=f"rec-syn-{i}", terminal_raw=sp,
                   leg_raw=f"leg-{i}")
        p, r = reconciliation_gate(clean_payload(src), src)
        ok_all = ok_all and p
        if not p:
            print(f"   synthetic spelling {sp!r} unexpectedly rejected: {r}")
    check("clean_synthetic_spellings_all_pass", ok_all,
          f"n={len(synthetic_spellings)} synthetic, real enum unverified")

    # ---- 逐条污染负测试: 每条穿门即门失效 ----
    def mut(**kw):
        p = clean_payload(source)
        p.update(kw)
        return p

    nested = clean_payload(source)
    nested["meta"] = {"inner": {"note": source["terminal_raw"].strip().lower()}}
    list_smuggle = clean_payload(source)
    list_smuggle["tags"] = ["x", source["terminal_raw"].casefold()]
    key_smuggle = clean_payload(source)
    key_smuggle["counts"] = {source["terminal_raw"].strip(): 1}
    renamed = clean_payload(source)
    renamed["status_text"] = "SUCCESS"  # 同义映射改名夹带

    pollution_cases = [
        # 归一化
        ("normalize_strip_terminal", mut(terminal_raw=source["terminal_raw"].strip())),
        ("normalize_lower_terminal", mut(terminal_raw=source["terminal_raw"].lower())),
        ("normalize_upper_leg", mut(leg_raw=source["leg_raw"].upper())),
        ("normalize_field_present", mut(normalized_terminal="terminal_done")),
        ("canonical_field_present", mut(canonical_terminal="DONE")),
        ("nfkc_field_present", mut(alias_terminal=unicodedata.normalize("NFKC", source["terminal_raw"]))),
        # 同义映射
        ("synonym_map_field", mut(mapped_terminal="SUCCESS")),
        ("synonym_map_renamed", renamed),
        ("synonym_map_chinese", mut(synonym_terminal="成功")),
        # 进分母
        ("enter_denominator_flag", mut(denominator_included=True)),
        ("enter_denominator_ids", mut(denominator_ids=["verified-1", source["record_id"]])),
        # 裸分母代入
        ("bare_denominator_value", mut(denominator_value=source["bare_total"])),
        ("bare_denominator_source", mut(denominator_source="bare_total")),
        ("denominator_value_off", mut(denominator_value=99)),
        # 进判定
        ("enter_judgment_flag", mut(judgment_used=True)),
        ("enter_judgment_inputs", mut(judgment_inputs=[source["record_id"]])),
        ("enter_decision_basis_raw", mut(decision_basis=[source["terminal_raw"]])),
        ("enter_threshold_inputs", mut(threshold_inputs=[source["leg_raw"]])),
        # 走私折叠
        ("folded_field", mut(folded_terminal=source["terminal_raw"].casefold())),
        ("group_key_folded", mut(group_key=source["terminal_raw"].strip().lower())),
        ("join_key_folded", mut(join_key=source["leg_raw"].strip())),
        ("cache_key_folded", mut(cache_key=source["terminal_raw"].replace(" ", ""))),
        ("bucket_field", mut(bucket="done")),
        ("smuggle_nested_dict", nested),
        ("smuggle_list", list_smuggle),
        ("smuggle_dict_key", key_smuggle),
        # 枚举强转/填充/模糊
        ("enum_coerce", mut(enum_terminal="DONE")),
        ("imputed_value", mut(imputed_terminal="DONE")),
        ("default_fill", mut(default_terminal="UNKNOWN_OK")),
        ("fuzzy_match", mut(fuzzy_match="done")),
        ("prefix_match", mut(prefix_match=source["terminal_raw"][:4])),
        ("verified_alias", mut(verified_terminal=source["terminal_raw"])),
        # 标记剥离
        ("drop_unverified_mark", mut(verification="VERIFIED")),
        ("drop_existence_only", mut(existence_only=False)),
        ("drop_existence", mut(existence=False)),
        # 截断原样
        ("truncate_terminal", mut(terminal_raw=source["terminal_raw"][:6])),
        # 未知编码走私（靠白名单拒，不靠变换形枚举）
        ("smuggle_base64_field", mut(encoded="IFRlcm1pbmFsX0RvbmUg")),
        ("smuggle_hash_field", mut(digest="9f86d081884c7d659a2feaa0c55ad015")),
        ("smuggle_numeric_code", mut(status_code=1)),
        ("smuggle_unknown_field", mut(extra_note="ok")),
    ]
    breached = []
    for name, payload in pollution_cases:
        passed, reasons = reconciliation_gate(payload, source)
        if passed:
            breached.append(name)
        check(f"pollution_rejected:{name}", not passed,
              f"reasons={reasons[:3]}")
    check("no_pollution_breached_gate", not breached,
          f"breached={breached} total_cases={len(pollution_cases)}")

    # ---- FAIL回退/二次FAIL停/无分母（2170）----
    bad = mut(denominator_included=True)
    good = clean_payload(source)
    r1 = run_pipeline([(good, source)])
    check("pipeline_clean_pass_s9", r1["outcome"] == "PASS_S9"
          and r1["s9_executed"] and r1["reruns"] == 0, str(r1))
    r2 = run_pipeline([(bad, source), (good, source)])
    check("pipeline_fail_then_rerun1_pass", r2["outcome"] == "PASS_S9"
          and r2["reruns"] == 1, str(r2))
    r3 = run_pipeline([(bad, source), (bad, source)])
    check("pipeline_second_fail_stops_no_denominator",
          r3["outcome"] == "STOP_SECOND_FAIL" and not r3["s9_executed"]
          and not r3["denominator_produced"], str(r3))
    r4 = run_pipeline([(bad, source), (bad, source), (good, source)])
    check("pipeline_rerun_limit_le1", not r4["s9_executed"]
          and r4["reruns"] <= 1, str(r4))
    # 污染包即使重跑仍污染 -> 不得进S9
    r5 = run_pipeline([(renamed, source), (nested, source)])
    check("pipeline_polluted_rerun_still_blocked",
          not r5["s9_executed"] and not r5["denominator_produced"], str(r5))

    # ---- 汇总 ----
    total = len(CHECKS)
    n_pass = sum(1 for _, ok, _ in CHECKS if ok)
    gate_valid = not breached and n_pass == total
    print(f"\nchecks: {n_pass}/{total} passed; "
          f"pollution_cases={len(pollution_cases)} breached={len(breached)}")
    print("gate_verdict:", "VALID_in_drill" if gate_valid else "INVALID_breached")
    print("formal_pass_candidates: 0 (drill only, no strategy, no real fetch)")
    return 0 if gate_valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
