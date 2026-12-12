#!/usr/bin/env python3
"""741 bench方差分解净对照构成: frozen printed rows from 731/736 only.
Three-level SS decomposition (between-week / between-day-within-week /
within-day) for bench vs net, per week (top2 + rem1) and pooled.
No panel rerun, no new params. bench = entry-date level (lvl t->t+10),
so bench within-day SS is 0 by construction; net is stock-level."""
from collections import defaultdict

# Frozen EV731 rows: (week, entry_date, code, net@0.5%, bench%) -- same as 736
EV = [
    ("2026-W01","2025-12-29","sh605128", 0.711, 5.212),
    ("2026-W01","2025-12-29","sz001277", 2.061, 5.212),
    ("2026-W01","2025-12-31","sz001282", 3.721, 4.825),
    ("2025-W05","2025-01-27","sh600540", 1.299, 4.003),
    ("2025-W05","2025-01-27","sz000510", 2.899, 4.003),
    ("2025-W05","2025-01-27","sz000638", 1.119, 4.003),
    ("2025-W27","2025-06-30","sz001256", 0.227, 2.964),
    ("2025-W27","2025-07-01","sz003028", 0.311, 1.435),
    ("2025-W27","2025-07-03","sz000877", 4.763, 2.228),
    ("2025-W27","2025-07-03","sz001333", 1.147, 2.228),
]
WEEKS = ("2026-W01", "2025-W05", "2025-W27")
W = {w: [e for e in EV if e[0] == w] for w in WEEKS}
IDX = {"net": 3, "bench": 4}

def mean(x): return sum(x) / len(x)
def ss(x):
    m = mean(x); return sum((v - m) ** 2 for v in x)

def decomp(events, var):
    """3-level SS: between-week + between-day(within week) + within-day = total.
    Event-weighted throughout. Returns dict."""
    i = IDX[var]
    vals = [e[i] for e in events]; grand = mean(vals)
    weeks = sorted({e[0] for e in events})
    ss_bw = ss_bd = ss_wd = 0.0
    for w in weeks:
        ev = [e for e in events if e[0] == w]
        wm = mean([e[i] for e in ev])
        ss_bw += len(ev) * (wm - grand) ** 2
        days = defaultdict(list)
        for e in ev: days[e[1]].append(e[i])
        for d, dv in days.items():
            ss_bd += len(dv) * (mean(dv) - wm) ** 2
            ss_wd += ss(dv)
    tot = ss(vals)
    assert abs(ss_bw + ss_bd + ss_wd - tot) < 1e-9, (var, ss_bw, ss_bd, ss_wd, tot)
    return dict(n=len(events), days=len({(e[0], e[1]) for e in events}),
                distinct=len(set(vals)), tot=tot, bw=ss_bw, bd=ss_bd, wd=ss_wd)

# --- anchors vs 736 printed numbers (tol: SS 0.0005, share 0.05pp) ---
top2 = W["2026-W01"] + W["2025-W05"]
b2, n2 = decomp(top2, "bench"), decomp(top2, "net")
assert abs(b2["tot"] - 1.8494) < 0.0005 and abs(b2["bw"] - 1.7496) < 0.0005
assert abs(100 * b2["bw"] / b2["tot"] - 94.6) < 0.05 and b2["wd"] == 0.0
assert abs(n2["tot"] - 6.6968) < 0.0005 and abs(n2["wd"] - 2.8315) < 0.0005
assert abs(100 * n2["wd"] / n2["tot"] - 42.3) < 0.05
print("ANCHOR736_CHECK bench_ss_tot=%.4f bw=%.4f (%.1f%%) wd=%.4f | net_ss_tot=%.4f wd=%.4f (%.1f%%) OK"
      % (b2["tot"], b2["bw"], 100 * b2["bw"] / b2["tot"], b2["wd"],
         n2["tot"], n2["wd"], 100 * n2["wd"] / n2["tot"]))
print("FUNNEL741 inherited736: 7923->2502->358->325->210->209->27wk/197->Q1 7wk/20->rest6 17->posnet3wk/10->top2 2wk/6 (rem1 1wk/4 bg); trials_new_params=0")

