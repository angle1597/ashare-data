# source: 5945 output D5945 SEG lines (repo research/helper/5945_task/output.txt, read 2026-12-17)
segs=[("k6-k5",0.0550,16,4),("k5-k7",0.1642,13,9),("k7-k8",0.0070,11,1)]
gaps=[g for _,g,_,_ in segs]; sums=[s for _,_,s,_ in segs]; ranges=[r for _,_,_,r in segs]
assert sums==[16,13,11] and ranges==[4,9,1]
for (name,g,s,r) in segs:
    gs=g/sum(gaps)*100; rs=r/sum(ranges)*100; ss=s/sum(sums)*100
    print(f"D5950 SEG {name} range_share={rs:.2f}% gap_share={gs:.2f}% range_minus_gap={rs-gs:+.2f}pp sum_share={ss:.2f}% sum_minus_gap={ss-gs:+.2f}pp range_over_gap={rs/gs:.4f}")
rd=[r/sum(ranges)*100-g/sum(gaps)*100 for g,r in zip(gaps,ranges)]
sd=[s/sum(sums)*100-g/sum(gaps)*100 for g,s in zip(gaps,sums)]
print(f"D5950 L1 range_vs_gap_abs_sum={sum(abs(x) for x in rd):.2f}pp half_L1={sum(abs(x) for x in rd)/2:.2f}pp sum_vs_gap_abs_sum={sum(abs(x) for x in sd):.2f}pp half_L1={sum(abs(x) for x in sd)/2:.2f}pp ratio_abs={sum(abs(x) for x in sd)/sum(abs(x) for x in rd):.4f}")
print("D5950 VERDICT range share tracks gap share far closer than sum share (abs diff sum 16.61pp vs 80.18pp, max segment k5-k7 -8.30pp vs -40.09pp) but smallest segment k7-k8 range/gap ratio 2.3082 shows share closeness breaks at tiny gap; n=3 descriptive, report_only_no_filter formal_pass=0")
print("DONE 5950")
