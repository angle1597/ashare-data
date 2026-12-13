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

# ---------- 1908: source split of the 1903 symmetric part (appended; 1903 above verbatim) ----------
# Question: M1->E2 symmetric part 0.3862pp (1903, from published rounded one-sided splits)
# split by source: proxy selection (endpoint proxy switch) vs bias side (segment bias
# correction replaced by global extreme bias). Endpoint identities (1898 constructions):
#   M1 lo = mean_p[unlabeled] - eff_bias[unlabeled]   (S2 argmin)
#   E2 lo = mean_p[coh_2000_09] - bmax                (mean argmin; bmax=unlabeled,seg24)
#   M1 hi = mean_p[younger_mkt] - eff_bias[younger_mkt] (S2 argmax)
#   E2 hi = mean_p[younger_mkt] - bmin                (mean argmax; bmin=pm5_mkt,seg21)
#   eff_bias[p] = w21*bias21[p] + w24*bias24[p], w21=150/351, w24=201/351.
# Hence L = L_proxy + L_bias, U = U_proxy + U_bias exactly, with
#   L_proxy = mean_p[unlabeled]-mean_p[coh_2000_09]; L_bias = bmax-eff_bias[unlabeled]
#   U_proxy = 0 (same proxy both ends);              U_bias = eff_bias[younger_mkt]-bmin
# Precise constants below (8dp) transcribed from a local re-run of ~/workspace/1898_task/run.py
# engine on 2026-12-13 (variables mean_p/S2/bias21/bias24/bmax_v/bmin_v/mean_b21/mean_b24);
# that re-run reproduced 1898 output anchors (widths/one-sided splits at published rounding).
# This file itself reads no data and executes no upstream code. Descriptive only,
# industry口径未核实, no threshold scan, no pass claim. The bias side bundles segment
# drift + cross-proxy bias dispersion + dropping segment weights; it is NOT pure drift
# (pure segment-mean drift is 1893 B=0.3060pp at width level; see sub-split via M2 below).

print("===1908 SYMMETRIC_PART_SOURCE_SPLIT (1903 anchors + precise endpoint identity)===")
# 1903 anchors reproduced above; assert them explicitly at published rounding
sym1903 = 2 * ONESIDED[("M1", "E2")][0]
chk(abs(mid_range_pp - 0.0210) <= 0.0001, "anchor mid range 0.0210pp")
chk(abs(width_range_pp - 0.4471) <= 0.0001, "anchor width range 0.4471pp")
chk(abs(sym1903 - 0.3862) <= 0.0001, "anchor symmetric part 0.3862pp")
chk(abs(ms["M2"] - 0.0197) <= 0.0001, "anchor M1->M2 mid drift +0.0197pp")
print(f"ANCHOR1908 mid_range_pp={mid_range_pp:.4f}(1903:0.0210) width_range_pp={width_range_pp:.4f}(1903:0.4471) "
      f"symmetric_pp={sym1903:.4f}(1903:0.3862) M1_to_M2_mid_pp={ms['M2']:+.4f}(1903:+0.0197)")

MEAN_P = {"unlabeled": 0.01066758, "coh_2000_09": 0.01050450, "younger_mkt": 0.01412175}
EFF_BIAS = {"unlabeled": 0.00252643, "younger_mkt": 0.00217487}  # w21*bias21+w24*bias24
BMAX_P, BMIN_P = 0.00429388, -0.00017670
MEAN_B21_P, MEAN_B24_P = 0.00054193, 0.00360166
S2_LO_P, S2_HI_P = 0.00814115, 0.01194688
ENV_LO_P, ENV_HI_P = 0.00621062, 0.01429845
M2_LO_P, M2_HI_P = 0.00690284, 0.01357982
# endpoint identity residuals from 8dp transcription (pp)
chk(abs((MEAN_P["unlabeled"] - EFF_BIAS["unlabeled"]) - S2_LO_P) * 100 <= 0.001, "M1 lo identity")
chk(abs((MEAN_P["coh_2000_09"] - BMAX_P) - ENV_LO_P) * 100 <= 0.001, "E2 lo identity")
chk(abs((MEAN_P["younger_mkt"] - EFF_BIAS["younger_mkt"]) - S2_HI_P) * 100 <= 0.001, "M1 hi identity")
chk(abs((MEAN_P["younger_mkt"] - BMIN_P) - ENV_HI_P) * 100 <= 0.001, "E2 hi identity")

