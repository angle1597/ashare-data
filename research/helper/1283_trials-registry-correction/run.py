#!/usr/bin/env python3
"""1283 trials registry + Bonferroni/BH demonstration. Offline, stdlib only.
Parses HELPER_TODO_new.md and batch 1262-1281 reports in parent dir.
Does NOT rerun any strategy; anchor numbers are cited from 1262 report.
"""
import collections, math, os, re, sys

BASE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(BASE)
checks = fails = 0
def check(name, cond):
    global checks, fails
    checks += 1
    if not cond:
        fails += 1
        print(f"FAIL {name}")
    return cond

# ---- TODO registry ----
todo = open(os.path.join(PARENT, "HELPER_TODO_new.md"), encoding="utf-8").read().splitlines()
items = []
for ln in todo:
    m = re.match(r"^(\d+)\.\s", ln)
    if m:
        items.append((int(m.group(1)), "✅" in ln))
ids = [i for i, _ in items]
cnt = collections.Counter(ids)
dups = sorted(k for k, v in cnt.items() if v > 1)
missing = [i for i in range(min(ids), max(ids) + 1) if i not in cnt]
checked = sum(c for _, c in items)
unchecked = [i for i, c in items if not c]
print(f"TODO numbered_lines={len(items)} unique_ids={len(cnt)} id_range={min(ids)}-{max(ids)}")
print(f"TODO checked_lines={checked} unchecked_lines={len(unchecked)} unchecked_ids={unchecked}")
print(f"TODO duplicate_ids={dups} missing_ids={missing}")
print(f"TODO checkmark_chars_total={sum(ln.count(chr(0x2705)) for ln in todo)} (incl. non-item lines / multiple per line; not an item count)")
check("todo_max_1283", max(ids) == 1283)
check("1282_1283_unchecked", 1282 in unchecked and 1283 in unchecked)

# ---- batch trials from each report's trials line ----
dirs = sorted(d for d in os.listdir(PARENT) if re.match(r"12(6[2-9]|7\d|8[01])_", d))
trials = {}
for d in dirs:
    num = int(d[:4])
    txt = open(os.path.join(PARENT, d, "report.md"), encoding="utf-8").read()
    m = re.search(r"trials\s*=\s*(\d+)", txt)
    check(f"trials_found_{num}", m is not None)
    trials[num] = int(m.group(1))
    # every batch report carries the historical-selection caveat
    check(f"hist15000_caveat_{num}", "15000" in txt)
print("BATCH trials " + " ".join(f"{k}={v}" for k, v in sorted(trials.items())))
print(f"BATCH items={len(trials)} trials_sum={sum(trials.values())} "
      f"descriptive_trials1={sum(1 for v in trials.values() if v==1)} multi_cell={sum(1 for v in trials.values() if v>1)}")
check("batch_20_items", len(trials) == 20 and set(trials) == set(range(1262, 1282)))

# ---- extractable p-values: 1272 distinct reported p (incl. slash lists) ----
r1272 = open(os.path.join(PARENT, "1272_cold-random1000", "report.md"), encoding="utf-8").read()
p1272 = sorted({float(x) for grp in re.findall(r"p=((?:0\.\d+/)*0\.\d+)", r1272)
                for x in grp.split("/")})
print(f"P1272 distinct_n={len(p1272)} values={['%.4f'%p for p in p1272]}")

