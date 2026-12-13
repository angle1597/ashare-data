"""1903: midpoint-stability bookkeeping decomposition of the five 1898 envelope constructions.

Question: 1898 five constructions M1/M2/M3/E1/E2 have widths 0.3617..0.8088pp but
midpoints all 0.0100..0.0103. Decompose, for each construction relative to M1 and for
each pre-set step, the endpoint movement into symmetric widening vs asymmetric excess:
  L = lo_ref - lo_X   (lower-end outward move, pp; negative = inward)
  U = hi_X - hi_ref   (upper-end outward move, pp)
  width change = L + U ;  midpoint shift = (U - L) / 2
  symmetric part = 2*min(L,U) (both ends move at least this much, when L,U>0)
  asymmetric excess = |U-L| = 2*|midpoint shift|
Inputs are the published 1898 output.txt values only (CONSTRUCT1898 / WIDTH1898 /
ONESIDED1898 / ENV1893 lines, transcribed below with source tags); no upstream code
is executed and no new data are read. Endpoint lo/hi are published at 4dp, so
endpoint-derived quantities carry +-0.01pp rounding; ONESIDED1898 splits are
published at 0.0001pp and are used wherever available (M1/E1/M2/E2 relative moves).
M3 has no published one-sided split, so its relative move is endpoint-derived and
flagged approx. Descriptive only, industry口径未核实, no threshold scan, no pass claim.
"""
checks = 0
def chk(cond, msg):
    global checks
    assert cond, msg
    checks += 1

# --- transcribed published values (1898 output.txt) ---
# CONSTRUCT1898 lines: lo, hi (4dp), width_pp (0.0001pp), mid (4dp where printed)
C = {
    "M1": dict(lo=0.0081, hi=0.0119, width=0.3806, mid=0.0100),
    "M2": dict(lo=0.0069, hi=0.0136, width=0.6677, mid=0.0102),
    "M3": dict(lo=0.0082, hi=0.0118, width=0.3617, mid=None),  # mid not printed in 1898
    "E1": dict(lo=0.0072, hi=0.0130, width=0.5812, mid=0.0101),
    "E2": dict(lo=0.0062, hi=0.0143, width=0.8088, mid=0.0103),
}
# WIDTH1898 excess_over_M1_pp
EXCESS_M1 = {"M1": 0.0000, "M2": 0.2871, "M3": -0.0188, "E1": 0.2006, "E2": 0.4282}
# ONESIDED1898 (lower_widen_pp, upper_widen_pp), 0.0001pp
ONESIDED = {
    ("M1", "E2"): (0.1931, 0.2352),
    ("M2", "E2"): (0.0692, 0.0719),
    ("E1", "E2"): (0.0959, 0.1317),
    ("M1", "E1"): (0.0972, 0.1035),
}
# ENV1893 / EXTREMES / CONSTRUCT1898 extras
S0_MID = 0.0123            # ENV1893 S0_mid (4dp)
E2_MID_SHIFT_PP = -0.2059  # ENV1893 mid_shift_pp = -(bmax+bmin)/2 in pp (0.0001pp)
MEAN_B21, MEAN_B24 = 0.0005, 0.0036   # 4dp
BMAX, BMIN = 0.0043, -0.0002          # 4dp
M3_BIAS = 0.0023                      # 4dp, pooled uniform bias
ENV21, ENV24 = (0.0100, 0.0142), (0.0051, 0.0120)  # 4dp
W21_UNL, W24_UNL = 0.4274, 0.5726

print("===1903 MIDPOINT_STABILITY_DECOMPOSITION (inputs=1898 published output only)===")
for k, v in C.items():
    mid_ep = (v["lo"] + v["hi"]) / 2
    print(f"CONSTRUCT1903 {k} lo={v['lo']:.4f} hi={v['hi']:.4f} width_pp={v['width']:.4f} "
          f"mid_published={format(v['mid'],'.4f') if v['mid'] is not None else 'not_printed'} mid_from_endpoints4dp={mid_ep:.4f}")
    chk(abs((v["hi"] - v["lo"]) * 100 - v["width"]) <= 0.0101, f"{k} width vs endpoints rounding")
    if v["mid"] is not None:
        chk(abs(mid_ep - v["mid"]) <= 0.0001, f"{k} mid vs endpoints rounding")

