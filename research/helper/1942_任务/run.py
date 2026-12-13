#!/usr/bin/env python3
"""1942: 1937 small-pool cluster repeated structural signatures (3 pairs).
Reuse only: parse ~/workspace/helper1937/output.txt CFG1937/SIG1937 lines.
No new MC, no exact enumeration (exact p_sync unverified), no param scan,
no split-half, no pass claim. Descriptive only.
"""
import re, ast
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

SRC = Path.home() / "workspace/helper1937/output.txt"
lines = SRC.read_text().splitlines()
cfg_lines = [l for l in lines if l.startswith("CFG1937 ")]
sig_line = [l for l in lines if l.startswith("SIG1937 ")]
checks1937 = [l for l in lines if l.startswith("CHECKS1937 ")]
assert len(cfg_lines) == 10, len(cfg_lines)
assert len(sig_line) == 1 and len(checks1937) == 1

pat = re.compile(r"CFG1937 idx=(\d+) anchor=(\d{4}-\d{2}-\d{2}) nb=(\d+) np=(\d+) "
                 r"removed_pos=(\[[0-9, ]*\]) sealed_pos=(\[[0-9, ]*\]) "
                 r"p_sync_mc=([0-9.]+) ceil=([0-9.]+) gap=([+-][0-9.]+) ratio=([0-9.]+) "
                 r"episodes_before=(\d+)")
cfgs = []
for l in cfg_lines:
    m = pat.match(l); assert m, l
    idx, anchor, nb, np_, removed, sealed, p, ceil, gap, ratio, ep = m.groups()
    cfgs.append(dict(idx=int(idx), anchor=anchor, year=int(anchor[:4]), nb=int(nb), np=int(np_),
                     removed_pos=ast.literal_eval(removed), sealed_pos=ast.literal_eval(sealed),
                     p=float(p), ceil=float(ceil), gap=float(gap), ratio=float(ratio),
                     episodes_before=int(ep)))
for c in cfgs:
    c["sig"] = (c["nb"], c["np"], tuple(c["removed_pos"]), tuple(c["sealed_pos"]))

groups = defaultdict(list)
for c in cfgs: groups[c["sig"]].append(c)
repeated = {s: v for s, v in groups.items() if len(v) == 2}
singletons = {s: v for s, v in groups.items() if len(v) == 1}
# fixed pair order as in 1937 SIGROW1937: nb2[0], nb2[1], nb3[0,2]
order = [(2,1,(0,),()), (2,1,(1,),()), (3,1,(0,2),())]
assert set(repeated) == set(order), repeated.keys()

print("DEF1942 sample=1937_near_ceiling_10configs repeated_structural_signatures_only "
      "signature=(nb,np,removed_pos,sealed_pos) exact_p_sync=NOT_enumerated_unverified "
      "MC_estimate_only descriptive_only no_param_scan no_split_half no_pass_claim")
print(f"ANCHOR1942 source=helper1937/output.txt CFG1937={len(cfgs)} "
      f"distinct_signatures={len(groups)}/10 repeated_signatures={len(repeated)} "
      f"configs_in_repeated={sum(len(v) for v in repeated.values())} singletons={len(singletons)} "
      f"nb_mean10={sum(c['nb'] for c in cfgs)/len(cfgs):.4f} (1937: 7/10, 3, 6, 4, 3.3000)")
print(f"SIG1937_COPIED {sig_line[0]}")

