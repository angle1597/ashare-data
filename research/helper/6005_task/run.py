import math
lo,mid,hi=15.6852/4.2567,40.0906/8.3049,24.4054/4.0483
rows=[]
for name,a,b in [("lo-mid",lo,mid),("mid-hi",mid,hi)]:
    u=0.5*math.log(b/a); corr=(1-math.tanh(u)/u)/(u*u/3); approx=1-2*u*u/5
    rows.append((corr,approx)); print(f"{name} corr={corr:.6f} approx={approx:.6f} rel_err={corr/approx-1:.6%}")
cr=rows[0][0]/rows[1][0]; ar=rows[0][1]/rows[1][1]
t0=math.log(rows[0][0]/rows[0][1]); t1=math.log(rows[1][0]/rows[1][1])
assert abs(math.log(cr/ar)-(t0-t1))<1e-15
print(f"corr_ratio={cr:.6f} approx_ratio={ar:.6f} diff={cr-ar:.8f}")
print(f"log_terms lo={t0:.8f} hi={-t1:.8f} net={t0-t1:.8f} gross={t0+t1:.8f} net_over_gross={(t0-t1)/(t0+t1):.4%}")
print("formal_pass=0")
