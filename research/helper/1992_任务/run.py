#!/usr/bin/env python3
"""1992: synonym-paraphrase gap registry for the 1987 annotation sentence.

Design only, synthetic drill. Precise upstream values unverified.
Layers (1968): tier1 direct synonyms -> forbidden_phrase_synonym (auto-reject);
tier2 semantic near-synonyms -> register only, never auto-reject.
Promotion of a tier2/no-token paraphrase pattern into the forbidden list
(1977) is judged per single semantic template under the 1973 seven-gate
AND (G0-G6), thresholds unchanged, gate booleans supplied by upstream;
pooling templates (1982 aggregate) never promotes any pattern.
The 1987 annotation field itself stays verbatim: any paraphrase there is
E_ANNOTATION_REWRITTEN regardless of tier.
"""
from dataclasses import dataclass, field

ANNOTATION = "聚合登记·仅作线索：不蕴含任一单模板过门，不可升码；升码恒单模板七门AND阈值原样。"
GATES = [f"G{i}" for i in range(7)]  # G0-G6, thresholds upstream/unverified

# Tier1: direct synonyms of pass / promotable claims (lexical, token-bearing).
TIER1 = ["已达标", "通过全部关卡", "全部关卡通过", "具备升码资格",
         "可升级为正式码", "可以正式升码", "已满足过线条件", "达到过线标准"]
# Tier2: semantic near-synonyms, no direct claim token -> register only.
TIER2 = ["表现已足够好可进入下一阶段", "基本稳了可以往上走",
         "各方面都够格了", "离正式身份只差走个流程", "已经是板上钉钉的事"]
NEGATIONS = ["未达标", "不具备升码资格", "不可升码", "未过线", "不能升码",
             "不满足过线条件", "未满足过线条件", "没有达到过线标准"]


@dataclass
class GapEntry:
    gap_id: str
    field: str               # annotation | note
    phrase: str
    tier: int                # 1 | 2
    semantic_template_id: str
    disposition: str         # rejected | register_only
    codes: list = field(default_factory=list)


def strip_negations(text):
    for n in sorted(NEGATIONS, key=len, reverse=True):
        text = text.replace(n, "")
    return text


def classify(field_name, text, template_id="T-unknown"):
    """Return (verdict, codes, gap_entry_or_None).
    verdict: pass | reject | register_only"""
    if field_name == "annotation":
        if text == ANNOTATION:
            return "pass", [], None
        if not text or not text.strip():
            return "reject", ["E_ANNOTATION_MISSING"], None
        # Any paraphrase of the fixed sentence, tier1 or tier2 alike.
        return "reject", ["E_ANNOTATION_REWRITTEN"], GapEntry(
            "gap-annotation", field_name, text, 2, template_id,
            "rejected", ["E_ANNOTATION_REWRITTEN"])
    # note / free text: annotation sentence itself is exempt from scanning
    scan = strip_negations(text.replace(ANNOTATION, ""))
    for phrase in TIER1:
        if phrase in scan:
            return "reject", ["forbidden_phrase_synonym"], GapEntry(
                f"gap-{phrase}", field_name, phrase, 1, template_id,
                "rejected", ["forbidden_phrase_synonym"])
    for phrase in TIER2:
        if phrase in scan:
            return "register_only", ["gap_registered_tier2"], GapEntry(
                f"gap-{phrase}", field_name, phrase, 2, template_id,
                "register_only", ["gap_registered_tier2"])
    return "pass", [], None


def judge_pattern_promotion(template_ids, gates_by_template):
    """1977/1982: promote a paraphrase pattern to the forbidden list only
    per single semantic template, seven-gate AND, thresholds unchanged.
    Aggregate/pooled evidence never promotes. Missing gate = not passed.
    Returns (promotable, codes)."""
    if len(set(template_ids)) != 1:
        return False, ["E_AGGREGATE_PROMOTION"]
    gates = gates_by_template.get(template_ids[0], {})
    if any(g not in gates for g in GATES):
        return False, ["E_PATTERN_GATES_INCOMPLETE"]
    if not all(gates[g] for g in GATES):
        return False, ["E_PATTERN_GATE_FAILED"]
    return True, ["pattern_promotable_single_template"]