for i, sig in enumerate(order, 1):
    pair = sorted(repeated[sig], key=lambda c: c["anchor"])
    nb, np_, removed, sealed = sig
    ceil = pair[0]["ceil"]
    d0, d1 = (date.fromisoformat(c["anchor"]) for c in pair)
    print(f"PAIR1942 pair={i} signature=(nb={nb},np={np_},removed_pos={list(removed)},sealed_pos={list(sealed)}) "
          f"ceil={ceil:.4f} ceil_eq_1_over_nb={1/nb:.4f} configs=2 "
          f"anchors={[c['anchor'] for c in pair]} years={[c['year'] for c in pair]} "
          f"year_diff={pair[1]['year']-pair[0]['year']} anchor_gap_days={(d1-d0).days} "
          f"p_sync_mc={['%.4f'%c['p'] for c in pair]} ratio={['%.4f'%c['ratio'] for c in pair]} "
          f"gap={['%+.4f'%c['gap'] for c in pair]} episodes_before={[c['episodes_before'] for c in pair]} "
          f"p_mc_absdiff_within_pair={abs(pair[0]['p']-pair[1]['p']):.4f}")
    for c in pair:
        print(f"CFG1942 pair={i} anchor={c['anchor']} year={c['year']} nb={c['nb']} np={c['np']} "
              f"removed_pos={c['removed_pos']} sealed_pos={c['sealed_pos']} ceil={c['ceil']:.4f} "
              f"p_sync_mc={c['p']:.4f} ratio={c['ratio']:.4f} gap={c['gap']:+.4f} episodes_before={c['episodes_before']}")

for sig, v in sorted(singletons.items()):
    c = v[0]
    print(f"SINGLE1942 signature=(nb={sig[0]},np={sig[1]},removed_pos={list(sig[2])},sealed_pos={list(sig[3])}) "
          f"ceil={c['ceil']:.4f} anchor={c['anchor']} year={c['year']} configs=1")

rep_cfgs = [c for s in order for c in repeated[s]]
print(f"SUM1942 repeated_pairs=3 configs=6 share_of_10={6/10:.4f} pair_nb={[s[0] for s in order]} "
      f"pair_ceil={['%.4f'%repeated[s][0]['ceil'] for s in order]} "
      f"repeated_nb_counts={dict(sorted(Counter(c['nb'] for c in rep_cfgs).items()))} "
      f"repeated_years={sorted(c['year'] for c in rep_cfgs)} "
      f"all10_nb_counts={dict(sorted(Counter(c['nb'] for c in cfgs).items()))} "
      f"all10_year_counts={dict(sorted(Counter(c['year'] for c in cfgs).items()))}")

checks = [
    ("cfg10", len(cfgs) == 10),
    ("distinct_sig7", len(groups) == 7),
    ("repeated_sig3_pairs", len(repeated) == 3 and all(len(v) == 2 for v in repeated.values())),
    ("configs_in_repeated6", sum(len(v) for v in repeated.values()) == 6),
    ("singletons4", len(singletons) == 4),
    ("np_all1", all(c["np"] == 1 for c in cfgs)),
    ("sealed_all_empty", all(c["sealed_pos"] == [] for c in cfgs)),
    ("ceil_eq_1_over_nb_rounded4", all(abs(c["ceil"] - round(1/c["nb"], 4)) < 1e-9 for c in cfgs)),
    ("anchors10_distinct", len({c["anchor"] for c in cfgs}) == 10),
    ("pair_anchors_distinct", all(repeated[s][0]["anchor"] != repeated[s][1]["anchor"] for s in order)),
    ("nb_mean10_3.3000", abs(sum(c["nb"] for c in cfgs)/10 - 3.3) < 1e-9),
    ("sig1937_line_matches", "distinct_signatures=7/10" in sig_line[0] and "repeated_signatures=3" in sig_line[0]
     and "configs_in_repeated_signatures=6" in sig_line[0] and "sealed_any_configs=0/10" in sig_line[0]),
]
assert all(ok for _, ok in checks), checks
print("CHECKS1942 " + " ".join(f"{k}=OK" for k, _ in checks) + f" ({len(checks)}/{len(checks)})")
print("TRIALS1942 reuse_1937_only new_MC=0 exact_enumeration=0 new_param_search=0 no_split_half no_pass_claim")
print("NOTE1942 exact p_sync unverified (not enumerated; within-pair exact equality unverified); "
      "p_sync_mc/ratio are MC estimates, ratio>1 is MC noise around ceil, not exact exceedance; "
      "success-conditioned anchor sample, unconditional rate unverified; descriptive only.")
