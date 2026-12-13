#!/usr/bin/env python3
"""1962: 1957 gap vs nb/np/removed-length, all same-signature pairs in 37 configs.
Embedded transcription: 1957 three ceil=0.5000 pairs + 1952/1942 pair3
(nb=3,np=1,ceil=0.3333,gap=768) = the 4 repeated signatures among the
1927-deduped 37 configs (1937 S=10: 3 repeated; 1947 C=27: 1 repeated;
no cross S/C signature). Descriptive only; exact p_sync unverified.
"""
from datetime import date
from statistics import mean, median

# (label, nb, np, removed_pos, sealed_pos, anchors, ceil_str)
PAIRS = [
    ("1942_pair1", 2, 1, [0], [], ["2023-04-04", "2025-08-06"], "0.5000"),
    ("1942_pair2", 2, 1, [1], [], ["2022-02-21", "2024-12-23"], "0.5000"),
    ("1942_pair3", 3, 1, [0, 2], [], ["2021-04-15", "2023-05-23"], "0.3333"),
    ("1947_C_pair", 4, 2, [1, 2], [], ["2022-03-31", "2022-07-28"], "0.5000"),
]
# 37-config context transcribed from 1937/1947 checks
CTX = dict(total=37, s=10, c=27, s_distinct=7, s_repeated=3, s_in_repeated=6,
           c_distinct=26, c_repeated=1, c_in_repeated=2, cross_signature=0)

def enrich(r):
    label, nb, np_, removed, sealed, anchors, ceil = r
    d = [date.fromisoformat(a) for a in anchors]
    return dict(label=label, nb=nb, np=np_, removed=removed, rlen=len(removed),
                sealed=sealed, anchors=anchors, ceil=ceil,
                gap=(d[1] - d[0]).days, ydiff=d[1].year - d[0].year)

def group(rows, key):
    out = {}
    for r in rows:
        out.setdefault(r[key], []).append(r["gap"])
    return {k: out[k] for k in sorted(out)}

def fmt_group(name, g):
    parts = []
    for k, v in g.items():
        parts.append(f"{name}={k}:n={len(v)},gaps={v},mean={mean(v):.4f},"
                     f"median={median(v):.4f},min={min(v)},max={max(v)},spread={max(v)-min(v)}")
    return " ".join(parts)

