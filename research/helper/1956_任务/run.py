#!/usr/bin/env python3
"""1956: decomposable bounds for the 1951 per-trade gross ratio R=3.13-66.33
(high-multiplicity vs mid, majority side of 6 flipped cells).

Exact identity (within a year, U=uniq trades, S=pooled rows, be=S/U):
  |g_i| = (1/U) * c_i * |r_i|,  c_i = nseed_i/be - 1  (>0 on majority side)
  R = mean_H(c|r|) / mean_M(c|r|) = Kc * Q
  Kc = mean_c_H / mean_c_M                         (weight-coefficient ratio)
  Q  = rtilde_H / rtilde_M,  rtilde_G = sum_G(c|r|)/sum_G(c)
       (c-weighted mean |r| ratio; plain mean|r| ratio Kr is different,
        it differs by within-group c-|r| covariance, per-trade |r| unverified)

Three nested bound stages, transcribed inputs only, no engine rerun:
  stage0 1951 aggregates only: mid n in [floor(be)+1,9], high n in [10,30]
         (30 seeds), Kc range from independent mean_c ranges.
  stage1 + 1946 box pooled rows: majority pooled P = box_pooled -
         minority_pooled (integers), sum_mid integer coupled to sum_high.
  stage2 + absolute gross scale and tail |r| range: A_G = mean_G(c|r_pp|)
         = per_trade_gross_pp_G * U (derived from 1951/1946 4dp values,
         rounding interval used); each |r| in box [amin,amax] pp
         (1946 TAIL1916 r range), so amin*mean_c_G <= A_G <= amax*mean_c_G.
Plain Kr bounds use majority |r| sum from box/minority r means (same tail
sign) split under [amin,amax] only; they are NOT Q.
New parameter search = 0; descriptive only; no passing claim.
"""
import math

# year, tail, mid, high, share, minority_gross_pp, minority_over_majority,
# box_uniq, box_pooled, minority_pooled, minority_r_mean_pp, box_r_mean_pp,
# absr_min_pp, absr_max_pp, box_nseed_max, U_year, S_year
# share/gross/ratio: 1951 (from 1946 FLIP1946); box pooled/r range/nseed_max:
# 1946 TAIL1916; minority pooled/r mean: 1946 FLIP1946; U/S: 1946 YEARCTX1901.
CELLS = [
    (2022, "le-5", 5, 3, 0.8176, 0.2601, 0.2518, 24, 131, 34, -6.7387, -7.2135, 5.2786, 15.5056, 30, 157, 540),
    (2023, "gt5", 1, 3, 0.9950, 0.4034, 0.2651, 16, 124, 44, 7.1508, 8.8540, 5.0556, 18.8460, 30, 83, 480),
    (2023, "le-5", 4, 2, 0.9493, 0.2724, 0.5249, 11, 83, 15, -8.8005, -7.9952, 5.0727, 13.8024, 30, 83, 480),
    (2024, "gt5", 8, 5, 0.6615, 1.8038, 0.9504, 27, 182, 26, 27.0238, 19.6809, 5.1319, 79.8797, 30, 113, 480),
    (2025, "gt5", 10, 5, 0.8474, 0.5870, 0.7834, 26, 165, 32, 15.1157, 11.2898, 5.1785, 55.5998, 16, 108, 630),
    (2026, "le-5", 7, 2, 0.5905, 0.7413, 0.8925, 24, 109, 33, -6.9239, -7.4445, 5.0113, 17.1530, 18, 75, 360),
]

checks = []
def check(name, ok):
    checks.append((name, bool(ok)))
    print(f"CHECK1956 {name} ok={bool(ok)}")

print("DEF1956 R=mean_H(c|r|)/mean_M(c|r|)=Kc*Q; c=nseed/be-1 be=S/U exact; "
      "Kc=mean_c_H/mean_c_M; Q=c-weighted mean|r| ratio rtilde_H/rtilde_M; "
      "plain mean|r| ratio Kr!=Q (covariance absorbed in Q); per-trade |r| "
      "unverified; stage0=1951 only n_mid in [floor(be)+1,9] n_high in [10,30]; "
      "stage1=+1946 box pooled coupling sum_mid integer; stage2=+absolute gross "
      "A_G=per_trade_gross_pp*U with 4dp rounding interval and box |r| range "
      "amin*mean_c<=A<=amax*mean_c; descriptive only")

