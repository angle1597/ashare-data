# source: 5950 output (repo research/helper/5950_task/output.txt, read 2026-12-17)
segs=[("k6-k5",0.0550,16,4),("k5-k7",0.1642,13,9),("k7-k8",0.0070,11,1)]
gaps=[g for _,g,_,_ in segs]
rds=[]; sds=[]
for name,g,s,r in segs:
    gs=g/sum(gaps)*100; rd=r/14*100-gs; sd=s/40*100-gs
    rds.append(rd); sds.append(sd)
    print(f"D5955 SEG {name} range_diff={rd:+.4f}pp sum_diff={sd:+.4f}pp same_sign={rd*sd>0} sum_over_range={sd/rd:.4f} compression_range_over_sum={rd/sd:.4f}")
assert all(a*b>0 for a,b in zip(rds,sds))
# 3 segments, deviations sum to 0 and only middle is negative for both:
# abs-sum = 2*|middle|, so overall L1 ratio equals middle segment ratio exactly.
overall=sum(abs(x) for x in sds)/sum(abs(x) for x in rds)
print(f"D5955 L1 range_abs={sum(abs(x) for x in rds):.4f}pp sum_abs={sum(abs(x) for x in sds):.4f}pp overall_ratio={overall:.4f} middle_ratio={sds[1]/rds[1]:.4f} diff={overall-sds[1]/rds[1]:+.6f}")
assert abs(overall-sds[1]/rds[1])<1e-9
print("D5955 VERDICT all three segments same-sign (range diff is compressed copy, no reordering); compression sum/range = 3.6849/4.8273/6.0286 rising toward smallest segment, and overall 4.8273 is not an average but exactly the sole negative middle segment ratio (abs-sum=2*|middle| when deviations sum to zero); n=3 descriptive, report_only_no_filter formal_pass=0")
print("DONE 5955")
