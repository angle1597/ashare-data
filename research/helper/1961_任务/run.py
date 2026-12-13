#!/usr/bin/env python3
"""1961: robustness of the 1956 point identification in the two 2023 cells.

1956 found, for 2023 gt5 (R=66.33) and 2023 le-5 (R=37.45), that the mid
nseed sum s is uniquely feasible ({6} and {25}), giving point Kc
(87.074 / 33.665) and narrow Q (0.754-0.770 / 1.111-1.114), where
R = Kc * Q, Kc = mean_c_high/mean_c_mid, c = nseed/be - 1, be = S/U,
Q = c-weighted mean|r| ratio (per-trade |r| unverified).

This item perturbs, on paper only, the two identifying assumptions:
  (a) 1946 coupling: majority pooled P = box_pooled - minority_pooled
      (integers transcribed from 1946 FLIP1946/TAIL1916). Variants:
      P shifted by dP, and coupling removed entirely (mid sum and high
      sum feasible independently).
  (b) tail-box |r| range [amin, amax] pp (1946 TAIL1916 box range, a
      superset of the majority subset; r after flat 0.5% cost, tail
      defined beyond +-5pp). Variants: amin lowered to the 5.0 floor /
      -10% / -20%, amax widened +5% / +50% / removed, amin-only,
      amax-only, no tail range, and nested tightening (amin*1.1,
      amax*0.9) which is the direction the true majority range lies.
Plus bookkeeping margins: critical amin/amax/A-scale/P at which the
singleton or the Q sign breaks, A rounding widened x10, be perturbed
(S+-1, +-1%, holding A and P fixed), and a small joint grid.
All inputs hardcoded from 1956 run.py CELLS (1951 six cells + 1946
FLIP1946/TAIL1916/YEARCTX1901 transcribed aggregates; 1956 output.txt
verified identical via PAT get-file research/helper/1956_任务/output.txt,
status 200). No engine rerun, no threshold scan to rescue anything,
no five-line verdict, no passing claim; descriptive sensitivity only.
"""
import math

# year, tail, mid, high, share, minority_gross_pp, minority_over_majority,
# box_pooled, minority_pooled, amin_pp, amax_pp, U_year, S_year
# Source: 1956 run.py CELLS rows for 2023 (share/gross/ratio from 1951 via
# 1946 FLIP1946; box pooled and |r| range from 1946 TAIL1916; minority
# pooled from 1946 FLIP1946; U/S from 1946 YEARCTX1901).
CELLS = [
    (2023, "gt5", 1, 3, 0.9950, 0.4034, 0.2651, 124, 44, 5.0556, 18.8460, 83, 480),
    (2023, "le-5", 4, 2, 0.9493, 0.2724, 0.5249, 83, 15, 5.0727, 13.8024, 83, 480),
]
BASE_S = {"gt5": 6, "le-5": 25}      # 1956 stage2 feasible singletons
BASE_KC = {"gt5": 87.074, "le-5": 33.665}

checks = []
def check(name, ok):
    checks.append((name, bool(ok)))
    print(f"CHECK1961 {name} ok={bool(ok)}")

print("DEF1961 perturb 1956 2023 point ID: (a) 1946 coupling P=box_pooled-"
      "minority_pooled shifted/removed; (b) tail |r| range [amin,amax] "
      "widened/narrowed/removed (box range is superset of majority, true "
      "range nested inside); margins to singleton/Q-sign break; per-trade "
      "|r| unverified; descriptive only, no rescue scan")

