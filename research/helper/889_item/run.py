#!/usr/bin/env python3
"""889: 882 yearly 2026-incomplete-year sensitivity for 363/438.

Mechanical computation ONLY from 882 yearly/segment/full numbers transcribed
below (source: research/helper/882_item/output.txt, fetched via PAT API
2026-12-12). No parameters changed, no engine rerun, no new trials.

Caveat printed throughout: 882 yearly cells are independent-start runs and
medians are not multiplicative, so product-of-yearly-medians is a descriptive
proxy only. The true ex-2026 standalone segment/full medians (2024-25,
2021-25) CANNOT be derived from yearly medians; they would need an engine
rerun with end=2025-12-31 (same params) and are marked unverified here.
Paper only.
"""
import math
import statistics as st

YEARS = [2021, 2022, 2023, 2024, 2025, 2026]  # 2026 incomplete (see below)
COSTS = ["0.25%", "0.5%", "1%"]

# --- 363: yearly standalone medians by cost, from 882 output.txt YEAR lines ---
Y363 = {  # year: (med025, med05, med1, mdd05, ntr_med, gate_open, win_days, cand)
    2021: (1.021, 0.991, 0.934, -0.162, 95, 168, 242, 515),
    2022: (1.115, 1.072, 0.991, -0.147, 125, 139, 241, 1046),
    2023: (1.115, 1.080, 1.012, -0.100, 106, 113, 241, 718),
    2024: (1.276, 1.239, 1.168, -0.207, 99, 118, 241, 1562),
    2025: (1.713, 1.639, 1.499, -0.108, 147, 178, 242, 1145),
    2026: (1.017, 0.989, 0.936, -0.147, 90, 98, 218, 659),  # to 2026-11-30
}
FULL363 = (3.119, 2.535, 1.676)          # standalone full medians by cost
SEG363 = {"2021-23": (1.303, 1.175, 0.956), "2024-26": (2.494, 2.247, 1.821)}
CAND363_FULL, NTR363_FULL = 5654, 675

# --- 438: three arms, yearly standalone medians by cost + signals + events ---
# arm: {year: (med025, med05, med1, signals, ntr_med, share_gt1_05, ev_n, ev_mean)}
Y438 = {
    "A95": {2021: (1.4047, 1.3394, 1.2173, 27, 21, 1.000, 27, 0.0231),
            2022: (1.4077, 1.3060, 1.1238, 64, 32, 1.000, 64, 0.0202),
            2023: (1.3748, 1.3429, 1.2812, 12, 11, 1.000, 12, 0.0369),
            2024: (1.1351, 1.0704, 0.9513, 33, 25, 1.000, 33, 0.0099),
            2025: (1.3967, 1.3436, 1.2431, 26, 17, 1.000, 26, 0.0133),
            2026: (1.0214, 0.9238, 0.7552, 85, 44, 0.321, 85, 0.0009)},
    "A99": {2021: (1.3639, 1.3035, 1.1903, 25, 20, 1.000, 25, 0.0237),
            2022: (1.3385, 1.2452, 1.0771, 56, 31, 1.000, 56, 0.0215),
            2023: (1.3196, 1.2908, 1.2350, 11, 10, 1.000, 11, 0.0336),
            2024: (1.0111, 0.9579, 0.8592, 30, 23, 0.493, 30, 0.0085),
            2025: (1.0788, 1.0341, 0.9499, 27, 18, 0.880, 27, 0.0049),
            2026: (1.1621, 1.0537, 0.8654, 80, 43, 0.619, 80, 0.0039)},
    "EXACT": {2021: (1.2118, 1.1654, 1.0775, 23, 17, 1.000, 23, 0.0234),
              2022: (1.3242, 1.2337, 1.0703, 53, 30, 0.999, 53, 0.0221),
              2023: (1.4412, 1.4097, 1.3485, 10, 10, 1.000, 10, 0.0418),
              2024: (1.0869, 1.0297, 0.9238, 29, 23, 0.827, 29, 0.0119),
              2025: (1.1796, 1.1341, 1.0481, 25, 17, 1.000, 25, 0.0073),
              2026: (1.1621, 1.0537, 0.8654, 80, 43, 0.619, 80, 0.0039)},
}  # 2026 entry <= 2026-11-27, incomplete
FULL438 = {"A95": (5.1612, 3.6591, 1.8323), "A99": (3.6044, 2.5790, 1.3182),
           "EXACT": (3.8403, 2.7787, 1.4513)}
SEG438 = {"A95": {"2021-23": (3.0221, 2.6111, 1.9472), "2024-26": (1.7146, 1.4070, 0.9450)},
          "A99": {"2021-23": (2.6814, 2.3312, 1.7601), "2024-26": (1.3430, 1.1058, 0.7482)},
          "EXACT": {"2021-23": (2.4597, 2.1554, 1.6532), "2024-26": (1.5683, 1.2944, 0.8813)}}
SIG438_FULL = {"A95": 247, "A99": 229, "EXACT": 220}


