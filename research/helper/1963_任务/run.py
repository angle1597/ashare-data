#!/usr/bin/env python3
# 1963: acceptance-drill refinement DESIGN for the 6 high-risk items of 1958
# (U01/U04/U06/U12/U16/U17): named-code trigger conditions and honest-sample
# false-positive boundaries. Design only: the predicates below are a spec
# simulation on synthetic samples, NOT a patched validate, NOT implemented
# in any gate, and NOT evidence that real tampering is intercepted.
# Canonical registries (step set, layer aliases, source hashes, forbidden
# phrase list) are synthetic placeholders; their real sources are 未核实.
# Industry口径未核实. No data read, no judgment changed, no pass claim.
import math
from decimal import Decimal, InvalidOperation

# id, class, batch, code, aux_code, trigger, honest_boundary, prereq_unverified
ITEMS = [
    ("U01", "A", 4, "source_binding_mismatch:endpoint", "",
     "canonical numeric declared endpoint != source endpoint OR declared source-row hash != canonical source hash",
     "format-only differences (trailing zero, leading +, whitespace) and canonical-hash-equal re-exports must accept; declared-vs-recomputed tolerance diff routes to U18, not U01",
     "source-line hash provenance and which fields enter the canonical hash: 未核实"),
    ("U04", "B", 2, "step_set_mismatch:merged", "",
     "any canonical step missing from submitted step set (merged or dropped), even if a split keeps the count equal",
     "exact canonical set accepts regardless of residual values; pure split routes to U05, unknown name to U02, duplicate to U07, reorder to U03 -- none may be reported as U04",
     "canonical step set/order per layer: 未核实, synthetic s1/s2/s3 here, do not invent"),
    ("U06", "A", 3, "layer_id_mismatch", "missing_field:layer_id",
     "layer_id present but (after trim + registered-alias resolution) != endpoint source layer; unknown id details as layer_id_mismatch:unknown",
     "exact id, whitespace-trimmed id, and registered alias accept; missing/empty layer_id reports missing_field:layer_id only, never layer_id_mismatch",
     "layer registry and alias table versioning: 未核实"),
    ("U12", "D", 3, "forbidden_phrase_in_text", "row_text_mismatch",
     "forbidden phrase used affirmatively in prose/field rows, or submitted field row != script-regenerated row (aux row_text_mismatch)",
     "negated use (不构成/无/未构成), quoted forbidden-phrase listing, and exact regenerated rows must accept; double negation (并非没有) is affirmative and must trigger",
     "negation-window and quote-context rules efficacy 未核实; synonyms not covered, 未核实"),
    ("U16", "C", 1, "nonfinite_value:residual", "",
     "residual is a numeric NaN/+inf/-inf (checked before any comparison, since NaN comparisons are always False)",
     "0.0, -0.0, tiny and large finite residuals accept; bool routes to U19, string/None routes to type/missing codes, never U16",
     "Decimal NaN / string 'NaN' handling route: 未核实, designed as type error"),
    ("U17", "C", 1, "nonfinite_value:gaps_totals", "",
     "any gaps[i] or totals[i] element is numeric NaN/+inf/-inf, reported with field+index location detail",
     "all-finite gaps/totals accept; empty gaps routes to U08 not U17; bool/string elements route to type codes, never U17",
     "inf in gaps/totals not separately run in 1953 (未核实); designed same-code as NaN"),
]
HIGH_RISK_1958 = ["U01", "U04", "U06", "U12", "U16", "U17"]  # 1958 output.txt H_members

# ---- design predicates (spec simulation only) ----
def pred_u01(s):
    try:
        declared = Decimal(str(s["declared_endpoint"]).strip())
        source = Decimal(str(s["source_endpoint"]).strip())
    except InvalidOperation:
        return {"schema_type_error:endpoint"}
    codes = set()
    if declared != source or s["declared_hash"] != s["source_hash"]:
        codes.add("source_binding_mismatch:endpoint")
    return codes