rows = {}
for (year, tail, mid, high, share, ming, ratio, bp, mp, amin, amax, U, S) in CELLS:
    be = S / U
    P = bp - mp
    nmin = math.floor(be) + 1
    R = (share / high) / ((1 - share) / mid)
    R_lo = ((share - 5e-5) / high) / ((1 - share + 5e-5) / mid)
    R_hi = ((share + 5e-5) / high) / ((1 - share - 5e-5) / mid)
    def a_intervals(eps):
        ah = ((share - eps) * (ming - eps) / (ratio + eps) / high * U,
              (share + eps) * (ming + eps) / (ratio - eps) / high * U)
        am = ((1 - share - eps) * (ming - eps) / (ratio + eps) / mid * U,
              (1 - share + eps) * (ming + eps) / (ratio - eps) / mid * U)
        return am, ah
    (AM_lo, AM_hi), (AH_lo, AH_hi) = a_intervals(5e-5)
    cm = lambda s, be=be: s / mid / be - 1.0
    ch = lambda s, P=P, be=be: (P - s) / high / be - 1.0
    kc = lambda s, P=P, be=be: ch(s, P, be) / cm(s, be)
    s0 = BASE_S[tail]

    def feas(P=P, amin=amin, amax=amax, be=be, am_lo=AM_lo, am_hi=AM_hi,
             ah_lo=AH_lo, ah_hi=AH_hi, asc=1.0):
        slo = max(mid * (math.floor(be) + 1), P - high * 30)
        shi = min(mid * 9, P - high * 10)
        return [s for s in range(slo, shi + 1)
                if am_lo * asc <= amax * cm(s, be)
                and am_hi * asc >= amin * cm(s, be)
                and ah_lo * asc <= amax * ch(s, P, be)
                and ah_hi * asc >= amin * ch(s, P, be)]

    def q_of(s, P=P, be=be):
        k = kc(s, P, be)
        return (R_lo / k, R_hi / k)

    base = feas()
    print(f"BASE1961 year={year} tail={tail} be={be:.4f} mid={mid} high={high} "
          f"R={R:.2f} P={P} amin={amin} amax={amax} AM_pp=[{AM_lo:.4f},{AM_hi:.4f}] "
          f"AH_pp=[{AH_lo:.4f},{AH_hi:.4f}] feas={base} Kc={kc(s0):.3f} "
          f"Q=[{q_of(s0)[0]:.3f},{q_of(s0)[1]:.3f}] (1956 anchor)")

    # (a) coupling: P shifts; singleton and Q sign along the way
    dp_rows = []
    for dP in (-10, -5, -2, -1, 1, 2, 3, 5, 10):
        f = feas(P=P + dP)
        q = q_of(s0, P=P + dP)
        dp_rows.append((dP, f, kc(s0, P=P + dP), q))
        print(f"DP1961 tail={tail} dP={dP:+d} feas={f} Kc_at_s0={kc(s0, P=P+dP):.3f} "
              f"Q=[{q[0]:.3f},{q[1]:.3f}] Q_sign={'below1' if q[1] < 1 else 'above1' if q[0] > 1 else 'contains1'}")
    # critical P where Kc = R (Q = 1), at R point and rounding ends
    pcrit = [s0 + high * be * (1 + Rv * cm(s0)) for Rv in (R_lo, R, R_hi)]
    print(f"PCRIT1961 tail={tail} P_at_Q1=[{pcrit[0]:.3f},{pcrit[2]:.3f}] "
          f"dP_at_Q1=[{pcrit[0]-P:.3f},{pcrit[2]-P:.3f}] dKc_per_dP={kc(s0, P=P+1)-kc(s0):.3f}")
    # coupling removed: mid/high sums independently feasible
    ms = [s for s in range(mid * nmin, mid * 9 + 1)
          if AM_lo <= amax * cm(s) and AM_hi >= amin * cm(s)]
    hs = [h for h in range(high * 10, high * 30 + 1)
          if AH_lo <= amax * (h / high / be - 1)
          and AH_hi >= amin * (h / high / be - 1)]
    kc_off = [((h / high / be - 1) / cm(m)) for m in ms for h in hs]
    print(f"NOCOUPLE1961 tail={tail} mid_sums={ms} high_sums=[{min(hs)},{max(hs)}] "
          f"({len(hs)} values) Kc_range=[{min(kc_off):.3f},{max(kc_off):.3f}] "
          f"Q_range=[{R_lo/max(kc_off):.3f},{R_hi/min(kc_off):.3f}]")

    # (b) tail range variants
    variants = [
        ("amin=5.0_floor", dict(amin=5.0)),
        ("amin-10pct", dict(amin=amin * 0.9)),
        ("amin-20pct", dict(amin=amin * 0.8)),
        ("amax+5pct", dict(amax=amax * 1.05)),
        ("amax+50pct", dict(amax=amax * 1.5)),
        ("amin_only_amax_inf", dict(amax=1e9)),
        ("amax_only_amin0", dict(amin=0.0)),
        ("no_tail_range", dict(amin=0.0, amax=1e9)),
        ("nested_tighten_amin*1.1_amax*0.9", dict(amin=amin * 1.1, amax=amax * 0.9)),
    ]
    var_rows = []
    for label, kw in variants:
        f = feas(**kw)
        var_rows.append((label, f))
        print(f"TAIL1961 tail={tail} variant={label} feas={f} "
              f"Kc={[round(kc(s), 3) for s in f]}")
    # critical margins (mid-side constraints bind; high side slack checked)
    amin_next = AM_hi / cm(s0 + 1)
    amin_excl = AM_hi / cm(s0)
    amax_excl = AM_lo / cm(s0)
    prev = s0 - 1 if s0 - 1 >= mid * nmin else None
    amax_prev = AM_lo / cm(prev) if prev else None
    print(f"MARGIN1961 tail={tail} amin_crit_admit_s0+1={amin_next:.4f} "
          f"({(amin_next/amin-1)*100:.1f}% vs amin) amin_crit_exclude_s0={amin_excl:.4f} "
          f"amax_crit_exclude_s0={amax_excl:.4f} ({(amax_excl/amax-1)*100:.1f}% vs amax) "
          + (f"amax_crit_admit_s0-1={amax_prev:.4f} ({(amax_prev/amax-1)*100:.1f}% vs amax)"
             if prev else "no_s0-1_in_stage1_range")
          + f" A_scale_admit_s0+1>={amin*cm(s0+1)/AM_hi:.4f} "
          f"A_scale_exclude_s0_outside=({amin*cm(s0)/AM_hi:.4f},{amax*cm(s0)/AM_lo:.4f})"
          + (f" A_scale_admit_s0-1<={amax*cm(prev)/AM_lo:.4f}" if prev else ""))

    # A rounding x10 and A scale +-10%
    (am2_lo, am2_hi), (ah2_lo, ah2_hi) = a_intervals(5e-4)
    print(f"AROUND1961 tail={tail} rounding_x10 feas="
          f"{feas(am_lo=am2_lo, am_hi=am2_hi, ah_lo=ah2_lo, ah_hi=ah2_hi)} "
          f"A_scale0.9 feas={feas(asc=0.9)} A_scale1.1 feas={feas(asc=1.1)}")
    # be perturbations, A and P held fixed (pure bookkeeping)
    be_rows = []
    for label, be2 in [("S-1", (S - 1) / U), ("S+1", (S + 1) / U),
                       ("be-1pct", be * 0.99), ("be+1pct", be * 1.01)]:
        f = feas(be=be2)
        be_rows.append((label, f))
        print(f"BE1961 tail={tail} variant={label} be={be2:.4f} feas={f} "
              f"Kc={[round(kc(s, be=be2), 3) for s in f]}")
    # joint small grid: dP in {-2,0,2} x amin=5.0 x amax in {*0.95,*1.05}
    joint = [(dP, af, feas(P=P + dP, amin=5.0, amax=amax * af))
             for dP in (-2, 0, 2) for af in (0.95, 1.05)]
    print(f"JOINT1961 tail={tail} dP_x_amin5_x_amax095/105 singleton_cells="
          f"{sum(1 for _, _, f in joint if f == [s0])}/{len(joint)} "
          f"feas_sets={[f for _, _, f in joint]}")
    rows[tail] = dict(base=base, dp=dp_rows, pcrit=pcrit, ms=ms, hs=hs,
                      kc_off=kc_off, var=dict(var_rows), be_rows=dict(be_rows),
                      joint=joint, kc0=kc(s0), q0=q_of(s0), s0=s0)

