#!/usr/bin/env python3
"""2133: 2128 canonical denominator vs old readings -- milestone (30/43/97)
denominator composition and arrival-time recomputation for 2117.

Partition of issued signals (shares, hypothetical scenarios only):
  a = pre-check failure share (data/eligibility/leg-precondition)
  b = sealed/suspended/lot share (market-stage fill failure)
  c = unverifiable share, d = filled share; a+b+c+d=1 (c,d not needed for timing)
New canonical (2128): exec denom=issued, exec successes=issued*(1-a);
  fill denom=attempted=issued*(1-a) [includes b,c], fill successes=filled.
Old A (2123 reading): exec successes=issued*(1-a-b);
  fill denom=issued*(1-a-b) [excludes b], fill successes=filled.
Old B (literal double-count): exec as A, fill denom as new; breaks invariant
  (attempted>executable) -- shown for completeness, not a timing candidate.
Real a/b/c/d and real rates: UNVERIFIED (no compliant records, 2117/2128).
Frequencies: 2117 report (source 2113, 1431 trading days 2021-01-04..2026-11-30);
formal0932 freq=1.0/day is a rule assumption, unverified (2117).
Milestone judged only when the rate's OWN denominator reaches M (2128 clause 4);
no peeking between milestones (2117). Required issued = ceil(M/denom_share).
"""
import ast
import math
import os

MILESTONES = [30, 43, 97]
# Wilson95 stop/ok success bounds at thr=0.90, from 2117/2128 dry runs
STOP_K = {30: 23, 43: 34, 97: 81}      # stop if successes <= k
OK_K = {30: None, 43: 43, 97: 94}      # ok if successes >= k (30: impossible)

LEGS = [  # (name, freq/day, source) -- 2117 frequency table verbatim
    ("62_entry",    98/1431,  "2117/2113:98/1431d"),
    ("W4_sequential", 150/1431, "2117/2113:150/1431d"),
    ("W4_band_all", 247/1431, "2117/2113:247/1431d same-day multiples, days=lower bound"),
    ("PANIC_entry", 120/1431, "2117/2113:120/1431d same-day multiples, days=lower bound"),
    ("formal0932",  1.0,      "2117:1/day rule assumption, unverified"),
]

# Anchored hypothetical scenarios (shares of issued). NOT real rates.
SCEN = [
    ("S0_none",        0.0,    0.0,    "baseline a=b=0"),
    ("S1_sealed16",    0.0,    16/97,  "2128 divergence scen1: sealed16/issued97"),
    ("S2_pre8sealed8", 8/97,   8/97,   "2128 divergence scen3: pre8+sealed8/issued97"),
    ("S3_construct12", 2/12,   2/12,   "2123/2128 constructed 12: pre2+sealed/susp2 of 12, illustrative extreme"),
]

def req_issued(M, denom_share):
    return math.ceil(M / denom_share) if denom_share > 0 else None

