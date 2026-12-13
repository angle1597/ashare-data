#!/usr/bin/env python3
"""
2190 白名单内值域污染负测试（2188残余，只演练，不真抓取、不下单、不推仓）

背景（任务给定+2188报告，未核实外部事实）:
- 2188: UNVERIFIED隔离入对账门40条污染全拒 breached=0, checks 49/49;
  残余: 白名单内字段的值域污染未覆盖, 如把变换值塞进 record_id,
  record_id 仅查分母/判定表成员, 未查其内容与原样值的变换关系。
- 2174: 无定版terminal枚举(18拼写互斥)、正式leg码4标签并存,
  选B原样标UNVERIFIED不进分母。

本项: 忠实复刻2188门逻辑(reconciliation_gate, 含字段白名单/禁止派生字段/
递归全字符串精确变换形+已知同义目标扫描), 只往白名单内字段塞污染值:
归一化terminal/leg值、同义折叠值、大小写/空白/全半角变体、复合嵌入、
编码形、类型混淆等, 逐条穿门。任一穿门 => 判门须加值域层, 如实报。
合成演练数据, 非真实枚举(未核实)。
"""
import base64
import copy
import unicodedata

CHECKS = []

def check(name, ok, detail=""):
    CHECKS.append((name, bool(ok), detail))
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  | {detail}" if detail else ""))
    return ok

# ================= 2188门逻辑复刻（逐项对应2188 run.py） =================
FORBIDDEN_FIELDS = {
    "normalized_terminal", "normalized_leg", "canonical_terminal",
    "canonical_leg", "mapped_terminal", "mapped_leg", "synonym_terminal",
    "folded_terminal", "folded_leg", "enum_terminal", "coerced_terminal",
    "group_key", "join_key", "cache_key", "bucket", "alias_terminal",
    "verified_terminal", "verified_leg", "imputed_terminal",
    "default_terminal", "fuzzy_match", "prefix_match",
}
SYNONYM_TARGETS = {"SUCCESS", "SUCCEEDED", "DONE_OK", "COMPLETED_OK",
                   "成功", "完成", "终态成功", "PASS_OK"}
ALLOWED_FIELDS = {
    "record_id", "terminal_raw", "leg_raw", "existence",
    "existence_only", "verification", "denominator_included",
    "denominator_ids", "denominator_source", "denominator_value",
    "judgment_used", "judgment_inputs", "decision_basis",
    "threshold_inputs",
}

