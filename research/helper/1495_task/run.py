#!/usr/bin/env python3
"""1495 W4 narrow-band lt020: yearly three-scale bridge residuals,
sum-to-1 identity composition, and the 2021 offset-share -0.0159 source.

Offline, self-contained. Constants inherited verbatim (4dp) from 1490
(1490_report.md / 1490_run.py / 1490_output.txt):
A = {2021:0, 2022:0, 2023:0, 2024:0, 2025:0, 2026:-0.1415}
B = {2021:-0.027, 2022:0.1467, 2023:0, 2024:0.1471, 2025:0, 2026:0.0887}
offset(S) = |A_S| + |B_S| - |A_S + B_S|; full offset 0.2830 (1490);
reaching = offset(S) == offset(full) within tol 5e-05 (1490).
Three scales (1490 definitions): pivotal share (equal count / 40),
threshold-game Shapley (0/1 reaching game), offset-Shapley share
(offset-game Shapley / 0.2830). Descriptive only, no filter, no pass.
"""
import itertools
import math
from collections import Counter, defaultdict

years = [2021, 2022, 2023, 2024, 2025, 2026]
A = dict(zip(years, [0, 0, 0, 0, 0, -0.1415]))              # source 1490, 4dp
B = dict(zip(years, [-0.0270, 0.1467, 0, 0.1471, 0, 0.0887]))  # source 1490, 4dp
TOL = 5e-5  # source 1490


def off(S):
    a = sum(A[y] for y in S)
    b = sum(B[y] for y in S)
    return abs(a) + abs(b) - abs(a + b)


def shapley_weight(k):
    return math.factorial(k) * math.factorial(5 - k) / math.factorial(6)


full = off(years)


def reaching(S):
    return abs(off(S) - full) < TOL


def bases_of(y):
    return [list(S) for r in range(6)
            for S in itertools.combinations([z for z in years if z != y], r)]


print(f"INPUT1495 A={A} B={B} source=1490_report.md/1490_run.py/1490_output.txt_4dp tol={TOL}")
print(f"FULL1495 offset={full:.4f} cap_2absA={2 * abs(A[2026]):.4f} "
      f"n_subsets=64 n_reaching={sum(reaching(list(S)) for r in range(7) for S in itertools.combinations(years, r))}")

rows = {}
piv_all = {}
for y in years:
    piv_all[y] = sum(1 for S in bases_of(y)
                     if not reaching(S) and reaching(S + [y]))
tot_piv = sum(piv_all.values())
print(f"PIVTOT1495 total_pivotal_incidences={tot_piv} "
      + " ".join(f"{y}:{piv_all[y]}" for y in years))

for y in years:
    bases = bases_of(y)
    assert len(bases) == 32
    piv_share = piv_all[y] / tot_piv
    thr = sum(shapley_weight(len(S)) for S in bases
              if not reaching(S) and reaching(S + [y]))
    shap = sum(shapley_weight(len(S)) * (off(S + [y]) - off(S)) for S in bases)
    rows[y] = dict(piv=piv_all[y], piv_share=piv_share, thr=thr,
                   shap=shap, shap_share=shap / full)
    r = rows[y]
    print(f"YEAR1495 {y} pivotal={r['piv']}/{tot_piv} pivotal_share={piv_share:.4f} "
          f"threshold_shapley={thr:.4f} threshold_exact={thr:.6f} "
          f"offset_shapley={shap:+.6f} offset_share={r['shap_share']:.4f} "
          f"offset_share_exact={r['shap_share']:+.6f} "
          f"resid_piv_minus_threshold={piv_share - thr:+.4f} "
          f"resid_threshold_minus_offset={thr - r['shap_share']:+.4f} "
          f"resid_piv_minus_offset={piv_share - r['shap_share']:+.4f} "
          f"bridge_sum_check={(piv_share - thr) + (thr - r['shap_share']) - (piv_share - r['shap_share']):+.6f}")

# --- sum-to-1 identity composition per scale: yearly terms, pos/neg/gross ---
scales = [("pivotal_share", "piv_share"), ("threshold_shapley", "thr"),
          ("offset_share", "shap_share")]