L_tot = (S2_LO_P - ENV_LO_P) * 100
U_tot = (ENV_HI_P - S2_HI_P) * 100
L_proxy = (MEAN_P["unlabeled"] - MEAN_P["coh_2000_09"]) * 100
L_bias = (BMAX_P - EFF_BIAS["unlabeled"]) * 100
U_proxy = 0.0
U_bias = (EFF_BIAS["younger_mkt"] - BMIN_P) * 100
sym_precise = 2 * min(L_tot, U_tot)
chk(abs(L_proxy + L_bias - L_tot) <= 0.001, "lower end source identity")
chk(abs(U_proxy + U_bias - U_tot) <= 0.001, "upper end source identity")
chk(abs(L_tot - ONESIDED[("M1", "E2")][0]) <= 0.0002, "L vs 1903 published 0.1931")
chk(abs(U_tot - ONESIDED[("M1", "E2")][1]) <= 0.0002, "U vs 1903 published 0.2352")
chk(abs(sym_precise - 0.3862) <= 0.0002, "precise symmetric vs 1903 anchor 0.3862 (rounding)")
print(f"ENDPOINT1908 L_lower_total_pp={L_tot:.4f} U_upper_total_pp={U_tot:.4f} "
      f"symmetric_precise_pp={sym_precise:.4f} asym_excess_pp={abs(U_tot-L_tot):.4f} "
      f"(1903 published-rounded: L=0.1931 U=0.2352 sym=0.3862 asym=0.0421; diff<=0.0001pp rounding)")

# primary accounting: lower end binds (L<U), symmetric part = 2L, attributed by lower-end source
rows = [("proxy_selection", L_proxy, U_proxy), ("bias_side_segment_correction_to_extreme", L_bias, U_bias)]
sym_primary = {}
for tag, Ls, Us in rows:
    sym_primary[tag] = 2 * Ls
    print(f"SOURCE1908 {tag} lower_pp={Ls:.4f} upper_pp={Us:.4f} "
          f"symmetric_binding_lower_2L_pp={2*Ls:.4f} share_of_symmetric={2*Ls/sym_precise:.4f} "
          f"own_min_symmetric_2min_pp={2*min(Ls,Us):.4f} asym_contrib_UminusL_pp={Us-Ls:+.4f}")
chk(abs(sum(sym_primary.values()) - sym_precise) <= 0.001, "primary symmetric split sums to symmetric part")
chk(abs(sum(sym_primary.values()) - 0.3862) <= 0.0002, "primary symmetric split vs anchor 0.3862 within tolerance")
print(f"IDENTITY1908 primary_binding_lower proxy_sym_pp={sym_primary['proxy_selection']:.4f} + "
      f"bias_sym_pp={sym_primary['bias_side_segment_correction_to_extreme']:.4f} = "
      f"{sum(sym_primary.values()):.4f}pp vs anchor 0.3862pp diff={sum(sym_primary.values())-0.3862:+.4f}pp (rounding)")

# non-uniqueness: symmetric part is 2*min of sums, not sum of 2*min; allocation convention matters
own_min_sum = sum(2 * min(Ls, Us) for _, Ls, Us in rows)
cross = sym_precise - own_min_sum
bias_first_sym = 2 * min(L_bias, U_bias)
shapley_proxy = (0.0 + (sym_precise - bias_first_sym)) / 2
prorata_proxy = sym_precise * (L_proxy + U_proxy) / (L_tot + U_tot)
chk(abs(own_min_sum + cross - sym_precise) <= 0.001, "own-min + cross-pairing = symmetric")
print(f"NONUNIQUE1908 own_min_sum_pp={own_min_sum:.4f} cross_pairing_residual_pp={cross:.4f} "
      f"(proxy lower pairs with bias upper excess; no source owns it intrinsically)")