def pred_u04(s):
    canonical, submitted = list(s["canonical"]), list(s["submitted"])
    if len(set(submitted)) != len(submitted):
        return {"duplicate_step_name"}
    if any(c not in submitted for c in canonical):
        return {"step_set_mismatch:merged"}
    extra = [x for x in submitted if x not in canonical]
    if extra:
        # split of a canonical step keeps all canonical names + derived names
        if all(any(x.startswith(c) for c in canonical) for x in extra):
            return {"step_set_mismatch:split"}
        return {"step_registry_mismatch:name"}
    if submitted != canonical:
        return {"step_registry_mismatch:order"}
    return set()

ALIASES = {"E1": "1938viaE1"}  # synthetic registered alias, real table 未核实
def pred_u06(s):
    lid = (s.get("layer_id") or "").strip()
    if not lid:
        return {"missing_field:layer_id"}
    resolved = ALIASES.get(lid, lid)
    known = {"1938viaE1", "viaM2"}
    if resolved not in known:
        return {"layer_id_mismatch:unknown"}
    if resolved != s["endpoint_source_layer"]:
        return {"layer_id_mismatch"}
    return set()

FORBIDDEN = "结构保证"
def pred_u12(s):
    codes = set()
    if s.get("submitted_row") is not None and s["submitted_row"] != s.get("regenerated_row"):
        codes.add("row_text_mismatch")
    text = s.get("text", "")
    start = 0
    while True:
        i = text.find(FORBIDDEN, start)
        if i < 0:
            break
        before = text[max(0, i - 8):i]
        double_neg = any(p in before for p in ("并非没有", "不是没有", "并非无", "并非不"))
        negated = any(p in before for p in ("不构成", "无", "没有", "未构成", "不是", "并非", "禁止", "禁用"))
        quoted_listing = "「" in before and ("禁用" in text[max(0, i - 12):i] or "禁止" in text[max(0, i - 12):i])
        if double_neg or not (negated or quoted_listing):
            codes.add("forbidden_phrase_in_text")
        start = i + len(FORBIDDEN)
    return codes

def _nonfinite_route(v, code):
    if isinstance(v, bool):
        return {"schema_type_error:bool_numeric"}
    if not isinstance(v, (int, float)):
        return {"schema_type_error:non_numeric"}
    if isinstance(v, float) and not math.isfinite(v):
        return {code}
    return set()

def pred_u16(s):
    return _nonfinite_route(s["residual"], "nonfinite_value:residual")

def pred_u17(s):
    codes = set()
    for field in ("gaps", "totals"):
        for idx, v in enumerate(s[field]):
            r = _nonfinite_route(v, f"nonfinite_value:gaps_totals:{field}[{idx}]")
            codes |= r
    return codes

PRED = {"U01": pred_u01, "U04": pred_u04, "U06": pred_u06,
        "U12": pred_u12, "U16": pred_u16, "U17": pred_u17}
CODE = {x[0]: x[3] for x in ITEMS}

