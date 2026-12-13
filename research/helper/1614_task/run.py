#!/usr/bin/env python3
"""1614 multiple-testing correction. No new backtest.
Counts only countable evidence in HELPER_TODO_new.md (numbered lines to 1619)
plus cited historical trial estimates already written in that file
(item 252: 15000-17366; items 31/98/115/939: ~15000 lower bound).
Candidate statistics are cited constants from prior items (source item in
each row); p-values from t use normal approx (optimistic vs t-dist when df
small/unknown, labelled unverified) and, where weekly n=302 is known from
1609 output, t-dist df=301 sensitivity. Placebo/percentile p are as cited.
Bonferroni: p_adj=min(1,N*p), valid under any dependence.
BH: full ordered p-list of the searched family is NOT available, so BH is
computed as a best case assuming the listed candidates are the smallest
ranks 1..k of m=N tests: q_i=min_{j>=i} (N/j)*p_(j). If this best case
fails, true BH (unknown ranks/list) cannot rescue it at same N; BH also
needs independence/PRDS, unverified here. Naive BH within the selected
subset only is printed labelled INVALID (selection-biased denominator).
"""
import os, re, sys, math
from statistics import NormalDist
ND = NormalDist()

def find_todo():
    cands = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "HELPER_TODO_new.md"),
             os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-1327-1213/HELPER_TODO_new.md")]
    if len(sys.argv) > 1: cands.insert(0, sys.argv[1])
    for c in cands:
        if os.path.exists(c): return c
    return None

path = find_todo()
# snapshot counts from 2026-12-13 file (fallback if file absent in repo copy)
snap = dict(numbered_lines=1619, unique_nums=1614, done_lines=1598, max_num=1619,
            done_le252=241, done_253_939=687, done_940_1619=670, done_gt252=1357)
if path:
    lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
    nums = []
    for l in lines:
        m = re.match(r"^(\d+)\.\s", l)
        if m: nums.append((int(m.group(1)), "✅" in l))
    snap = dict(numbered_lines=len(nums), unique_nums=len({n for n, _ in nums}),
                done_lines=sum(d for _, d in nums), max_num=max(n for n, _ in nums),
                done_le252=sum(d for n, d in nums if n <= 252),
                done_253_939=sum(d for n, d in nums if 253 <= n <= 939),
                done_940_1619=sum(d for n, d in nums if n >= 940),
                done_gt252=sum(d for n, d in nums if n > 252))
    print(f"TODO_FILE {path}")
else:
    print("TODO_FILE not found, using embedded snapshot counts (unverified in this run)")
for k, v in snap.items(): print(f"COUNT {k}={v}")
print("COUNT dup_nums=761-765 each twice, missing=781-785 (from snapshot inspection, script recounts lines not identity)")
print("HIST item252 trials=15000-17366 (overlap unverified); item31/98/115/939 lower~15000")
lo, hi_hist = 15000, 17366
hi_scen = hi_hist + snap["done_gt252"]
print(f"ESTIMATE scenario_interval=[{lo},{hi_scen}] = [hist_lower, hist_upper+done_items_after_252({snap['done_gt252']})]")
print(f"ESTIMATE alt_interval=[{lo+snap['done_gt252']},{hi_scen}] if every post-252 done item added >=1 new direction (assumption, audits may add 0, grids may add many; true total unverified, could exceed)")
print(f"ESTIMATE generous_floor_done_items_only={snap['done_lines']} (ignores pre-helper parameter search, shown only as absurdly generous bound)")

