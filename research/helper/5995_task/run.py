import math
lo,mid,hi=15.6852/4.2567,40.0906/8.3049,24.4054/4.0483
us=[];ds=[]
for name,a,b in [("lo-mid",lo,mid),("mid-hi",mid,hi)]:
    u=0.5*math.log(b/a); d=1-math.tanh(u)/u; us.append(u); ds.append(d)
    terms=[-u*u/3, 2*u**4/15, -17*u**6/315, 62*u**8/2835]
    assert abs((1+sum(terms))-(1-d))<1e-9
    print(f"{name} u={u:.6f} u2={u*u:.6f} discount={d:.6f} u2_over_3={u*u/3:.6f} corr={d/(u*u/3):.6f} term4={terms[1]:.8f} term6={terms[2]:.8f}")
print(f"discount_ratio={ds[0]/ds[1]:.6f} u2_ratio={us[0]**2/us[1]**2:.6f} diff={ds[0]/ds[1]-us[0]**2/us[1]**2:.6f} rel_diff={(ds[0]/ds[1])/(us[0]**2/us[1]**2)-1:.6%}")
print(f"corr_ratio={(ds[0]/(us[0]**2/3))/(ds[1]/(us[1]**2/3)):.6f}")
print("formal_pass=0")
