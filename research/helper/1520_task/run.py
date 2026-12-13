#!/usr/bin/env python3
# Inherited 1515: single2022=3.4777 single2024=3.4925 double=8.9258 gap=1.9556 u22=5.4333 u24=5.4481
s22,s24,dbl,gap,u22,u24=3.4777,3.4925,8.9258,1.9556,5.4333,5.4481
assert round(dbl-(s22+s24),4)==gap
assert round(dbl-s22,4)==u24 and round(dbl-s24,4)==u22
# sign cases: identity dbl-(s1+s2)=gap holds for any signs of units/gap (pure algebra)
cases=[("base u>0,gap>0",u22,u24,gap),("u22<0",-u22,u24,gap),("gap<0(slack)",u22,u24,-gap),("both u<0,gap<0",-u22,-u24,-gap)]
lines=["1520 gap-single-count identity boundary (descriptive, no filter)"]
for name,a,b,g in cases:
    s1,s2,d=a-g,b-g,a+b-g
    lines.append(f"{name}: s1={s1:.4f} s2={s2:.4f} double={d:.4f} double-sum_singles={d-(s1+s2):.4f} gap={g:.4f} identity_ok={round(d-(s1+s2),4)==round(g,4)}")
lines.append(f"inherited: double={dbl:.4f} sum_singles={s22+s24:.4f} diff={dbl-(s22+s24):.4f}=gap")
lines.append("sign_reading: diff sign = gap sign only; unit sign flips move singles/double equally, identity unchanged")
lines.append("conclusion: identity is sign-invariant algebra, no filter, new_params=0 formal_pass=False")
print("\n".join(lines))