for name, key in scales:
    terms = [rows[y][key] for y in years]
    pos = sum(t for t in terms if t > 0)
    neg = sum(t for t in terms if t < 0)
    gross = sum(abs(t) for t in terms)
    print(f"SUMID1495 {name} terms=" + "+".join(f"({t:+.4f})" for t in terms)
          + f" pos_sum={pos:+.4f} pos_exact={pos:+.6f} neg_sum={neg:+.4f} "
            f"neg_exact={neg:+.6f} gross_abs={gross:.4f} gross_exact={gross:.6f} "
            f"net={sum(terms):.4f} net_exact={sum(terms):.6f} "
            f"n_pos={sum(t > 0 for t in terms)} n_neg={sum(t < 0 for t in terms)} "
            f"n_zero={sum(t == 0 for t in terms)}")
# offset-Shapley raw-value identity (sums to full offset, not to 1)
raw = [rows[y]["shap"] for y in years]
print(f"SUMID1495 offset_shapley_raw terms=" + "+".join(f"({t:+.6f})" for t in raw)
      + f" pos_sum={sum(t for t in raw if t > 0):+.6f} "
        f"neg_sum={sum(t for t in raw if t < 0):+.6f} "
        f"gross_abs={sum(abs(t) for t in raw):.6f} net={sum(raw):+.6f} "
        f"offset_full={full:.4f}")

# --- bridge-difference yearly residuals: pos/neg cancellation to 0 ---
bridges = [("piv_minus_threshold", lambda r: r["piv_share"] - r["thr"]),
           ("threshold_minus_offset", lambda r: r["thr"] - r["shap_share"]),
           ("piv_minus_offset", lambda r: r["piv_share"] - r["shap_share"])]
for name, f in bridges:
    terms = [f(rows[y]) for y in years]
    print(f"BRIDGEID1495 {name} terms=" + "+".join(f"({t:+.4f})" for t in terms)
          + f" pos_sum={sum(t for t in terms if t > 0):+.4f} "
            f"pos_exact={sum(t for t in terms if t > 0):+.6f} "
            f"neg_sum={sum(t for t in terms if t < 0):+.4f} "
            f"neg_exact={sum(t for t in terms if t < 0):+.6f} "
            f"gross_abs={sum(abs(t) for t in terms):.4f} net={sum(terms):+.6f}")

# --- 2021 marginal-offset distribution over its 32 bases ---
y = 2021
marg = []
for S in bases_of(y):
    m = off(S + [y]) - off(S)
    marg.append((S, m))
dist = Counter(round(m, 6) for _, m in marg)
print(f"MARG2021 n_bases=32 A2021={A[2021]} B2021={B[2021]} "
      f"distribution=" + " ".join(f"{v:+.4f}x{c}" for v, c in sorted(dist.items()))
      + f" n_negative={sum(m < -1e-12 for _, m in marg)} "
        f"n_zero={sum(abs(m) < 1e-12 for _, m in marg)} "
        f"n_positive={sum(m > 1e-12 for _, m in marg)} "
        f"min={min(m for _, m in marg):+.4f} max={max(m for _, m in marg):+.4f}")
# grouped by (2026 in base?, count of {2022,2024} in base)
groups = defaultdict(list)
for S, m in marg:
    groups[(2026 in S, sum(z in S for z in (2022, 2024)))].append(m)
for key in sorted(groups):
    vals = groups[key]
    print(f"MARG2021GROUP has2026={int(key[0])} n_of_2022_2024={key[1]} "
          f"n_bases={len(vals)} marginal_values="
          + ",".join(f"{(v if v != 0 else 0.0):+.4f}"
                     for v in sorted(set(round(v, 6) for v in vals))))
# nonzero bases explicitly, with Shapley weight and contribution
tot_w = 0.0
for S, m in marg:
    if abs(m) > 1e-12:
        w = shapley_weight(len(S))
        tot_w += w
        print(f"MARG2021NONZERO base={S} base_size={len(S)} "
              f"offset_base={off(S):.4f} offset_with2021={off(S + [y]):.4f} "
              f"marginal={m:+.4f} shapley_weight={w:.6f} "
              f"contribution={w * m:+.6f}")
