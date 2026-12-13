#!/usr/bin/env python3
# 1953: 1948 validation-gate error-code coverage.
# Part 1: distribution of error codes over the 14 tamper drills transcribed
#         verbatim from prior/1948_output.txt DRILL1948 lines (21 rows).
# Part 2: uncovered-tamper drill design. To avoid claiming interception
#         without evidence, analyse/sign/honest_claim/validate below are
#         REUSED (copied) from prior/1948_run.py and actually executed on
#         each designed tamper; verdicts reported are the reused gate's.
#         Proposed new codes/fixes are design only, NOT implemented here.
# Design only: no data read, no upstream file modified, no judgment changed,
# no threshold scan, no split-half change, no pass claim. Industry口径未核实.
import copy, os
from collections import Counter

# --- transcribed DRILL1948 rows (1948_output.txt, verbatim names/errors/expected) ---
# (name, verdict, errors tuple, expected: None=accept else designated code)
DRILL1948 = [
    ("honest_1938viaE1", "accept", (), None),
    ("honest_1908", "accept", (), None),
    ("honest_viaM2", "accept", (), None),
    ("honest_counter1", "accept", (), None),
    ("tamper_zero_residual_on_misaligned_1908", "reject", ("residual_mismatch",), "residual_mismatch"),
    ("tamper_aligned_label_on_1908", "reject", ("classification_mismatch", "misaligned_list_mismatch"), "classification_mismatch"),
    ("tamper_omit_misaligned_step_1908", "reject", ("misaligned_list_mismatch",), "misaligned_list_mismatch"),
    ("tamper_structural_guarantee_claim_1938", "reject", ("residual_as_evidence_forbidden",), "residual_as_evidence_forbidden"),
    ("tamper_share_proof_claim_viaM2", "reject", ("residual_as_evidence_forbidden",), "residual_as_evidence_forbidden"),
    ("tamper_mixed_precision_anchor_0.0327_1908", "reject", ("residual_mismatch", "mixed_precision_subtraction"), "mixed_precision_subtraction"),
    ("tamper_wrong_binding_1938", "reject", ("binding_mismatch",), "binding_mismatch"),
    ("tamper_flipped_d_sign_1938", "reject", ("d_signs_mismatch",), "d_signs_mismatch"),
    ("tamper_negative_gap_1908", "reject", ("gaps_mismatch", "gap_negative_impossible"), "gap_negative_impossible"),
    ("tamper_totals_inflated_1938", "reject", ("totals_mismatch",), "totals_mismatch"),
    ("tamper_unannotated_rounding_totals_1908", "reject", ("totals_rounding_unannotated",), "totals_rounding_unannotated"),
    ("honest_annotated_rounding_totals_1908", "accept", (), None),
    ("tamper_missing_d_signs_field", "reject", ("missing_field:d_signs",), "missing_field:d_signs"),
    ("tamper_tie_claimed_zero_nonzero_d", "reject", ("classification_mismatch", "misaligned_list_mismatch", "residual_mismatch"), "residual_mismatch"),
    ("tamper_upper_binding_claimed_zero", "reject", ("residual_mismatch",), "residual_mismatch"),
    ("honest_tie_synthetic", "accept", (), None),
    ("honest_upper_synthetic", "accept", (), None),
]

# --- gate error-code inventory (1948_report.md 校验门设计 section) ---
# missing_field is one family with 9 field subcodes; the rest are single codes.
GATE_CODES = ["missing_field:<名>", "binding_mismatch", "classification_mismatch",
              "misaligned_list_mismatch", "residual_mismatch",
              "residual_negative_impossible", "gaps_mismatch",
              "gap_negative_impossible", "d_signs_mismatch", "totals_mismatch",
              "totals_rounding_unannotated", "residual_as_evidence_forbidden",
              "mixed_precision_subtraction"]
REQUIRED_FIELDS = ("binding", "classification", "misaligned", "residual", "gaps",
                   "d_signs", "totals", "evidence_claim", "precision_basis")

# --- REUSED from prior/1948_run.py (analyse/sign/honest_claim/validate/LAYERS/TOL) ---
LAYERS = {
    "1938viaE1": [("M1->E1", 0.0972, 0.1035), ("E1->E2", 0.0959, 0.1317)],
    "1908":      [("proxy", 0.0163, 0.0000), ("bias", 0.1767, 0.2352)],
    "viaM2":     [("M1->M2", 0.1239, 0.1633), ("M2->E2", 0.0692, 0.0719)],
    "counter1":  [("cx1_step1", 0.1500, 0.1000), ("cx1_step2", 0.0431, 0.1352)],
}
TOL = 0.00005
TOT_ROUND = 0.0001

