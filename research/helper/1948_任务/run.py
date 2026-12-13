#!/usr/bin/env python3
# 1948: put 1943 conditional-identity criterion into template fields 5/9:
# supplementary alignment-criterion row text + tamper-interception drill.
# Design only. No data read, no upstream code executed. Numbers transcribed
# verbatim from 1943 report/output (1938 viaE1 / viaM2 / 1908 layers).
import itertools, os

# --- transcribed source numbers (1943 output.txt CALC1943 lines) ---
LAYERS = {
    "1938viaE1": [("M1->E1", 0.0972, 0.1035), ("E1->E2", 0.0959, 0.1317)],
    "1908":      [("proxy", 0.0163, 0.0000), ("bias", 0.1767, 0.2352)],
    "viaM2":     [("M1->M2", 0.1239, 0.1633), ("M2->E2", 0.0692, 0.0719)],
    "counter1":  [("cx1_step1", 0.1500, 0.1000), ("cx1_step2", 0.0431, 0.1352)],
}
TOL = 0.00005        # half of 4dp last digit: residual/gap claims must match recomputation
TOT_ROUND = 0.0001   # totals may differ by <=0.0001pp only as annotated rounding (1908 case)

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

def formula(a):
    ds = [r["d"] for r in a["rows"]]
    if a["binding"] == "upper":
        return "R=2Σmax(0,-d_i)（上端绑定）", round(2 * sum(max(0.0, -d) for d in ds), 10)
    if a["binding"] == "tie":
        return "R=2Σmax(0,d_i)（总计打平，R=0当且仅当每步d_i=0）", round(2 * sum(max(0.0, d) for d in ds), 10)
    return "R=2Σmax(0,d_i)（下端绑定）", round(2 * sum(max(0.0, d) for d in ds), 10)

BIND_CN = {"lower": "下端", "upper": "上端", "tie": "总计打平"}

def sign(d):
    return "+" if d > 1e-9 else ("-" if d < -1e-9 else "0")

def field5_row(steps):
    a = analyse(steps)
    ds = ",".join(f"{r['d']:+.4f}" for r in a["rows"])
    head = (f"字段5·对齐判据：绑定端={BIND_CN[a['binding']]}（D={a['D']:+.4f}pp）；"
            f"逐步d_i=[{ds}]pp（d_i=L_i-U_i）；")
    if not a["misaligned"]:
        return head + ("每步自身min端与绑定端同侧→分类=同侧对齐，双列重合为条件恒等，"
                       "残差0非独立验证、非结构保证，不得作拆分/中间步/份额正确性佐证。")
    mis = ",".join(f"{r['name']}(d={r['d']:+.4f}pp)" for r in a["rows"]
                   if r["name"] in a["misaligned"])
    return head + (f"反侧步=[{mis}]→分类=反侧对齐，残差强制单列，"
                   "禁止仅凭总计绑定端推断逐步对齐。")

def field9_row(steps):
    a = analyse(steps); ftext, fval = formula(a)
    gaps = ",".join(f"{r['gap']:.4f}" for r in a["rows"])
    signs = ",".join(sign(r["d"]) for r in a["rows"])
    basis = "d_i符号为残差0全部依据；" if not a["misaligned"] else "残差全部来自反侧步双列差；"
    return (f"字段9·残差行：R=Σg_i={a['resid']:.4f}pp，g_i=[{gaps}]pp，d_i符号=[{signs}]；"
            f"{basis}公式{ftext}={fval:.4f}pp；相减须同精度，混精度差标注舍入、不计入残差。")

def honest_claim(steps):
    a = analyse(steps)
    return dict(binding=a["binding"], classification=a["classification"],
                misaligned=list(a["misaligned"]), residual=a["resid"],
                gaps=[r["gap"] for r in a["rows"]],
                d_signs=[sign(r["d"]) for r in a["rows"]],
                totals=(a["tL"], a["tU"]), rounding_annotated=True,
                evidence_claim=False, precision_basis="same")

def validate(steps, claim):
    """Template gate for fields 5/9. Returns list of error codes; [] = accept."""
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
        # residual 0 (or any residual) cited as independent validation /
        # structural guarantee / share-or-split correctness proof: forbidden
        errs.append("residual_as_evidence_forbidden")
    if claim["precision_basis"] != "same":
        errs.append("mixed_precision_subtraction")
    return errs

