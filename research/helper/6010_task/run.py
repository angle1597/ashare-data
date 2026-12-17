import math
lo,mid,hi=15.6852/4.2567,40.0906/8.3049,24.4054/4.0483
rows=[]
for name,a,b in [("lo-mid",lo,mid),("mid-hi",mid,hi)]:
    u=0.5*math.log(b/a); corr=(1-math.tanh(u)/u)/(u*u/3); approx=1-2*u*u/5
    rows.append((corr,approx)); print(f"{name} rel_err={corr/approx-1:.6%} log_term={math.log(corr/approx):.8f}")
e=[c/a-1 for c,a in rows]; t=[math.log(c/a) for c,a in rows]
r_e,r_t=e[1]/e[0],t[1]/t[0]; net_gross=(t[0]-t[1])/(t[0]+t[1])
assert abs((1-r_t)/(1+r_t)-net_gross)<1e-15
print(f"rel_err_ratio={r_e:.6f} (1-r)/(1+r)={ (1-r_e)/(1+r_e):.6%}")
print(f"log_ratio={r_t:.6f} (1-r)/(1+r)={(1-r_t)/(1+r_t):.6%} net_over_gross={net_gross:.6%}")
print(f"rel_vs_log_identity_diff_pp={((1-r_e)/(1+r_e)-net_gross)*100:.6f}")
print("formal_pass=0")