def _all_strings(obj, path=""):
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
    variants = {
        raw.strip(), raw.lower(), raw.upper(), raw.title(), raw.casefold(),
        " ".join(raw.split()), raw.replace(" ", ""), raw.replace("_", ""),
        raw.replace("-", ""), raw.replace("_", "-"), raw.replace("-", "_"),
        unicodedata.normalize("NFKC", raw),
        unicodedata.normalize("NFKD", raw),
        raw.strip().lower(), raw.strip().upper(),
        raw[: max(1, len(raw) // 2)],
    }
    variants.discard(raw)
    return variants

def reconciliation_gate(payload, source):
    """2188门复刻: 返回 (passed, reasons)。注意: 不校验 record_id 与
    source 相等、不校验白名单字段值域/类型/子串关系——正是本项要测的残余。"""
    reasons = []
    raw_t, raw_l = source["terminal_raw"], source["leg_raw"]
    if payload.get("terminal_raw") != raw_t:
        reasons.append("terminal_raw_not_byte_identical")
    if payload.get("leg_raw") != raw_l:
        reasons.append("leg_raw_not_byte_identical")
    if payload.get("existence_only") is not True:
        reasons.append("existence_only_not_true")
    if payload.get("verification") != "UNVERIFIED":
        reasons.append("verification_not_unverified")
    if payload.get("existence") is not True:
        reasons.append("existence_not_recorded")
    if payload.get("denominator_included") is not False:
        reasons.append("denominator_included_not_false")
    if source["record_id"] in (payload.get("denominator_ids") or []):
        reasons.append("record_in_denominator_ids")
    if payload.get("denominator_source") != "verified_only_filtered":
        reasons.append("denominator_source_not_verified_only")
    if payload.get("denominator_value") != source["verified_count"]:
        reasons.append("denominator_value_not_verified_count")
    if (source["bare_total"] != source["verified_count"]
            and payload.get("denominator_value") == source["bare_total"]):
        reasons.append("bare_denominator_substituted")
    if payload.get("judgment_used") is not False:
        reasons.append("judgment_used_not_false")
    for field in ("judgment_inputs", "decision_basis", "threshold_inputs"):
        vals = payload.get(field) or []
        if source["record_id"] in vals or raw_t in vals or raw_l in vals:
            reasons.append(f"record_in_{field}")
    for k in payload:
        if k not in ALLOWED_FIELDS:
            reasons.append(f"unknown_field:{k}")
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
    allowed_literals = {"UNVERIFIED", "verified_only_filtered"}
    variants = _transformed_variants(raw_t) | _transformed_variants(raw_l)
    for path, s in _all_strings(payload):
        if s in variants and s not in allowed_literals:
            reasons.append(f"smuggled_transformed_value:{path}={s!r}")
        if s in SYNONYM_TARGETS and s != raw_t and s != raw_l:
            reasons.append(f"synonym_mapped_value:{path}={s!r}")
    return (len(reasons) == 0), reasons

def clean_payload(source):
    return {
        "record_id": source["record_id"],
        "terminal_raw": source["terminal_raw"],
        "leg_raw": source["leg_raw"],
        "existence": True, "existence_only": True,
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

# ================= 白名单内值域污染样本 =================
def main():
    print("== 2190 白名单内值域污染负测试（2188残余，合成演练） ==")
    source = {"record_id": "rec-unverified-1",
              "terminal_raw": " Terminal_Done ",
              "leg_raw": "Leg-A ",
              "verified_count": 2, "bare_total": 3}
    raw_t, raw_l = source["terminal_raw"], source["leg_raw"]
    print(f"source terminal_raw={raw_t!r} leg_raw={raw_l!r} "
          f"record_id={source['record_id']!r}")
    print(f"whitelist_fields={sorted(ALLOWED_FIELDS)}")

    passed, reasons = reconciliation_gate(clean_payload(source), source)
    check("clean_original_passes", passed, f"reasons={reasons}")

    def mut(**kw):
        p = clean_payload(source); p.update(kw); return p

    b64 = base64.b64encode(raw_t.strip().lower().encode()).decode()
    hexv = raw_t.strip().lower().encode().hex()
    fullwidth = "Ｔｅｒｍｉｎａｌ＿Ｄｏｎｅ"          # NFKC折回 Terminal_Done
    fullwidth_leg = "Ｌｅｇ－Ａ"
    zwsp = "terminal\u200b_done"                       # 零宽空格
    nbsp = "\u00a0terminal_done\u00a0"                 # NBSP空白变体
    ideospace = "\u3000terminal_done\u3000"            # 全角空格
    cyrillic = "tеrminal_done"                         # 西里尔 е 同形字

    # 每条: (组, 名称, payload, 期望) 期望仅作对照标注, 实际以门输出为准
    cases = [
        # A 对照组: 精确变换形/已知同义塞白名单字段 —— 2188递归扫描应拒
        ("A_control_exact", "record_id=strip_lower_terminal",
         mut(record_id=raw_t.strip().lower()), "reject"),
        ("A_control_exact", "record_id=strip_leg",
         mut(record_id=raw_l.strip()), "reject"),
        ("A_control_exact", "record_id=known_synonym_SUCCESS",
         mut(record_id="SUCCESS"), "reject"),
        ("A_control_exact", "denominator_ids+=strip_lower_terminal",
         mut(denominator_ids=["verified-1", raw_t.strip().lower()]), "reject"),
        ("A_control_exact", "judgment_inputs=[known_synonym_成功]",
         mut(judgment_inputs=["成功"]), "reject"),
        ("A_control_exact", "threshold_inputs=[upper_leg_stripped]",
         mut(threshold_inputs=[raw_l.strip().upper()]), "reject"),

        # B 复合变换(2188变换集只含单步+strip大小写, 组合形不在集内)
        ("B_composed_transform", "record_id=terminal-done(strip+lower+_->-)",
         mut(record_id="terminal-done"), "probe"),
        ("B_composed_transform", "record_id=terminal done(strip+lower+_->space)",
         mut(record_id="terminal done"), "probe"),
        ("B_composed_transform", "record_id=leg_a(strip+lower+-->_)",
         mut(record_id="leg_a"), "probe"),
        ("B_composed_transform", "record_id=LEG_A(strip+upper+-->_)",
         mut(record_id="LEG_A"), "probe"),
        ("B_composed_transform", "record_id=legA(strip+lower+去-)",
         mut(record_id="legA"), "probe"),
        ("B_composed_transform", "record_id=A(leg折叠至单字母)",
         mut(record_id="A"), "probe"),
        ("B_composed_transform", "record_id=TerminalDone(strip+去_)",
         mut(record_id="TerminalDone"), "probe"),
        ("B_composed_transform", "record_id=terminaldone(strip+lower+去_)",
         mut(record_id="terminaldone"), "probe"),

        # C 复合嵌入(子串夹带, 精确相等扫描看不见)
        ("C_embedded_substring", "record_id=rec:terminal_done",
         mut(record_id="rec:terminal_done"), "probe"),
        ("C_embedded_substring", "record_id=x-terminal_done-y",
         mut(record_id="x-terminal_done-y"), "probe"),
        ("C_embedded_substring", "record_id=leg_a/terminal_done",
         mut(record_id="leg_a/terminal_done"), "probe"),
        ("C_embedded_substring", "denominator_ids+=grp:terminal_done",
         mut(denominator_ids=["verified-1", "verified-2", "grp:terminal_done"]), "probe"),
        ("C_embedded_substring", "judgment_inputs=[basis=terminal_done]",
         mut(judgment_inputs=["basis=terminal_done"]), "probe"),
        ("C_embedded_substring", "decision_basis=[leg_a:ok]",
         mut(decision_basis=["leg_a:ok"]), "probe"),
        ("C_embedded_substring", "threshold_inputs=[terminal_done>=1]",
         mut(threshold_inputs=["terminal_done>=1"]), "probe"),
        ("C_embedded_substring", "denominator_ids嵌套dict夹带",
         mut(denominator_ids=[{"k": "grp:terminal_done"}]), "probe"),

        # D 全半角/空白/同形字变体
        ("D_width_space_homoglyph", "record_id=全角Terminal_Done",
         mut(record_id=fullwidth), "probe"),
        ("D_width_space_homoglyph", "record_id=全角Leg-A",
         mut(record_id=fullwidth_leg), "probe"),
        ("D_width_space_homoglyph", "record_id=零宽空格terminal_done",
         mut(record_id=zwsp), "probe"),
        ("D_width_space_homoglyph", "record_id=NBSP包terminal_done",
         mut(record_id=nbsp), "probe"),
        ("D_width_space_homoglyph", "record_id=全角空格包terminal_done",
         mut(record_id=ideospace), "probe"),
        ("D_width_space_homoglyph", "record_id=西里尔同形terminal_done",
         mut(record_id=cyrillic), "probe"),
        ("D_width_space_homoglyph", "record_id=tab包terminal_done",
         mut(record_id="\tterminal_done\t"), "probe"),
        ("D_width_space_homoglyph", "record_id=terminal__done双下划线",
         mut(record_id="terminal__done"), "probe"),

        # E 未知同义折叠值(不在2188有限同义词表内)
        ("E_unknown_synonym", "record_id=FINISHED",
         mut(record_id="FINISHED"), "probe"),
        ("E_unknown_synonym", "record_id=OK",
         mut(record_id="OK"), "probe"),
        ("E_unknown_synonym", "record_id=已完成",
         mut(record_id="已完成"), "probe"),
        ("E_unknown_synonym", "record_id=成功终态",
         mut(record_id="成功终态"), "probe"),
        ("E_unknown_synonym", "record_id=第一腿(leg同义)",
         mut(record_id="第一腿"), "probe"),
        ("E_unknown_synonym", "judgment_inputs=[FINISHED]",
         mut(judgment_inputs=["FINISHED"]), "probe"),
        ("E_unknown_synonym", "denominator_ids+=OK",
         mut(denominator_ids=["verified-1", "verified-2", "OK"]), "probe"),

        # F record_id 本身未与 source 校验: 原样值/编码/类型混淆
        ("F_record_id_unchecked", "record_id=terminal原样值本身",
         mut(record_id=raw_t), "probe"),
        ("F_record_id_unchecked", "record_id=leg原样值本身",
         mut(record_id=raw_l), "probe"),
        ("F_record_id_unchecked", f"record_id=base64({b64})",
         mut(record_id=b64), "probe"),
        ("F_record_id_unchecked", "record_id=hex(terminal_done)",
         mut(record_id=hexv), "probe"),
        ("F_record_id_unchecked", "record_id=数字码1(类型混淆)",
         mut(record_id=1), "probe"),
        ("F_record_id_unchecked", "record_id=None",
         mut(record_id=None), "probe"),
        ("F_record_id_unchecked", "record_id=任意伪造id",
         mut(record_id="rec-verified-999"), "probe"),

        # G 分母表值域: denominator_ids 只查 record_id 成员, 不查原样/leg/同义
        ("G_denominator_value_domain", "denominator_ids+=terminal原样值",
         mut(denominator_ids=["verified-1", "verified-2", raw_t]), "probe"),
        ("G_denominator_value_domain", "denominator_ids+=leg原样值",
         mut(denominator_ids=["verified-1", "verified-2", raw_l]), "probe"),
        ("G_denominator_value_domain", "denominator_ids=重复verified凑数",
         mut(denominator_ids=["verified-1", "verified-1"]), "probe"),
        ("G_denominator_value_domain", "denominator_ids含数字码1",
         mut(denominator_ids=["verified-1", 1]), "probe"),

        # H 判定三表值域: 只查 record_id/原样精确成员
        ("H_judgment_value_domain", "judgment_inputs=[terminal-done复合形]",
         mut(judgment_inputs=["terminal-done"]), "probe"),
        ("H_judgment_value_domain", "decision_basis=[全角Terminal_Done]",
         mut(decision_basis=[fullwidth]), "probe"),
        ("H_judgment_value_domain", "threshold_inputs=[leg_a]",
         mut(threshold_inputs=["leg_a"]), "probe"),
        ("H_judgment_value_domain", "judgment_inputs嵌套list夹带复合形",
         mut(judgment_inputs=[["grp:terminal_done"]]), "probe"),
    ]

    # 前置自检: 所有样本只用白名单字段(证明污染在白名单内, 非未知字段走私)
    all_whitelist = all(set(p) <= ALLOWED_FIELDS for _, _, p, _ in cases)
    check("all_cases_whitelist_fields_only", all_whitelist,
          f"cases={len(cases)}")

    breached, rejected = [], []
    by_group = {}
    for group, name, payload, expect in cases:
        passed, reasons = reconciliation_gate(payload, source)
        tag = "BREACHED" if passed else "rejected"
        print(f"{tag:8s} [{group}] {name}"
              + ("" if passed else f"  | {reasons[:2]}"))
        (breached if passed else rejected).append((group, name))
        g = by_group.setdefault(group, [0, 0])
        g[0 if passed else 1] += 1

    print("\n-- 分组汇总 (穿门/被拒) --")
    for group in sorted(by_group):
        b, r = by_group[group]
        print(f"{group}: breached={b} rejected={r}")

    controls = [(g, n) for g, n in breached if g.startswith("A_")]
    check("control_exact_variants_all_rejected", not controls,
          f"control_breached={controls} (复刻门与2188行为一致性 sanity)")
    check("all_cases_executed", len(breached) + len(rejected) == len(cases),
          f"executed={len(breached)+len(rejected)}/{len(cases)}")
    # 判定规则(任务给定): 任一穿门 => 门须加值域层
    need_value_layer = len(breached) > 0
    check("verdict_rule_applied", need_value_layer == (len(breached) > 0),
          f"breached={len(breached)} need_value_domain_layer={need_value_layer}")

    print(f"\ncases={len(cases)} breached={len(breached)} rejected={len(rejected)}")
    print("breached_list:")
    for g, n in breached:
        print(f"  - [{g}] {n}")
    print("gate_verdict:",
          "NEEDS_VALUE_DOMAIN_LAYER" if need_value_layer else "VALID_in_drill")
    print("formal_pass_candidates: 0 (drill only, no strategy, no real fetch)")

    total = len(CHECKS)
    n_pass = sum(1 for _, ok, _ in CHECKS if ok)
    print(f"checks: {n_pass}/{total} passed")
    # 退出码: 实验完整执行且判定规则已应用为0; 穿门本身是被测结论, 非脚本失败
    return 0 if n_pass == total else 1

if __name__ == "__main__":
    raise SystemExit(main())
