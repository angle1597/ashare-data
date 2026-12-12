# 743: identity composition of 738 DiD residual -4.036pp (81.1% of new-stock
# deepening). 04-17 new cell = 2 new identities (sz002452, sh603429) +
# 1 repeat (sh603801, also the sole 04-16 new trade). Per-trade residual
# contribution; is residual driven by new identities or the repeat?
# Descriptive only, no filter. Values transcribed 3-decimal from 738
# output.txt CELL738/PAIRED738 (which transcribed 733/728 frozen prints).
# No panel rerun, 0 new params, no scan.
import statistics as st

new16=[("sh603801",-12.013)]
new17=[("sh603801",-19.243),("sz002452",-16.582),("sh603429",-15.139)]
plat16=[("sh603208",-17.569),("sh603086",-11.359),("sh603599",-7.863)]
plat17=[("sh603086",-19.284),("sz002825",-12.137),("sh603966",-11.637),("sh603599",-9.751)]
identity={"sh603801":"REPEAT(also sole 04-16 new)","sz002452":"NEW_IDENTITY","sh603429":"NEW_IDENTITY"}

def m(x): return sum(v for _,v in x)/len(x)
def med(x): return st.median([v for _,v in x])

print("== 743 DID RESIDUAL IDENTITY COMPOSITION (net@0.5%, deep<=-5%, descriptive only) ==")
print("SOURCE738 helper-1427/738_gap_day_effect output.txt CELL738/PAIRED738/DID738")
# anchors from 738
gap16=m(new16)-m(plat16); gap17=m(new17)-m(plat17)
d_new=m(new17)-m(new16); d_plat=m(plat17)-m(plat16); did=gap17-gap16
assert abs(m(new17)-(-16.988))<0.001 and abs(m(plat17)-(-13.202))<0.001 and abs(m(plat16)-(-12.264))<0.001
assert abs(gap16-0.251)<0.001 and abs(gap17-(-3.786))<0.001 and abs(did-(-4.036))<0.001
assert abs(d_new-(-4.975))<0.001 and abs(d_plat-(-0.939))<0.001
print(f"ANCHOR743 new16={m(new16):.3f}% new17={m(new17):.3f}% plat16={m(plat16):.3f}% plat17={m(plat17):.3f}% gap16={gap16:+.3f}pp gap17={gap17:+.3f}pp did={did:+.3f}pp residual_share_of_new_deepening={abs(did)/abs(d_new)*100:.1f}% assert OK (738)")
print(f"IDENTITY743 new_cells trades=4 distinct_identities=3 (sh603801 x2, sz002452, sh603429); 04-17 new: repeat 1/3 trades, new identities 2/3 trades")

print("-- per-trade residual contribution: excess vs counterfactual expected = new16 + plat_day_shift --")
exp=m(new16)+d_plat
assert abs(exp-(-12.952))<0.001
print(f"COUNTERFACT743 expected_0417_new_if_only_plat_day_shift={exp:.3f}% (=new16 {m(new16):.3f}% + plat_shift {d_plat:+.3f}pp); mean_excess={m(new17)-exp:+.3f}pp = DiD residual")
contribs=[]
for s,v in new17:
    excess=v-exp; contrib=excess/3; contribs.append((s,excess,contrib))
    print(f"TRADE743 {s} {identity[s]} net={v:.3f}% excess_vs_expected={excess:+.3f}pp contrib_to_residual(excess/3)={contrib:+.3f}pp share_of_residual={contrib/did*100:.1f}% excess_vs_plat17mean={v-m(plat17):+.3f}pp excess_vs_plat17med={v-med(plat17):+.3f}pp")
assert abs(sum(c for _,_,c in contribs)-did)<0.001
print(f"SUM743 contributions sum={sum(c for _,_,c in contribs):+.3f}pp = did {did:+.3f}pp assert OK")

print("-- grouped: repeat vs new identities (weighted) --")
rep=[x for x in new17 if x[0]=="sh603801"]; newid=[x for x in new17 if x[0]!="sh603801"]
for lab,grp,w in [("REPEAT sh603801",rep,1/3),("NEW_IDENTITIES sz002452+sh603429",newid,2/3)]:
    excess=m(grp)-exp; contrib=w*excess
    # pseudo-DiD of subgroup alone vs new16 baseline and plat shift
    pseudo=(m(grp)-m(new16))-d_plat
    print(f"GROUP743 {lab} n={len(grp)} weight={w*100:.1f}% mean={m(grp):.3f}% med={med(grp):.3f}% excess_vs_expected={excess:+.3f}pp weighted_contrib={contrib:+.3f}pp share_of_residual={contrib/did*100:.1f}% subgroup_pseudo_did={pseudo:+.3f}pp gap17_vs_plat17={m(grp)-m(plat17):+.3f}pp")
print(f"GROUP743 check weighted: 1/3*{(m(rep)-exp):+.3f} + 2/3*{(m(newid)-exp):+.3f} = {(m(rep)-exp)/3+2*(m(newid)-exp)/3:+.3f}pp")
# per-identity average contribution comparison
print(f"GROUP743 contrib_per_trade repeat={contribs[0][2]:+.3f}pp vs new_identity_avg={(contribs[1][2]+contribs[2][2])/2:+.3f}pp ratio={abs(contribs[0][2])/abs((contribs[1][2]+contribs[2][2])/2):.2f}x; repeat_excess_vs_newid_mean_excess ratio={abs(m(rep)-exp)/abs(m(newid)-exp):.2f}x")