# ---- paired weekly-diff t medians across batch (verified verbatim in reports) ----
t_readings = [  # (item, label, t, verbatim fragment that must exist in that report)
    (1269, "mktcap-asc", -0.15, "11/30、−0.15"), (1269, "mktcap-desc", -0.88, "2/30、−0.88"),
    (1269, "amt20-asc", 0.11, "17/30、0.11"), (1269, "amt20-desc", 0.14, "17/30、0.14"),
    (1274, "eps-filter", 0.19, "t中位0.19"), (1274, "np-filter", 0.21, "t中位0.21"),
    (1274, "ann-filter", 0.23, "t中位0.23"),
    (1280, "streak-stop", 0.63, "配对周差t中位0.63"), (1280, "dd-stop", -0.35, "配对周差t中位-0.35"),
    (1281, "industry-cap", 0.27, "周log差t中位0.27"),
]
dir_of = {int(d[:4]): d for d in dirs}
for num, label, t, frag in t_readings:
    txt = open(os.path.join(PARENT, dir_of[num], "report.md"), encoding="utf-8").read()
    check(f"t_verbatim_{num}_{label}", frag in txt)
# two-sided normal approx p from t (df~296 weekly; seed-median t is NOT a formal
# test statistic -- conversion is demonstration only, labelled as such)
def p_from_t(t):
    return math.erfc(abs(t) / math.sqrt(2))
t_p = [(num, label, t, p_from_t(t)) for num, label, t, _ in t_readings]
for num, label, t, p in t_p:
    print(f"TPAIR item={num} {label} t={t:+.2f} p_norm_approx={p:.4f}")

# ---- Bonferroni / BH ----
def bonf(ps):
    m = len(ps); return [min(1.0, p * m) for p in ps]
def bh(ps):
    m = len(ps); order = sorted(range(m), key=lambda i: ps[i])
    adj = [0.0] * m; run = 1.0
    for rank in range(m, 0, -1):
        i = order[rank - 1]
        run = min(run, ps[i] * m / rank)
        adj[i] = min(1.0, run)
    return adj

def family(name, labelled_ps):
    ps = [p for _, p in labelled_ps]
    b, h = bonf(ps), bh(ps)
    print(f"FAMILY {name} m={len(ps)} bonf_alpha={0.05/len(ps):.6f} "
          f"raw_sig05={sum(p<0.05 for p in ps)} bonf_sig05={sum(p<0.05 for p in b)} bh_sig05={sum(p<0.05 for p in h)}")
    for (lab, p), pb, ph in sorted(zip(labelled_ps, b, h), key=lambda x: x[0][1]):
        print(f"  {lab} p={p:.4f} bonf_adj={pb:.4f} bh_adj={ph:.4f}")
    return ps

famA = family("A_1272_distinct_p", [(f"1272_p{i+1}", p) for i, p in enumerate(p1272)])
famB = family("B_batch_paired_t_approx", [(f"{n}_{l}", p) for n, l, _, p in t_p])
famC = family("C_A_plus_B", [(f"1272_p{i+1}", p) for i, p in enumerate(p1272)] +
              [(f"{n}_{l}", p) for n, l, _, p in t_p])

# ---- sensitivity: smallest observed p under larger trial counts ----
pmin = min(p1272)
print(f"SENS pmin={pmin:.4f} (1272 weekly-t vs elig-random)")
for m, lab in [(sum(trials.values()), "batch1262-1281_trials"),
               (checked, "checked_TODO_lines_illustrative"),
               (15000, "historical_param_sets_LESSONS"),
               (15000 + sum(trials.values()), "naive_sum_INVALID_see_report")]:
    print(f"SENS m={m} {lab} bonf_alpha={0.05/m:.8f} bonf_adj_pmin={min(1.0,pmin*m):.4f} "
          f"expected_false_pos_at_0.05={0.05*m:.2f}")
check("pmin_bonf_batch_nonsig", min(1.0, pmin * sum(trials.values())) >= 0.05)
check("no_bh_sig_familyC", all(p >= 0.05 for p in bh(famC)))
print("ANCHOR cited_from_1262 final_median_0.5pct=1.9978 weekly_t_self=1.35 vs_eq=1.10 (not rerun here)")
print(f"SUMMARY1283 todo_checked={checked}/{len(items)} batch_trials={sum(trials.values())} "
      f"p1272_distinct={len(p1272)} paired_t={len(t_p)} checks={checks} fails={fails}")
sys.exit(1 if fails else 0)