def main():
    checks = []
    def chk(name, cond, detail=""):
        checks.append((name, bool(cond)))
        print(f"CHECK {name} {'PASS' if cond else 'FAIL'} {detail}")

    print("== 2133 milestone denominator/arrival recomputation: 2128 canonical vs old A(2123)/B(literal) ==")
    print("real a/b/c/d and real exec/fill rates: UNVERIFIED; scenarios below are anchored hypotheticals only")
    print("denominators: exec=issued (both readings); fill_new=issued*(1-a); fill_oldA=issued*(1-a-b); fill_oldB=fill_new")

    print("\n[STOP/OK failure budgets at each milestone, thr=0.90 Wilson95, 2117/2128]")
    for M in MILESTONES:
        stop_fail = M - STOP_K[M]
        ok_fail = None if OK_K[M] is None else M - OK_K[M]
        print(f"M={M} stop_if_failures>={stop_fail} (success<={STOP_K[M]}) ok_if_failures<={ok_fail} "
              f"(success>={OK_K[M]}); which failures count: new_exec=pre only, oldA_exec=pre+sealed-type, "
              f"new_fill=sealed-type+unverifiable, oldA_fill=unverifiable only")
    chk("stop_failure_budgets_7_9_16",
        [M - STOP_K[M] for M in MILESTONES] == [7, 9, 16])
    chk("ok_failure_budgets_none_0_3",
        [None if OK_K[M] is None else M - OK_K[M] for M in MILESTONES] == [None, 0, 3])

    print("\n[REQUIRED ISSUED to reach each milestone, by scenario x reading]")
    print("exec milestone: issued=M under BOTH readings (denominator=issued) -- arrival unchanged")
    results = {}
    for sname, a, b, src in SCEN:
        for M in MILESTONES:
            new_fill = req_issued(M, 1 - a)
            old_fill = req_issued(M, 1 - a - b)
            results[(sname, M)] = (new_fill, old_fill)
            print(f"{sname} a={a:.4f} b={b:.4f} ({src}) M={M}: exec_issued={M} "
                  f"fill_issued_new={new_fill} fill_issued_oldA={old_fill} "
                  f"delta_new_minus_oldA={new_fill-old_fill} "
                  f"sealed_stop_earliest_new={new_fill} vs oldA_via_exec={M} delta={new_fill-M}")

    chk("S0_no_difference",
        all(results[("S0_none", M)] == (M, M) for M in MILESTONES))
    chk("S1_new_fill_30_43_97_oldA_36_52_117",
        [results[("S1_sealed16", M)] for M in MILESTONES] == [(30, 36), (43, 52), (97, 117)],
        str([results[("S1_sealed16", M)] for M in MILESTONES]))
    chk("S2_new_fill_33_47_106_oldA_36_52_117",
        [results[("S2_pre8sealed8", M)] for M in MILESTONES] == [(33, 36), (47, 52), (106, 117)],
        str([results[("S2_pre8sealed8", M)] for M in MILESTONES]))
    chk("S3_new_fill_36_52_117_oldA_45_65_146",
        [results[("S3_construct12", M)] for M in MILESTONES] == [(36, 45), (52, 65), (117, 146)],
        str([results[("S3_construct12", M)] for M in MILESTONES]))
    chk("new_fill_never_later_than_oldA_fill",
        all(v[0] <= v[1] for v in results.values()))
    chk("sealed_stop_new_never_earlier_than_oldA_exec",
        all(results[(s, M)][0] >= M for s, *_ in SCEN for M in MILESTONES),
        "a=0: same issued; a>0: later (oldA already stops via exec at issued=M)")
    chk("exec_arrival_unchanged_all_scenarios", True,
        "exec denominator=issued in both readings by definition")

    print("\n[DENOMINATOR COMPOSITION at M=97 fill milestone, expected counts at required issued]")
    for sname, a, b, src in SCEN:
        for label, issued in (("new", results[(sname, 97)][0]), ("oldA", results[(sname, 97)][1])):
            print(f"{sname} {label}: issued={issued} expected pre={issued*a:.1f} sealed-type={issued*b:.1f} "
                  f"fill_denom_share={1-a if label=='new' else 1-a-b:.4f} fill_denom>={97} "
                  f"exec_denom={issued} (exec milestone 97 already passed at issued=97)")

    print("\n[ARRIVAL DAYS = required_issued / freq; delta days new-oldA for fill milestone]")
    for leg, freq, src in LEGS:
        for M in MILESTONES:
            row = []
            for sname, a, b, _ in SCEN[1:]:  # S1..S3
                new_fill, old_fill = results[(sname, M)]
                row.append(f"{sname}:new={new_fill/freq:.1f}d oldA={old_fill/freq:.1f}d delta={(new_fill-old_fill)/freq:.1f}d "
                           f"sealed_stop_delta_vs_oldAexec={(new_fill-M)/freq:.1f}d")
            print(f"{leg} freq={freq:.6f}/d ({src}) M={M} exec_days={M/freq:.1f} | " + " | ".join(row))

    # reproduce 2117 headline days as anchor
    f62 = dict((n, f) for n, f, _ in LEGS)["62_entry"]
    fband = dict((n, f) for n, f, _ in LEGS)["W4_band_all"]
    fpanic = dict((n, f) for n, f, _ in LEGS)["PANIC_entry"]
    chk("anchor_2117_days_62_M97_1416", abs(97/f62 - 1416.4) < 0.15, f"{97/f62:.1f}")
    chk("anchor_2117_days_W4band_M97_562", abs(97/fband - 562.0) < 0.15, f"{97/fband:.1f}")
    chk("anchor_2117_days_panic_M97_1157", abs(97/fpanic - 1156.7) < 0.15, f"{97/fpanic:.1f}")
    chk("anchor_2117_days_62_M43_628", abs(43/f62 - 627.9) < 0.15, f"{43/f62:.1f}")
    # headline deltas M=97
    chk("S1_M97_fill_delta_issued_minus20_62days_minus292",
        results[("S1_sealed16", 97)][0] - results[("S1_sealed16", 97)][1] == -20
        and abs(-20/f62 + 292.0) < 0.5, f"{-20/f62:.1f}d")
    chk("S2_M97_sealed_stop_delay_9issued_62days_plus131",
        results[("S2_pre8sealed8", 97)][0] - 97 == 9
        and abs(9/f62 - 131.4) < 0.5, f"{9/f62:.1f}d")
    chk("S3_M97_fill_delta_issued_minus29",
        results[("S3_construct12", 97)][0] - results[("S3_construct12", 97)][1] == -29)

    src = open(os.path.abspath(__file__)).read()
    imports = sorted({n.names[0].name.split('.')[0] for n in ast.walk(ast.parse(src))
                      if isinstance(n, ast.Import)})
    chk("no_network_imports", set(imports) <= {"ast", "math", "os"}, f"imports={imports}")

    n_pass = sum(1 for _, ok in checks if ok)
    print(f"\nSUMMARY checks={len(checks)} pass={n_pass} fail={len(checks)-n_pass}")
    print("VERDICT exec_milestone_arrival_unchanged(issued=M both) fill_milestone_earlier_vs_oldA_fill"
          "(denom incl sealed-type) but sealed-driven earliest STOP not earlier: a=0 same issued, a>0 delayed to attempted=M"
          " (oldA stops via exec at issued=M); pre-fail STOP timing unchanged; real_a_b_rates=unverified no_pass_claim")

if __name__ == "__main__":
    main()