# candidates: (name, kind, stat, source, df_or_None)
# kind t: stat=t (positive direction); p: stat=p directly
cand = [
    ("41_incentive_hold60_excess_t", "t", 4.171, "item41/382, strongest in 939", None),
    ("W4_weekly_t_item115", "t", 3.0, "item115 (terminal 3.7996 itemP1/1609)", None),
    ("W4_cond_weekly_t_item251", "t", 3.12, "item251 conditional weeks only", None),
    ("W4_filled_weekly_t_item251", "t", 1.38, "item251 incl empty weeks", None),
    ("62_weekly_t_item105_115", "t", 1.11, "item105/115 (terminal 2.535 item62)", None),
    ("62_weekly_t_item1541", "t", 1.916, "item1541 (terminal version 2.2559, differs from 62)", None),
    ("62_aboveMA20_vs0_t_1609", "t", 3.0539, "1609 output seg above vs0 (proxy index unverified)", 301),
    ("62_aboveMA20_diffEQW_t_1609", "t", 1.3361, "1609 output seg above vs EQW paired", 301),
    ("W4_belowMA20_vs0_t_1609", "t", 2.1655, "1609 output seg below vs0", 301),
    ("W4_belowMA20_diffEQW_t_1609", "t", 1.0519, "1609 output seg below vs EQW paired", 301),
    ("W4_all_diffEQW_t_1609", "t", 1.3710, "1609 output all vs EQW paired", 301),
    ("62_all_diffEQW_t_1609", "t", 1.2916, "1609 output all vs EQW paired", 301),
    ("62_placebo_p_280", "p", 0.0010, "item280 placebo 1000x", None),
    ("W4_placebo_p_280", "p", 0.0040, "item280 placebo 1000x same low-open band", None),
    ("41_basket_placebo_p_280", "p", 0.012, "item280 basket (other arms 0.074/0.033)", None),
    ("W4_random_pct99.48_359", "p", 0.0052, "item359 percentile 99.48 => p=1-0.9948", None),
    ("W4_random_pct100_1598", "p", 0.0001, "item1598 full pct100.00/10000 => p<=0.0001 upper bound used", None),
    ("W4_random2026_pct52.60_1598", "p", 0.4740, "item1598 2026 pct52.60 => p=0.474", None),
    ("62_random0of1000_1541", "p", 0.0010, "item1541 0/1000 => p<=~0.001 upper bound used", None),
]

def p_from_t(t, df=None):
    p_norm_1 = 1 - ND.cdf(abs(t))          # one-sided (direction pre-chosen? unverified, optimistic)
    out = (p_norm_1, 2 * p_norm_1, None)
    if df:
        try:
            from scipy import stats
            out = (p_norm_1, 2 * p_norm_1, float(stats.t.sf(abs(t), df)))
        except Exception:
            pass
    return out

rows = []
for name, kind, stat, src, df in cand:
    if kind == "t":
        p1, p2, pt = p_from_t(stat, df)
    else:
        p1 = p2 = stat; pt = None  # placebo p already one-sided tail
    rows.append(dict(name=name, kind=kind, stat=stat, src=src, p1=p1, p2=p2, pt=pt))
    print(f"CAND {name} stat={stat} p_one={p1:.6g} p_two={p2:.6g}" +
          (f" p_t301_one={pt:.6g}" if pt else "") + f" src={src}")

Ns = [snap["done_lines"], lo, hi_hist, hi_scen]
print("\nTHRESHOLDS alpha=0.05")
for N in Ns:
    a = 0.05 / N
    z2 = ND.inv_cdf(1 - a / 2); z1 = ND.inv_cdf(1 - a)
    print(f"N={N} bonf_alpha={a:.4g} required_|z|_two={z2:.4f} required_z_one={z1:.4f} "
          f"BH_rank1_p<={a:.4g} BH_rank5_p<={5*a:.4g} BH_rank10_p<={10*a:.4g}")

# BH best case: sort by p_one ascending, ranks 1..k within m=N
order = sorted(rows, key=lambda r: r["p1"])
for N in Ns:
    qs = [None] * len(order); run = 1.0
    for i in range(len(order) - 1, -1, -1):
        run = min(run, N / (i + 1) * order[i]["p1"]); qs[i] = min(1.0, run)
    surv_b = sum(1 for r in order if min(1.0, N * r["p1"]) < 0.05)
    surv_bh = sum(1 for q in qs if q < 0.05)
    print(f"\nCORRECT N={N} bonf_survivors={surv_b}/{len(order)} BH_bestcase_survivors={surv_bh}/{len(order)}")
    for i, r in enumerate(order):
        print(f"  rank{i+1} {r['name']} p_one={r['p1']:.6g} bonf_p={min(1.0,N*r['p1']):.6g} BHbest_q={qs[i]:.6g} maxN_bonf={math.floor(0.05/r['p1'])} maxN_BH_at_this_rank={math.floor(0.05*(i+1)/r['p1'])}")

# naive BH within selected subset (invalid, for contrast)
k = len(order); qs = [None] * k; run = 1.0
for i in range(k - 1, -1, -1):
    run = min(run, k / (i + 1) * order[i]["p1"]); qs[i] = min(1.0, run)
print(f"\nNAIVE_BH_within_selected_k={k} INVALID_selection_biased survivors={sum(1 for q in qs if q<0.05)}")
for i, r in enumerate(order): print(f"  rank{i+1} {r['name']} naive_q={qs[i]:.6g}")

print("\nNOTE two-sided p doubles t-based p (placebo unchanged); conclusions unchanged if bonf_p_two>=0.05 for all at N>=15000:")
for r in order[:6]: print(f"  {r['name']} bonf_p_two_N15000={min(1.0,15000*r['p2']):.6g}")
print("DONE")