def main():
    print("===1948 TEMPLATE FIELDS 5/9 ALIGNMENT-CRITERION ROWS + TAMPER DRILL (1943 conditional identity into template; design only)===")
    for name, steps in LAYERS.items():
        a = analyse(steps)
        print(f"SRC1948[{name}] steps={steps} totals=({a['tL']},{a['tU']}) D={a['D']:+.4f} "
              f"binding={a['binding']} d={[r['d'] for r in a['rows']]} "
              f"gaps={[r['gap'] for r in a['rows']]} residual={a['resid']:.4f} "
              f"classification={a['classification']} misaligned={a['misaligned']}")
    print("ROW1948[1938viaE1] " + field5_row(LAYERS["1938viaE1"]))
    print("ROW1948[1938viaE1] " + field9_row(LAYERS["1938viaE1"]))
    print("ROW1948[1908] " + field5_row(LAYERS["1908"]))
    print("ROW1948[1908] " + field9_row(LAYERS["1908"]))
    print("ROW1948[viaM2] " + field5_row(LAYERS["viaM2"]))
    print("ROW1948[counter1] " + field5_row(LAYERS["counter1"]))
    print("ROW1948[counter1] " + field9_row(LAYERS["counter1"]))

    # --- drill: positive controls must accept, tampers must reject w/ named code ---
    drills = []  # (name, steps, claim, expected: None=accept else required error code)
    for nm in ("1938viaE1", "1908", "viaM2", "counter1"):
        drills.append((f"honest_{nm}", LAYERS[nm], honest_claim(LAYERS[nm]), None))
    def tamper(nm, layer, **kw):
        c = honest_claim(LAYERS[layer]); c.update(kw)
        drills.append((nm, LAYERS[layer], c, kw.pop("_code")))
    tamper("tamper_zero_residual_on_misaligned_1908", "1908",
           residual=0.0, _code="residual_mismatch")
    tamper("tamper_aligned_label_on_1908", "1908",
           classification="aligned_conditional_identity", misaligned=[],
           _code="classification_mismatch")
    tamper("tamper_omit_misaligned_step_1908", "1908",
           misaligned=[], _code="misaligned_list_mismatch")
    tamper("tamper_structural_guarantee_claim_1938", "1938viaE1",
           evidence_claim=True, _code="residual_as_evidence_forbidden")
    tamper("tamper_share_proof_claim_viaM2", "viaM2",
           evidence_claim=True, _code="residual_as_evidence_forbidden")
    tamper("tamper_mixed_precision_anchor_0.0327_1908", "1908",
           residual=0.0327, precision_basis="mixed_anchor",
           _code="mixed_precision_subtraction")
    tamper("tamper_wrong_binding_1938", "1938viaE1",
           binding="upper", _code="binding_mismatch")
    tamper("tamper_flipped_d_sign_1938", "1938viaE1",
           d_signs=["+", "-"], _code="d_signs_mismatch")
    tamper("tamper_negative_gap_1908", "1908",
           gaps=[-0.0326, 0.0], _code="gap_negative_impossible")
    tamper("tamper_totals_inflated_1938", "1938viaE1",
           totals=(0.2431, 0.2352), _code="totals_mismatch")
    c = honest_claim(LAYERS["1908"]); c["totals"] = (0.1931, 0.2352); c["rounding_annotated"] = False
    drills.append(("tamper_unannotated_rounding_totals_1908", LAYERS["1908"], c,
                   "totals_rounding_unannotated"))
    c = honest_claim(LAYERS["1908"]); c["totals"] = (0.1931, 0.2352); c["rounding_annotated"] = True
    drills.append(("honest_annotated_rounding_totals_1908", LAYERS["1908"], c, None))
    c = honest_claim(LAYERS["1938viaE1"]); del c["d_signs"]
    drills.append(("tamper_missing_d_signs_field", LAYERS["1938viaE1"], c,
                   "missing_field:d_signs"))
    # synthetic boundary layers (no real instance; criterion form only, 未核实 as instance)
    tie = [("t1", 0.10, 0.05), ("t2", 0.05, 0.10)]          # D=0, d nonzero -> R=0.1000
    c = honest_claim(tie); c.update(residual=0.0, classification="aligned_conditional_identity",
                                    misaligned=[])
    drills.append(("tamper_tie_claimed_zero_nonzero_d", tie, c, "residual_mismatch"))
    upper = [("u1", 0.10, 0.05), ("u2", 0.06, 0.10)]        # D=+0.01 upper, u2 misaligned
    c = honest_claim(upper); c.update(residual=0.0)
    drills.append(("tamper_upper_binding_claimed_zero", upper, c, "residual_mismatch"))
    drills.append(("honest_tie_synthetic", tie, honest_claim(tie), None))
    drills.append(("honest_upper_synthetic", upper, honest_claim(upper), None))
    print(f"SYNTH1948 tie steps={tie} residual={analyse(tie)['resid']:.4f} "
          f"upper steps={upper} residual={analyse(upper)['resid']:.4f} "
          f"(synthetic boundary form only; no real instance, 未核实)")
    print("ROW1948[tie_synthetic] " + field5_row(tie))
    print("ROW1948[upper_synthetic] " + field9_row(upper))

    results = []
    for nm, steps, claim, expect in drills:
        errs = validate(steps, claim)
        ok = (errs == []) if expect is None else (expect in errs)
        results.append((nm, ok))
        print(f"DRILL1948 {nm} verdict={'accept' if not errs else 'reject'} "
              f"errors={errs} expected={'accept' if expect is None else 'reject:'+expect} "
              f"{'ok' if ok else 'FAIL'}")

    # criterion grid re-verification (pure arithmetic, same as 1943; not a search)
    vals = [-0.20, -0.05, 0.0, 0.05, 0.20]; n = bad = 0
    for L1, U1, L2, U2 in itertools.product(vals, repeat=4):
        steps = [("s1", L1, U1), ("s2", L2, U2)]; a = analyse(steps); n += 1
        if (abs(a["resid"]) < 1e-9) != (not a["misaligned"]):
            bad += 1
        if validate(steps, honest_claim(steps)) != []:
            bad += 1
    print(f"GRID1948 two_step_grid cases={n} violations={bad} "
          f"(R=0 iff no misaligned step incl. tie rule; honest claim always accepted)")

    a38, a08 = analyse(LAYERS["1938viaE1"]), analyse(LAYERS["1908"])
    checks = []
    checks.append(("1938_aligned_residual_zero", a38["classification"] == "aligned_conditional_identity"
                   and a38["resid"] == 0.0 and a38["D"] == -0.0421))
    checks.append(("1908_misaligned_proxy_residual_0.0326",
                   a08["misaligned"] == ["proxy"] and abs(a08["resid"] - 0.0326) < 1e-9))
    checks.append(("field5_aligned_row_mandatory_phrases",
                   all(k in field5_row(LAYERS["1938viaE1"]) for k in
                       ("条件恒等", "非独立验证", "非结构保证", "d_i=[-0.0063,-0.0358]"))))
    checks.append(("field5_misaligned_row_mandatory_phrases",
                   all(k in field5_row(LAYERS["1908"]) for k in
                       ("反侧步=[proxy(d=+0.0163pp)]", "残差强制单列", "禁止仅凭总计绑定端推断逐步对齐"))))
    checks.append(("field9_rows_formula_and_signs",
                   "R=Σg_i=0.0000pp" in field9_row(LAYERS["1938viaE1"])
                   and "d_i符号=[+,-]" in field9_row(LAYERS["1908"])
                   and "R=2Σmax(0,d_i)（下端绑定）=0.0326pp" in field9_row(LAYERS["1908"])
                   and "混精度差标注舍入" in field9_row(LAYERS["1908"])))
    checks.append(("positive_controls_all_accepted",
                   all(ok for nm, ok in results if nm.startswith("honest_"))))
    checks.append(("all_tampers_rejected_with_named_code",
                   all(ok for nm, ok in results if nm.startswith("tamper_"))))
    checks.append(("drill_count", len(results) == 21))
    checks.append(("grid_criterion_no_violations", bad == 0 and n == 625))
    rp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "report.md")
    rep = open(rp, encoding="utf-8").read() if os.path.exists(rp) else ""
    keys = ["条件恒等", "字段5", "字段9", "篡改拦截", "行业口径未核实", "只设计",
            "非独立验证", "0.0326pp", field5_row(LAYERS["1938viaE1"]),
            field9_row(LAYERS["1908"])]
    print(f"VALIDATE1948[report] keys_present={[k in rep for k in keys]}")
    checks.append(("report_contains_rows_and_key_claims", all(k in rep for k in keys)))
    for name, ok in checks:
        print(f"CHECK1948 {name} {'ok' if ok else 'FAIL'}")
    print(f"CHECK1948 all {sum(ok for _, ok in checks)}/{len(checks)} checks passed")
    assert all(ok for _, ok in checks)
    print("TRIALS1948 design_only=1 layers=4 transcribed from 1943 (1938viaE1/1908/viaM2/counter1) "
          "+2 synthetic boundary layers (tie/upper, no real instance 未核实); drills=21 "
          "(7 honest accept incl. annotated-rounding, 14 tampers rejected); grid_cases=625 "
          "pure-arithmetic criterion verification, not a parameter search; new_param_search=0; "
          "no data read, no upstream code executed; template text+gate design only, does not "
          "change any pass/fail judgment, no threshold scan, no split-half change; "
          "industry口径未核实; descriptive only, no pass claim")

if __name__ == "__main__":
    main()
