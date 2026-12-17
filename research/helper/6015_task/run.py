import math
lo,mid,hi=15.6852/4.2567,40.0906/8.3049,24.4054/4.0483
t=[]
for a,b in [(lo,mid),(mid,hi)]:
    u=0.5*math.log(b/a); corr=(1-math.tanh(u)/u)/(u*u/3); approx=1-2*u*u/5
    t.append(math.log(corr/approx))
r=t[1]/t[0]; f=lambda x:(1-x)/(1+x); deriv=-2/(1+r)**2
h=1e-6; assert abs((f(r+h)-f(r-h))/(2*h)-deriv)<1e-9
print(f"r={r:.6f} net_over_gross={f(r):.6%} deriv={deriv:.6f}")
print(f"r_plus_0.01 delta={f(r+0.01)-f(r):.6%} r_minus_0.01 delta={f(r-0.01)-f(r):.6%}")
print(f"asymmetry_pp={(abs(f(r-0.01)-f(r))-abs(f(r+0.01)-f(r)))*100:.6f}")
print("formal_pass=0")
