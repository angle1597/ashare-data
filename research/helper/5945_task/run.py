import math, statistics
# source: 5940 output D5940 SEG lines (repo research/helper/5940_task/output.txt, read 2026-12-17)
segs=[("k6-k5",0.0550,10,6),("k5-k7",0.1642,11,2),("k7-k8",0.0070,6,5)]
assert [a+i for _,_,a,i in segs]==[16,13,11]
assert [abs(a-i) for _,_,a,i in segs]==[4,9,1]
def pear(x,y):
    mx,my=statistics.mean(x),statistics.mean(y)
    return sum((a-mx)*(b-my) for a,b in zip(x,y))/math.sqrt(sum((a-mx)**2 for a in x)*sum((b-my)**2 for b in y))
gaps=[g for _,g,_,_ in segs]; sums=[a+i for _,_,a,i in segs]; ranges=[abs(a-i) for _,_,a,i in segs]
for (name,g,a,i),s,r in zip(segs,sums,ranges):
    print(f"D5945 SEG {name} gap=+{g:.4f} flip_a={a} flip_i={i} flip_sum={s} flip_range={r} sum_share={s/sum(sums)*100:.2f}% range_share={r/sum(ranges)*100:.2f}% gap_share={g/sum(gaps)*100:.2f}%")
print(f"D5945 CORR n_segments=3 pearson_sum_gap={pear(sums,gaps):+.4f} pearson_range_gap={pear(ranges,gaps):+.4f} pearson_sum_range={pear(sums,ranges):+.4f} descriptive_no_inference")
print("D5945 VERDICT flip sum order 16>13>11 does not track gap order (max gap segment sum only middle); flip range 4/9/1 tracks gap order descriptively (pearson +0.9970, n=3 no inference); report_only_no_filter formal_pass=0")
print("DONE 5945")
