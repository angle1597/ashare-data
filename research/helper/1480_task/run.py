#!/usr/bin/env python3
"""1480 minimal year subsets reaching full-period lt020 offset.

Offline, self-contained. Constants copied verbatim (4dp) from
1475_task/run.py, which copied them from 1470 output.txt OFF rows:
A = rp60<0.10 bin yearly net50_sum, B = [0.10,0.20) bin yearly net50_sum.
offset(S) = |A_S| + |B_S| - |A_S + B_S| for a year subset S.
No new parameters, no filter; descriptive registry only.
"""
import itertools
import math
from collections import Counter

years = [2021, 2022, 2023, 2024, 2025, 2026]
A = dict(zip(years, [0, 0, 0, 0, 0, -0.1415]))          # 1475/1470, 4dp
B = dict(zip(years, [-0.0270, 0.1467, 0, 0.1471, 0, 0.0887]))  # 1475/1470, 4dp
TOL = 5e-5  # same tolerance as 1475


def sums(S):
    return sum(A[y] for y in S), sum(B[y] for y in S)


def off(S):
    a, b = sums(S)
    return abs(a) + abs(b) - abs(a + b)


all_subsets = [list(S) for r in range(7) for S in itertools.combinations(years, r)]
full = off(years)
reaching = [S for S in all_subsets if abs(off(S) - full) < TOL]
non_reaching = [S for S in all_subsets if S not in reaching]
# inclusion-minimal: reaching, and no proper subset reaches
minimal = [S for S in reaching
            if not any(set(T) < set(S) for T in reaching)]
min_card = min(len(S) for S in reaching)
min_card_sets = [S for S in reaching if len(S) == min_card]

print(f"INPUT1480 A={A} B={B} source=1475run.py/1470output.txt_4dp tol={TOL}")
print(f"FULL1480 offset={full:.4f} sum_yearly={sum(off([y]) for y in years):.4f} "
      f"D={full - sum(off([y]) for y in years):+.4f} n_subsets={len(all_subsets)} "
      f"n_reaching={len(reaching)} n_non_reaching={len(non_reaching)}")
by_size = Counter(len(S) for S in reaching)
tot_by_size = Counter(len(S) for S in all_subsets)
print("BYSIZE1480 " + " ".join(
    f"size{r}:{by_size.get(r, 0)}/{tot_by_size[r]}" for r in range(7)))
print(f"REACH1480 subsets={reaching}")
print(f"MINCARD1480 min_cardinality={min_card} n={len(min_card_sets)} subsets={min_card_sets}")
print(f"MINIMAL1480 n_inclusion_minimal={len(minimal)} subsets={minimal} "
      f"same_as_min_cardinality={int(minimal == min_card_sets)}")
for S in minimal:
    a, b = sums(S)
    proper = [list(T) for r in range(len(S)) for T in itertools.combinations(S, r)]
    print(f"MINSET1480 {S} A={a:+.4f} B={b:+.4f} net={a + b:+.4f} offset={off(S):.4f} "
          f"B_minus_absA={b - abs(a):+.4f} "
          f"proper_subset_offsets={[round(off(T), 4) for T in proper]} "
          f"any_proper_reaches={int(any(abs(off(T) - full) < TOL for T in proper))}")
# analytic condition check: 2026 in S and B_S >= |A_S| (=0.1415)
cond = [S for S in all_subsets if 2026 in S and sums(S)[1] >= abs(sums(S)[0]) - TOL]
print(f"COND1480 reaching_iff_2026_and_BgeAbsA n_cond={len(cond)} "
      f"matches_reaching={int(cond == reaching)} "
      f"required_other_B_ge={abs(A[2026]) - B[2026]:.4f} "
      f"B2022_excess={B[2022] - (abs(A[2026]) - B[2026]):+.4f} "
      f"B2024_excess={B[2024] - (abs(A[2026]) - B[2026]):+.4f} "
      f"B2021={B[2021]:+.4f} zero_years={[y for y in years if A[y] == 0 and B[y] == 0]}")
necessary = sorted(set.intersection(*[set(S) for S in reaching])) if reaching else []
union = sorted(set.union(*[set(S) for S in reaching])) if reaching else []
print(f"NECESSARY1480 intersection_all_reaching={necessary} union_all_reaching={union} "
      f"intersection_minimal={sorted(set.intersection(*[set(S) for S in minimal]))}")
for y in years:
    in_min = sum(y in S for S in minimal)
    in_reach = sum(y in S for S in reaching)
    print(f"MEMBER1480 {y} in_minimal={in_min}/{len(minimal)} "
          f"share_minimal={in_min / len(minimal):.4f} in_reaching={in_reach}/{len(reaching)} "
          f"share_reaching={in_reach / len(reaching):.4f}")
max_non = max(off(S) for S in non_reaching)
near = [S for S in non_reaching if abs(off(S) - max_non) < TOL]
print(f"NEARMISS1480 max_non_reaching_offset={max_non:.4f} gap_to_full={full - max_non:.4f} "
      f"n_subsets_at_max={len(near)} subsets={near}")
# Shapley + LOO recomputed on same constants (contrast, cf. 1475)
shap = {}
for y in years:
    s = 0.0
    for r in range(6):
        for S in itertools.combinations([z for z in years if z != y], r):
            s += (math.factorial(len(S)) * math.factorial(5 - len(S)) / math.factorial(6)
                  * (off(list(S) + [y]) - off(list(S))))
    shap[y] = s
    loo = off([z for z in years if z != y])
    print(f"YEAR1480 {y} shapley={s:+.4f} share={s / full:+.4f} loo_offset={loo:.4f} "
          f"loo_delta={loo - full:+.4f} loo_invariant={int(abs(loo - full) < TOL)}")
print(f"SHAPSUM1480 sum={sum(shap.values()):.4f} check={sum(shap.values()) - full:+.6f}")
# pivotal count in the reaching (threshold) game: S not containing y,
# S non-reaching but S+{y} reaching. Descriptive enumeration count only.
piv = {}
for y in years:
    c = 0
    for r in range(6):
        for S in itertools.combinations([z for z in years if z != y], r):
            if abs(off(list(S)) - full) >= TOL and abs(off(list(S) + [y]) - full) < TOL:
                c += 1
    piv[y] = c
tot_piv = sum(piv.values())
for y in years:
    print(f"PIVOTAL1480 {y} pivotal_subsets={piv[y]}/32 share_of_pivotal={piv[y] / tot_piv:.4f}")
print(f"PIVTOT1480 total_pivotal_incidences={tot_piv}")
print("TRIALS1480 subsets_enumerated=64 reaching_test=1 minimality_test=1 "
      "shapley_convention=1 loo=6 pivotal_count=6 new_strategy_parameters=0 no_filter")
print("NOTE1480 Descriptive only: minimal subsets are {2022,2026} and {2024,2026} "
      "(OR-substitutes); only 2026 is necessary (intersection of all reaching sets, "
      "agrees with LOO); 2021/2023/2025 appear in reaching supersets as padding/drag "
      "but in no minimal set; Shapley splits the redundant OR credit, so a small "
      "Shapley share does not mean a year is dispensable in every minimal set. "
      "Inputs 4dp from 1470 via 1475; no filter, no pass.")