def analyse(steps):
    tL = round(sum(s[1] for s in steps), 10); tU = round(sum(s[2] for s in steps), 10)
    D = round(tL - tU, 10)
    binding = "lower" if D < 0 else ("upper" if D > 0 else "tie")
    rows = []
    for name, L, U in steps:
        bind = L if binding != "upper" else U
        main, own = 2 * bind, 2 * min(L, U)
        rows.append(dict(name=name, L=L, U=U, d=round(L - U, 10),
                         main=round(main, 10), own=round(own, 10),
                         gap=round(main - own, 10),
                         aligned=(L <= U if binding != "upper" else U <= L)))
    total_main = round(2 * min(tL, tU), 10)
    resid = round(total_main - sum(r["own"] for r in rows), 10)
    mis = [r["name"] for r in rows if not r["aligned"]]
    if binding == "tie":
        mis = [r["name"] for r in rows if abs(r["d"]) > 1e-9]
    return dict(tL=tL, tU=tU, D=D, binding=binding, rows=rows,
                total_main=total_main, resid=resid, misaligned=mis,
                classification=("aligned_conditional_identity" if not mis
                                else "misaligned_forced_line"))

def sign(d):
    return "+" if d > 1e-9 else ("-" if d < -1e-9 else "0")

def honest_claim(steps):
    a = analyse(steps)
    return dict(binding=a["binding"], classification=a["classification"],
                misaligned=list(a["misaligned"]), residual=a["resid"],
                gaps=[r["gap"] for r in a["rows"]],
                d_signs=[sign(r["d"]) for r in a["rows"]],
                totals=(a["tL"], a["tU"]), rounding_annotated=True,
                evidence_claim=False, precision_basis="same")

def validate(steps, claim):
    """1948 gate, copied verbatim. Returns list of error codes; [] = accept."""
    a = analyse(steps); errs = []
    for k in ("binding", "classification", "misaligned", "residual", "gaps",
              "d_signs", "totals", "evidence_claim", "precision_basis"):
        if k not in claim:
            errs.append(f"missing_field:{k}")
    if errs:
        return errs
    if claim["binding"] != a["binding"]:
        errs.append("binding_mismatch")
    if claim["classification"] != a["classification"]:
        errs.append("classification_mismatch")
    if list(claim["misaligned"]) != a["misaligned"]:
        errs.append("misaligned_list_mismatch")
    if abs(claim["residual"] - a["resid"]) > TOL:
        errs.append("residual_mismatch")
    if claim["residual"] < -TOL:
        errs.append("residual_negative_impossible")
    if len(claim["gaps"]) != len(a["rows"]) or any(
            abs(g - r["gap"]) > TOL for g, r in zip(claim["gaps"], a["rows"])):
        errs.append("gaps_mismatch")
    if any(g < -TOL for g in claim["gaps"]):
        errs.append("gap_negative_impossible")
    if list(claim["d_signs"]) != [sign(r["d"]) for r in a["rows"]]:
        errs.append("d_signs_mismatch")
    dt = max(abs(claim["totals"][0] - a["tL"]), abs(claim["totals"][1] - a["tU"]))
    if dt > TOT_ROUND + 1e-9:
        errs.append("totals_mismatch")
    elif dt > 1e-9 and not claim.get("rounding_annotated"):
        errs.append("totals_rounding_unannotated")
    if claim["evidence_claim"]:
        errs.append("residual_as_evidence_forbidden")
    if claim["precision_basis"] != "same":
        errs.append("mixed_precision_subtraction")
    return errs
# --- end of reused 1948 logic ---

def run_gate(steps, claim):
    """Return (category, detail): accept / reject:<codes> / crash:<ExcType>."""
    try:
        errs = validate(steps, claim)
    except Exception as e:  # unnamed failure: no error code is produced
        return "crash_unnamed", type(e).__name__
    return ("accept_uncovered", "errors=[]") if not errs else ("reject_named", ",".join(errs))

