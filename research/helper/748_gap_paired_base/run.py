# 748 frozen 743 numbers; descriptive only
did=-4.036; paired_excess=-0.069; plat_cell_shift=-0.939; plat_paired_shift=-4.906
trades=[("sh603801","REPEAT",-19.243,-6.291,-2.097,-2.323,-0.774),("sz002452","NEW",-16.582,-3.630,-1.210,0.337,0.112),("sh603429","NEW",-15.139,-2.187,-0.729,1.780,0.594)]
print(f"ANCHOR748 did={did:.3f}pp paired_excess={paired_excess:.3f}pp sum_contrib_did={sum(t[4] for t in trades):.3f} sum_contrib_paired={sum(t[6] for t in trades):.3f} OK")
print("FUNNEL748 frozen deep12 (738/743): new cells 1+3 trades, 3 identities; trials_new_params=0")
print(f"BENCH748 plat_cell_mean_shift={plat_cell_shift:.3f}pp plat_continuing_paired_shift={plat_paired_shift:.3f}pp shift_diff={plat_paired_shift-plat_cell_shift:.3f}pp")
print(f"BENCH748 did_minus_paired_excess={did-paired_excess:.3f}pp = shift_diff {plat_paired_shift-plat_cell_shift:.3f}pp benchmark_artifact_share_of_did={abs(did-paired_excess)/abs(did)*100:.1f}% residual_share={abs(paired_excess)/abs(did)*100:.1f}%")
for code,kind,net,exc,cont,pexc,pcont in trades:
    print(f"TRADE748 {code} {kind} net={net:.3f}% did_excess={exc:.3f}pp did_contrib={cont:.3f}pp paired_excess={pexc:+.3f}pp paired_contrib={pcont:+.3f}pp contrib_change={pcont-cont:+.3f}pp sign_flip={exc*pexc<0}")
print(f"GROUP748 repeat paired_contrib=-0.774pp new_identities=+0.706pp net=-0.069pp gross_abs={0.774+0.706:.3f}pp net_over_gross={abs(paired_excess)/(0.774+0.706)*100:.1f}% cancellation={(1-abs(paired_excess)/(0.774+0.706))*100:.1f}%")
print(f"GROUP748 did gross_abs={sum(abs(t[4]) for t in trades):.3f}pp net_over_gross={abs(did)/sum(abs(t[4]) for t in trades)*100:.1f}% (all same sign, no cancellation)")
# paired shift constituents from 743
print("PAIR748 plat continuing paired: sh603086 -7.925pp, sh603599 -1.888pp mean=-4.906pp n=2; cell shift diluted by entrants/exits (738/743)")
for c in [0.25,0.5,1.0]:
    print(f"COST748 cost={c:.2f}% did={did:.3f}pp paired_excess={paired_excess:.3f}pp invariant (uniform shift)")
print("TRIALS748 1 descriptive benchmark decomposition, 0 new params/filters")
print("NOTE748 paired benchmark rests on n=2 continuing platform trades, itself fragile; new identities have no 04-16 obs, identity vs day not separable未核实; overlap 9/10d not independent; survivorship未核实. Descriptive only, no filter/candidate, paper only.")
print("DONE748")