def main():
    rows = [enrich(r) for r in PAIRS]
    by_gap = sorted(rows, key=lambda r: r["gap"])
    distinct = CTX["s_distinct"] + CTX["c_distinct"]
    repeated = CTX["s_repeated"] + CTX["c_repeated"]
    in_repeated = CTX["s_in_repeated"] + CTX["c_in_repeated"]
    print("DEF1962 all same-signature pairs among 37 deduped configs (1957 three ceil=0.5000 pairs + 1942_pair3 ceil=0.3333): anchor_gap_days vs nb/np/removed_len; descriptive only, exact p_sync unverified, new_params=0")
    print("SRC1962 research/helper/1957_任务/output.txt PAIR1957 x3 + 1952_任务/output.txt PAIR1952 1942_pair3 + 1937/1947 signature counts (PAT get-file status 200)")
    print(f"CTX1962 total_configs={CTX['total']} S={CTX['s']} C={CTX['c']} distinct_signatures={distinct} repeated_signatures={repeated} configs_in_repeated={in_repeated} share_configs_in_repeated={in_repeated/CTX['total']:.4f} singleton_signatures={distinct-repeated} cross_S_C_signature={CTX['cross_signature']}")
    for r in rows:
        print(f"PAIR1962 {r['label']} nb={r['nb']} np={r['np']} ceil={r['ceil']} removed_pos={r['removed']} removed_len={r['rlen']} sealed_pos={r['sealed']} anchors={r['anchors']} year_diff={r['ydiff']} anchor_gap_days={r['gap']}")
    gaps = [r["gap"] for r in rows]
    print(f"SUM1962 n_pairs=4 nb={[r['nb'] for r in rows]} np={[r['np'] for r in rows]} removed_len={[r['rlen'] for r in rows]} gaps_days={gaps} gaps_sorted={[r['gap'] for r in by_gap]} labels_by_gap={[r['label'] for r in by_gap]} nb_by_gap={[r['nb'] for r in by_gap]} np_by_gap={[r['np'] for r in by_gap]} removed_len_by_gap={[r['rlen'] for r in by_gap]} year_diffs={[r['ydiff'] for r in rows]}")
    print("GRP1962 " + fmt_group("nb", group(rows, "nb")))
    print("GRP1962 " + fmt_group("np", group(rows, "np")))
    print("GRP1962 " + fmt_group("removed_len", group(rows, "rlen")))
    g = {r["label"]: r["gap"] for r in rows}
    print(f"REL1962 nb2_mean_over_nb4_gap={mean([855,1036])/119:.4f} nb3_gap_over_nb4_gap={768/119:.4f} np1_mean_over_np2_gap={mean([855,1036,768])/119:.4f} rlen1_mean_over_rlen2_mean={mean([855,1036])/mean([768,119]):.4f} rlen2_spread_ratio={768/119:.4f} rlen1_spread_ratio={1036/855:.4f} same_nb2_gap_diff={1036-855} removed_len_eq_nb_minus_np_all={all(r['rlen']==r['nb']-r['np'] for r in rows)}")
    checks = {
        "ctx_37_eq_10_plus_27": CTX["total"] == CTX["s"] + CTX["c"] == 37,
        "distinct_33_repeated_4_in_repeated_8": (distinct, repeated, in_repeated) == (33, 4, 8),
        "n_pairs_4": len(rows) == 4,
        "nb_2_2_3_4_np_1_1_1_2_rlen_1_1_2_2": [r["nb"] for r in rows] == [2, 2, 3, 4] and [r["np"] for r in rows] == [1, 1, 1, 2] and [r["rlen"] for r in rows] == [1, 1, 2, 2],
        "ceil_05000_05000_03333_05000": [r["ceil"] for r in rows] == ["0.5000", "0.5000", "0.3333", "0.5000"],
        "ceil_eq_np_over_nb_rounded4": all(f"{r['np']/r['nb']:.4f}" == r["ceil"] for r in rows),
        "removed_len_eq_nb_minus_np": all(r["rlen"] == r["nb"] - r["np"] for r in rows),
        "sealed_all_empty": all(r["sealed"] == [] for r in rows),
        "gaps_855_1036_768_119": gaps == [855, 1036, 768, 119],
        "gaps_sorted_119_768_855_1036": [r["gap"] for r in by_gap] == [119, 768, 855, 1036],
        "nb_by_gap_4_3_2_2_nonincreasing": [r["nb"] for r in by_gap] == [4, 3, 2, 2],
        "year_diffs_2_2_2_0": [r["ydiff"] for r in rows] == [2, 2, 2, 0],
        "anchors_8_distinct_sorted_in_pair": len({a for r in rows for a in r["anchors"]}) == 8 and all(r["anchors"][0] < r["anchors"][1] for r in rows),
        "anchor_span_20210415_20250806": min(a for r in rows for a in r["anchors"]) == "2021-04-15" and max(a for r in rows for a in r["anchors"]) == "2025-08-06",
        "group_means_nb_np_rlen": f"{mean([855,1036]):.4f}" == "945.5000" and f"{mean([855,1036,768]):.4f}" == "886.3333" and f"{mean([768,119]):.4f}" == "443.5000",
        "rlen2_spread_gt_rlen1_spread": (768 - 119) > (1036 - 855),
    }
    ok = sum(checks.values())
    print("CHECKS1962 " + " ".join(f"{k}={'OK' if v else 'FAIL'}" for k, v in checks.items()) + f" ({ok}/{len(checks)})")
    assert ok == len(checks)
    print("NOTE1962 exact p_sync unverified (not enumerated); n=4 pairs only, nb/np/removed_len not independent (removed_len=nb-np), no correlation/inference claim; descriptive only, no pass claim, new_params=0")

if __name__ == "__main__":
    main()