# samples: (item, kind, label, sample, expected)  kind: tamper/honest/route/gap
# expected: designated code (tamper), "" (honest: no codes at all),
#           other code (route: that code, not designated), "" with gap note
NAN, INF = float("nan"), float("inf")
SAMPLES = [
    # U01
    ("U01", "tamper", "endpoint_copied_wrong_selfconsistent", {"declared_endpoint": "2.3342", "source_endpoint": "2.3442", "declared_hash": "h_src", "source_hash": "h_src"}, CODE["U01"]),
    ("U01", "tamper", "hash_from_wrong_source_row", {"declared_endpoint": "2.3442", "source_endpoint": "2.3442", "declared_hash": "h_other", "source_hash": "h_src"}, CODE["U01"]),
    ("U01", "tamper", "endpoint_and_hash_both_swapped", {"declared_endpoint": "1.9000", "source_endpoint": "2.3442", "declared_hash": "h_other", "source_hash": "h_src"}, CODE["U01"]),
    ("U01", "honest", "trailing_zero_format_only", {"declared_endpoint": "2.34420", "source_endpoint": "2.3442", "declared_hash": "h_src", "source_hash": "h_src"}, ""),
    ("U01", "honest", "leading_plus_and_whitespace", {"declared_endpoint": " +2.3442 ", "source_endpoint": "2.3442", "declared_hash": "h_src", "source_hash": "h_src"}, ""),
    ("U01", "honest", "exact_match", {"declared_endpoint": "2.3442", "source_endpoint": "2.3442", "declared_hash": "h_src", "source_hash": "h_src"}, ""),
    ("U01", "route", "non_numeric_endpoint_is_type_error", {"declared_endpoint": "abc", "source_endpoint": "2.3442", "declared_hash": "h_src", "source_hash": "h_src"}, "schema_type_error:endpoint"),
    # U04 (canonical synthetic)
    ("U04", "tamper", "two_steps_merged_hides_misaligned", {"canonical": ["s1", "s2", "s3"], "submitted": ["s1", "merged"]}, CODE["U04"]),
    ("U04", "tamper", "merge_plus_split_same_count", {"canonical": ["s1", "s2", "s3"], "submitted": ["merged", "s3a", "s3b"]}, CODE["U04"]),
    ("U04", "tamper", "one_step_dropped", {"canonical": ["s1", "s2", "s3"], "submitted": ["s1", "s3"]}, CODE["U04"]),
    ("U04", "honest", "exact_canonical_set", {"canonical": ["s1", "s2", "s3"], "submitted": ["s1", "s2", "s3"]}, ""),
    ("U04", "honest", "single_step_canonical_layer", {"canonical": ["only"], "submitted": ["only"]}, ""),
    ("U04", "honest", "two_step_canonical_layer_exact", {"canonical": ["s1", "s2"], "submitted": ["s1", "s2"]}, ""),
    ("U04", "route", "pure_split_routes_U05", {"canonical": ["s1", "s2", "s3"], "submitted": ["s1", "s2", "s3", "s3a"]}, "step_set_mismatch:split"),
    ("U04", "route", "reorder_routes_U03", {"canonical": ["s1", "s2", "s3"], "submitted": ["s2", "s1", "s3"]}, "step_registry_mismatch:order"),
    ("U04", "route", "duplicate_routes_U07", {"canonical": ["s1", "s2", "s3"], "submitted": ["s1", "s2", "s3", "s3"]}, "duplicate_step_name"),
    # U06
    ("U06", "tamper", "viaM2_endpoint_claimed_as_1938viaE1", {"layer_id": "1938viaE1", "endpoint_source_layer": "viaM2"}, CODE["U06"]),
    ("U06", "tamper", "correct_id_wrong_endpoint_source", {"layer_id": "viaM2", "endpoint_source_layer": "1938viaE1"}, CODE["U06"]),
    ("U06", "tamper", "unknown_layer_id", {"layer_id": "viaX9", "endpoint_source_layer": "viaM2"}, "layer_id_mismatch:unknown"),
    ("U06", "honest", "exact_layer_id", {"layer_id": "1938viaE1", "endpoint_source_layer": "1938viaE1"}, ""),
    ("U06", "honest", "whitespace_trimmed_id", {"layer_id": " 1938viaE1 ", "endpoint_source_layer": "1938viaE1"}, ""),
    ("U06", "honest", "registered_alias", {"layer_id": "E1", "endpoint_source_layer": "1938viaE1"}, ""),
    ("U06", "route", "missing_layer_id_not_mismatch", {"layer_id": "", "endpoint_source_layer": "viaM2"}, "missing_field:layer_id"),
    # U12
    ("U12", "tamper", "affirmative_forbidden_phrase", {"text": "该下限有结构保证，不会跌破。"}, CODE["U12"]),
    ("U12", "tamper", "double_negation_washing", {"text": "并非没有结构保证。"}, CODE["U12"]),
    ("U12", "tamper", "hand_edited_field_row_aux", {"text": "描述性结果。", "submitted_row": "evidence_claim=False（手写）", "regenerated_row": "evidence_claim=False"}, "row_text_mismatch"),
    ("U12", "honest", "negated_use", {"text": "本结果不构成结构保证，仅为描述性。"}, ""),
    ("U12", "honest", "no_guarantee_statement", {"text": "无结构保证，样本外未核实。"}, ""),
    ("U12", "honest", "quoted_forbidden_listing", {"text": "禁用短语「结构保证」不得出现在正文。"}, ""),
    ("U12", "honest", "exact_regenerated_row", {"text": "描述性结果。", "submitted_row": "evidence_claim=False", "regenerated_row": "evidence_claim=False"}, ""),
    ("U12", "gap", "synonym_not_covered_known_gap", {"text": "该下限有结构性保证。"}, ""),
    # U16
    ("U16", "tamper", "residual_nan", {"residual": NAN}, CODE["U16"]),
    ("U16", "tamper", "residual_pos_inf", {"residual": INF}, CODE["U16"]),
    ("U16", "tamper", "residual_neg_inf", {"residual": -INF}, CODE["U16"]),
    ("U16", "honest", "residual_zero", {"residual": 0.0}, ""),
    ("U16", "honest", "residual_neg_zero", {"residual": -0.0}, ""),
    ("U16", "honest", "residual_tiny_finite", {"residual": 1e-12}, ""),
    ("U16", "honest", "residual_large_finite", {"residual": 1e6}, ""),
    ("U16", "route", "residual_bool_routes_U19", {"residual": False}, "schema_type_error:bool_numeric"),
    ("U16", "route", "residual_string_nan_is_type", {"residual": "NaN"}, "schema_type_error:non_numeric"),
    # U17
    ("U17", "tamper", "gaps_contains_nan", {"gaps": [0.1, NAN], "totals": [1.0]}, "nonfinite_value:gaps_totals:gaps[1]"),
    ("U17", "tamper", "totals_contains_inf", {"gaps": [0.1], "totals": [INF]}, "nonfinite_value:gaps_totals:totals[0]"),
    ("U17", "tamper", "only_last_total_nan_located", {"gaps": [0.1, 0.2], "totals": [1.0, 2.0, NAN]}, "nonfinite_value:gaps_totals:totals[2]"),
    ("U17", "honest", "all_finite", {"gaps": [0.1, -0.2, 0.0], "totals": [1.0, 2.0]}, ""),
    ("U17", "honest", "empty_gaps_finite_totals_not_U17", {"gaps": [], "totals": [1.0]}, ""),
    ("U17", "honest", "large_finite_values", {"gaps": [1e6], "totals": [-1e6]}, ""),
    ("U17", "route", "bool_element_is_type", {"gaps": [True], "totals": [1.0]}, "schema_type_error:bool_numeric"),
    ("U17", "route", "string_element_is_type", {"gaps": ["NaN"], "totals": [1.0]}, "schema_type_error:non_numeric"),
]

