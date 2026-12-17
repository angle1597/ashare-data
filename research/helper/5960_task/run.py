import math
segs=[("k6-k5",4.2567,15.6852,24.31),("k5-k7",-8.3049,-40.0906,72.59),("k7-k8",4.0483,24.4054,3.09)]
ratios=[abs(s)/abs(r) for _,r,s,_ in segs]; shares=[g for *_,g in segs]
def ranks(x): return [sorted(x).index(v)+1 for v in x]
rr,gr=ranks(ratios),ranks(shares)
def pearson(a,b):
 ma,mb=sum(a)/len(a),sum(b)/len(b)
 return sum((x-ma)*(y-mb) for x,y in zip(a,b))/math.sqrt(sum((x-ma)**2 for x in a)*sum((y-mb)**2 for y in b))
for (name,rd,sd,g),ratio in zip(segs,ratios):
 print(f"D5960 SEG {name} compression={ratio:.4f} gap_share={g:.2f}% ratio_rank={rr[segs.index((name,rd,sd,g))]} gap_rank={gr[segs.index((name,rd,sd,g))]}")
print(f"D5960 ORDER compression_order=k6-k5<k5-k7<k7-k8 gap_share_order=k7-k8<k6-k5<k5-k7 spearman={pearson(rr,gr):+.4f} pearson_ratio_vs_share={pearson(ratios,shares):+.4f}")
# two positive segments seg1 vs seg3
d=ratios[2]-ratios[0]; logr=math.log(ratios[2]/ratios[0])
log_sum=math.log(abs(segs[2][2])/abs(segs[0][2])); log_range=math.log(abs(segs[2][1])/abs(segs[0][1]))
print(f"D5960 POS_PAIR k7-k8_minus_k6-k5 compression_diff={d:+.4f} ratio_of_ratios={ratios[2]/ratios[0]:.4f} log_ratio={logr:+.6f} log_sumdiff={log_sum:+.6f} minus_log_rangediff={-log_range:+.6f} sum_share_of_log={log_sum/logr*100:.2f}% range_share_of_log={-log_range/logr*100:.2f}%")
assert abs(log_sum-log_range-logr)<1e-12
print("D5960 VERDICT compression order is monotone toward smallest segment while gap-share order peaks in middle segment (spearman -0.5000, n=3 descriptive); positive-pair compression gap is driven mostly by larger sum-diff in k7-k8 not smaller range-diff; report_only_no_filter formal_pass=0")
print("DONE 5960")
