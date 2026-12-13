#!/usr/bin/env python3
"""1485 W4 narrow-band lt020: 2022/2024 OR-substitute pivotal structure.

Offline, self-contained. Constants copied verbatim (4dp) from 1480 run.py
(source 1475 run.py / 1470 output.txt OFF rows):
A = rp60<0.10 bin yearly net50_sum, B = [0.10,0.20) bin yearly net50_sum.
offset(S) = |A_S| + |B_S| - |A_S + B_S| for a year subset S.
Reaching = offset(S) == offset(full) within tol 5e-5 (same as 1475/1480).

New in 1485 (descriptive only, no filter, no new parameters):
1. Substitution structure: bases containing 2026 but neither 2022 nor 2024;
   adding 2022 vs 2024 vs both (first gets the gap, second gets 0).
2. Composition of pivotal share (0.2000) minus Shapley share (0.0781):
   marginal-offset distribution over all 32 bases per year, split by
   pivotal / non-pivotal and by (2026 in base?, other substitute in base?);
   bridge via threshold-game Shapley (crossing counted as a full unit).
3. Symmetry: B2022=0.1467 vs B2024=0.1471 (diff 0.0004) yet pivotal
   counts and Shapley values are exactly equal (cap saturation).
"""
import itertools
import math
from collections import Counter

years = [2021, 2022, 2023, 2024, 2025, 2026]
A = dict(zip(years, [0, 0, 0, 0, 0, -0.1415]))            # 1480/1475/1470, 4dp
B = dict(zip(years, [-0.0270, 0.1467, 0, 0.1471, 0, 0.0887]))  # 1480/1475/1470, 4dp
TOL = 5e-5  # same tolerance as 1475/1480
SUBS = [2022, 2024]
OTHER = {2022: 2024, 2024: 2022}
FILLERS = [2021, 2023, 2025]


def sums(S):
    return sum(A[y] for y in S), sum(B[y] for y in S)


def off(S):
    a, b = sums(S)
    return abs(a) + abs(b) - abs(a + b)


def reaching(S):
    return abs(off(S) - full) < TOL


def shapley_weight(k):
    """Shapley weight for a base of size k in a 6-player game."""
    return math.factorial(k) * math.factorial(5 - k) / math.factorial(6)


full = off(years)
all_subsets = [list(S) for r in range(7) for S in itertools.combinations(years, r)]
n_reaching = sum(reaching(S) for S in all_subsets)

print(f"INPUT1485 A={A} B={B} source=1480run.py/1475run.py/1470output.txt_4dp tol={TOL}")
print(f"FULL1485 offset={full:.4f} cap_2absA={2 * abs(A[2026]):.4f} "
      f"n_subsets={len(all_subsets)} n_reaching={n_reaching} "
      f"B2022={B[2022]:+.4f} B2024={B[2024]:+.4f} B_diff={B[2024] - B[2022]:+.4f}")

# ---- 1. Substitution bases: contain 2026, neither substitute; fillers vary ----
base8 = []
for r in range(4):
    for T in itertools.combinations(FILLERS, r):
        base8.append(sorted([2026] + list(T)))
print(f"BASE8_1485 n_bases={len(base8)} definition=2026_in_neither_2022_2024_fillers_any")
for S in base8:
    o0 = off(S)
    o22, o24 = off(S + [2022]), off(S + [2024])
    oboth = off(S + [2022, 2024])
    _, b22 = sums(S + [2022])
    _, b24 = sums(S + [2024])
    print(f"BASE1485 {S} offset_base={o0:.4f} gap_to_full={full - o0:.4f} "
          f"add2022_offset={o22:.4f} marg2022={o22 - o0:+.4f} "
          f"B_excess_over_absA_2022={b22 - abs(A[2026]):+.4f} "
          f"add2024_offset={o24:.4f} marg2024={o24 - o0:+.4f} "
          f"B_excess_over_absA_2024={b24 - abs(A[2026]):+.4f} "
          f"add_both_offset={oboth:.4f} "
          f"second_marg_after2022={oboth - o22:+.4f} "
          f"second_marg_after2024={oboth - o24:+.4f} "
          f"pivotal2022={int(not reaching(S) and reaching(S + [2022]))} "
          f"pivotal2024={int(not reaching(S) and reaching(S + [2024]))}")