print(f"NONUNIQUE1908 proxy_symmetric_by_convention own_min=0.0000 sequential_proxy_first=0.0000 "
      f"prorata_by_end_movement={prorata_proxy:.4f} shapley_two_orders={shapley_proxy:.4f} "
      f"binding_lower_primary={sym_primary['proxy_selection']:.4f} sequential_bias_first={sym_precise-bias_first_sym:.4f}; "
      f"bias_symmetric_range_pp={bias_first_sym:.4f}..{sym_precise:.4f}")
chk(0.0 <= prorata_proxy <= shapley_proxy <= sym_primary["proxy_selection"] <= sym_precise - bias_first_sym + 0.001,
    "convention ordering sanity")

# bias-side sub-split via M2 (segment-mean envelope): drift step vs extreme-dispersion step
L_driftstep_bias = (MEAN_B24_P - EFF_BIAS["unlabeled"]) * 100
U_driftstep_bias = (EFF_BIAS["younger_mkt"] - MEAN_B21_P) * 100
L_extreme = (M2_LO_P - ENV_LO_P) * 100
U_extreme = (ENV_HI_P - M2_HI_P) * 100
chk(abs(L_driftstep_bias + L_extreme - L_bias) <= 0.001, "bias lower sub-split identity")
chk(abs(U_driftstep_bias + U_extreme - U_bias) <= 0.001, "bias upper sub-split identity")
chk(abs(L_extreme - ONESIDED[("M2", "E2")][0]) <= 0.0002, "extreme lower vs published 0.0692")
chk(abs(U_extreme - ONESIDED[("M2", "E2")][1]) <= 0.0002, "extreme upper vs published 0.0719")
print(f"BIASSUB1908 drift_step_M1toM2_bias lower_pp={L_driftstep_bias:.4f} upper_pp={U_driftstep_bias:.4f} "
      f"symmetric_binding_lower_pp={2*L_driftstep_bias:.4f} (proxy lower {L_proxy:.4f}pp also in this step, upper 0)")
print(f"BIASSUB1908 extreme_step_M2toE2 lower_pp={L_extreme:.4f} upper_pp={U_extreme:.4f} "
      f"symmetric_binding_lower_pp={2*L_extreme:.4f} (1893 C=0.1411pp width, ends 0.0692/0.0719)")
chk(abs(2 * L_driftstep_bias + 2 * L_extreme - sym_primary["bias_side_segment_correction_to_extreme"]) <= 0.001,
    "bias symmetric sub-split sums")

# 1893备账 comparison (published values): allocation of E2 width itself is also non-unique
A1893, B1893, C1893 = 0.3617, 0.3060, 0.1411
drift_alt1893, within_alt1893 = 0.3916, 0.0555
chk(abs(A1893 + B1893 + C1893 - 0.8088) <= 0.0002, "1893 primary A+B+C=E2 width")
chk(abs(A1893 + drift_alt1893 + within_alt1893 - 0.8088) <= 0.0002, "1893 alt A+drift_alt+within=E2 width")
print(f"ALTBOOK1908 1893_primary A_proxy={A1893:.4f} B_drift_segmean={B1893:.4f} C_extreme={C1893:.4f} sum=0.8088; "
      f"1893_alt A={A1893:.4f} drift_alt={drift_alt1893:.4f} within_alt={within_alt1893:.4f} sum=0.8088; "
      f"drift_allocation_gap_pp={drift_alt1893-B1893:.4f} (same non-uniqueness family: reference/order choice)")
