#!/usr/bin/env python3
"""733: magnitude composition of 728 window-first-seen new-stock deep trades.
Per-trade net@0.5% values transcribed from 728 output.txt CLASS728/INFLOW728/
PAIRED728 lines (research/helper/728_gap_jump_steps). Descriptive only, no filter.
"""
import itertools, statistics as st
from pathlib import Path

# (entry_date, symbol, net@0.5 %); frame=platform4 (2019-04-10..04-15), jump=04-16..04-17
NEW = [("2019-04-16","sh603801",-12.013),   # CLASS728 04-16 new_stock
       ("2019-04-17","sh603801",-19.243),   # CLASS728 04-17 new_stock (same stock, 2nd trade)
       ("2019-04-17","sz002452",-16.582),
       ("2019-04-17","sh603429",-15.139)]
PLAT = [("2019-04-16","sh603208",-17.569),  # platform repeat_deep
        ("2019-04-16","sh603086",-11.359),
        ("2019-04-16","sh603599",-7.863),
        ("2019-04-17","sh603086",-19.284),
        ("2019-04-17","sz002825",-12.137),
        ("2019-04-17","sh603966",-11.637),
        ("2019-04-17","sh603599",-9.751)]
PRIOR_NONDEEP = [("2019-04-16","sz002735",-10.377)]  # 12th jump deep trade, for rank context

def vals(x): return [r[2] for r in x]
def mean(x): return st.mean(vals(x))
def med(x): return st.median(vals(x))

lines=[]
def p(s=""): lines.append(s); print(s)

p("== 733 GAP JUMP FIRST-SEEN NEW-STOCK MAGNITUDE COMPOSITION (net@0.5%, deep<=-5%, descriptive only) ==")
p("SOURCE728 research/helper/728_gap_jump_steps output.txt CLASS728_JUMP2/CLASS728/INFLOW728/PAIRED728; values 3-decimal as printed there")
nm, pm = mean(NEW), mean(PLAT)
assert abs(nm - (-15.744)) < 0.001, nm          # 728 anchor
assert abs(pm - (-12.800)) < 0.001, pm          # 728 anchor
assert abs(med(NEW) - (-15.861)) < 0.001 and abs(med(PLAT) - (-11.637)) < 0.001
p(f"ANCHOR733 new_mean={nm:.3f}% (728 -15.744%) plat_repeat_deep_mean={pm:.3f}% (728 -12.800%) gap={nm-pm:.3f}pp assert OK")
for name,x in [("NEW",NEW),("PLAT_REPEAT_DEEP",PLAT)]:
    v=vals(x)
    p(f"POOL733 {name} n={len(x)} unique_stocks={len(set(r[1] for r in x))} mean={mean(x):.3f}% med={med(x):.3f}% min={min(v):.3f}% max={max(v):.3f}% range={max(v)-min(v):.3f}pp sd_sample={st.stdev(v):.3f}pp sum={sum(v):.3f}pp")
p(f"GAP733 mean_gap={nm-pm:.3f}pp median_gap={med(NEW)-med(PLAT):.3f}pp new_deeper_than_plat_mean={sum(1 for r in NEW if r[2]<pm)}/4 new_deeper_than_plat_med={sum(1 for r in NEW if r[2]<med(PLAT))}/4")

p("-- per-trade new vs platform same-day / pooled --")
for d,s,v in NEW:
    same=[r for r in PLAT if r[0]==d]
    p(f"TRADE733 NEW {d} {s} net={v:.3f}% excess_vs_plat_pooled_mean={v-pm:+.3f}pp excess_vs_plat_sameday_mean={v-mean(same):+.3f}pp plat_sameday_n={len(same)} plat_sameday_mean={mean(same):.3f}% plat_sameday_med={med(same):.3f}% deeper_than_sameday_plat={sum(1 for r in same if v<r[2])}/{len(same)}")
for d,s,v in PLAT:
    p(f"TRADE733 PLAT {d} {s} net={v:.3f}% excess_vs_plat_pooled_mean={v-pm:+.3f}pp")

p("-- leave-one-out (single-extreme test) --")
for r in NEW:
    rest=[q for q in NEW if q is not r]
    p(f"LOO733 drop_new {r[0]} {r[1]} {r[2]:.3f}% rest_n=3 rest_mean={mean(rest):.3f}% rest_med={med(rest):.3f}% gap_vs_plat={mean(rest)-pm:.3f}pp")
for r in PLAT:
    rest=[q for q in PLAT if q is not r]
    p(f"LOO733 drop_plat {r[0]} {r[1]} {r[2]:.3f}% rest_n=6 rest_mean={mean(rest):.3f}% gap_new_vs_rest={nm-mean(rest):.3f}pp")
# excess decomposition
exc=[(r, r[2]-pm) for r in NEW]; tot=sum(e for _,e in exc)
for r,e in sorted(exc,key=lambda t:t[1]):
    p(f"EXCESS733 {r[0]} {r[1]} excess={e:+.3f}pp share_of_total_excess_sum={e/tot*100:.1f}% (total {tot:.3f}pp over 4 trades)")