# thresholds a substitute's B must clear on these bases
need_no_drag = abs(A[2026]) - B[2026]                 # base {2026,...} without 2021
need_with_drag = abs(A[2026]) - B[2026] - B[2021]     # base also contains 2021 (B<0)
print(f"NEED1485 B_substitute_needed_no2021={need_no_drag:.4f} "
      f"with2021={need_with_drag:.4f} "
      f"B2022_margin_over_max_need={B[2022] - need_with_drag:+.4f} "
      f"B2024_margin_over_max_need={B[2024] - need_with_drag:+.4f}")

# ---- 2. All 32 bases per substitute: cells, marginal distribution, Shapley ----
# pivotal counts for every year (denominator of pivotal share, cf. 1480)
piv_all = {}
for y in years:
    piv_all[y] = sum(
        1 for r in range(6)
        for S in itertools.combinations([z for z in years if z != y], r)
        if not reaching(list(S)) and reaching(list(S) + [y]))
tot_piv = sum(piv_all.values())
print(f"PIVTOT1485 total_pivotal_incidences={tot_piv} "
      + " ".join(f"{y}:{piv_all[y]}" for y in years))

results = {}
for y in SUBS:
    o = OTHER[y]
    bases = [list(S) for r in range(6)
             for S in itertools.combinations([z for z in years if z != y], r)]
    assert len(bases) == 32
    marg = {tuple(S): off(S + [y]) - off(S) for S in bases}
    piv_bases = [S for S in bases if not reaching(S) and reaching(S + [y])]
    nonpiv_bases = [S for S in bases if S not in piv_bases]

    # 2x2 cells: (2026 in base, other substitute in base)
    for has26 in (1, 0):
        for has_other in (1, 0):
            cell = [S for S in bases
                    if (2026 in S) == bool(has26) and (o in S) == bool(has_other)]
            cm = Counter(round(marg[tuple(S)], 4) for S in cell)
            print(f"CELL1485 {y} has2026={has26} has_other{o}={has_other} "
                  f"n={len(cell)} pivotal={sum(S in piv_bases for S in cell)} "
                  f"base_reaching={sum(reaching(S) for S in cell)} "
                  f"marg_dist={dict(sorted(cm.items()))} "
                  f"offset_base_dist={dict(sorted(Counter(round(off(S), 4) for S in cell).items()))}")

    dist_all = Counter(round(m, 4) for m in marg.values())
    dist_piv = Counter(round(marg[tuple(S)], 4) for S in piv_bases)
    dist_non = Counter(round(marg[tuple(S)], 4) for S in nonpiv_bases)
    print(f"MARGDIST1485 {y} all32={dict(sorted(dist_all.items()))} "
          f"pivotal{len(piv_bases)}={dict(sorted(dist_piv.items()))} "
          f"nonpivotal{len(nonpiv_bases)}={dict(sorted(dist_non.items()))}")

    # Shapley of the offset game, decomposed by marginal value / pivotal status
    shap = sum(shapley_weight(len(S)) * marg[tuple(S)] for S in bases)
    shap_piv = sum(shapley_weight(len(S)) * marg[tuple(S)] for S in piv_bases)
    shap_non = sum(shapley_weight(len(S)) * marg[tuple(S)] for S in nonpiv_bases)
    by_val = {}
    for S in bases:
        v = round(marg[tuple(S)], 4)
        w, c = by_val.get(v, (0.0, 0))
        by_val[v] = (w + shapley_weight(len(S)), c + 1)
    for v in sorted(by_val):
        w, c = by_val[v]
        print(f"SHAPBYVAL1485 {y} marg={v:+.4f} n_bases={c} "
              f"total_shapley_weight={w:.6f} contribution={w * v:+.6f} "
              f"marg_over_full={v / full:.4f}")
    # pivotal base sizes and their Shapley weights
    size_ct = Counter(len(S) for S in piv_bases)
    print(f"PIVSIZE1485 {y} pivotal_base_sizes={dict(sorted(size_ct.items()))} "
          f"weights_per_size=" + ",".join(
              f"k{k}:{shapley_weight(k):.6f}" for k in sorted(size_ct)))

    # threshold game: v(S)=1 if reaching else 0; its Shapley counts a
    # crossing as one full unit. Pivotal share = count / total incidences
    # (normalized Banzhaf-style equal count), a different denominator.
    thr_shap = sum(shapley_weight(len(S)) for S in piv_bases)
    piv_share = piv_all[y] / tot_piv
    shap_share = shap / full
    print(f"SHARES1485 {y} pivotal={piv_all[y]}/{tot_piv} pivotal_share={piv_share:.4f} "
          f"shapley={shap:+.6f} shapley_share={shap_share:.4f} "
          f"diff_piv_minus_shap_share={piv_share - shap_share:.4f}")
    print(f"BRIDGE1485 {y} threshold_game_shapley={thr_shap:.4f} "
          f"equal_count_minus_threshold={piv_share - thr_shap:+.4f} "
          f"threshold_minus_offset_shapley_share={thr_shap - shap_share:+.4f} "
          f"sum_of_two_parts={piv_share - shap_share:.4f} "
          f"avg_marg_over_full_on_pivotal_weighted={shap_share / thr_shap:.4f} "
          f"shapley_from_pivotal={shap_piv:+.6f} shapley_from_nonpivotal={shap_non:+.6f} "
          f"check_piv_plus_non_minus_shap={shap_piv + shap_non - shap:+.6f}")
    results[y] = dict(shap=shap, piv=piv_all[y], marg=marg, bases=bases,
                      thr=thr_shap, piv_share=piv_share, shap_share=shap_share)