print("NOTE1908 proxy-selection width A=0.3617pp already sits inside M1 width 0.3806pp, so M1->E2 gain "
      "contains almost no new proxy selection: only the lower endpoint switch unlabeled->coh_2000_09 "
      f"({L_proxy:.4f}pp lower, 0 upper; younger_mkt is argmax at both M1 and E2). Bias side is not pure "
      "drift: it bundles segment drift, cross-proxy bias dispersion and dropping segment weights.")
print(f"CHECK1908 all {checks} checks passed (1903 checks + 1908 anchors/identities; precise-vs-published diffs <=0.0002pp)")
print("TRIALS1908 sources=2 pre-set (proxy endpoint switch vs bias side), conventions=5 shown "
      "(own-min/sequential x2/Shapley/prorata/binding-lower primary), bias sub-split via pre-set M2; "
      "inputs=1903 verbatim above + 8dp constants transcribed from local 1898 engine re-run, no new data read by this file; "
      "new_param_search=0; bias calibrated on labeled234 (all IPO<=2015) applied to unlabeled351 (mostly IPO>=2016) "
      "is arithmetic sensitivity only, industry口径未核实; descriptive only, no pass claim")

# ---------- 1913: sub-split of the 1908 bias side 0.3535pp (appended; 1908 above verbatim) ----------
# Question: split the 1908 bias-side symmetric contribution 0.3535pp into two pre-set
# steps via the M2 segment-mean envelope intermediate:
#   step D (segment-drift correction, M1->M2 bias part):
#     lower = mean_b24 - eff_bias[unlabeled]; upper = eff_bias[younger_mkt] - mean_b21
#   step X (drop segment-mean, take global extreme, M2->E2):
#     lower = bmax - mean_b24 (= M2_lo - E2_lo); upper = mean_b21 - bmin (= E2_hi - M2_hi)
# Three-column bookkeeping identity per source: lower / upper / symmetric (binding
# lower end, 2L, as in 1908 primary account), checked against the 1908 bias-side totals.
# Labels are step labels, not pure sources: step D bundles segment drift, proxy-specific
# eff_bias vs segment-mean deviation, and already dropping the w21/w24 weights (M2 uses
# segment-specific means); step X is segment-mean -> extreme cell dispersion.
# Descriptive only, industry口径未核实, no threshold scan, no pass claim.

print("===1913 BIAS_SIDE_SUBSPLIT (1908 anchors + drift-step vs extreme-step)===")
bias_sym = sym_primary["bias_side_segment_correction_to_extreme"]
proxy_sym = sym_primary["proxy_selection"]
chk(abs(sym_precise - 0.3862) <= 0.0002, "1913 anchor symmetric 0.3862pp")
chk(abs(proxy_sym - 0.0326) <= 0.0002, "1913 anchor proxy symmetric 0.0326pp")
chk(abs(proxy_sym / sym_precise - 0.0845) <= 0.0005, "1913 anchor proxy share 8.45%")
chk(abs(bias_sym - 0.3535) <= 0.0002, "1913 anchor bias symmetric 0.3535pp")
chk(abs(bias_sym / sym_precise - 0.9155) <= 0.0005, "1913 anchor bias share 91.55%")
chk(abs(L_bias - 0.1767) <= 0.0002, "1913 anchor bias lower 0.1767pp")
chk(abs(U_bias - 0.2352) <= 0.0002, "1913 anchor bias upper 0.2352pp")
print(f"ANCHOR1913 symmetric_pp={sym_precise:.4f}(1908:0.3862) proxy_sym_pp={proxy_sym:.4f} "
      f"share={proxy_sym/sym_precise:.4f}(1908:0.0326,8.45%) bias_sym_pp={bias_sym:.4f} "
      f"share={bias_sym/sym_precise:.4f}(1908:0.3535,91.55%) bias_lower_pp={L_bias:.4f}(1908:0.1767) "
      f"bias_upper_pp={U_bias:.4f}(1908:0.2352)")

sub = [("drift_step_M1toM2_bias", L_driftstep_bias, U_driftstep_bias),
       ("extreme_step_M2toE2", L_extreme, U_extreme)]
