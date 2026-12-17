import math
for name,x in [("3->4",0.759672),("4->5",0.084861)]:  # 5972源数
    rb,rs=0.01/x,0.001/x
    shrink=10*(1-rs)/(1-rb); factor=shrink/10
    big,small=-math.log(1-rb),math.log(1-rs)
    assert abs(math.log(factor)-(big+small))<1e-12
    print(f"{name} x={x:.6f} r_big={rb:.6f} r_small={rs:.6f} shrink={shrink:.4f} factor={factor:.6f}")
    print(f"  1/(1-r_big)={1/(1-rb):.6f} (1-r_small)={1-rs:.6f} log_factor={math.log(factor):.6f} big={big:.6f} small={small:.6f} shares={big/math.log(factor):.4%}/{small/math.log(factor):.4%}")
assert abs(10*(1-0.001/0.759672)/(1-0.01/0.759672)-10.1201)<5e-5
assert abs(10*(1-0.001/0.084861)/(1-0.01/0.084861)-11.2022)<5e-5
print("formal_pass=0")
