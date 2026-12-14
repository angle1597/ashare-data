"""2813 基准门槛重标定影响: only re-judge L1 (terminal median > threshold)
for existing terminals/halves against 4 candidate thresholds from 2804.
No backtest rerun, no threshold change, no scan beyond the 4 given candidates.
formal_pass=0."""
import json, os
OUT = os.path.dirname(os.path.abspath(__file__))

# L1 candidates (given): v2 ALL net-of-cost / v2 ALL gross / current (old-universe
# 1.4387 rounded) / v2 FILT gross. 2804: ALL gross 1.3631, ALL 0.5% cost 1.2799
# (given 1.2791 differs by 0.0008, source unverified, used as given), FILT 1.5202.
THRESHOLDS = [
    ("1.2791_v2等权扣成本(给定)", 1.2791),
    ("1.3631_v2等权毛", 1.3631),
    ("1.44_现行(旧宇宙1.4387取整)", 1.44),
    ("1.5202_v2_FILT毛", 1.5202),
]
CURRENT = 1.44

# Existing terminals, 0.5% cost median (sourced, not recomputed here):
# mid: 2791/2793/2796/2806; 62: 2801 (1645 anchor odd/even); three-line: 2806.
# Note: 2806 track table lists 62 halves 2.1846/1.9323 under its filtering;
# both > all candidates too, so L1 verdicts unchanged (checked below).
ENTITIES = [
    ("中盘全集", 2.5830, "2796/2806"),
    ("中盘奇半", 1.6708, "2796/2806"),
    ("中盘偶半", 1.8675, "2796/2806"),
    ("62单槽全集", 2.3442, "2801/2806"),
    ("62单槽奇半", 2.0377, "2801(1645锚)"),
    ("62单槽偶半", 1.5890, "2801(1645锚)"),
    ("三线全集", 1.6680, "2806"),
    ("三线奇半", 1.3230, "2806"),
    ("三线偶半", 1.3496, "2806"),
]
ALT_62_HALVES = [2.1846, 1.9323]  # 2806 track-table caliber, sensitivity only

rows, flips = [], []
for name, val, src in ENTITIES:
    cells = {}
    for tname, thr in THRESHOLDS:
        cells[tname] = {"pass": val > thr, "margin": round(val - thr, 4)}
        if thr != CURRENT and (val > thr) != (val > CURRENT):
            flips.append({"entity": name, "value": val, "threshold": thr,
                          "from_current": val > CURRENT, "to": val > thr})
    rows.append({"entity": name, "value": val, "source": src, "cells": cells})

# sensitivity: alt 62 halves verdict pattern identical to canonical halves
alt_pattern = [[v > t for _, t in THRESHOLDS] for v in ALT_62_HALVES]
canon_pattern = [[r["cells"][tn]["pass"] for tn, _ in THRESHOLDS]
                 for r in rows if r["entity"] in ("62单槽奇半", "62单槽偶半")]
assert alt_pattern == canon_pattern == [[True]*4, [True]*4]
assert len(rows) == 9 and sum(len(r["cells"]) for r in rows) == 36
# flips vs current 1.44: only three-line halves at 1.2791
assert [(f["entity"], f["threshold"]) for f in flips] == [
    ("三线奇半", 1.2791), ("三线偶半", 1.2791)], flips

print("2813 L1 threshold recalibration impact (existing terminals, 0.5% cost median)")
print("thresholds:", " ".join(f"{t}" for _, t in THRESHOLDS),
      "| current=1.44 (old-universe EW 1.4387, 2804)")
print("note: 2804 ALL 0.5%-cost terminal=1.2799 vs given candidate 1.2791, diff 0.0008 unverified; candidate used as given")
hdr = f"{'entity':<14}{'value':>8}" + "".join(f"{t:>10}" for _, t in THRESHOLDS)
print(hdr)
for r in rows:
    line = f"{r['entity']:<14}{r['value']:>8.4f}"
    for tn, _ in THRESHOLDS:
        c = r["cells"][tn]
        line += f"{('PASS' if c['pass'] else 'FAIL'):>10}"
    print(line)
    print(f"{'  margin':<14}{'':>8}" + "".join(
        f"{r['cells'][tn]['margin']:>+10.4f}" for tn, _ in THRESHOLDS))
for _, thr in THRESHOLDS:
    n = sum(r["cells"][tn]["pass"] for r in rows for tn, t in THRESHOLDS if t == thr)
    full = sum(r["cells"][tn]["pass"] for r in rows if "全集" in r["entity"]
               for tn, t in THRESHOLDS if t == thr)
    print(f"thr={thr}: L1 pass {n}/9 (full-set {full}/3)")
print(f"flips vs current 1.44: {len(flips)} cells ->",
      [(f['entity'], f['threshold'], f['from_current'], f['to']) for f in flips])
print("full-set verdict change at any candidate: 0/3 (all full >1.5202)")
print("three-line halves other lines (2806): odd 1/5 (only L2), even 1/5 (only L3); "
      "even if L1 flips at 1.2791 -> 2/5 each, still fail split-half gate")
print("mid halves 5/5 & 62 halves 5/5 at 1.44 (2796/2801) unchanged at all candidates (L1 all PASS); "
      "their downgrade reasons (post-hoc layer / slippage) untouched by L1")
print("alt 62 halves 2.1846/1.9323 (2806 track caliber): L1 PASS at all 4, same as canonical")
print("formal_pass=0 (report only, threshold NOT changed)")

res = {"meta": {"task": "2813 基准门槛重标定影响", "formal_pass": 0,
                "scope": "L1 only, existing terminals, 4 given candidates, no rerun/no threshold change",
                "trials": "1 judgement table 9 entities x 4 thresholds = 36 cells; no scan",
                "note_1.2791_vs_2804_1.2799": "diff 0.0008 unverified, candidate used as given"},
       "thresholds": [{"name": n, "value": t} for n, t in THRESHOLDS],
       "rows": rows, "flips_vs_current_1.44": flips,
       "full_set_changes": 0,
       "conclusion": "No full-set L1 change at any candidate; only three-line halves flip FAIL->PASS at 1.2791, still 2/5 per half; formal_pass=0"}
with open(os.path.join(OUT, "results.json"), "w") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)
print("wrote results.json")
