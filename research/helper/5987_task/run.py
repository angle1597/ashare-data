import math
for name,x in [("3->4",0.759672),("4->5",0.084861)]:
    rb=0.01/x; rs=rb/10
    big=-math.log(1-rb); small=math.log(1-rs); ratio=small/big
    fb=sum(rb**k/(k+1) for k in range(60)); fs=sum(rs**k/(k+1) for k in range(60))
    assert abs(ratio-(-0.1*fs/fb))<1e-12
    print(f"{name} r_big={rb:.6f} small_over_big={ratio:.6f} factor_ratio={fs/fb:.6f} dev_from_-0.1={ratio+0.1:.6f}")
    print(f" approx_-0.1(1-0.45r)={-0.1*(1-0.45*rb):.6f} err={ratio+0.1*(1-0.45*rb):.6f}")
print("formal_pass=0")