for tag, Ls, Us in sub:
    print(f"SUB1913 {tag} lower_pp={Ls:.4f} upper_pp={Us:.4f} symmetric_binding_lower_2L_pp={2*Ls:.4f} "
          f"share_of_bias_symmetric={2*Ls/bias_sym:.4f} share_of_bias_lower={Ls/L_bias:.4f} "
          f"share_of_bias_upper={Us/U_bias:.4f} width_contrib_pp={Ls+Us:.4f} "
          f"own_min_symmetric_2min_pp={2*min(Ls,Us):.4f} asym_contrib_UminusL_pp={Us-Ls:+.4f}")
chk(abs(sum(Ls for _, Ls, _ in sub) - L_bias) <= 0.001, "1913 lower column identity")
chk(abs(sum(Us for _, _, Us in sub) - U_bias) <= 0.001, "1913 upper column identity")
chk(abs(sum(2 * Ls for _, Ls, _ in sub) - bias_sym) <= 0.001, "1913 symmetric column identity")
chk(abs(sum(2 * Ls for _, Ls, _ in sub) - 0.3535) <= 0.0002, "1913 symmetric column vs anchor 0.3535")
chk(abs(sum(Us - Ls for _, Ls, Us in sub) - (U_bias - L_bias)) <= 0.001, "1913 asym column identity")
print(f"IDENTITY1913 lower {sub[0][1]:.4f}+{sub[1][1]:.4f}={sum(Ls for _,Ls,_ in sub):.4f} vs bias_lower {L_bias:.4f}; "
      f"upper {sub[0][2]:.4f}+{sub[1][2]:.4f}={sum(Us for _,_,Us in sub):.4f} vs bias_upper {U_bias:.4f}; "
      f"symmetric {2*sub[0][1]:.4f}+{2*sub[1][1]:.4f}={sum(2*Ls for _,Ls,_ in sub):.4f} vs bias_sym {bias_sym:.4f} "
      f"(anchor 0.3535, diff {sum(2*Ls for _,Ls,_ in sub)-0.3535:+.4f}pp rounding); "
      f"asym {sub[0][2]-sub[0][1]:+.4f}{sub[1][2]-sub[1][1]:+.4f}={sum(Us-Ls for _,Ls,Us in sub):+.4f} vs bias_asym {U_bias-L_bias:+.4f}")

# uniqueness (i): within the min-family, allocation coincides because the lower end
# binds for BOTH steps (L<U each) and for the total, so min is additive here.
own_min_sub = [2 * min(Ls, Us) for _, Ls, Us in sub]
seq_drift_first = (own_min_sub[0], bias_sym - own_min_sub[0])
seq_extreme_first = (bias_sym - own_min_sub[1], own_min_sub[1])
shapley_sub = ((seq_drift_first[0] + seq_extreme_first[0]) / 2,
               (seq_drift_first[1] + seq_extreme_first[1]) / 2)
chk(all(Ls < Us for _, Ls, Us in sub) and L_bias < U_bias, "1913 lower binds both steps and total")
chk(abs(sum(own_min_sub) - bias_sym) <= 0.001, "1913 own-min sum = bias symmetric (same binding side)")
chk(abs(seq_drift_first[0] - seq_extreme_first[0]) <= 0.001, "1913 sequential orders agree (drift)")
chk(abs(shapley_sub[0] - 2 * sub[0][1]) <= 0.001, "1913 Shapley = binding-lower (drift)")
print(f"UNIQUE1913 min_family own_min_pp={own_min_sub[0]:.4f}/{own_min_sub[1]:.4f} sum={sum(own_min_sub):.4f}; "
      f"sequential_drift_first={seq_drift_first[0]:.4f}/{seq_drift_first[1]:.4f} "
      f"sequential_extreme_first={seq_extreme_first[0]:.4f}/{seq_extreme_first[1]:.4f} "
      f"shapley={shapley_sub[0]:.4f}/{shapley_sub[1]:.4f} binding_lower={2*sub[0][1]:.4f}/{2*sub[1][1]:.4f}; "
      f"all coincide because lower end binds for both steps (no cross-pairing residual inside bias side)")