def prod(xs):
    p = 1.0
    for x in xs:
        p *= x
    return p


def yearly_block(name, yearly, full, seg):
    """yearly: {year:(med025,med05,med1,...)}; prints ex-2026 sensitivity."""
    print(f"== {name} ==")
    for ci, c in enumerate(COSTS):
        allv = [yearly[y][ci] for y in YEARS]
        exv = [yearly[y][ci] for y in YEARS if y < 2026]
        print(f"{name} cost={c} yearly_meds=" + "/".join(f"{v:.4f}" for v in allv))
        print(f"{name} cost={c} years>1 incl2026={sum(v > 1 for v in allv)}/6 "
              f"ex2026={sum(v > 1 for v in exv)}/5 "
              f"min_incl={min(allv):.4f} min_ex={min(exv):.4f} "
              f"max_incl={max(allv):.4f} max_ex={max(exv):.4f} "
              f"median_of_yearly_incl={st.median(allv):.4f} ex={st.median(exv):.4f}")
        pa, pe = prod(allv), prod(exv)
        print(f"{name} cost={c} prod_yearly_meds_proxy incl2026={pa:.4f} ex2026={pe:.4f} "
              f"ratio_ex/incl={pe/pa:.4f} (=1/2026med={1/allv[-1]:.4f}) "
              f"geomean_yearly incl={pa**(1/6):.4f} ex={pe**(1/5):.4f} "
              f"standalone_full={full[ci]:.4f} prod/full={pa/full[ci]:.4f}")
        # two-segment: 2021-23 untouched by 2026; 2024-26 -> 2024-25 proxy
        p2425 = prod([yearly[y][ci] for y in (2024, 2025)])
        p2426 = prod([yearly[y][ci] for y in (2024, 2025, 2026)])
        s1, s2 = seg["2021-23"][ci], seg["2024-26"][ci]
        print(f"{name} cost={c} seg2021-23_standalone={s1:.4f} (unchanged ex2026) "
              f"seg2024-26_standalone={s2:.4f} prod2426_proxy={p2426:.4f} "
              f"prod2425_proxy_ex2026={p2425:.4f} "
              f"seg2>seg1 standalone={s2 > s1} proxy_ex2026={p2425 > s1} "
              f"seg2>1 standalone={s2 > 1} proxy_ex2026={p2425 > 1}")
    print(f"{name} NOTE true ex2026 standalone 2024-25 / 2021-25 medians, p10/p90, "
          f"MDD: NOT derivable from yearly medians (independent starts, medians "
          f"not multiplicative) = unverified, needs same-param engine rerun "
          f"end=2025-12-31")


print("889 source=research/helper/882_item/output.txt (PAT fetch 2026-12-12) "
      "mechanical only, trials=0, no param change")
print("2026 completeness: 363 window 2026-01-05..2026-11-30 win_days=218 vs "
      "full-year 241/242 (ratio vs 241.5 avg=%.4f); 438 entry<=2026-11-27"
      % (218 / 241.5))

yearly_block("363", Y363, FULL363, SEG363)
cand_sum = sum(Y363[y][7] for y in YEARS)
print(f"363 cand_gateopen yearly_sum={cand_sum} full={CAND363_FULL} "
      f"diff={CAND363_FULL-cand_sum} cand2026={Y363[2026][7]} "
      f"share_of_yearly_sum={Y363[2026][7]/cand_sum:.4f} "
      f"ntr_yearly_sum={sum(Y363[y][4] for y in YEARS)} ntr_full_med={NTR363_FULL} "
      f"ntr2026={Y363[2026][4]}")
print(f"363 gate_open_rate 2026={Y363[2026][5]}/{Y363[2026][6]}="
      f"{Y363[2026][5]/Y363[2026][6]:.4f} ex2026_years="
      + "/".join(f"{Y363[y][5]/Y363[y][6]:.3f}" for y in YEARS if y < 2026))

for arm in ("A95", "A99", "EXACT"):
    yearly_block(f"438-{arm}", Y438[arm], FULL438[arm], SEG438[arm])
    sig = {y: Y438[arm][y][3] for y in YEARS}
    print(f"438-{arm} signals yearly_sum={sum(sig.values())} full={SIG438_FULL[arm]} "
          f"sig2026={sig[2026]} share={sig[2026]/sum(sig.values()):.4f} "
          f"max_complete_year={max(sig[y] for y in YEARS if y < 2026)} "
          f"sig2026/max_complete={sig[2026]/max(sig[y] for y in YEARS if y < 2026):.4f}")
    for lab, ys in (("incl2026", YEARS), ("ex2026", [y for y in YEARS if y < 2026]),
                    ("2026only", [2026])):
        n = sum(Y438[arm][y][6] for y in ys)
        wm = sum(Y438[arm][y][6] * Y438[arm][y][7] for y in ys) / n
        print(f"438-{arm} event {lab} n={n} wmean_gross={wm:+.4f} net05={wm-0.005:+.4f}")

print("DONE trials=0 descriptive sensitivity only, paper only, no candidate "
      "promoted by excluding 2026")
