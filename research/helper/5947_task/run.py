import math
# source: 5942 output D5942 CELL lines (repo research/helper/5942_task/output.txt, read 2026-12-17)
cells=[(1,"B@0.0025 G9",-0.4388,8.8851,20.2472),(2,"A@0.0025 G9",-2.1886,8.6082,3.9332),(3,"A@0.0100 G21",3.6412,8.2969,2.2786),(4,"B@0.0100 G21",6.3612,8.9538,1.4076),(5,"B@0.0050 G9",-7.1992,10.3686,1.4402),(6,"A@0.0050 G9",-9.0227,9.8191,1.0883)]
expected_gaps=[16.3140,1.6546,0.8710,-0.0326,0.3519]
for (a,b),eg in zip(zip(cells,cells[1:]),expected_gaps):
    gap=round(a[4]-b[4],4); assert abs(gap-eg)<0.0002, (gap,eg)
    cr=b[4]/a[4]; nr=b[3]/a[3]; dr=abs(a[2])/abs(b[2])
    print(f"D5947 PAIR {a[0]}->{b[0]} {a[1]}->{b[1]} cross_gap={gap:+.4f} cross_ratio={cr:.4f} num_ratio={nr:.4f} den_inv_ratio={dr:.4f} product={nr*dr:.4f} log_share_num_pct={math.log(nr)/math.log(cr)*100:+.2f} log_share_den_pct={math.log(dr)/math.log(cr)*100:+.2f}")
print("D5947 VERDICT adjacent cross drops denominator-dominated in pairs 1-2/2-3/5-6 (log den share 98.07/93.25/80.59%), pair 3-4 denominator overcomes rising numerator (115.83%), pair 4-5 sole inversion numerator-dominated (640.74%); post-hoc accounting only; report_only_no_filter formal_pass=0")
print("DONE 5947")