g, l = rows["gt5"], rows["le-5"]
check("base_replicates_1956_singletons_and_Kc",
      g["base"] == [6] and l["base"] == [25]
      and abs(g["kc0"] - BASE_KC["gt5"]) < 0.001
      and abs(l["kc0"] - BASE_KC["le-5"]) < 0.001)
check("dP_pm10_singleton_kept_both_cells",
      all(f == [6] for _, f, _, _ in g["dp"])
      and all(f == [25] for _, f, _, _ in l["dp"]))
check("gt5_Q_below1_for_all_dP_in_grid",
      all(q[1] < 1 for _, _, _, q in g["dp"]))
check("le5_Q_above1_up_to_dP+3_below1_at_dP+5",
      all(q[0] > 1 for dP, _, _, q in l["dp"] if dP <= 3)
      and all(q[1] < 1 for dP, _, _, q in l["dp"] if dP >= 5))
check("pcrit_margins_gt5_dP_about-13.5_le5_about+3.5",
      -14.0 < g["pcrit"][1] - 80 < -13.0 and 3.0 < l["pcrit"][1] - 68 < 4.0)
check("coupling_off_mid_sum_still_unique_both",
      g["ms"] == [6] and l["ms"] == [25])
check("coupling_off_Kc_range_wide_Q_contains1_both",
      min(g["kc_off"]) < 60 and max(g["kc_off"]) > 110
      and min(l["kc_off"]) < 19 and max(l["kc_off"]) > 49)