print(f"MARG2021SHAPLEY nonzero_weight_sum={tot_w:.6f} "
      f"marginal_x_weight_sum={tot_w * (-0.054):+.6f} "
      f"offset_shapley_2021={rows[2021]['shap']:+.6f} "
      f"offset_share_2021={rows[2021]['shap_share']:.4f} "
      f"offset_share_exact={rows[2021]['shap_share']:+.6f} "
      f"check_minus0.0045={int(abs(rows[2021]['shap'] + 0.0045) < 1e-9)} "
      f"check_share_minus0.0159={int(abs(rows[2021]['shap_share'] + 0.0159) < 5e-5)}")
# by base size: count, nonzero count, weight sum of nonzero, contribution
for k in range(6):
    sub = [(S, m) for S, m in marg if len(S) == k]
    nz = [(S, m) for S, m in sub if abs(m) > 1e-12]
    print(f"MARG2021SIZE base_size={k} n_bases={len(sub)} n_nonzero={len(nz)} "
          f"shapley_weight_each={shapley_weight(k):.6f} "
          f"nonzero_weight_sum={sum(shapley_weight(k) for _ in nz):.6f} "
          f"contribution={sum(shapley_weight(k) * m for _, m in nz):+.6f}")
# reaching transitions when adding 2021 (why pivot/threshold are 0)
trans = Counter((reaching(S), reaching(S + [y])) for S, _ in marg)
print(f"TRANS2021 base_notreach_to_reach={trans[(False, True)]} "
      f"base_notreach_to_notreach={trans[(False, False)]} "
      f"base_reach_to_reach={trans[(True, True)]} "
      f"base_reach_to_notreach={trans[(True, False)]} "
      f"pivotal_2021={piv_all[2021]} threshold_2021={rows[2021]['thr']:.4f}")

# --- 2023 / 2025 all-zero contrast ---
for y in (2023, 2025):
    ms = [off(S + [y]) - off(S) for S in bases_of(y)]
    trans = Counter((reaching(S), reaching(S + [y])) for S in bases_of(y))
    print(f"ZEROYEAR1495 {y} A={A[y]} B={B[y]} n_bases=32 "
          f"marginal_min={min(ms):+.4f} marginal_max={max(ms):+.4f} "
          f"n_nonzero_marginal={sum(abs(m) > 1e-12 for m in ms)} "
          f"pivotal={piv_all[y]} pivotal_share={rows[y]['piv_share']:.4f} "
          f"threshold={rows[y]['thr']:.4f} offset_shapley={rows[y]['shap']:+.6f} "
          f"offset_share={rows[y]['shap_share']:.4f} "
          f"base_notreach_to_reach={trans[(False, True)]} "
          f"base_reach_to_notreach={trans[(True, False)]}")

print(f"CHECK1495 sums_all_1={int(all(abs(sum(rows[y][k] for y in years) - 1) < 1e-9 for _, k in scales))} "
      f"offset_share_2021={rows[2021]['shap_share']:.4f} target=-0.0159 "
      f"match={int(abs(rows[2021]['shap_share'] + 0.0159) < 5e-5)} "
      f"pivotal_2021={piv_all[2021]} threshold_2021={rows[2021]['thr']:.4f} "
      f"zero_years_2023_2025_all_scales_zero="
      f"{int(all(rows[y][k] == 0 for y in (2023, 2025) for _, k in scales))}")
print("TRIALS1495 subsets_enumerated=64 bases_per_year=32 years=6 scales=3 "
      "bridge_residuals=3x6 sum_identities=3+1raw bridge_identities=3 "
      "marginal_bases_2021=32 marginal_bases_zero_years=2x32 "
      "new_strategy_parameters=0 no_filter")
print("NOTE1495 Descriptive only: 2021 never raises offset (marginal 0 on "
      "28 bases, -0.0540 on the 4 bases holding 2026 without 2022/2024), "
      "so it is never pivotal and its threshold Shapley is 0, yet its "
      "offset-Shapley is -0.004500 (share -0.0159); 2023/2025 are exact "
      "dummies (A=B=0, all marginals 0, all three scales 0). Inputs 4dp "
      "from 1490; no filter, no pass.")