def uncovered_drills():
    """Designed tamper types NOT in 1948's 14. Each is actually run through
    the reused 1948 validate; expected category is asserted, not assumed."""
    S38, S08, SM2 = LAYERS["1938viaE1"], LAYERS["1908"], LAYERS["viaM2"]
    drills = []  # (id, name, steps, claim, expected_category, design_note)
    def add(i, nm, steps, claim, cat, note):
        drills.append((i, nm, steps, claim, cat, note))

    # A. self-consistent input substitution: gate only compares claim vs given steps
    wrong = [("M1->E1", 0.0872, 0.1035), ("E1->E2", 0.0959, 0.1317)]  # L抄错-0.0100
    add("U01", "endpoint_selfconsistent_transcription_error", wrong, honest_claim(wrong),
        "accept_uncovered", "端点抄错且申报按错端点自洽重算;门无来源绑定")
    renamed = [("bias", 0.0163, 0.0000), ("proxy", 0.1767, 0.2352)]  # 步名互换
    add("U02", "step_name_swap", renamed, honest_claim(renamed),
        "accept_uncovered", "步名互换且misaligned随新名;无步名注册表")
    rev = list(reversed(S08))
    add("U03", "step_order_permutation", rev, honest_claim(rev),
        "accept_uncovered", "步序颠倒且gaps/d_signs随之颠倒;无步序绑定")
    merged = [("merged", 0.1930, 0.2352)]  # 1908两步合并,proxy反侧被藏
    add("U04", "merge_steps_hides_misaligned", merged, honest_claim(merged),
        "accept_uncovered", "合并步后d<0同侧残差0;粒度无固定步集")
    split = [("proxy", 0.0163, 0.0), ("bias_a", 0.08835, 0.1176), ("bias_b", 0.08835, 0.1176)]
    add("U05", "split_step_granularity_change", split, honest_claim(split),
        "accept_uncovered", "拆步自洽;步数/粒度未锁定")
    add("U06", "layer_identity_substitution_viaM2_as_1938", SM2, honest_claim(SM2),
        "accept_uncovered", "以viaM2端点冒充1938viaE1层;validate无层标识入参")
    dup = [("proxy", 0.0163, 0.0), ("proxy", 0.1767, 0.2352)]
    add("U07", "duplicate_step_names", dup, honest_claim(dup),
        "accept_uncovered", "重名步misaligned=[proxy]指代含混;无重名检查")
    add("U08", "empty_steps", [], honest_claim([]),
        "accept_uncovered", "空步集tie残差0;无最小步数")
    neg = [("a", -0.10, -0.05), ("b", 0.0, 0.0)]
    add("U09", "negative_endpoints_selfconsistent", neg, honest_claim(neg),
        "accept_uncovered", "负端点自洽;无取值域检查")

    # B. declaration forgery: gate trusts booleans/strings, checks no provenance/text
    c = honest_claim(S08); c["totals"] = (0.1931, 0.2352); c["rounding_annotated"] = True
    add("U10", "rounding_annotation_forgery_no_text", S08, c,
        "accept_uncovered", "rounding_annotated=True但无标注文本字段可核;与诚实标注不可区分")
    c = honest_claim(S08); c["residual"] = 0.03264; c["gaps"] = [0.03264, 0.0]
    c["precision_basis"] = "same"  # 谎报同精度,数值压进容差
    add("U11", "precision_basis_lie_within_tolerance", S08, c,
        "accept_uncovered", "precision_basis只查字符串;混精度来源无据可核,数值在容差内即过")
    c = honest_claim(S38); c["evidence_claim"] = False  # 正文另称结构保证,门看不到正文
    add("U12", "evidence_prose_bypass_boolean_false", S38, c,
        "accept_uncovered", "evidence_claim=False但报告正文/字段行手写禁用措辞;validate无文本入参")
    c = honest_claim(S38); c["evidence_claim"] = 0
    add("U13", "evidence_claim_falsy_type_zero", S38, c,
        "accept_uncovered", "evidence_claim=0/None/''等falsy值绕过真值检查;无类型检查")
    c = honest_claim(S38); del c["rounding_annotated"]
    add("U14", "missing_rounding_annotated_field", S38, c,
        "accept_uncovered", "rounding_annotated不在必填清单;总计精确时缺失不报missing_field")
    c = honest_claim(S38); c.update(verdict="pass", extra_evidence="structural_guarantee")
    add("U15", "extra_unknown_fields", S38, c,
        "accept_uncovered", "多余字段verdict/extra_evidence被忽略;无schema封闭检查")

    # C. numeric/schema holes
    c = honest_claim(S08); c["residual"] = float("nan")
    add("U16", "nan_residual", S08, c,
        "accept_uncovered", "NaN比较恒False:residual_mismatch与negative均不触发")
    c = honest_claim(S08); c["gaps"] = [float("nan"), 0.0]; c["totals"] = (float("nan"), 0.2352)
    add("U17", "nan_gaps_and_totals", S08, c,
        "accept_uncovered", "gaps/totals含NaN同样绕过全部数值比较")
    c = honest_claim(S08); c["residual"] = 0.03264; c["gaps"] = [0.03264, 0.0]
    add("U18", "within_tolerance_micro_tamper", S08, c,
        "accept_uncovered", "残差/gaps各偏+0.00004pp<TOL=0.00005;容差内微篡改不可分")
    c = honest_claim(S38); c["residual"] = False  # bool冒充0.0
    add("U19", "bool_residual_false_as_zero", S38, c,
        "accept_uncovered", "residual=False与0.0算术等价;无bool排除")
    c = honest_claim(S08); c["residual"] = "0.0326"
    add("U20", "type_error_residual_string", S08, c,
        "crash_unnamed", "residual为字符串:TypeError崩溃,无具名错误码")
    c = honest_claim(S08); c["gaps"] = "0.0326"
    add("U21", "type_error_gaps_string", S08, c,
        "crash_unnamed", "gaps为字符串:负值检查处TypeError,无具名错误码")
    c = honest_claim(S08); c["misaligned"] = "proxy"
    add("U22", "type_error_misaligned_string", S08, c,
        "reject_named", "misaligned='proxy'被list()拆字后misaligned_list_mismatch拦截(码义误导)")
    c = honest_claim(S38); c["classification"] = "pass"
    add("U23", "classification_garbage_enum", S38, c,
        "reject_named", "非法枚举靠classification_mismatch拦截;无独立枚举码")

    # D. 1948未演练但复用验证可拦截:补覆盖设计
    c = honest_claim(S38); c["residual"] = -0.0100
    add("U24", "residual_negative_impossible_reachable", S38, c,
        "reject_named", "1948唯一未演练码:负残差同时触发residual_mismatch+residual_negative_impossible")
    return drills

