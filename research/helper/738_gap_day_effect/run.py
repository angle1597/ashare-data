# 738: 04-17 new-stock 3 trades all deep vs 04-16 new shallower:
# day effect vs new-stock effect decomposition. Descriptive only, no filter.
# Values transcribed 3-decimal from frozen prints:
#  733 output.txt TRADE733/DAY733/DAYMIX733/RANK733
#  728 output.txt DAY728/CLASS728 (platform4 frame)/PAIRED728/STEPDECOMP728
# No panel rerun, 0 new params, no scan.
import statistics as st

# deep trades (net@0.5%, deep<=-5%), platform4 frame
new16=[("sh603801",-12.013)]
new17=[("sh603801",-19.243),("sz002452",-16.582),("sh603429",-15.139)]
plat16=[("sh603208",-17.569),("sh603086",-11.359),("sh603599",-7.863)]
plat17=[("sh603086",-19.284),("sz002825",-12.137),("sh603966",-11.637),("sh603599",-9.751)]
prior_nondeep16=[("sz002735",-10.377)]  # platform entered, not deep before
nondeep16=[("sz002825",-0.230),("sh603966",5.469)]  # 04-16 repeat_deep cat, scope=all (728 CLASS728)
# day aggregates printed 728
day16=dict(n=7,n_neg=6,n_deep=5,mean=-7.706,deep_mean=-11.836,deep_med=-11.359)
day17=dict(n=7,n_neg=7,n_deep=7,mean=-14.825,deep_mean=-14.825,deep_med=-15.139)

def m(x): return sum(v for _,v in x)/len(x)
def med(x): return st.median([v for _,v in x])

print("== 738 GAP DAY EFFECT VS NEW-STOCK EFFECT (net@0.5%, deep<=-5%, descriptive only) ==")
print("SOURCE733 research/helper/733_gap_newticket output.txt; SOURCE728 research/helper/728_gap_jump_steps output.txt DAY728/CLASS728/PAIRED728")
# anchors 733
new_all=new16+new17; plat_all=plat16+plat17
assert abs(m(new_all)-(-15.744))<0.001 and abs(m(plat_all)-(-12.800))<0.001
assert abs(med(new_all)-(-15.861))<0.001 and abs(med(plat_all)-(-11.637))<0.001
assert abs(m(new17)-(-16.988))<0.001 and abs(m(plat17)-(-13.202))<0.001
assert abs(m(plat16)-(-12.264))<0.001
print(f"ANCHOR738 new_mean={m(new_all):.3f}% plat_mean={m(plat_all):.3f}% gap={m(new_all)-m(plat_all):.3f}pp new17={m(new17):.3f}% plat17={m(plat17):.3f}% plat16={m(plat16):.3f}% assert OK (733)")

print("-- 2x2 cells: entry day x new/platform (deep only) --")
for lab,cell in [("2019-04-16 NEW",new16),("2019-04-16 PLAT",plat16),("2019-04-17 NEW",new17),("2019-04-17 PLAT",plat17)]:
    print(f"CELL738 {lab} n={len(cell)} mean={m(cell):.3f}% med={med(cell):.3f}% min={min(v for _,v in cell):.3f}% max={max(v for _,v in cell):.3f}% trades="+",".join(f"{s}:{v:.3f}%" for s,v in cell))
print(f"CELL738 2019-04-16 PRIOR_NONDEEP n=1 mean={m(prior_nondeep16):.3f}% trades=sz002735:-10.377% (excluded from 733 plat pool)")
print(f"CELL738 2019-04-16 NONDEEP_ALLSCOPE n=2 mean={m(nondeep16):.3f}% trades=sz002825:-0.230%,sh603966:+5.469% (728 CLASS728 scope=all); 2019-04-17 nondeep n=0")

print("-- day overall (728 DAY728) vs cells --")
for d,day,cells in [("2019-04-16",day16,new16+plat16+prior_nondeep16),("2019-04-17",day17,new17+plat17)]:
    assert abs(m(cells)-day["deep_mean"])<0.002, (d,m(cells))
    print(f"DAY738 {d} n={day['n']} n_neg={day['n_neg']} n_deep={day['n_deep']} deep/all={day['n_deep']/day['n']*100:.1f}% mean_all={day['mean']:.3f}% deep_mean={day['deep_mean']:.3f}% deep_med={day['deep_med']:.3f}% cells_recompute_deep_mean={m(cells):.3f}% assert OK")