p(f"COUNTERFACT733 replace_deepest_new(-19.243) with plat_mean({pm:.3f}): new_mean={(sum(vals(NEW))+19.243+pm)/4:.3f}% gap={(sum(vals(NEW))+19.243+pm)/4-pm:.3f}pp")
p(f"COUNTERFACT733 replace_deepest_new with shallowest_new(-12.013): new_mean={(sum(vals(NEW))+19.243-12.013)/4:.3f}%")

p("-- entry-day composition / day-mix standardization --")
for d in ["2019-04-16","2019-04-17"]:
    a=[r for r in NEW if r[0]==d]; b=[r for r in PLAT if r[0]==d]
    p(f"DAY733 {d} new_n={len(a)} new_mean={mean(a):.3f}% new_med={med(a):.3f}% plat_n={len(b)} plat_mean={mean(b):.3f}% plat_med={med(b):.3f}% mean_gap={mean(a)-mean(b):+.3f}pp")
new_std_platmix = (3/7)*mean([r for r in NEW if r[0]=="2019-04-16"]) + (4/7)*mean([r for r in NEW if r[0]=="2019-04-17"])
plat_std_newmix = (1/4)*mean([r for r in PLAT if r[0]=="2019-04-16"]) + (3/4)*mean([r for r in PLAT if r[0]=="2019-04-17"])
p(f"DAYMIX733 new_day_share_0417=3/4=75.0% plat_day_share_0417=4/7=57.1% new_reweighted_to_plat_daymix={new_std_platmix:.3f}% gap={new_std_platmix-pm:.3f}pp plat_reweighted_to_new_daymix={plat_std_newmix:.3f}% gap={nm-plat_std_newmix:.3f}pp simple_avg_of_day_gaps={( (mean([r for r in NEW if r[0]=='2019-04-16'])-mean([r for r in PLAT if r[0]=='2019-04-16'])) + (mean([r for r in NEW if r[0]=='2019-04-17'])-mean([r for r in PLAT if r[0]=='2019-04-17'])) )/2:.3f}pp")

p("-- unique-stock view (sh603801 counted twice in the 4) --")
first=[NEW[0],NEW[2],NEW[3]]
p(f"UNIQUE733 first_appearance_only n=3 mean={mean(first):.3f}% med={med(first):.3f}% gap_vs_plat={mean(first)-pm:.3f}pp trades={[(r[0],r[1],r[2]) for r in first]}")
bystock={}
for _,s,v in NEW: bystock.setdefault(s,[]).append(v)
stock_means=[st.mean(v) for v in bystock.values()]
p(f"UNIQUE733 per_stock_mean_of_means n_stocks=3 mean={st.mean(stock_means):.3f}% stock_means={ {k:round(st.mean(v),3) for k,v in bystock.items()} } sh603801_second_minus_first={-19.243-(-12.013):.3f}pp (adjacent-day, 9/10 holding days overlap per 728)")

p("-- rank within jump deep 12 (incl. prior_nondeep sz002735 -10.377%) --")
all12=sorted([(v,d,s,"NEW") for d,s,v in NEW]+[(v,d,s,"PLAT") for d,s,v in PLAT]+[(v,d,s,"PRIOR_NONDEEP") for d,s,v in PRIOR_NONDEEP])
for i,(v,d,s,c) in enumerate(all12,1):
    p(f"RANK733 {i}/12 {d} {s} {c} net={v:.3f}%")
p(f"RANK733 new_in_deepest5={sum(1 for v,d,s,c in all12[:5] if c=='NEW')}_of_top5 new_ranks={[i for i,(v,d,s,c) in enumerate(all12,1) if c=='NEW']}")

p("-- cost sensitivity (uniform shift, classification unchanged: shallowest plat -7.863% still deep at 0.25%) --")
for cost,shift in [(0.25,0.25),(0.5,0.0),(1.0,-0.5)]:
    p(f"COST733 cost={cost:.2f}% new_mean={nm+shift:.3f}% plat_mean={pm+shift:.3f}% gap={nm-pm:.3f}pp (gap invariant under uniform cost shift)")

# exact permutation over the 11 trades, descriptive only (trades not independent)
v11=vals(NEW)+vals(PLAT); obs=nm-pm; cnt=tot=0
for idx in itertools.combinations(range(11),4):
    a=[v11[i] for i in idx]; b=[v11[i] for i in range(11) if i not in idx]
    tot+=1; cnt += (st.mean(a)-st.mean(b) <= obs+1e-12)
p(f"PERM733 exact_label_permutation n=4v7 combos={tot} share_with_gap<={obs:.3f}pp: {cnt}/{tot}={cnt/tot:.3f} (descriptive only; adjacent-day trades share 9/10 holding days, not independent, not a significance claim)")
p("TRIALS733 1 descriptive composition of 728 new-stock 4 vs platform repeat-deep 7, 0 new params fitted, 0 filters derived, no param scan")
p("NOTE733 single event, new n=4 trades / 3 unique stocks (sh603801 twice), platform n=7/5 unique; window-first-seen only, out-of-window history unverified (未核实); survivorship/delisted unverified (未核实). Descriptive only, no filter, no candidate, paper only.")
p("DONE733")
Path(__file__).with_name("output.txt").write_text("\n".join(lines)+"\n",encoding="utf-8")