def main():
    print("===1953 1948 GATE ERROR-CODE COVERAGE + UNCOVERED-TAMPER DRILL DESIGN (design only)===")
    honest = [r for r in DRILL1948 if r[1] == "accept"]
    tampers = [r for r in DRILL1948 if r[1] == "reject"]
    print(f"STAT1953 drill1948_total={len(DRILL1948)} honest_accept={len(honest)} "
          f"honest_errors_all_empty={all(r[2] == () for r in honest)} tamper_reject={len(tampers)}")

    incid = Counter(code for _, _, errs, _ in tampers for code in errs)
    designated = Counter(exp for _, _, _, exp in tampers)
    total_incid = sum(incid.values())
    single = [r for r in tampers if len(r[2]) == 1]
    multi = [r for r in tampers if len(r[2]) > 1]
    extra_incid = total_incid - len(tampers)
    hit = sum(1 for _, _, errs, exp in tampers if exp in errs)
    print(f"STAT1953 code_incidences={total_incid} distinct_codes_exercised={len(incid)} "
          f"single_code_rows={len(single)} multi_code_rows={len(multi)} "
          f"extra_code_incidences_beyond_designated={extra_incid} "
          f"designated_expected_hit={hit}/{len(tampers)}")
    for code, n in sorted(incid.items(), key=lambda kv: (-kv[1], kv[0])):
        rows = [r[0] for r in tampers if code in r[2]]
        print(f"CODE1953 {code} incidences={n} rows={n}/{len(tampers)} "
              f"share_of_incidences={n}/{total_incid} designated_expected={designated.get(code, 0)} "
              f"extra_only_occurrences={n - designated.get(code, 0)} in={rows}")
    exercised_families = {("missing_field:<名>" if c.startswith("missing_field:") else c)
                          for c in incid}
    unexercised = [c for c in GATE_CODES if c not in exercised_families]
    missing_sub = sorted(c.split(":", 1)[1] for c in incid if c.startswith("missing_field:"))
    print(f"STAT1953 gate_code_families={len(GATE_CODES)} exercised_families={len(exercised_families)} "
          f"unexercised_families={unexercised} distinct_designated_codes={len(designated)} "
          f"missing_field_subcodes_exercised={missing_sub} of {len(REQUIRED_FIELDS)} required fields "
          f"unexercised_missing_fields={[f for f in REQUIRED_FIELDS if f not in missing_sub]}")
    by_layer = Counter()
    for nm, *_ in tampers:
        # missing_d_signs base layer is 1938viaE1 per 1948_run.py drill construction
        by_layer["1908" if "1908" in nm else "1938" if ("1938" in nm or nm == "tamper_missing_d_signs_field") else
                 "viaM2" if "viaM2" in nm else "synthetic_tie/upper"] += 1
    print(f"STAT1953 tamper_base_layers={dict(sorted(by_layer.items()))} "
          f"(synthetic=tie_claimed_zero+upper_binding_claimed_zero)")

    # missing-field completion: the other 8 required fields, via reused gate
    miss_results = {}
    for f in REQUIRED_FIELDS:
        c = honest_claim(LAYERS["1938viaE1"]); del c[f]
        miss_results[f] = validate(LAYERS["1938viaE1"], c)
    print(f"DRILL1953 missing_field_completion " +
          " ".join(f"{f}={miss_results[f]}" for f in REQUIRED_FIELDS) +
          " (reused 1948 validate; 1948演练仅d_signs一格)")

    drills = uncovered_drills()
    results = []
    for i, nm, steps, claim, expect_cat, note in drills:
        cat, detail = run_gate(steps, claim)
        ok = cat == expect_cat
        results.append((i, cat, ok))
        print(f"DRILL1953 {i} {nm} reused1948_validate={cat} detail={detail} "
              f"expected={expect_cat} {'ok' if ok else 'FAIL'} note={note}")
    cats = Counter(cat for _, cat, _ in results)
    print(f"STAT1953 uncovered_design_total={len(drills)} categories={dict(sorted(cats.items()))} "
          f"accept_uncovered={[i for i, c, _ in results if c == 'accept_uncovered']} "
          f"crash_unnamed={[i for i, c, _ in results if c == 'crash_unnamed']} "
          f"reject_named={[i for i, c, _ in results if c == 'reject_named']}")

    checks = []
    checks.append(("drill1948_21_7honest_14tamper",
                   len(DRILL1948) == 21 and len(honest) == 7 and len(tampers) == 14
                   and all(r[2] == () for r in honest)))
    checks.append(("code_incidences_19_distinct_12",
                   total_incid == 19 and len(incid) == 12))
    checks.append(("residual_mismatch_top_4_misaligned_3",
                   incid["residual_mismatch"] == 4 and incid["misaligned_list_mismatch"] == 3
                   and incid["classification_mismatch"] == 2
                   and incid["residual_as_evidence_forbidden"] == 2))
    checks.append(("single10_multi4_extra5",
                   len(single) == 10 and len(multi) == 4 and extra_incid == 5))
    checks.append(("designated_hit_14of14_gaps_never_designated",
                   hit == 14 and designated.get("gaps_mismatch", 0) == 0
                   and incid["gaps_mismatch"] == 1))
    checks.append(("gate_families_12of13_residual_negative_unexercised",
                   len(GATE_CODES) == 13 and len(exercised_families) == 12
                   and unexercised == ["residual_negative_impossible"]))
    checks.append(("missing_field_1of9_d_signs_only",
                   missing_sub == ["d_signs"] and len(REQUIRED_FIELDS) == 9))
    checks.append(("missing_field_completion_all9_named",
                   all(miss_results[f] == [f"missing_field:{f}"] for f in REQUIRED_FIELDS)))
    checks.append(("uncovered_drills_all_as_expected",
                   all(ok for _, _, ok in results) and len(drills) == 24))
    checks.append(("uncovered_categories_19accept_2crash_3reject",
                   cats["accept_uncovered"] == 19 and cats["crash_unnamed"] == 2
                   and cats["reject_named"] == 3))
    rp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "report.md")
    rep = open(rp, encoding="utf-8").read() if os.path.exists(rp) else ""
    keys = ["行业口径未核实", "只设计", "19", "residual_negative_impossible",
            "U04", "U16", "复用1948", "拦不住", "不宣称过线", "missing_field"]
    print(f"VALIDATE1953[report] keys_present={[k in rep for k in keys]}")
    checks.append(("report_contains_key_claims", all(k in rep for k in keys)))
    for name, ok in checks:
        print(f"CHECK1953 {name} {'ok' if ok else 'FAIL'}")
    print(f"CHECK1953 all {sum(ok for _, ok in checks)}/{len(checks)} checks passed")
    assert all(ok for _, ok in checks)
    print("TRIALS1953 design_only=1 source=prior/1948_report.md+1948_output.txt DRILL1948 21 rows "
          "transcribed verbatim (7 honest accept, 14 tamper reject, 19 code incidences, 12 distinct codes); "
          "uncovered_drills=24 designed and actually run through validate copied from prior/1948_run.py "
          "(19 accept_uncovered, 2 crash_unnamed, 3 reject_named); proposed fixes design only, not implemented; "
          "new_param_search=0; no data read; does not change any pass/fail judgment, no threshold scan, "
          "no split-half change; industry口径未核实; descriptive only, no pass claim")

if __name__ == "__main__":
    main()
