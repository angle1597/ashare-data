import math
for name,x in [("3->4",0.759672),("4->5",0.084861)]:
    rb=0.01/x; rs=rb/10
    big,small=-math.log(1-rb),math.log(1-rs); tot=big+small
    assert abs(rs-0.001/x)<1e-15
    print(f"{name} r_big={rb:.6f} share_big={big/tot:.4%} excess_share={big/tot-1:.4%} neg_small_share={-small/tot:.4%} small_over_big={small/big:.4f}")
print("formal_pass=0")
