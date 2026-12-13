#!/usr/bin/env python3
"""1952: 1947唯一同型对(nb=4/np=2)与1942三对特征对照: np/nb/锚日间隔, 只描述.
Independent embedded transcription from prior/1947_report.md + 1947_output.txt
(SIGROW1937 three pairs; PAIR1947_C). No new params, no threshold scan,
no split-half change, no pass claim. Exact p_sync unverified; MC is estimate only.
"""
from datetime import date

# Transcribed verbatim: (label, nb, np, removed_pos, sealed_pos, anchors, p_sync_mc or None)
PAIRS_1942 = [
    ("1942_pair1", 2, 1, [0], [], ["2023-04-04", "2025-08-06"], None),
    ("1942_pair2", 2, 1, [1], [], ["2022-02-21", "2024-12-23"], None),
    ("1942_pair3", 3, 1, [0, 2], [], ["2021-04-15", "2023-05-23"], None),
]
PAIR_1947 = ("1947_C_pair", 4, 2, [1, 2], [], ["2022-03-31", "2022-07-28"], ["0.3335", "0.3275"])
# Transcribed anchors for cross-checks (1947_output.txt PAIR1947_C / report)
TRANSCRIBED_1947_GAP = 119
TRANSCRIBED_1947_CEIL = 0.5


def enrich(row):
    label, nb, np_, removed, sealed, anchors, mc = row
    d = [date.fromisoformat(a) for a in anchors]
    return {
        "label": label, "nb": nb, "np": np_, "removed": removed, "sealed": sealed,
        "anchors": anchors, "mc": mc, "ceil": np_ / nb,
        "gap_days": (d[1] - d[0]).days, "year_diff": d[1].year - d[0].year,
    }


def main():
    rows42 = [enrich(r) for r in PAIRS_1942]
    row47 = enrich(PAIR_1947)
    rows = rows42 + [row47]

    print("DEF1952 compare 1947 unique same-signature pair (nb=4,np=2) vs 1942 three pairs "
          "(np=1): np/nb(=ceil), anchor gap days, removed_pos/sealed_pos; descriptive only, "
          "exact p_sync unverified, MC estimate only, new_params=0")
    print("SRC1952 prior/1947_report.md + prior/1947_output.txt SIGROW1937 (3 pairs) + PAIR1947_C")
    for r in rows:
        mc = ",".join(r["mc"]) if r["mc"] else "unverified"
        print(f"PAIR1952 {r['label']} nb={r['nb']} np={r['np']} ceil={r['ceil']:.4f} "
              f"removed_pos={r['removed']} sealed_pos={r['sealed']} anchors={r['anchors']} "
              f"year_diff={r['year_diff']} anchor_gap_days={r['gap_days']} p_sync_mc={mc}")

    gaps42 = [r["gap_days"] for r in rows42]
    ceils42 = [r["ceil"] for r in rows42]
    print(f"SUM1952 1942_pairs n=3 nb={[r['nb'] for r in rows42]} np={[r['np'] for r in rows42]} "
          f"ceil={[f'{c:.4f}' for c in ceils42]} gaps_days={gaps42} "
          f"gap_min={min(gaps42)} gap_max={max(gaps42)} year_diffs={[r['year_diff'] for r in rows42]}")
    print(f"SUM1952 1947_pair n=1 nb={row47['nb']} np={row47['np']} ceil={row47['ceil']:.4f} "
          f"gap_days={row47['gap_days']} year_diff={row47['year_diff']} "
          f"gap_vs_1942_min_ratio={row47['gap_days']/min(gaps42):.4f} "
          f"gap_vs_1942_max_ratio={row47['gap_days']/max(gaps42):.4f}")
    print(f"FEATURE1952 removed_len={[len(r['removed']) for r in rows]} nb_minus_np={[r['nb']-r['np'] for r in rows]} "
          f"sealed_all_empty={all(r['sealed'] == [] for r in rows)} "
          f"removed_pos={[r['removed'] for r in rows]} "
          f"ceil_1947_eq_1942_pair1_pair2={row47['ceil'] == rows42[0]['ceil'] == rows42[1]['ceil']} "
          f"ceil_1947_gt_1942_pair3={row47['ceil'] > rows42[2]['ceil']}")

    checks = {
        "pairs_3plus1": len(rows42) == 3 and len(rows) == 4,
        "np_1942_all1_1947_eq2": all(r["np"] == 1 for r in rows42) and row47["np"] == 2,
        "nb_1942_2_2_3_1947_4": [r["nb"] for r in rows42] == [2, 2, 3] and row47["nb"] == 4,
        "ceil_eq_np_over_nb": all(abs(r["ceil"] - r["np"] / r["nb"]) < 1e-12 for r in rows),
        "ceil_values_05000_05000_03333_05000": [f"{r['ceil']:.4f}" for r in rows] == ["0.5000", "0.5000", "0.3333", "0.5000"],
        "gaps_855_1036_768_119": [r["gap_days"] for r in rows] == [855, 1036, 768, 119],
        "year_diffs_2_2_2_0": [r["year_diff"] for r in rows] == [2, 2, 2, 0],
        "gap1947_matches_transcribed119": row47["gap_days"] == TRANSCRIBED_1947_GAP,
        "ceil1947_matches_transcribed05": row47["ceil"] == TRANSCRIBED_1947_CEIL,
        "removed_len_eq_nb_minus_np": all(len(r["removed"]) == r["nb"] - r["np"] for r in rows),
        "sealed_all_empty": all(r["sealed"] == [] for r in rows),
        "anchors_8_distinct_sorted_in_pair": len({a for r in rows for a in r["anchors"]}) == 8
            and all(r["anchors"][0] < r["anchors"][1] for r in rows),
        "gap1947_lt_all_1942": all(row47["gap_days"] < g for g in gaps42),
        "mc_only_1947_transcribed": row47["mc"] == ["0.3335", "0.3275"] and all(r["mc"] is None for r in rows42),
    }
    ok = sum(checks.values())
    print("CHECKS1952 " + " ".join(f"{k}={'OK' if v else 'FAIL'}" for k, v in checks.items())
          + f" ({ok}/{len(checks)})")
    assert ok == len(checks), "checks failed"
    print("NOTE1952 exact p_sync unverified (not enumerated); p_sync_mc MC estimate only; "
          "descriptive only, no pass claim, new_params=0")


if __name__ == "__main__":
    main()
