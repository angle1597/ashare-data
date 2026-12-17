import math
lo,mid,hi=15.6852/4.2567,40.0906/8.3049,24.4054/4.0483
rows=[]
for name,a,b in [("lo-mid",lo,mid),("mid-hi",mid,hi)]:
    u=0.5*math.log(b/a); d=1-math.tanh(u)/u; corr=d/(u*u/3)
    approx=1-2*u*u/5; approx2=approx+17*u**4/105
    assert abs(corr-(1-2*u*u/5+17*u**4/105-62*u**6/945))<1e-8
    rows.append((corr,approx))
    print(f"{name} u={u:.6f} corr={corr:.6f} approx_1minus2u2over5={approx:.6f} err={corr-approx:.8f} rel={(corr/approx-1):.6%} approx2={approx2:.6f} err2={corr-approx2:.8f}")
print(f"corr_ratio={rows[0][0]/rows[1][0]:.6f} approx_ratio={rows[0][1]/rows[1][1]:.6f} ratio_err={rows[0][0]/rows[1][0]-rows[0][1]/rows[1][1]:.8f}")
print("formal_pass=0")