rows = []
for (year, tail, mid, high, share, ming, ratio, bu, bp, mp, mr, br,
     amin, amax, nmax, U, S) in CELLS:
    be = S / U
    nmin = math.floor(be) + 1
    R = (share / high) / ((1 - share) / mid)
    R_lo = ((share - 5e-5) / high) / ((1 - share + 5e-5) / mid)
    R_hi = ((share + 5e-5) / high) / ((1 - share - 5e-5) / mid)
    c = lambda n: n / be - 1.0
    # stage0
    kc0 = (c(10) / c(9), c(30) / c(nmin))
    # stage1: coupled integer sum_mid
    P = bp - mp
    s_lo = max(mid * nmin, P - high * nmax)
    s_hi = min(mid * 9, P - high * 10)
    def kc_of(s):
        return c((P - s) / high) / c(s / mid)
    kc1 = (kc_of(s_hi), kc_of(s_lo))  # Kc decreasing in sum_mid
    # stage2: absolute gross A with rounding intervals
    majg = ming / ratio
    AH = share * majg / high * U
    AM = (1 - share) * majg / mid * U
    AH_lo = (share - 5e-5) * (ming - 5e-5) / (ratio + 5e-5) / high * U
    AH_hi = (share + 5e-5) * (ming + 5e-5) / (ratio - 5e-5) / high * U
    AM_lo = (1 - share - 5e-5) * (ming - 5e-5) / (ratio + 5e-5) / mid * U
    AM_hi = (1 - share + 5e-5) * (ming + 5e-5) / (ratio - 5e-5) / mid * U
    feas = []
    for s in range(s_lo, s_hi + 1):
        cm, ch = c(s / mid), c((P - s) / high)
        if AM_lo <= amax * cm and AM_hi >= amin * cm and \
           AH_lo <= amax * ch and AH_hi >= amin * ch:
            feas.append(s)
    assert feas, (year, tail)
    kc2 = (min(kc_of(s) for s in feas), max(kc_of(s) for s in feas))
    q = lambda kc: (R_lo / kc[1], R_hi / kc[0])
    q0, q1, q2 = q(kc0), q(kc1), q(kc2)
    # c-weighted |r| levels at stage2, capped to [amin,amax] by definition
    cm_rng = (c(min(feas) / mid), c(max(feas) / mid))
    ch_rng = (c((P - max(feas)) / high), c((P - min(feas)) / high))
    tilde_m = (max(amin, AM_lo / cm_rng[1]), min(amax, AM_hi / cm_rng[0]))
    tilde_h = (max(amin, AH_lo / ch_rng[1]), min(amax, AH_hi / ch_rng[0]))
    # plain mean|r| ratio Kr bounds: majority |r| sum split under [amin,amax]
    minu = bu - mid - high
    sabs = abs(bu * br - minu * mr)
    sh_lo = max(high * amin, sabs - mid * amax)
    sh_hi = min(high * amax, sabs - mid * amin)
    kr = ((sh_lo / high) / ((sabs - sh_lo) / mid),
          (sh_hi / high) / ((sabs - sh_hi) / mid))
    d = dict(year=year, tail=tail, be=be, mid=mid, high=high, R=R, P=P,
             s_lo=s_lo, s_hi=s_hi, feas=feas, kc0=kc0, kc1=kc1, kc2=kc2,
             q0=q0, q1=q1, q2=q2, kr=kr, AH=AH, AM=AM,
             tilde_h=tilde_h, tilde_m=tilde_m, sabs=sabs)
    rows.append(d)
    print(f"CELL1956 year={year} tail={tail} be={be:.4f} mid={mid} high={high} "
          f"R={R:.2f} R_rounding=[{R_lo:.3f},{R_hi:.3f}] majority_pooled={P} "
          f"sum_mid_stage1=[{s_lo},{s_hi}] sum_mid_stage2_feas={feas} "
          f"mean_n_mid_stage2=[{min(feas)/mid:.2f},{max(feas)/mid:.2f}] "
          f"mean_n_high_stage2=[{(P-max(feas))/high:.2f},{(P-min(feas))/high:.2f}]")
    print(f"BOUND1956 year={year} tail={tail} Kc_stage0=[{kc0[0]:.3f},{kc0[1]:.3f}] "
          f"Q_stage0=[{q0[0]:.3f},{q0[1]:.3f}] Kc_stage1=[{kc1[0]:.3f},{kc1[1]:.3f}] "
          f"Q_stage1=[{q1[0]:.3f},{q1[1]:.3f}] Kc_stage2=[{kc2[0]:.3f},{kc2[1]:.3f}] "
          f"Q_stage2=[{q2[0]:.3f},{q2[1]:.3f}] logKc_over_logR_stage2="
          f"[{math.log(kc2[0])/math.log(R):.3f},{math.log(kc2[1])/math.log(R):.3f}]")
    print(f"ABS1956 year={year} tail={tail} A_high_pp={AH:.3f} A_mid_pp={AM:.4f} "
          f"rtilde_high_pp=[{tilde_h[0]:.2f},{tilde_h[1]:.2f}] "
          f"rtilde_mid_pp=[{tilde_m[0]:.2f},{tilde_m[1]:.2f}] "
          f"majority_absr_sum_pp={sabs:.2f} plain_Kr_bounds=[{kr[0]:.3f},{kr[1]:.3f}] "
          f"note=Kr plain mean|r| ratio, not Q; per-trade |r| unverified")