# ---- 3. Symmetry 2022 vs 2024 ----
r22, r24 = results[2022], results[2024]
# marginal multiset equality, and elementwise equality under the
# label-swap correspondence (base for 2022 <-> base for 2024 with
# 2022/2024 swapped in membership)
def swap_base(S):
    return sorted(2024 if z == 2022 else 2022 if z == 2024 else z for z in S)

elem_equal = all(abs(r22["marg"][tuple(S)] - r24["marg"][tuple(swap_base(S))]) < 1e-12
                 for S in r22["bases"])
print(f"SYMM1485 B_diff={B[2024] - B[2022]:+.4f} "
      f"pivotal2022={r22['piv']} pivotal2024={r24['piv']} "
      f"shapley2022={r22['shap']:+.6f} shapley2024={r24['shap']:+.6f} "
      f"shapley_diff={0.0 if abs(r24['shap'] - r22['shap']) < 1e-12 else r24['shap'] - r22['shap']:+.6f} "
      f"marg_multiset_equal={int(Counter(round(m, 10) for m in r22['marg'].values()) == Counter(round(m, 10) for m in r24['marg'].values()))} "
      f"marg_elementwise_equal_under_swap={int(elem_equal)} "
      f"net_minset2022={sums([2022, 2026])[0] + sums([2022, 2026])[1]:+.4f} "
      f"net_minset2024={sums([2024, 2026])[0] + sums([2024, 2026])[1]:+.4f} "
      f"offset_minset2022={off([2022, 2026]):.4f} offset_minset2024={off([2024, 2026]):.4f}")

# contrast: 2026 (necessary year) on the same three scales
bases26 = [list(S) for r in range(6)
           for S in itertools.combinations([z for z in years if z != 2026], r)]
shap26 = sum(shapley_weight(len(S)) * (off(S + [2026]) - off(S)) for S in bases26)
thr26 = sum(shapley_weight(len(S)) for S in bases26
            if not reaching(S) and reaching(S + [2026]))
print(f"CONTRAST1485 2026 pivotal={piv_all[2026]}/{tot_piv} "
      f"pivotal_share={piv_all[2026] / tot_piv:.4f} "
      f"threshold_game_shapley={thr26:.4f} shapley={shap26:+.6f} "
      f"shapley_share={shap26 / full:.4f} "
      f"diff_piv_minus_shap_share={piv_all[2026] / tot_piv - shap26 / full:+.4f}")

print("TRIALS1485 subsets_enumerated=64 bases_per_substitute=32 base8=8 "
      "cells=2x2x2 marginal_distributions=2 shapley_conventions=2(offset+threshold_bridge) "
      "pivotal_count=6 symmetry_checks=1 new_strategy_parameters=0 no_filter")
print("NOTE1485 Descriptive only: 2022 and 2024 are exact OR-substitutes on every "
      "2026-containing base without the other (first addition takes the whole gap, "
      "second adds 0); pivotal share counts crossings equally over 40 incidences "
      "while offset-Shapley averages the actual marginal offset (only the remaining "
      "gap on pivotal bases, 0 elsewhere), so the two shares measure different "
      "games and their difference is not an inconsistency. B diff 0.0004 is "
      "truncated by the 2|A| cap in every context. Inputs 4dp from 1480/1470; "
      "no filter, no pass.")
