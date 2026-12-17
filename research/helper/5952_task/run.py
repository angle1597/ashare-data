import math
# source: 5947 output D5947 PAIR lines + 5942 cells (repo, read 2026-12-17)
cells=[(1,"B@0.0025 G9",-0.4388,8.8851,20.2472),(2,"A@0.0025 G9",-2.1886,8.6082,3.9332),(3,"A@0.0100 G21",3.6412,8.2969,2.2786),(4,"B@0.0100 G21",6.3612,8.9538,1.4076),(5,"B@0.0050 G9",-7.1992,10.3686,1.4402),(6,"A@0.0050 G9",-9.0227,9.8191,1.0883)]
for a,b in zip(cells,cells[1:]):
    cr=b[4]/a[4]; nr=b[3]/a[3]; dr=abs(a[2])/abs(b[2])
    ln,ld,lc=math.log(nr),math.log(dr),math.log(cr)
    print(f"D5952 PAIR {a[0]}->{b[0]} net_log={lc:+.6f} log_num={ln:+.6f} log_den={ld:+.6f} gross_abs={abs(ln)+abs(ld):.6f} net_over_gross={abs(lc)/(abs(ln)+abs(ld)):.4f} share_num={ln/lc*100:+.2f}% share_den={ld/lc*100:+.2f}% share_abs_sum={abs(ln/lc*100)+abs(ld/lc*100):.2f}%")
print("D5952 VERDICT pair4->5 extreme shares (+640.74%/-540.50% as reported 5947; recomputed from rounded cells in lines above) come from smallest net log change (+0.0229, net/gross 0.0847) with opposing num/den logs, vs next extreme pair3->4 share_den +115.83% on net -0.4817 (net/gross 0.7596); share magnitude ranks net-cancellation, not effect size; post-hoc accounting only formal_pass=0")
print("DONE 5952")
