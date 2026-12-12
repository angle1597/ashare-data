# 754 frozen 749 peaks; denom-effect composition, descriptive only, 0 new params
import statistics, math
peaks=[("2021",0.0237),("2025",0.5468),("2023",1.1852),("2018",1.3762),("2026",1.5950),("2024",2.4188),("2020",5.1985),("2019",5.7417)]
steps=[(peaks[i],peaks[i+1]) for i in range(7)]
med=statistics.median([p[1] for p in peaks])  # 1.4856
rows=[]
for i,((ya,a),(yb,b)) in enumerate(steps,1):
    r=b/a; r_med=1+(b-a)/med; eff=r/r_med
    rows.append(dict(step=i,ya=ya,yb=yb,a=a,b=b,gap=b-a,r=r,r_med=r_med,eff=eff,med_over_a=med/a))
# anchors vs 749 output.txt (3dp)
exp_eff=[17.063,1.516,1.029,1.010,0.976,0.749,0.809]
assert all(abs(round(x['eff'],3)-e)<0.0015 for x,e in zip(rows,exp_eff)), [round(x['eff'],3) for x in rows]
print(f"ANCHOR754 median_peak={med:.4f}pp eff_first={rows[0]['eff']:.3f}x eff_rest_min={min(x['eff'] for x in rows[1:]):.3f}x eff_rest_max={max(x['eff'] for x in rows[1:]):.3f}x matches_749=True")
print("FUNNEL754 frozen 8 peaks/7 steps (734/739/744/749), 2022 NA excluded; trials_new_params=0")
def ranks_desc(vals):
    order=sorted(range(len(vals)),key=lambda i:-vals[i]); r=[0]*len(vals)
    for k,i in enumerate(order,1): r[i]=k
    return r
def ranks_asc(vals):
    order=sorted(range(len(vals)),key=lambda i:vals[i]); r=[0]*len(vals)
    for k,i in enumerate(order,1): r[i]=k
    return r
start_rank=ranks_asc([x['a'] for x in rows]); eff_rank=ranks_desc([x['eff'] for x in rows])
for x,sr,er in zip(rows,start_rank,eff_rank):
    print(f"STEP754 step{x['step']} {x['ya']}({x['a']:.4f})->{x['yb']}({x['b']:.4f}) gap={x['gap']:.4f}pp start_rank_asc={sr}/7 median_over_start={x['med_over_a']:.3f}x ratio={x['r']:.3f} ratio_on_median={x['r_med']:.3f} denom_effect={x['eff']:.3f}x effect_rank_desc={er}/7 sign_vs_1={'+' if x['eff']>1 else '-'}")
effs=sorted([x['eff'] for x in rows],reverse=True)
gaps_mult=[effs[i]/effs[i+1] for i in range(6)]
print("SORT754 effects_desc="+" ".join(f"{e:.3f}" for e in effs)+" adjacent_multiplicative_gaps="+" ".join(f"{g:.3f}x" for g in gaps_mult))
print(f"ISOLATION754 first_over_second={effs[0]/effs[1]:.3f}x largest_rest_adjacent_gap={max(gaps_mult[1:]):.3f}x isolation_gap_over_next_largest={gaps_mult[0]/max(gaps_mult[1:]):.3f}x first_dev_from_1={effs[0]-1:.3f} sum_abs_dev_rest={sum(abs(e-1) for e in effs[1:]):.3f} first_share_abs_dev={(effs[0]-1)/((effs[0]-1)+sum(abs(e-1) for e in effs[1:]))*100:.1f}%")
logabs=[abs(math.log(x['eff'])) for x in rows]
print(f"LOG754 abs_log_effects="+" ".join(f"{v:.3f}" for v in logabs)+f" first_share_abs_log={logabs[0]/sum(logabs)*100:.1f}% rest_share={100-logabs[0]/sum(logabs)*100:.1f}%")
# monotonicity start asc vs effect desc: concordant pairs (smaller start, larger effect)
conc=disc=0; disc_pairs=[]
for i in range(7):
    for j in range(i+1,7):
        if rows[i]['eff']>rows[j]['eff']: conc+=1
        else: disc+=1; disc_pairs.append((rows[i]['step'],rows[j]['step']))
print(f"MONO754 start_asc_vs_effect_desc concordant_pairs={conc}/21 discordant={disc}/21 discordant_pairs={disc_pairs} start_ranks={start_rank} effect_ranks={eff_rank}")
# sign split at median denominator (identity check, not a rule): a<med <=> eff>1 ?
sign_ok=all((x['a']<med)==(x['eff']>1) for x in rows)
print(f"SIGN754 steps_start_below_median={[x['step'] for x in rows if x['a']<med]} effects_above_1={[x['step'] for x in rows if x['eff']>1]} sign_matches_median_split={sign_ok} (algebraic identity of eff definition, not a discovered rule)")
print(f"COUNTER754 step6_start={rows[5]['a']:.4f} eff={rows[5]['eff']:.3f}x step7_start={rows[6]['a']:.4f} eff={rows[6]['eff']:.3f}x larger_start_but_effect_closer_to_1=True gap6={rows[5]['gap']:.4f}pp gap7={rows[6]['gap']:.4f}pp effect_depends_on_gap_not_start_alone=True")
print("VERDICT754 isolation_is_single_step: first effect 17.063x separated from second by 11.255x multiplicative gap (7.6x the largest remaining adjacent gap), first accounts for >90% of abs deviation from 1; remaining 6 effects form a continuous 0.749-1.516x band ordered almost monotonically by start (20/21 pairs) with one gap-driven inversion (steps6-7); descriptive only, no rule")
print("TRIALS754 1 descriptive recompute of 749 published numbers, 0 new parameters/thresholds/rules/backtests")
print("NOTE754 4dp printed peaks only, unrounded/seed/slippage/delisted未核实; 2026 incomplete; n=7 steps no inference; descriptive only, no rule, paper only.")
print("DONE754")