print("-- leave-one-out / subgroup-only DiD (same gap16, plat shift) --")
for drop in [s for s,_ in new17]:
    sub=[x for x in new17 if x[0]!=drop]
    sub_did=(m(sub)-m(plat17))-gap16
    print(f"LOO743 drop_{drop} remaining_n=2 mean={m(sub):.3f}% gap17={m(sub)-m(plat17):+.3f}pp did={sub_did:+.3f}pp did_change_vs_full={sub_did-did:+.3f}pp")
for lab,sub in [("only_repeat",rep),("only_new_identities",newid)]:
    sub_did=(m(sub)-m(plat17))-gap16
    print(f"SUBONLY743 {lab} n={len(sub)} mean={m(sub):.3f}% gap17={m(sub)-m(plat17):+.3f}pp did={sub_did:+.3f}pp")

print("-- within-day gap17 decomposition (for cross-check; DiD = gap17 - gap16) --")
for s,v in new17:
    print(f"GAP17743 {s} {identity[s]} excess_vs_plat17mean={v-m(plat17):+.3f}pp contrib_to_gap17={(v-m(plat17))/3:+.3f}pp share_of_gap17={((v-m(plat17))/3)/gap17*100:.1f}%")
print(f"GAP17743 sum_contrib={sum((v-m(plat17))/3 for _,v in new17):+.3f}pp = gap17 {gap17:+.3f}pp; did = gap17 - gap16 = {gap17:+.3f} - ({gap16:+.3f}) = {did:+.3f}pp (gap16 rests solely on repeat sh603801)")

print("-- depth vs 04-17 platform distribution --")
print(f"PLAT17DIST743 plat17 mean={m(plat17):.3f}% med={med(plat17):.3f}% min={min(v for _,v in plat17):.3f}%(sh603086) max={max(v for _,v in plat17):.3f}%(sh603599); new17 all 3 deeper than plat mean and median; only repeat sh603801 -19.243% near plat deepest -19.284% (diff +0.041pp shallower); new identities -16.582%/-15.139% shallower than plat deepest by {(-16.582)-(-19.284):+.3f}pp/{(-15.139)-(-19.284):+.3f}pp")

print("-- sensitivity: alternative day-shift benchmark = continuing platform paired shift (738 PAIRED) --")
paired_plat_shift=((-19.284+11.359)+(-9.751+7.863))/2
exp2=m(new16)+paired_plat_shift
print(f"PAIREDBENCH743 plat_continuing_paired_shift={paired_plat_shift:+.3f}pp (sh603086 -7.925pp, sh603599 -1.888pp) vs plat_cell_mean_shift={d_plat:+.3f}pp (diluted by entrants/exits, 738); expected_new17_under_paired_shift={exp2:.3f}% actual={m(new17):.3f}% mean_excess={m(new17)-exp2:+.3f}pp")
for s,v in new17:
    print(f"PAIREDBENCH743 {s} {identity[s]} excess_vs_paired_expected={v-exp2:+.3f}pp contrib={(v-exp2)/3:+.3f}pp")
print(f"PAIREDBENCH743 repeat_contrib={(rep[0][1]-exp2)/3:+.3f}pp new_identities_weighted_contrib={2/3*(m(newid)-exp2):+.3f}pp sum={(m(new17)-exp2):+.3f}pp; repeat own paired change={rep[0][1]-new16[0][1]:+.3f}pp vs plat paired mean {paired_plat_shift:+.3f}pp diff={(rep[0][1]-new16[0][1])-paired_plat_shift:+.3f}pp")

print("-- cost sensitivity (uniform shift, excess/contributions invariant) --")
for c,shift in [(0.25,0.25),(0.50,0.0),(1.00,-0.50)]:
    print(f"COST743 cost={c:.2f}% new17_mean={m(new17)+shift:.3f}% expected={exp+shift:.3f}% did={did:+.3f}pp repeat_contrib={contribs[0][2]:+.3f}pp newid_contrib={contribs[1][2]+contribs[2][2]:+.3f}pp (invariant)")
print("FUNNEL743 frozen deep12 (738): 2x2 cells n=1/3/3/4; this item uses new cells 1+3 trades, 3 distinct identities; 0 panel rerun")
print("TRIALS743 1 descriptive identity decomposition of 738 DiD residual, 0 new params fitted, 0 filters derived, no param scan")
print("NOTE743 repeat sh603801 is itself the sole 04-16 new baseline, so its residual = own deepening beyond plat shift (paired, identified); new identities have no 04-16 observation, so their residual mixes identity level vs sh603801-04-16 with any day interaction (not separable, unverified); adjacent-day holding overlap 9/10d not independent; window-first-seen only, out-of-window history unverified; survivorship/delisted unverified. Descriptive only, no filter, no candidate, paper only.")
print("DONE743")
