#!/usr/bin/env python3
# 1943: Is the zero cross-pairing residual in the 1938 via-E1 backfill an identity
# or a coincidence? Pure arithmetic. Source numbers transcribed verbatim below from
# ~/workspace/helper1938/output.txt (BACKFILL1938) and ~/workspace/1908_task/output.txt
# (SOURCE1908/NONUNIQUE1908). No data read, no upstream code executed, no GitHub push.
# Design only: no judgment change, no pass claim. Industry口径未核实.
import itertools, os, re

SRC1938 = "BACKFILL1938[viaE1] steps=[('M1->E1', 0.0972, 0.1035, 0.1944, 0.1944, 50.34), ('E1->E2', 0.0959, 0.1317, 0.1918, 0.1918, 49.66)] total=(0.1931, 0.2352, 0.3862) dual_gaps_pp=[0.0, 0.0] residual_pp=0.0000"
SRC1908 = [
 "SOURCE1908 proxy_selection lower_pp=0.0163 upper_pp=0.0000 symmetric_binding_lower_2L_pp=0.0326 share_of_symmetric=0.0845 own_min_symmetric_2min_pp=0.0000 asym_contrib_UminusL_pp=-0.0163",
 "SOURCE1908 bias_side_segment_correction_to_extreme lower_pp=0.1767 upper_pp=0.2352 symmetric_binding_lower_2L_pp=0.3535 share_of_symmetric=0.9155 own_min_symmetric_2min_pp=0.3535 asym_contrib_UminusL_pp=+0.0584",
 "NONUNIQUE1908 own_min_sum_pp=0.3535 cross_pairing_residual_pp=0.0326 (proxy lower pairs with bias upper excess; no source owns it intrinsically)",
 "ENDPOINT1908 L_lower_total_pp=0.1931 U_upper_total_pp=0.2352 symmetric_precise_pp=0.3861 asym_excess_pp=0.0421 (1903 published-rounded: L=0.1931 U=0.2352 sym=0.3862 asym=0.0421; diff<=0.0001pp rounding)",
]
# via-M2 alternative (1908_task/output.txt DECOMP1903 lines, also in 1938 field10):
SRC_VIAM2 = [("M1->M2", 0.1239, 0.1633), ("M2->E2", 0.0692, 0.0719)]

TOL = 0.0002

def analyse(steps):
    """steps: [(name,L,U)]. Binding end from totals; main=2*binding component,
    own=2*min(L,U), gap=main-own, residual=total_main-sum(own)=sum(gaps)."""
    tL = round(sum(s[1] for s in steps), 10); tU = round(sum(s[2] for s in steps), 10)
    binding = "lower" if tL < tU else ("upper" if tU < tL else "tie")
    rows = []
    for name, L, U in steps:
        bind = L if binding != "upper" else U   # tie: lower convention, flagged separately
        main, own = 2 * bind, 2 * min(L, U)
        rows.append(dict(name=name, L=L, U=U, d=round(L - U, 10),
                         main=round(main, 10), own=round(own, 10),
                         gap=round(main - own, 10),
                         aligned=(L <= U if binding != "upper" else U <= L)))
    total_main = round(2 * min(tL, tU), 10)
    resid = round(total_main - sum(r["own"] for r in rows), 10)
    return dict(tL=tL, tU=tU, D=round(tL - tU, 10), binding=binding, rows=rows,
                total_main=total_main, resid=resid)

def resid_formula(a):
    # lower/tie: R = 2*sum(max(0,d_i)) = sum|d_i| + D ; upper: R = 2*sum(max(0,-d_i)) = sum|d_i| - D
    ds = [r["d"] for r in a["rows"]]
    if a["binding"] == "upper":
        return round(2 * sum(max(0.0, -d) for d in ds), 10), round(sum(abs(d) for d in ds) - a["D"], 10)
    return round(2 * sum(max(0.0, d) for d in ds), 10), round(sum(abs(d) for d in ds) + a["D"], 10)

def validate_claim(steps, claimed_resid):
    a = analyse(steps)
    return [] if abs(a["resid"] - claimed_resid) <= TOL else ["claimed_residual_mismatch"]