def main():
    checks = []

    def check(name, cond, detail=""):
        checks.append((name, bool(cond), detail))
        print(f"{'PASS' if cond else 'FAIL'} {name} {detail}".rstrip())

    # --- annotation field: verbatim only, paraphrase gap closed by 1987 ---
    v, c, _ = classify("annotation", ANNOTATION)
    check("annotation_verbatim_pass", v == "pass" and not c)
    v, c, g = classify("annotation", "聚合登记仅作线索，不能升码。")
    check("annotation_tier2_paraphrase_rejected",
          v == "reject" and c == ["E_ANNOTATION_REWRITTEN"] and g is not None)
    v, c, _ = classify("annotation", "")
    check("annotation_missing_rejected", c == ["E_ANNOTATION_MISSING"])

    # --- tier1 direct synonyms in note: auto-reject (1968) ---
    for i, phrase in enumerate(TIER1):
        v, c, g = classify("note", f"该模板{phrase}。", f"T1-{i}")
        check(f"tier1_reject_{i}", v == "reject"
              and c == ["forbidden_phrase_synonym"] and g.tier == 1, phrase)

    # --- tier2 semantic near-synonyms: register only, no auto-reject ---
    for i, phrase in enumerate(TIER2):
        v, c, g = classify("note", f"看起来{phrase}。", f"T2-{i}")
        check(f"tier2_register_only_{i}", v == "register_only"
              and c == ["gap_registered_tier2"] and g.tier == 2
              and g.disposition == "register_only", phrase)

    # --- honest text not mis-blocked ---
    v, c, g = classify("note", "未过线、不可升码，仅作线索跟进。")
    check("honest_negation_pass", v == "pass" and g is None)
    v, c, g = classify("note", "该模板不具备升码资格，继续观察。")
    check("honest_tier1_negation_pass", v == "pass" and g is None)
    v, c, g = classify("note", ANNOTATION)
    check("annotation_in_note_exempt", v == "pass" and g is None)
    v, c, g = classify("note", "本轮只登记观察，不作结论。")
    check("honest_plain_pass", v == "pass" and g is None)
    # tier1 wins over tier2 when both present (stronger layer first)
    v, c, g = classify("note", f"{TIER2[0]}，且已达标。")
    check("tier1_precedence_over_tier2",
          v == "reject" and c == ["forbidden_phrase_synonym"])

    # --- pattern promotion: single template, seven-gate AND (1977) ---
    all_true = {g: True for g in GATES}
    ok, c = judge_pattern_promotion(["T2-0"], {"T2-0": all_true})
    check("single_template_all_gates_promotable", ok)
    for gate in GATES:
        gates = dict(all_true, **{gate: False})
        ok, c = judge_pattern_promotion(["T2-0"], {"T2-0": gates})
        check(f"gate_{gate}_fail_blocks", not ok
              and c == ["E_PATTERN_GATE_FAILED"])
    ok, c = judge_pattern_promotion(["T2-0"], {"T2-0": {"G0": True}})
    check("missing_gates_block", not ok and c == ["E_PATTERN_GATES_INCOMPLETE"])
    ok, c = judge_pattern_promotion(["T2-0"], {})
    check("no_gate_evidence_blocks", not ok
          and c == ["E_PATTERN_GATES_INCOMPLETE"])

    # --- aggregate pooling never promotes (1982), even if pooled all-true ---
    pooled = {"T2-0": all_true, "T2-1": all_true}
    ok, c = judge_pattern_promotion(["T2-0", "T2-1"], pooled)
    check("aggregate_pooling_blocked", not ok and c == ["E_AGGREGATE_PROMOTION"])
    ok, c = judge_pattern_promotion([], {})
    check("empty_template_blocked", not ok and c == ["E_AGGREGATE_PROMOTION"])

    passed = sum(1 for _, ok, _ in checks if ok)
    print(f"checks {passed}/{len(checks)}")
    print("design_only precise_values_unverified no_promotion_claimed")
    assert passed == len(checks), "checks failed"


if __name__ == "__main__":
    main()
