#!/usr/bin/env python3
"""736 bench层级机械成分构成: frozen printed numbers from 731 output.txt only.
No panel rerun, no new params. bench = entry-date level (lvl t->t+10)."""
from collections import Counter
from itertools import combinations, product
import statistics as st

# Frozen EV731 rows: (week, entry_date, code, net@0.5%, bench%)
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
W = {w:[e for e in EV if e[0]==w] for w in ("2026-W01","2025-W05","2025-W27")}

def mean(x): return sum(x)/len(x)

# --- anchors vs 731 STAT731/PAIR731/ANCHOR726_CHECK (tol 0.002pp, printed rounding) ---
anchors = {  # week: (net_mean, bench_mean, bench_range, entry_days)
    "2026-W01": (2.164, 5.083, 0.387, 2),
    "2025-W05": (1.773, 4.003, 0.000, 1),
    "2025-W27": (1.612, 2.214, 1.529, 3),
}
for w,(nm,bm,br,days) in anchors.items():
    ev=W[w]; nets=[e[3] for e in ev]; ben=[e[4] for e in ev]
    assert abs(mean(nets)-nm)<0.002 and abs(mean(ben)-bm)<0.002, w
    assert abs((max(ben)-min(ben))-br)<0.002, w
    assert len({e[1] for e in ev})==days, w
    # mechanical identity: same entry date => identical bench
    by={}
    for e in ev: by.setdefault(e[1],set()).add(e[4])
    assert all(len(v)==1 for v in by.values()), w
bdiff = mean([e[4] for e in W["2026-W01"]]) - mean([e[4] for e in W["2025-W05"]])
ndiff = mean([e[3] for e in W["2026-W01"]]) - mean([e[3] for e in W["2025-W05"]])
assert abs(bdiff-1.079)<0.002 and abs(ndiff-0.392)<0.002
cross=[a[4]-b[4] for a,b in product(W["2026-W01"],W["2025-W05"])]
assert len(cross)==9 and all(d>0 for d in cross)
assert abs(min(cross)-0.822)<0.002 and abs(max(cross)-1.208)<0.002
print("ANCHOR731_CHECK net_diff_pp=%+.3f bench_diff_pp=%+.3f cross_bench_pos=9/9 cross_range_pp=[%+.3f,%+.3f] tol=0.002 OK"
      % (ndiff,bdiff,min(cross),max(cross)))
print("FUNNEL736 inherited726: 7923->2502->358->325->210->209->27wk/197->Q1 7wk/20->rest6 17->posnet3wk/10->top2 2wk/6 (rem1 1wk/4 bg); trials_new_params=0")

# --- per-week day structure ---
for w in ("2026-W01","2025-W05","2025-W27"):
    ev=W[w]; days=Counter(e[1] for e in ev)
    day_bench={d:next(e[4] for e in ev if e[1]==d) for d in days}
    ben=[e[4] for e in ev]
    ev_mean=mean(ben); day_mean=mean(list(day_bench.values()))
    pairs=list(combinations(ev,2))
    same=[p for p in pairs if p[0][1]==p[1][1]]
    print("DAY736 %s events=%d entry_days=%d day_counts=%s distinct_bench=%d bench_event_mean=%+.3f%% bench_day_equal_mean=%+.3f%% weighting_gap_pp=%+.3f within_range_pp=%.3f within_pairs=%d same_day_pairs=%d (%.1f%%, bench_diff=0 by construction) cross_day_pairs=%d"
          % (w,len(ev),len(days),dict(sorted(days.items())),len(set(ben)),ev_mean,day_mean,ev_mean-day_mean,
             max(ben)-min(ben),len(pairs),len(same),100*len(same)/len(pairs),len(pairs)-len(same)))
    # same-day net spread (stock-level contrast: net differs where bench cannot)
    for d in sorted(days):
        if days[d]>1:
            nets=[e[3] for e in ev if e[1]==d]
            print("SAMEDAY736 %s %s n=%d bench=%+.3f%% (single value) net_range_pp=%.3f net_values=%s"
                  % (w,d,days[d],day_bench[d],max(nets)-min(nets),["%+.3f"%x for x in nets]))

