import math
# source: 5952 output pairs (repo, read 2026-12-17)
# cells from 5947/5942 as embedded in 5952 run.py
cells=[(1,-0.4388,8.8851),(2,-2.1886,8.6082),(3,3.6412,8.2969),(4,6.3612,8.9538),(5,-7.1992,10.3686),(6,-9.0227,9.8191)]
for a,b in zip(cells,cells[1:]):
    ln=math.log(b[2]/a[2]); ld=math.log(abs(a[1])/abs(b[1])); net=ln+ld
    gross=abs(ln)+abs(ld); ng=abs(net)/gross; share=gross/abs(net)*100
    print(f"D5957 PAIR {a[0]}->{b[0]} opposite={ln*ld<0} net_over_gross={ng:.6f} share_abs_sum={share:.4f}% inv_net_over_gross_pct={100/ng:.4f}% diff={share-100/ng:+.6f}pp")
    assert abs(share-100/ng)<1e-9
# reported rounded pair from 5952 (net from cross ratio, hence small mismatch)
for name,ng,share in [("3->4",0.7596,131.64),("4->5",0.0847,1181.25)]:
    print(f"D5957 REPORTED {name} net_over_gross={ng:.4f} share_abs_sum={share:.2f}% inv_pct={100/ng:.4f}% mismatch={share-100/ng:+.4f}pp")
print("D5957 VERDICT share_abs_sum is exactly 100/(net/gross) by definition (gross/|net|), hyperbola not a fitted relation: same-sign pairs net/gross=1 give 100%, opposite pairs 0.7597->131.64% and 0.0849->1178.40% recomputed (1181.25% reported via cross-ratio net, rounding mismatch +0.61pp on rounded inputs); share adds no information beyond cancellation ratio; post-hoc accounting only formal_pass=0")
print("DONE 5957")
