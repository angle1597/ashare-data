#!/usr/bin/env python3
"""1500 W4 narrow-band lt020: composition of the 4 bases holding 2026
without 2022/2024 (the 2021 negative-marginal bases), and how adding
2022 and/or 2024 zeroes the 2021 marginal.

Offline, self-contained. Constants inherited verbatim (4dp) from 1495
(1495_task/report.md / run.py / output.txt, which inherit from 1490):
A = {2021:0, 2022:0, 2023:0, 2024:0, 2025:0, 2026:-0.1415}
B = {2021:-0.027, 2022:0.1467, 2023:0, 2024:0.1471, 2025:0, 2026:0.0887}
offset(S) = |A_S| + |B_S| - |A_S + B_S|.
Descriptive only, no filter, no pass.
"""
import itertools
import math

years = [2021, 2022, 2023, 2024, 2025, 2026]
A = dict(zip(years, [0, 0, 0, 0, 0, -0.1415]))              # source 1495, 4dp
B = dict(zip(years, [-0.0270, 0.1467, 0, 0.1471, 0, 0.0887]))  # source 1495, 4dp


def agg(S):
    return sum(A[y] for y in S), sum(B[y] for y in S)


def off(S):
    a, b = agg(S)
    return abs(a) + abs(b) - abs(a + b)


def shapley_weight(k):
    return math.factorial(k) * math.factorial(5 - k) / math.factorial(6)


print(f"INPUT1500 A={A} B={B} source=1495_task/report.md/run.py/output.txt_4dp "
      f"offset_def=abs(A_S)+abs(B_S)-abs(A_S+B_S) cap_2absA2026={2 * abs(A[2026]):.4f}")

# --- the 4 bases: subsets of {2023,2025,2026} holding 2026, no 2022/2024 ---
bases = []
for r in range(6):
    for S in itertools.combinations([y for y in years if y != 2021], r):
        S = list(S)
        if 2026 in S and 2022 not in S and 2024 not in S:
            bases.append(S)
assert bases == [[2026], [2023, 2026], [2025, 2026], [2023, 2025, 2026]], bases
print(f"BASES1500 n_bases={len(bases)} bases={bases} "
      f"rule=holds2026_excludes2022_2024_free2023_2025")

variants = [("base", []), ("plus2022", [2022]), ("plus2024", [2024]),
            ("plus2022_2024", [2022, 2024])]

for S in bases:
    a, b = agg(S)
    m2021 = off(S + [2021]) - off(S)
    w = shapley_weight(len(S))
    print(f"BASE1500 base={S} base_size={len(S)} "
          f"members=" + ",".join(f"{y}(A={A[y]:+.4f},B={B[y]:+.4f})" for y in S)
          + f" A_S={a:+.4f} B_S={b:+.4f} AplusB={a + b:+.4f} offset={off(S):.4f} "
            f"offset_with2021={off(S + [2021]):.4f} marginal2021={m2021:+.4f} "
            f"shapley_weight={w:.6f} contribution={w * m2021:+.6f} "
            f"B_minus_absA={b - abs(a):+.4f}")
    for name, add in variants[1:]:
        T = sorted(S + add)
        a2, b2 = agg(T)
        m = off(T + [2021]) - off(T)
        a3, b3 = agg(T + [2021])
        print(f"ADD1500 base={S} variant={name} set={T} "
              f"A_S={a2:+.4f} B_S={b2:+.4f} AplusB={a2 + b2:+.4f} offset={off(T):.4f} "
              f"B_minus_absA={b2 - abs(a2):+.4f} "
              f"with2021_B_S={b3:+.4f} with2021_B_minus_absA={b3 - abs(a3):+.4f} "
              f"offset_with2021={off(T + [2021]):.4f} marginal2021={(m if abs(m)>1e-12 else 0.0):+.4f} "
              f"marginal_change_vs_base={m - m2021:+.4f}")

# --- aggregate identity across the 4 bases (all share same A_S/B_S) ---
a0, b0 = agg([2026])
print(f"IDENT1500 all4_same_aggregate={int(all(agg(S) == (a0, b0) for S in bases))} "
      f"A_S={a0:+.4f} B_S={b0:+.4f} offset={off([2026]):.4f} "
      f"two_times_B_S={2 * b0:.4f} two_times_absA={2 * abs(a0):.4f} "
      f"offset_eq_2min_absA_B={int(abs(off([2026]) - 2 * min(abs(a0), b0)) < 1e-12)} "
      f"marginal2021={off([2021, 2026]) - off([2026]):+.4f} "
      f"minus_2x_absB2021={-2 * abs(B[2021]):+.4f} "
      f"weight_sum={sum(shapley_weight(len(S)) for S in bases):.6f} "
      f"contribution_sum={sum(shapley_weight(len(S)) * (off(S + [2021]) - off(S)) for S in bases):+.6f}")

# --- saturation arithmetic per variant (representative base [2026]) ---
for name, add in variants:
    T = sorted([2026] + add)
    a, b = agg(T)
    _, b1 = agg(T + [2021])
    print(f"SAT1500 variant={name} set={T} B_S={b:+.4f} absA={abs(a):.4f} "
          f"slack_B_minus_absA={b - abs(a):+.4f} saturated={int(b >= abs(a))} "
          f"offset={off(T):.4f} offset_eq_cap={int(abs(off(T) - 2 * abs(a)) < 1e-12)} "
          f"after2021_B_S={b1:+.4f} after2021_slack={b1 - abs(a):+.4f} "
          f"after2021_still_saturated={int(b1 >= abs(a))} "
          f"offset_with2021={off(T + [2021]):.4f} "
          f"marginal2021={((off(T + [2021]) - off(T)) if abs(off(T + [2021]) - off(T))>1e-12 else 0.0):+.4f}")

# --- checks ---
all_marg_zero_after = all(
    abs(off(sorted(S + add) + [2021]) - off(sorted(S + add))) < 1e-12
    for S in bases for _, add in variants[1:])
all_marg_neg_base = all(abs((off(S + [2021]) - off(S)) + 0.054) < 1e-12
                        for S in bases)
print(f"CHECK1500 n_bases=4 all_base_marginal2021_minus0.0540={int(all_marg_neg_base)} "
      f"all_12_added_variants_marginal2021_zero={int(all_marg_zero_after)} "
      f"all_added_offsets_at_cap0.2830="
      f"{int(all(abs(off(sorted(S + add)) - 0.283) < 1e-12 for S in bases for _, add in variants[1:]))}")
print("TRIALS1500 bases=4 variants_per_base=4(base+2022+2024+both) "
      "sets=16 offset_evals_with_without2021=32 marginals2021=16 "
      "new_strategy_parameters=0 no_filter")
print("NOTE1500 Descriptive only: the 4 bases differ only by zero-valued "
      "2023/2025 members, so all share A_S=-0.1415 B_S=+0.0887 offset=0.1774 "
      "and 2021 marginal -0.0540; adding 2022 (B+0.1467) or 2024 (B+0.1471) "
      "or both pushes B_S past |A_S|=0.1415, offset saturates at cap 0.2830, "
      "and subtracting 2021's 0.027 still leaves B_S above |A_S|, so the "
      "2021 marginal becomes exactly 0. Inputs 4dp from 1495; no filter, no pass.")