# --- cross-week separation reduced to day-level comparisons ---
a,b=W["2026-W01"],W["2025-W05"]
day_a={e[1]:e[4] for e in a}; day_b={e[1]:e[4] for e in b}
day_cross=[(da,db,va-vb) for da,va in sorted(day_a.items()) for db,vb in sorted(day_b.items())]
vals=Counter(round(d,3) for d in cross)
print("CROSS736 event_pairs=9 distinct_diff_values=%d diff_value_counts=%s day_level_comparisons=%d (%d W01 days x %d W05 day) day_diffs_pp=%s all_pos=%s"
      % (len(vals),dict(sorted(vals.items())),len(day_cross),len(day_a),len(day_b),
         ["%+.3f"%d for _,_,d in day_cross],all(d>0 for _,_,d in day_cross)))
ev_gap=mean([e[4] for e in a])-mean([e[4] for e in b])
day_gap=mean(list(day_a.values()))-mean(list(day_b.values()))
print("GAP736 bench_gap_event_weighted_pp=%+.3f bench_gap_day_equal_pp=%+.3f weighting_inflation_pp=%+.3f weighting_share_of_gap=%.1f%% day_level_share=%.1f%%"
      % (ev_gap,day_gap,ev_gap-day_gap,100*(ev_gap-day_gap)/ev_gap,100*day_gap/ev_gap))

# --- variance decomposition across top2 6 events: between-week vs within-week(=between-day) ---
allb=[e[4] for e in a+b]; grand=mean(allb)
ss_tot=sum((x-grand)**2 for x in allb)
ss_between=sum(len(W[w])*(mean([e[4] for e in W[w]])-grand)**2 for w in ("2026-W01","2025-W05"))
ss_within=ss_tot-ss_between
# within-week SS split: within-day SS is identically 0; all within SS is between-day
ss_within_day=0.0
for w in ("2026-W01","2025-W05"):
    for d in {e[1] for e in W[w]}:
        vals_d=[e[4] for e in W[w] if e[1]==d]
        ss_within_day+=sum((x-mean(vals_d))**2 for x in vals_d)
print("VAR736 top2_events=6 distinct_bench_values=%d ss_total=%.4f ss_between_weeks=%.4f (%.1f%%) ss_within_weeks=%.4f (%.1f%%) ss_within_day=%.4f (0 by construction) bench_df_within_W01=%d bench_df_within_W05=%d"
      % (len(set(allb)),ss_tot,ss_between,100*ss_between/ss_tot,ss_within,100*ss_within/ss_tot,
         ss_within_day,len(day_a)-1,len(day_b)-1))
# net contrast: same decomposition for net (stock-level, within-day SS > 0)
alln=[e[3] for e in a+b]; gn=mean(alln)
ssn_tot=sum((x-gn)**2 for x in alln)
ssn_within_day=0.0
for w in ("2026-W01","2025-W05"):
    for d in {e[1] for e in W[w]}:
        vals_d=[e[3] for e in W[w] if e[1]==d]
        ssn_within_day+=sum((x-mean(vals_d))**2 for x in vals_d)
print("VAR736_NET ss_total=%.4f ss_within_day=%.4f (%.1f%% of total; bench=0.0%%) net_within_range_pp W01=3.011 W05=1.780 vs bench 0.387/0.000"
      % (ssn_tot,ssn_within_day,100*ssn_within_day/ssn_tot))

# --- range vs entry-day count (incl rem1 bg): range can only grow with days ---
for w in ("2025-W05","2026-W01","2025-W27"):
    ev=W[w]; ben=[e[4] for e in ev]
    print("RANGE736 %s entry_days=%d events=%d bench_within_range_pp=%.3f bench_sd_pp=%.3f"
          % (w,len({e[1] for e in ev}),len(ev),max(ben)-min(ben),st.pstdev(ben) if len(ben)>1 else 0.0))
print("MECH736 separation_9of9 reduces to 2 day-level diffs (+1.208 x6 pairs, +0.822 x3 pairs); W05 within_range=0 forced by 1 entry day (0 df), not tightness evidence; effective bench obs = 2 vs 1 days, not 3 vs 3 events")
print("TRIALS 736: 0 new parameters/filters/thresholds; day-count/weighting/variance decomposition is descriptive arithmetic on frozen 731 printed rows")
print("NOTE736 descriptive only; bench is entry-date level (lvl t->t+10, 635 approx, ignores exit deferral) so same-day bench identity is definitional; ex-post top2 split, selection bias, no significance; no同期随机 control (未核实); survivorship/delisted inherited 9y panel (未核实). Paper only, no rule/candidate claimed.")
print("DONE736")
