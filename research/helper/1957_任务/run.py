#!/usr/bin/env python3
"""1957: 1952 same-ceil different-gap composition.
ceil=0.5000 three pairs: np/nb/removed vs gaps 119/855/1036 days.
Embedded transcription from 1952 output.txt PAIR1952 rows (pair1/pair2/1947_C).
Descriptive only; exact p_sync unverified; no new params, no pass claim.
"""
from datetime import date

# (label, nb, np, removed_pos, sealed_pos, anchors, p_sync_mc or None)
PAIRS = [
    ("1942_pair1", 2, 1, [0], [], ["2023-04-04", "2025-08-06"], None),
    ("1942_pair2", 2, 1, [1], [], ["2022-02-21", "2024-12-23"], None),
    ("1947_C_pair", 4, 2, [1, 2], [], ["2022-03-31", "2022-07-28"], ["0.3335", "0.3275"]),
]

def enrich(r):
    label, nb, np_, removed, sealed, anchors, mc = r
    d = [date.fromisoformat(a) for a in anchors]
    return dict(label=label, nb=nb, np=np_, removed=removed, sealed=sealed,
                anchors=anchors, mc=mc, ceil=np_/nb,
                gap=(d[1]-d[0]).days, ydiff=d[1].year-d[0].year)

def main():
    rows = [enrich(r) for r in PAIRS]
    by_gap = sorted(rows, key=lambda r: r["gap"])
    print("DEF1957 same ceil=0.5000 three pairs from 1952: np/nb/removed_pos vs anchor_gap_days 119/855/1036; descriptive only, exact p_sync unverified, new_params=0")
    print("SRC1957 research/helper/1952_任务/output.txt PAIR1952 rows 1942_pair1/1942_pair2/1947_C_pair (ceil=0.3333 pair3 excluded by definition)")
    for r in rows:
        mc = ",".join(r["mc"]) if r["mc"] else "unverified"
        print(f"PAIR1957 {r['label']} nb={r['nb']} np={r['np']} ceil={r['ceil']:.4f} removed_pos={r['removed']} removed_len={len(r['removed'])} sealed_pos={r['sealed']} anchors={r['anchors']} year_diff={r['ydiff']} anchor_gap_days={r['gap']} p_sync_mc={mc}")
    gaps = [r["gap"] for r in rows]
    print(f"SUM1957 n=3 ceil_all=0.5000 nb={[r['nb'] for r in rows]} np={[r['np'] for r in rows]} removed_pos={[r['removed'] for r in rows]} gaps_days={gaps} gaps_sorted={[r['gap'] for r in by_gap]} labels_by_gap={[r['label'] for r in by_gap]} year_diffs={[r['ydiff'] for r in rows]}")
    g119, g855, g1036 = by_gap[0]["gap"], by_gap[1]["gap"], by_gap[2]["gap"]
    print(f"GAP1957 diff_855_minus_119={g855-g119} diff_1036_minus_119={g1036-g119} diff_1036_minus_855={g1036-g855} ratio_855_over_119={g855/g119:.4f} ratio_1036_over_119={g1036/g119:.4f} ratio_1036_over_855={g1036/g855:.4f} ratio_119_over_855={g119/g855:.4f} ratio_119_over_1036={g119/g1036:.4f}")
    print(f"COMP1957 pair1_pair2_same_nb_np_ceil_removedlen={rows[0]['nb']==rows[1]['nb'] and rows[0]['np']==rows[1]['np'] and rows[0]['ceil']==rows[1]['ceil'] and len(rows[0]['removed'])==len(rows[1]['removed'])} pair1_pair2_removed_pos_diff={rows[0]['removed']!=rows[1]['removed']} pair1947_nb_over_pair1={rows[2]['nb']/rows[0]['nb']:.4f} pair1947_np_over_pair1={rows[2]['np']/rows[0]['np']:.4f} pair1947_removedlen_over_pair1={len(rows[2]['removed'])/len(rows[0]['removed']):.4f} sealed_all_empty={all(r['sealed']==[] for r in rows)}")
    checks = {
        "n_eq_3": len(rows)==3,
        "ceil_all_05000": all(f"{r['ceil']:.4f}"=="0.5000" for r in rows),
        "ceil_eq_np_over_nb": all(abs(r['ceil']-r['np']/r['nb'])<1e-12 for r in rows),
        "nb_2_2_4_np_1_1_2": [r['nb'] for r in rows]==[2,2,4] and [r['np'] for r in rows]==[1,1,2],
        "removed_0_1_12": [r['removed'] for r in rows]==[[0],[1],[1,2]],
        "removed_len_eq_nb_minus_np": all(len(r['removed'])==r['nb']-r['np'] for r in rows),
        "sealed_all_empty": all(r['sealed']==[] for r in rows),
        "gaps_855_1036_119": gaps==[855,1036,119],
        "gaps_sorted_119_855_1036": [r['gap'] for r in by_gap]==[119,855,1036],
        "year_diffs_2_2_0": [r['ydiff'] for r in rows]==[2,2,0],
        "anchors_6_distinct_sorted": len({a for r in rows for a in r['anchors']})==6 and all(r['anchors'][0]<r['anchors'][1] for r in rows),
        "pair1_pair2_same_scale_diff_removed_gap": rows[0]['nb']==rows[1]['nb'] and rows[0]['removed']!=rows[1]['removed'] and rows[0]['gap']!=rows[1]['gap'],
        "pair1947_double_scale": rows[2]['nb']==2*rows[0]['nb'] and rows[2]['np']==2*rows[0]['np'],
        "mc_only_1947_transcribed": rows[2]['mc']==["0.3335","0.3275"] and rows[0]['mc'] is None and rows[1]['mc'] is None,
    }
    ok=sum(checks.values())
    print("CHECKS1957 "+" ".join(f"{k}={'OK' if v else 'FAIL'}" for k,v in checks.items())+f" ({ok}/{len(checks)})")
    assert ok==len(checks)
    print("NOTE1957 exact p_sync unverified (not enumerated); p_sync_mc MC estimate only where transcribed; descriptive only, no pass claim, new_params=0")

if __name__=="__main__":
    main()