for d in rows:
    tag = f"{d['year']}_{d['tail']}"
    check(f"{tag}_kc_nested_stage2_in_stage1_in_stage0",
          d['kc0'][0] <= d['kc1'][0] <= d['kc2'][0] <= d['kc2'][1] <= d['kc1'][1] <= d['kc0'][1])
    check(f"{tag}_kc_stage2_gt1", d['kc2'][0] > 1)
    check(f"{tag}_feas_nonempty_within_stage1",
          d['feas'] and d['s_lo'] <= min(d['feas']) and max(d['feas']) <= d['s_hi'])

r2023 = [d for d in rows if d['year'] == 2023]
others = [d for d in rows if d['year'] != 2023]
check("anchor_R_range_3.13_66.33",
      abs(min(d['R'] for d in rows) - 3.1267) < 0.01
      and abs(max(d['R'] for d in rows) - 66.3333) < 0.01)
check("2023_both_cells_sum_mid_uniquely_feasible",
      all(len(d['feas']) == 1 for d in r2023)
      and r2023[0]['feas'] == [6] and r2023[1]['feas'] == [25])
check("2023gt5_Q_below1_2023le5_Q_above1",
      r2023[0]['q2'][1] < 1 < r2023[1]['q2'][0])
check("other4_cells_Q_stage2_contains1",
      all(d['q2'][0] < 1 < d['q2'][1] for d in others))
check("all_Q_stage0_contains1",
      all(d['q0'][0] < 1 < d['q0'][1] for d in rows))
check("plain_Kr_bounds_all_contain1",
      all(d['kr'][0] < 1 < d['kr'][1] for d in rows))
check("kc_stage2_lower_bounds_above1.6",
      all(d['kc2'][0] > 1.6 for d in rows))

print(f"SUM1956 Kc_stage2_lower_range=[{min(d['kc2'][0] for d in rows):.3f},"
      f"{max(d['kc2'][0] for d in rows):.3f}] Kc_stage2_upper_range="
      f"[{min(d['kc2'][1] for d in rows):.3f},{max(d['kc2'][1] for d in rows):.3f}] "
      f"Q_stage2_identified_sign_cells=2/6 (both 2023) "
      f"Q_stage2_contains1_cells=4/6 plain_Kr_contains1_cells=6/6")
print("TRIALS1956 reuse 1951 six cells + 1946 FLIP1946/TAIL1916/YEARCTX1901 "
      "transcribed aggregates; new_param_search=0; no threshold scan; no "
      "re-split; no five-line verdict; no passing claim (292); descriptive only")
print("NOTE1956 A_G and R derived from 4dp published share/gross values, "
      "rounding intervals used in stage2 feasibility and Q; be exact S/U; "
      "box pooled/minority pooled integers transcribed; amin/amax are box "
      "|r| range (superset of majority), r after flat 0.5% cost per 1946; "
      "Q is c-weighted |r| ratio, plain mean|r| ratio Kr and within-group "
      "c-|r| covariance unverified (per-trade nseed/|r| not in transcribed "
      "lines); bounds are feasibility bounds, not estimates; 6 cells; "
      "2026 Jan-Nov entry year; delisting coverage unverified; data to 2026-11-30.")
passed = sum(1 for _, ok in checks if ok)
print(f"CHECKS1956 passed={passed}/{len(checks)}")
assert passed == len(checks)