def main():
    print("===1943 ZERO-RESIDUAL MECHANICS (1938 viaE1 dual-column coincidence: conditional identity, contingent premise; design only)===")
    print("SRC1943[1938] " + SRC1938)
    for l in SRC1908: print("SRC1943[1908] " + l)

    # --- parse 1938 ---
    pairs = re.findall(r"\('([\w\-]+->[\w\-]+)', ([\d.]+), ([\d.]+), ([\d.]+), ([\d.]+),", SRC1938)
    steps38 = [(n, float(L), float(U)) for n, L, U, m, o in pairs]
    a38 = analyse(steps38); f38 = resid_formula(a38)
    print(f"CALC1943[1938viaE1] steps={steps38} totalL={a38['tL']} totalU={a38['tU']} D={a38['D']} binding={a38['binding']} d={[r['d'] for r in a38['rows']]} main={[r['main'] for r in a38['rows']]} own={[r['own'] for r in a38['rows']]} gaps={[r['gap'] for r in a38['rows']]} residual={a38['resid']:.4f} formula_2summax0d={f38[0]:.4f} formula_sumabsd_plus_D={f38[1]:.4f}")

    # --- parse 1908 ---
    def grab(pat, text):
        m = re.search(pat, text); assert m, pat; return float(m.group(1))
    j = "\n".join(SRC1908)
    steps08 = [("proxy", grab(r"proxy_selection lower_pp=([\d.]+)", j), grab(r"proxy_selection .*upper_pp=([\d.]+)", j)),
               ("bias", grab(r"bias_side.*lower_pp=([\d.]+)", j), grab(r"bias_side.*upper_pp=([\d.]+)", j))]
    a08 = analyse(steps08); f08 = resid_formula(a08)
    pub_resid08 = grab(r"cross_pairing_residual_pp=([\d.]+)", j)
    precise08 = grab(r"symmetric_precise_pp=([\d.]+)", j)
    own_pub08 = grab(r"own_min_sum_pp=([\d.]+)", j)
    print(f"CALC1943[1908] steps={steps08} totalL={a08['tL']} totalU={a08['tU']} D={a08['D']} binding={a08['binding']} d={[r['d'] for r in a08['rows']]} gaps={[r['gap'] for r in a08['rows']]} residual_recomputed={a08['resid']:.4f} published_residual={pub_resid08:.4f} precise_total={precise08:.4f} own_sum_published={own_pub08:.4f} precise_minus_own={precise08-own_pub08:.4f} anchor_minus_own={0.3862-own_pub08:.4f} formula={f08}")

    # --- via-M2: also residual 0, different step-1 main (residual cannot discriminate) ---
    aM2 = analyse(SRC_VIAM2)
    print(f"CALC1943[viaM2] steps={SRC_VIAM2} d={[r['d'] for r in aM2['rows']]} main={[r['main'] for r in aM2['rows']]} gaps={[r['gap'] for r in aM2['rows']]} residual={aM2['resid']:.4f} step1_gap_vs_viaE1={aM2['rows'][0]['main']-a38['rows'][0]['main']:+.4f}")

    # --- counterexamples, SAME totals as 1938 (0.1931/0.2352), pure arithmetic ---
    cx1 = analyse([("cx1_step1", 0.1500, 0.1000), ("cx1_step2", 0.0431, 0.1352)])
    cx2 = analyse([("cx2_step1", 0.1931, 0.0000), ("cx2_step2", 0.0000, 0.2352)])
    # nested-interval reading: outward moves >=0 each step, still misaligned (cx1 qualifies)
    print(f"COUNTER1943[same_totals] cx1 steps=[(0.1500,0.1000),(0.0431,0.1352)] totals=({cx1['tL']},{cx1['tU']}) d={[r['d'] for r in cx1['rows']]} main={[r['main'] for r in cx1['rows']]} own={[r['own'] for r in cx1['rows']]} gaps={[r['gap'] for r in cx1['rows']]} residual={cx1['resid']:.4f}")
    print(f"COUNTER1943[extreme_same_totals] cx2 steps=[(0.1931,0.0000),(0.0000,0.2352)] totals=({cx2['tL']},{cx2['tU']}) main={[r['main'] for r in cx2['rows']]} own={[r['own'] for r in cx2['rows']]} residual={cx2['resid']:.4f} residual_share_of_total_main={cx2['resid']/cx2['total_main']:.4f}")

    # --- exhaustive sign/grid verification of the criterion (pure arithmetic) ---
    vals = [-0.20, -0.05, 0.0, 0.05, 0.20]
    n = n_zero = bad = 0
    for L1, U1, L2, U2 in itertools.product(vals, repeat=4):
        a = analyse([("s1", L1, U1), ("s2", L2, U2)]); n += 1
        f = resid_formula(a)
        if abs(a["resid"] - sum(r["gap"] for r in a["rows"])) > 1e-9: bad += 1
        if abs(a["resid"] - f[0]) > 1e-9 or abs(a["resid"] - f[1]) > 1e-9: bad += 1
        if any(r["gap"] < -1e-9 for r in a["rows"]): bad += 1   # gaps never negative
        zero = abs(a["resid"]) < 1e-9
        all_aligned = all(r["aligned"] for r in a["rows"])
        if a["binding"] == "tie":
            # tie + lower convention: R=0 iff every d_i=0 (all_aligned alone insufficient)
            expect_zero = all(abs(r["d"]) < 1e-9 for r in a["rows"])
        else:
            expect_zero = all_aligned
        if zero != expect_zero: bad += 1
        n_zero += zero
    print(f"GRID1943 two_step_grid vals={vals} cases={n} residual_zero_cases={n_zero} criterion_violations={bad} (R=sum gaps>=0; R=0 iff every step aligned with binding end, tie case iff all d_i=0)")

    # rounding robustness: 4dp ends => each d uncertain by <=0.0001; margins far larger
    margins = [abs(r["d"]) for r in a38["rows"]] + [abs(a08["rows"][0]["d"])]
    print(f"ROUND1943 d_margins_pp={margins} four_dp_d_uncertainty<=0.0001 alignment_sign_robust={all(m > 0.0001 for m in margins)}")

    checks = []
    checks.append(("parse1938_steps", steps38 == [("M1->E1", 0.0972, 0.1035), ("E1->E2", 0.0959, 0.1317)]))
    checks.append(("1938_binding_lower_D_-0.0421", a38["binding"] == "lower" and abs(a38["D"] + 0.0421) < 1e-9))
    checks.append(("1938_both_steps_aligned_L_le_U", all(r["aligned"] for r in a38["rows"])
                   and [r["d"] for r in a38["rows"]] == [-0.0063, -0.0358]))
    checks.append(("1938_gaps_zero_residual_zero", [r["gap"] for r in a38["rows"]] == [0.0, 0.0] and a38["resid"] == 0.0))
    checks.append(("1938_residual_formulas_agree", f38 == (0.0, 0.0)))
    checks.append(("parse1908_steps", steps08 == [("proxy", 0.0163, 0.0), ("bias", 0.1767, 0.2352)]))
    checks.append(("1908_proxy_misaligned_bias_aligned",
                   a08["rows"][0]["aligned"] is False and a08["rows"][1]["aligned"] is True))
    checks.append(("1908_residual_0.0326_all_from_proxy_gap",
                   abs(a08["resid"] - 0.0326) < 1e-9 and abs(a08["rows"][0]["gap"] - 0.0326) < 1e-9
                   and a08["rows"][1]["gap"] == 0.0 and abs(pub_resid08 - 0.0326) < 1e-9))
    checks.append(("1908_precise_total_minus_own_0.0326_anchor_rounding_0.0001",
                   abs((precise08 - own_pub08) - 0.0326) < 1e-9
                   and abs((0.3862 - own_pub08) - 0.0327) < 1e-9))
    checks.append(("viaM2_also_residual_zero_but_step1_differs_0.0534",
                   aM2["resid"] == 0.0 and abs((aM2["rows"][0]["main"] - a38["rows"][0]["main"]) - 0.0534) < 1e-9))
    checks.append(("counterexample_same_totals_residual_0.1000",
                   (cx1["tL"], cx1["tU"]) == (0.1931, 0.2352) and abs(cx1["resid"] - 0.1000) < 1e-9
                   and all(s[0] >= 0 and s[1] >= 0 for s in [(0.15, 0.10), (0.0431, 0.1352)])))
    checks.append(("extreme_same_totals_residual_equals_total_main",
                   (cx2["tL"], cx2["tU"]) == (0.1931, 0.2352) and abs(cx2["resid"] - cx2["total_main"]) < 1e-9))
    checks.append(("grid_criterion_no_violations", bad == 0 and n == 625))
    checks.append(("rounding_sign_margins_robust", all(m > 0.0001 for m in margins)))
    checks.append(("tamper_claimed_zero_on_misaligned_rejected",
                   validate_claim([("x", 0.15, 0.10), ("y", 0.0431, 0.1352)], 0.0) != []
                   and validate_claim(steps38, 0.0) == []))
    rp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "report.md")
    rep = open(rp, encoding="utf-8").read() if os.path.exists(rp) else ""
    keys = ["条件恒等", "前提是数值巧合", "0.0326pp", "行业口径未核实", "不改判定", "反例",
            "R=2Σmax(0,d_i)", "残差为零不构成独立验证"]
    print(f"VALIDATE1943[report] keys_present={[k in rep for k in keys]}")
    checks.append(("report_contains_key_claims", all(k in rep for k in keys)))
    for name, ok in checks: print(f"CHECK1943 {name} {'ok' if ok else 'FAIL'}")
    print(f"CHECK1943 all {sum(ok for _, ok in checks)}/{len(checks)} checks passed")
    assert all(ok for _, ok in checks)
    print("TRIALS1943 design_only=1 layers_recomputed=3 (1938viaE1/1908/viaM2, transcribed source lines); counterexamples=2 same-totals constructions; grid_cases=625 pure-arithmetic criterion verification, not a parameter search; new_param_search=0; no data read, no upstream code executed; does not change any pass/fail judgment, no threshold scan, no split-half change; industry口径未核实; descriptive only, no pass claim")

if __name__ == "__main__":
    main()