widths = [v["width"] for v in C.values()]
mids_pub = [v["mid"] for v in C.values() if v["mid"] is not None]
print(f"RANGE1903 width_min_pp={min(widths):.4f}(M3) width_max_pp={max(widths):.4f}(E2) "
      f"width_range_pp={max(widths)-min(widths):.4f} mid_range_published4dp={min(mids_pub):.4f}..{max(mids_pub):.4f}")

def decompose(tag, L, U, width_change_pub=None):
    """Symmetric/asymmetric split of an endpoint move (pp)."""
    wc = L + U
    mid_shift = (U - L) / 2
    sym = 2 * min(L, U)
    asym = abs(U - L)
    share = asym / wc if wc > 0 else float("nan")
    print(f"DECOMP1903 {tag} L_lower_pp={L:.4f} U_upper_pp={U:.4f} width_change_pp={wc:.4f} "
          f"mid_shift_pp={mid_shift:+.4f} symmetric_2min_pp={sym:.4f} asym_excess_pp={asym:.4f} "
          f"asym_share_of_width_change={share:.4f}" if wc > 0 else
          f"DECOMP1903 {tag} L_lower_pp={L:.4f} U_upper_pp={U:.4f} width_change_pp={wc:.4f} "
          f"mid_shift_pp={mid_shift:+.4f} symmetric_2min_pp={sym:.4f} asym_excess_pp={asym:.4f} "
          f"asym_share_of_width_change=not_applicable_narrowing")
    chk(abs(sym + asym - wc) < 1e-9 or L < 0 or U < 0, f"{tag} sym+asym=width_change")
    chk(abs(asym - 2 * abs(mid_shift)) < 1e-12, f"{tag} asym=2|mid_shift|")
    if width_change_pub is not None:
        chk(abs(wc - width_change_pub) <= 0.0002, f"{tag} width_change vs published (rounding)")
    return mid_shift

# relative to M1: precise one-sided where published, derived/approx otherwise
print("-- relative to M1 --")
ms = {}
ms["E1"] = decompose("M1_to_E1", *ONESIDED[("M1", "E1")], EXCESS_M1["E1"])
# M1->M2 derived: (M1->E2) minus (M2->E2), both published 0.0001pp
L_m2 = ONESIDED[("M1", "E2")][0] - ONESIDED[("M2", "E2")][0]
U_m2 = ONESIDED[("M1", "E2")][1] - ONESIDED[("M2", "E2")][1]
ms["M2"] = decompose("M1_to_M2_derived", L_m2, U_m2, EXCESS_M1["M2"])
ms["E2"] = decompose("M1_to_E2", *ONESIDED[("M1", "E2")], EXCESS_M1["E2"])
# M3 endpoint-derived only (4dp endpoints => +-0.01pp per end), flagged approx
L_m3 = (C["M1"]["lo"] - C["M3"]["lo"]) * 100
U_m3 = (C["M3"]["hi"] - C["M1"]["hi"]) * 100
ms["M3"] = decompose("M1_to_M3_approx_endpoints4dp", L_m3, U_m3, None)
chk(abs((L_m3 + U_m3) - EXCESS_M1["M3"]) <= 0.0201, "M3 width change vs published within endpoint rounding")
print(f"NOTE1903 M3 relative move endpoint-derived approx: published excess_over_M1_pp={EXCESS_M1['M3']:.4f}, "
      f"endpoint-derived={L_m3+U_m3:.4f}, per-end rounding +-0.01pp, mid_shift approx only")

print("-- pre-set steps --")
decompose("E1_to_E2", *ONESIDED[("E1", "E2")], EXCESS_M1["E2"] - EXCESS_M1["E1"])
decompose("M2_to_E2", *ONESIDED[("M2", "E2")], EXCESS_M1["E2"] - EXCESS_M1["M2"])
# path consistency: mid shifts add along both paths M1->E1->E2 and M1->M2->E2
ms_e1e2 = (ONESIDED[("E1", "E2")][1] - ONESIDED[("E1", "E2")][0]) / 2
ms_m2e2 = (ONESIDED[("M2", "E2")][1] - ONESIDED[("M2", "E2")][0]) / 2
chk(abs(ms["E1"] + ms_e1e2 - ms["E2"]) <= 0.0002, "path I mid shifts add")
chk(abs(ms["M2"] + ms_m2e2 - ms["E2"]) <= 0.0002, "path II mid shifts add")
print(f"PATHMID1903 I M1_to_E1={ms['E1']:+.4f} + E1_to_E2={ms_e1e2:+.4f} = {ms['E1']+ms_e1e2:+.4f}pp; "
      f"II M1_to_M2={ms['M2']:+.4f} + M2_to_E2={ms_m2e2:+.4f} = {ms['M2']+ms_m2e2:+.4f}pp; "
      f"direct M1_to_E2={ms['E2']:+.4f}pp")