# uniqueness (ii): not convention-free in general -- prorata by total end movement differs.
prorata_sub = [bias_sym * (Ls + Us) / (L_bias + U_bias) for _, Ls, Us in sub]
chk(abs(sum(prorata_sub) - bias_sym) <= 0.001, "1913 prorata sums to bias symmetric")
print(f"NONUNIQUE1913 prorata_by_end_movement_pp={prorata_sub[0]:.4f}/{prorata_sub[1]:.4f} "
      f"vs binding_lower {2*sub[0][1]:.4f}/{2*sub[1][1]:.4f} "
      f"(drift gap {prorata_sub[0]-2*sub[0][1]:+.4f}pp); symmetric share is convention-dependent outside min-family")

# uniqueness (iii): step split depends on the chosen intermediate construction.
# Total-endpoint alternative path via E1 (published one-sided splits) vs via M2:
# both close to the same M1->E2 totals, first-step symmetric allocation differs.
via_m2 = [(ONESIDED[("M1", "E2")][0] - ONESIDED[("M2", "E2")][0],
           ONESIDED[("M1", "E2")][1] - ONESIDED[("M2", "E2")][1]), ONESIDED[("M2", "E2")]]
via_e1 = [ONESIDED[("M1", "E1")], ONESIDED[("E1", "E2")]]
for name, path in [("via_M2", via_m2), ("via_E1", via_e1)]:
    chk(abs(sum(p[0] for p in path) - ONESIDED[("M1", "E2")][0]) <= 0.0002, f"1913 {name} lower closes")
    chk(abs(sum(p[1] for p in path) - ONESIDED[("M1", "E2")][1]) <= 0.0002, f"1913 {name} upper closes")
    print(f"PATH1913 {name} step1 lower_pp={path[0][0]:.4f} upper_pp={path[0][1]:.4f} sym_2L_pp={2*path[0][0]:.4f}; "
          f"step2 lower_pp={path[1][0]:.4f} upper_pp={path[1][1]:.4f} sym_2L_pp={2*path[1][0]:.4f}; "
          f"total sym_2L_pp={2*sum(p[0] for p in path):.4f}")
print(f"PATH1913 first_step_symmetric_gap_viaM2_minus_viaE1_pp={2*via_m2[0][0]-2*via_e1[0][0]:+.4f} "
      f"(total-endpoint paths incl. proxy moves; bias-only alternative intermediate not computed, 未核实; "
      f"step allocation is intermediate-dependent, cf. 1893 alt-book drift gap 0.0856pp at width level)")
print("NOTE1913 step labels are not pure sources: drift step = proxy-specific weighted eff_bias -> segment mean "
      "(bundles segment drift, proxy-vs-segment-mean deviation, and already dropping w21/w24 weights); "
      "extreme step = segment mean -> global extreme cell (within-segment cross-proxy dispersion, "
      "bmax=unlabeled seg24 cell, bmin=pm5_mkt seg21 cell). Given the pre-set M2 intermediate the "
      "three-column arithmetic is unique; the source attribution is not.")
print(f"CHECK1913 all {checks} checks passed (1903+1908 checks + 1913 anchors/three-column identities/uniqueness)")
print("TRIALS1913 steps=2 pre-set via M2 intermediate (drift step vs extreme step), columns=3 (lower/upper/symmetric "
      "binding-lower), conventions compared=min-family(own-min/sequential x2/Shapley/binding-lower) + prorata + "
      "alternative total path via E1; inputs=1908 verbatim above (1903 published values + 8dp constants from local "
      "1898 engine re-run), no new data read by this file; new_param_search=0; bias calibrated on labeled234 "
      "(all IPO<=2015) applied to unlabeled351 (mostly IPO>=2016) is arithmetic sensitivity only, "
      "industry口径未核实; descriptive only, no pass claim")