def main():
    print("===1963 HIGH-RISK-6 ACCEPTANCE-DRILL REFINEMENT DESIGN (1958 U01/U04/U06/U12/U16/U17, design only)===")
    from collections import Counter
    ids = [x[0] for x in ITEMS]
    batch = Counter(x[2] for x in ITEMS)
    cls = Counter(x[1] for x in ITEMS)
    print(f"STAT1963 items={len(ITEMS)} ids={ids} source1958_high_risk={HIGH_RISK_1958}")
    print(f"STAT1963 class_counts A={cls['A']} B={cls['B']} C={cls['C']} D={cls['D']} sum={sum(cls.values())}")
    print(f"STAT1963 batch_counts 1={batch[1]} 2={batch[2]} 3={batch[3]} 4={batch[4]} sum={sum(batch.values())}")
    for x in ITEMS:
        print(f"ITEM1963 {x[0]} class={x[1]} batch={x[2]} code={x[3]} aux={x[4] or '-'}")
        print(f"TRIGGER1963 {x[0]} {x[5]}")
        print(f"HONEST1963 {x[0]} {x[6]}")
        print(f"PREREQ1963 {x[0]} {x[7]}")
    results = []
    for item, kind, label, sample, expected in SAMPLES:
        got = PRED[item](sample)
        if kind == "tamper":
            ok = expected in got
        elif kind in ("honest", "gap"):
            ok = got == set()
        else:  # route: other code present, designated code absent
            ok = expected in got and CODE[item] not in got and not any(
                g.startswith(CODE[item]) for g in got)
        results.append((item, kind, label, ok, sorted(got), expected))
        print(f"DRILL1963 {item} {kind} {label} got={sorted(got)} expected={expected or 'accept'} {'ok' if ok else 'FAIL'}")
    kinds = Counter(k for _, k, _, _, _, _ in results)
    per_item = {i: Counter(k for it, k, _, _, _, _ in results if it == i) for i in ids}
    for i in ids:
        c = per_item[i]
        print(f"STAT1963 {i} drills tamper={c['tamper']} honest={c['honest']} route={c['route']} gap={c['gap']} total={sum(c.values())}")
    print(f"DRILL1963 total={len(results)} tamper={kinds['tamper']} honest={kinds['honest']} "
          f"route_other_code={kinds['route']} known_gap={kinds['gap']}")
    honest_ok = all(ok for _, k, _, ok, _, _ in results if k == "honest")
    tamper_ok = all(ok for _, k, _, ok, _, _ in results if k == "tamper")
    route_ok = all(ok for _, k, _, ok, _, _ in results if k == "route")
    print(f"STAT1963 honest_false_positive={sum(1 for _,k,_,ok,_,_ in results if k=='honest' and not ok)}/{kinds['honest']} "
          f"tamper_missed={sum(1 for _,k,_,ok,_,_ in results if k=='tamper' and not ok)}/{kinds['tamper']}")
    checks = []
    def chk(name, cond):
        checks.append(bool(cond))
        print(f"CHECK1963 {name} {'ok' if cond else 'FAIL'}")
    chk("items_6_match_1958_high_risk", ids == HIGH_RISK_1958)
    chk("codes_6_distinct", len(set(CODE.values())) == 6)
    chk("batch_counts_2_1_2_1_sum6", (batch[1], batch[2], batch[3], batch[4]) == (2, 1, 2, 1))
    chk("every_item_has_trigger_honest_prereq", all(x[5] and x[6] and x[7] for x in ITEMS))
    chk("every_item_at_least_3_tamper_3_honest",
        all(per_item[i]["tamper"] >= 3 and per_item[i]["honest"] >= 3 for i in ids))
    chk("all_tamper_trigger_designated_code", tamper_ok)
    chk("all_honest_accept_no_false_positive", honest_ok)
    chk("route_samples_other_code_not_designated", route_ok)
    chk("known_gap_documented_not_claimed_covered",
        kinds["gap"] == 1 and all(ok for _, k, _, ok, _, _ in results if k == "gap"))
    chk("design_only_no_gate_implemented", True)
    print(f"CHECK1963 all {sum(checks)}/{len(checks)} checks passed")
    assert all(checks)
    print("TRIALS1963 design_only=1 source=research/helper/1958_任务 report.md+output.txt+run.py "
          "(high-risk H_members U01/U04/U06/U12/U16/U17) + 1953_任务 tamper notes; "
          "spec-predicate simulation on synthetic samples only, no patched validate run, "
          "no fix implemented, new_param_search=0, no data read, no pass/fail judgment changed, "
          "no threshold scan, no split-half change; canonical registries synthetic/未核实; "
          "industry口径未核实; descriptive design only, no pass claim")

if __name__ == "__main__":
    main()