# midpoint range (precise, M1/M2/E1/E2) vs width range
mid_range_pp = max(0.0, ms["E1"], ms["M2"], ms["E2"]) - min(0.0, ms["E1"], ms["M2"], ms["E2"])
width_range_pp = max(widths) - min(widths)
print(f"MIDRANGE1903 precise_M1M2E1E2_pp={mid_range_pp:.4f} width_range_five_pp={width_range_pp:.4f} "
      f"ratio_mid_over_width_range={mid_range_pp/width_range_pp:.4f} "
      f"mid_range_over_E2_width={mid_range_pp/C['E2']['width']:.4f} "
      f"mid_range_over_M1_to_E2_width_gain={mid_range_pp/EXCESS_M1['E2']:.4f}")
chk(abs(mid_range_pp - ms["E2"]) < 1e-12, "mid range = M1->E2 shift (M1 lowest, E2 highest)")

# why: bias-pair-average formula for M2/M3/E2 (mid = S0_mid - (bias_hi+bias_lo)/2)
print("-- bias-pair-average account (4dp inputs, approx) --")
for tag, pair in [("M3_pooled_uniform", (M3_BIAS, M3_BIAS)),
                  ("M2_segment_means", (MEAN_B24, MEAN_B21)),
                  ("E2_global_extremes", (BMAX, BMIN))]:
    pair_avg = (pair[0] + pair[1]) / 2
    print(f"BIASPAIR1903 {tag} bias_hi={pair[0]:.4f} bias_lo={pair[1]:.4f} pair_avg={pair_avg:.4f} "
          f"implied_mid_approx={S0_MID-pair_avg:.4f} bias_spread_pp={(pair[0]-pair[1])*100:.4f}")
# E2 pair sum precise from published mid shift: (bmax+bmin)/2 = 0.2059pp
print(f"BIASPAIR1903 E2_pair_avg_precise_from_ENV1893={-E2_MID_SHIFT_PP/100:.6f} "
      f"(mid_shift_pp={E2_MID_SHIFT_PP:.4f}); M2_vs_E2 mid gap precise={ms_m2e2:.4f}pp "
      f"=> bias pair sums differ by {2*ms_m2e2:.4f}pp only, while bias spreads differ by "
      f"{0.4471-0.3060:.4f}pp (1898 BIASSIDE extreme vs segment-mean range)")
chk(abs(0.4471 - 0.3060 - 0.1411) < 0.0002, "bias spread diff = M2->E2 width gain")
# E1 weighted segment-envelope mids (4dp endpoints, approx)
mid21 = sum(ENV21) / 2; mid24 = sum(ENV24) / 2
e1_mid_w = W21_UNL * mid21 + W24_UNL * mid24
print(f"E1MID1903 ENV21_mid_approx={mid21:.4f} ENV24_mid_approx={mid24:.4f} "
      f"weighted_mid_approx={e1_mid_w:.4f} weights={W21_UNL:.4f}/{W24_UNL:.4f} "
      f"segment_mid_gap_pp={(mid21-mid24)*100:.4f} (segment mids far apart, weighted mean lands near M1)")

print(f"CHECK1903 all {checks} checks passed (identities exact; published-value comparisons within stated rounding)")
print("TRIALS1903 constructions=5 pre-set as 1898 (M1/M2/M3/E1/E2), reference=M1, steps=2 pre-set paths; "
      "inputs=1898 published output values only, upstream code not executed, no new data; new_param_search=0; "
      "M3 relative move approx (endpoint 4dp rounding); bias calibrated on labeled234 (all IPO<=2015) applied "
      "to unlabeled351 (mostly IPO>=2016) is arithmetic sensitivity only, industry口径未核实; descriptive only, no pass claim")