# --- per-week decomposition (within-week SS split: between-day vs within-day) ---
for w in WEEKS:
    for var in ("bench", "net"):
        d = decomp(W[w], var)  # single week: bw=0, tot=bd+wd
        bd_sh = "%.1f%%" % (100 * d["bd"] / d["tot"]) if d["tot"] > 0 else "NA(ss=0)"
        wd_sh = "%.1f%%" % (100 * d["wd"] / d["tot"]) if d["tot"] > 0 else "NA(ss=0)"
        print("WEEK741 %s %s events=%d entry_days=%d distinct=%d ss_within_week=%.4f between_day=%.4f (%s) within_day=%.4f (%s) df_event=%d df_day_level=%d"
              % (w, var, d["n"], d["days"], d["distinct"], d["tot"], d["bd"], bd_sh,
                 d["wd"], wd_sh, d["n"] - 1, d["days"] - 1))

# --- pooled decomposition: top2 and top2+rem1, bench vs net ---
for label, evs in (("top2", top2), ("top2+rem1", EV)):
    for var in ("bench", "net"):
        d = decomp(evs, var)
        print("POOL741 %s %s events=%d entry_days=%d distinct_values=%d ss_tot=%.4f between_week=%.4f (%.1f%%) between_day=%.4f (%.1f%%) within_day=%.4f (%.1f%%) df_event=%d df_distinct=%d"
              % (label, var, d["n"], d["days"], d["distinct"], d["tot"],
                 d["bw"], 100 * d["bw"] / d["tot"], d["bd"], 100 * d["bd"] / d["tot"],
                 d["wd"], 100 * d["wd"] / d["tot"], d["n"] - 1, d["distinct"] - 1))

# --- apples-to-apples: net between-week share after removing within-day layer ---
# bench has no within-day layer by definition; compare bench 94.6% against
# net bw/(tot-wd) (day-level-and-above SS only) as well as net bw/tot.
for label, evs in (("top2", top2), ("top2+rem1", EV)):
    b, n = decomp(evs, "bench"), decomp(evs, "net")
    print("LAYER741 %s bench_bw_share=%.1f%% (wd layer absent by construction) | net_bw_share_of_total=%.1f%% net_bw_share_above_day=%.1f%% (bw/(tot-wd)) net_wd_share=%.1f%%"
          % (label, 100 * b["bw"] / b["tot"], 100 * n["bw"] / n["tot"],
             100 * n["bw"] / (n["tot"] - n["wd"]), 100 * n["wd"] / n["tot"]))

# --- day-equal weighting: collapse to one obs per entry day, redo between share ---
for label, evs in (("top2", top2), ("top2+rem1", EV)):
    for var in ("bench", "net"):
        i = IDX[var]
        day_obs = []  # (week, day mean of var)
        days = defaultdict(list)
        for e in evs: days[(e[0], e[1])].append(e[i])
        for (w, _), dv in sorted(days.items()): day_obs.append((w, mean(dv)))
        vals = [v for _, v in day_obs]; grand = mean(vals); tot = ss(vals)
        bw = sum(len([1 for w2, _ in day_obs if w2 == w]) *
                 (mean([v for w2, v in day_obs if w2 == w]) - grand) ** 2
                 for w in sorted({w for w, _ in day_obs}))
        print("DAYEQUAL741 %s %s day_obs=%d ss_tot_day=%.4f between_week_day=%.4f (%.1f%%) within_week_day=%.4f (%.1f%%)"
              % (label, var, len(day_obs), tot, bw, 100 * bw / tot,
                 tot - bw, 100 * (tot - bw) / tot))

# --- mechanical arithmetic counterfactual (labelled, not an estimate) ---
# If bench total SS carried a within-day layer of the same share as net top2
# (42.3% of total), between-week share would scale by (1-0.423).
wd_share_net = n2["wd"] / n2["tot"]
print("MECH741 bench_bw_share_top2=%.1f%% | scaled_if_wd_layer_at_net_share=%.1f%% (=%.1f%%*(1-%.1f%%), arithmetic counterfactual only) | bench_distinct_values=%d of %d events, df_distinct=%d vs df_event=%d; net_distinct=%d"
      % (100 * b2["bw"] / b2["tot"], 100 * b2["bw"] / b2["tot"] * (1 - wd_share_net),
         100 * b2["bw"] / b2["tot"], 100 * wd_share_net,
         b2["distinct"], b2["n"], b2["distinct"] - 1, b2["n"] - 1, n2["distinct"]))
print("TRIALS 741: 0 new parameters/filters/thresholds; SS decomposition is descriptive arithmetic on frozen 731/736 printed rows")
print("NOTE741 descriptive only; bench within-day SS=0 is definitional (entry-date level), so bench shares are computed on a denominator missing the within-day layer that net carries; ex-post top2 split, selection bias, no significance; no同期随机 control (未核实); survivorship/delisted inherited 9y panel (未核实). Paper only, no rule/candidate claimed.")
print("DONE741")
