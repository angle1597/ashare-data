#!/usr/bin/env python3
"""1490 W4 narrow-band lt020: threshold-game Shapley vs offset-Shapley bridge.

Offline, self-contained. Inputs inherited verbatim (4dp) from 1485
(/tmp/helper1490/1485_output.txt, 1485_run.py; source 1480/1475/1470):
A = rp60<0.10 bin yearly net50_sum, B = [0.10,0.20) bin yearly net50_sum.
offset(S) = |A_S| + |B_S| - |A_S + B_S| for a year subset S.
Reaching = offset(S) == offset(full) within tol 5e-5 (same as 1485).

Three scales per year (all descriptive, no filter, no pass):
1. pivotal_share = pivotal incidences / total pivotal incidences
   (equal count; pivotal = base not reaching, base+year reaching).
2. threshold_game_shapley = Shapley of 0/1 game v(S)=1 if reaching else 0
   (crossing counted as one full unit, Shapley-weighted by base size).
3. offset_shapley_share = Shapley of offset game / offset(full)
   (actual marginal offset, Shapley-weighted).
Bridge differences: pivotal-threshold, threshold-offset, pivotal-offset.
"""
import itertools
import math

years = [2021, 2022, 2023, 2024, 2025, 2026]
A = dict(zip(years, [0, 0, 0, 0, 0, -0.1415]))            # 1485, 4dp
B = dict(zip(years, [-0.0270, 0.1467, 0, 0.1471, 0, 0.0887]))  # 1485, 4dp
TOL = 5e-5  # same as 1485


def sums(S):
    return sum(A[y] for y in S), sum(B[y] for y in S)


def off(S):
    a, b = sums(S)
    return abs(a) + abs(b) - abs(a + b)


def shapley_weight(k):
    """Shapley weight for a base of size k in a 6-player game."""
    return math.factorial(k) * math.factorial(5 - k) / math.factorial(6)


full = off(years)


def reaching(S):
    return abs(off(S) - full) < TOL


all_subsets = [list(S) for r in range(7) for S in itertools.combinations(years, r)]
n_reaching = sum(reaching(S) for S in all_subsets)

print(f"INPUT1490 A={A} B={B} source=1485_output.txt/1485_run.py_4dp tol={TOL}")
print(f"FULL1490 offset={full:.4f} cap_2absA={2 * abs(A[2026]):.4f} "
      f"n_subsets={len(all_subsets)} n_reaching={n_reaching} "
      f"offset_empty={off([]):.4f} reaching_full={int(reaching(years))} "
      f"reaching_empty={int(reaching([]))}")

rows = {}
# pivotal counts first (denominator of pivotal share)
piv_all = {}
for y in years:
    piv_all[y] = sum(
        1 for r in range(6)
        for S in itertools.combinations([z for z in years if z != y], r)
        if not reaching(list(S)) and reaching(list(S) + [y]))
tot_piv = sum(piv_all.values())
print(f"PIVTOT1490 total_pivotal_incidences={tot_piv} "
      + " ".join(f"{y}:{piv_all[y]}" for y in years))

for y in years:
    bases = [list(S) for r in range(6)
             for S in itertools.combinations([z for z in years if z != y], r)]
    assert len(bases) == 32
    piv_bases = [S for S in bases if not reaching(S) and reaching(S + [y])]
    assert len(piv_bases) == piv_all[y]
    piv_share = piv_all[y] / tot_piv
    thr = sum(shapley_weight(len(S)) for S in piv_bases)
    shap = sum(shapley_weight(len(S)) * (off(S + [y]) - off(S)) for S in bases)
    shap_share = shap / full
    rows[y] = dict(piv=piv_all[y], piv_share=piv_share, thr=thr,
                   shap=shap, shap_share=shap_share)
    print(f"YEAR1490 {y} pivotal={piv_all[y]}/{tot_piv} pivotal_share={piv_share:.4f} "
          f"threshold_game_shapley={thr:.4f} threshold_exact={thr:.6f} "
          f"offset_shapley={shap:+.6f} offset_shapley_share={shap_share:.4f} "
          f"bridge_piv_minus_threshold={piv_share - thr:+.4f} "
          f"bridge_threshold_minus_offset={thr - shap_share:+.4f} "
          f"bridge_piv_minus_offset={piv_share - shap_share:+.4f} "
          f"bridge_sum_check={(piv_share - thr) + (thr - shap_share) - (piv_share - shap_share):+.6f}")