print(f"DAY738 change_0416_to_0417 deep_mean {day16['deep_mean']:.3f}%->{day17['deep_mean']:.3f}% delta={day17['deep_mean']-day16['deep_mean']:.3f}pp mean_all delta={day17['mean']-day16['mean']:.3f}pp deep_breadth 5/7=71.4%->7/7=100.0%")

print("-- decomposition: within-day gap, across-day change, diff-in-diff --")
gap16=m(new16)-m(plat16); gap17=m(new17)-m(plat17)
d_new=m(new17)-m(new16); d_plat=m(plat17)-m(plat16)
did=gap17-gap16
assert abs(did-(d_new-d_plat))<1e-9
print(f"GAP738 within_day_0416 new-plat={gap16:+.3f}pp within_day_0417 new-plat={gap17:+.3f}pp swing={did:+.3f}pp")
print(f"CHANGE738 across_day NEW {m(new16):.3f}%->{m(new17):.3f}% delta={d_new:+.3f}pp PLAT {m(plat16):.3f}%->{m(plat17):.3f}% delta={d_plat:+.3f}pp")
print(f"DID738 diff_in_diff={did:+.3f}pp (=new_change {d_new:+.3f} - plat_day_shift {d_plat:+.3f}); plat day shift explains {abs(d_plat)/abs(d_new)*100:.1f}% of new deepening, residual {abs(did)/abs(d_new)*100:.1f}%")
exp17=m(new16)+d_plat
print(f"COUNTERFACT738 if_0417_new_only_got_plat_day_shift expected={exp17:.3f}% actual={m(new17):.3f}% excess={m(new17)-exp17:+.3f}pp")
print(f"COUNTERFACT738 if_0417_new_equalled_0417_plat expected={m(plat17):.3f}% actual={m(new17):.3f}% excess={gap17:+.3f}pp; day_deep_mean_would_be={(sum(v for _,v in plat17)+len(new17)*m(plat17))/7:.3f}% vs actual {day17['deep_mean']:.3f}%")
# pooled gap vs day-mix (733 DAYMIX)
rew_new=(3/7)*m(new16)+(4/7)*m(new17)
print(f"DAYMIX738 pooled_gap={m(new_all)-m(plat_all):+.3f}pp new_reweighted_to_plat_daymix={rew_new:.3f}% gap={rew_new-m(plat_all):+.3f}pp simple_avg_day_gaps={(gap16+gap17)/2:+.3f}pp (733: -2.056pp/-1.768pp)")

print("-- continuing stocks paired 04-16->04-17 (728 PAIRED728): pure day shift on same stock --")
paired=[("sh603086","PLAT",-11.359,-19.284),("sh603599","PLAT",-7.863,-9.751),("sh603801","NEW(platform4 frame both days)",-12.013,-19.243)]
for s,cat,a,b in paired:
    print(f"PAIRED738 {s} {cat} {a:.3f}%->{b:.3f}% delta={b-a:+.3f}pp")
print(f"PAIRED738 plat_continuing_mean_delta={((-19.284+11.359)+(-9.751+7.863))/2:+.3f}pp new_continuing_delta={-19.243+12.013:+.3f}pp deepest_0417=PLAT sh603086 -19.284% deeper_than_deepest_new sh603801 -19.243% by -0.041pp")
print("STEP738 728 STEPDECOMP 04-16->04-17 deep_mean change=-2.989pp contrib_continuing_deepening=-2.435pp contrib_inflow_magnitude=-1.979pp contrib_exit_composition=+1.425pp")

print("-- cost sensitivity (uniform shift, gaps invariant) --")
for c,shift in [(0.25,0.25),(0.50,0.0),(1.00,-0.50)]:
    print(f"COST738 cost={c:.2f}% new17_mean={m(new17)+shift:.3f}% plat17_mean={m(plat17)+shift:.3f}% gap17={gap17:+.3f}pp gap16={gap16:+.3f}pp did={did:+.3f}pp (invariant)")
print("FUNNEL738 frozen deep12=04-16 deep5(new1+plat3+prior_nondeep1)+04-17 deep7(new3+plat4); 2x2 cells n=1/3/3/4; 0 panel rerun")
print("TRIALS738 1 descriptive day-vs-new decomposition of 733/728 frozen cells, 0 new params fitted, 0 filters derived, no param scan")
print("NOTE738 single event; 04-16 new n=1 so gap16/DiD rest on one trade; 04-17 new are 2 new identities + sh603801 repeat (identity vs day confounded); adjacent-day holding overlap 9/10d (728), not independent; window-first-seen only, out-of-window history unverified; survivorship/delisted unverified. Descriptive only, no filter, no candidate, paper only.")
print("DONE738")