check("amin_floor5_and_minus10pct_singleton_kept_both",
      g["var"]["amin=5.0_floor"] == [6] and l["var"]["amin=5.0_floor"] == [25]
      and g["var"]["amin-10pct"] == [6] and l["var"]["amin-10pct"] == [25])
check("amin_minus20pct_gt5_kept_le5_admits_26",
      g["var"]["amin-20pct"] == [6] and l["var"]["amin-20pct"] == [25, 26])
check("amax_widen_gt5_no_effect_le5_plus5pct_kept_plus50pct_admits_24",
      g["var"]["amax+50pct"] == [6] and l["var"]["amax+5pct"] == [25]
      and l["var"]["amax+50pct"] == [24, 25])
check("amin_only_gt5_unique_le5_two_amax_only_neither_unique",
      g["var"]["amin_only_amax_inf"] == [6]
      and l["var"]["amin_only_amax_inf"] == [24, 25]
      and len(g["var"]["amax_only_amin0"]) == 4
      and len(l["var"]["amax_only_amin0"]) == 12)
check("no_tail_range_recovers_stage1_sets",
      g["var"]["no_tail_range"] == [6, 7, 8, 9]
      and l["var"]["no_tail_range"] == list(range(24, 37)))
check("nested_tighten_singleton_kept_both",
      g["var"]["nested_tighten_amin*1.1_amax*0.9"] == [6]
      and l["var"]["nested_tighten_amin*1.1_amax*0.9"] == [25])
check("joint_small_grid_all_singleton_both",
      all(f == [6] for _, _, f in g["joint"])
      and all(f == [25] for _, _, f in l["joint"]))
check("be_plus1pct_gt5_empty_le5_kept_be_minus1pct_le5_admits_24",
      g["be_rows"]["be+1pct"] == [] and l["be_rows"]["be+1pct"] == [25]
      and l["be_rows"]["be-1pct"] == [24, 25] and g["be_rows"]["be-1pct"] == [6])

print("SUM1961 singleton_s does not need coupling (mid sum unique with "
      "coupling off in both cells) but point Kc and Q sign do: Q=1 at "
      "dP~-13.5 (gt5) / dP~+3.5 (le-5); tail amin is the binding side "
      "(critical amin 3.0322=-40.0% gt5, 4.4099=-13.1% le-5, both below "
      "the 5.0 tail floor); le-5 also needs amax not widened beyond "
      "14.5404 (+5.3%), but box amax is a superset bound so the true "
      "majority range is nested inside and widening is counterfactual; "
      "be is the fragile bookkeeping input (be+1% empties gt5)")
print("TRIALS1961 reuse 1956 two 2023 cells only (1951/1946 transcribed "
      "aggregates); perturbations are assumption bookkeeping, not a "
      "parameter search; new_param_search=0; no threshold scan; no "
      "re-split; no five-line verdict; no passing claim (292); descriptive only")
print("NOTE1961 P/box pooled/minority pooled and amin/amax are transcribed "
      "integers/4dp values, transcription error itself unverified; amin/"
      "amax are whole-box |r| range (superset of majority side), r after "
      "flat 0.5% cost, tail beyond +-5pp per 1946; A from 4dp published "
      "share/gross with rounding interval; be=S/U exact from transcribed "
      "U=83,S=480, be perturbations hold A,P fixed; Q is c-weighted |r| "
      "ratio, plain mean|r| ratio and per-trade |r|/nseed unverified; "
      "2023 cells only, mid 1+4 trades; delisting coverage unverified; "
      "data to 2026-11-30.")
passed = sum(1 for _, ok in checks if ok)
print(f"CHECKS1961 passed={passed}/{len(checks)}")
assert passed == len(checks)