sum_piv = sum(r["piv_share"] for r in rows.values())
sum_thr = sum(r["thr"] for r in rows.values())
sum_shap = sum(r["shap"] for r in rows.values())
sum_shap_share = sum(r["shap_share"] for r in rows.values())
print(f"SUM1490 pivotal_share_sum={sum_piv:.4f} exact={sum_piv:.6f} "
      f"threshold_shapley_sum={sum_thr:.4f} exact={sum_thr:.6f} "
      f"offset_shapley_sum={sum_shap:+.6f} offset_full={full:.4f} "
      f"offset_shapley_share_sum={sum_shap_share:.4f} exact={sum_shap_share:.6f}")
print(f"BRIDGESUM1490 piv_minus_threshold_sum={sum(r['piv_share'] - r['thr'] for r in rows.values()):+.6f} "
      f"threshold_minus_offset_sum={sum(r['thr'] - r['shap_share'] for r in rows.values()):+.6f} "
      f"piv_minus_offset_sum={sum(r['piv_share'] - r['shap_share'] for r in rows.values()):+.6f}")

# target checks inherited from 1485
print(f"CHECK1490 threshold_2022={rows[2022]['thr']:.4f} target=0.1667 "
      f"match={int(abs(rows[2022]['thr'] - 0.1667) < 5e-5)} "
      f"threshold_2024={rows[2024]['thr']:.4f} target=0.1667 "
      f"match={int(abs(rows[2024]['thr'] - 0.1667) < 5e-5)} "
      f"piv_minus_offset_2026={rows[2026]['piv_share'] - rows[2026]['shap_share']:+.4f} "
      f"target=-0.2597 "
      f"match={int(abs((rows[2026]['piv_share'] - rows[2026]['shap_share']) + 0.2597) < 5e-5)} "
      f"sums_all_1={int(abs(sum_piv - 1) < 1e-9 and abs(sum_thr - 1) < 1e-9 and abs(sum_shap_share - 1) < 1e-9)}")

# 0.1667 intermediate-scale composition: which years carry threshold mass,
# and how the two bridge parts split for the three nonzero-threshold years
for y in years:
    r = rows[y]
    print(f"COMPOSE1490 {y} threshold_share_of_total={r['thr'] / sum_thr:.4f} "
          f"piv_minus_threshold={r['piv_share'] - r['thr']:+.4f} "
          f"threshold_minus_offset={r['thr'] - r['shap_share']:+.4f} "
          f"piv_minus_offset={r['piv_share'] - r['shap_share']:+.4f}")

print("TRIALS1490 subsets_enumerated=64 bases_per_year=32 years=6 "
      "scales=3(pivotal_share+threshold_shapley+offset_shapley_share) "
      "bridge_differences=3x6 sum_checks=3 target_checks=3 "
      "new_strategy_parameters=0 no_filter")
print("NOTE1490 Descriptive only: threshold-game Shapley is the intermediate "
      "scale between equal-count pivotal share and offset-Shapley share; "
      "2022/2024 sit at 0.1667 on it while 2026 pivotal-minus-offset is "
      "-0.2597 (reverse sign), i.e. the three scales order the same years "
      "differently because they count crossings equally, crossings "
      "Shapley-weighted as full units, and actual marginal offset "
      "respectively. Inputs 4dp from 1485; no filter, no pass.")
