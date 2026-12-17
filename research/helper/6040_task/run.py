import math
lo,mid,hi=15.6852/4.2567,40.0906/8.3049,24.4054/4.0483
t=[]
for a,b in [(lo,mid),(mid,hi)]:
 u=0.5*math.log(b/a); corr=(1-math.tanh(u)/u)/(u*u/3); t.append(math.log(corr/(1-2*u*u/5)))
r=t[1]/t[0]; h=0.01
f=lambda x: ((1+x)/h)**2
deriv=2*(1+r)/h**2; second=2/h**2
up,down=f(r+0.01)-f(r),f(r)-f(r-0.01)
print(f"r={r:.6f} h={h} const={f(r):.4f} deriv_2(1+r)/h2={deriv:.4f} second={second:.4f}")
print(f"f(r+0.01)={f(r+0.01):.4f} up={up:.4f} linear={deriv*0.01:.4f} quad={0.5*second*0.01**2:.4f}")
print(f"f(r-0.01)={f(r-0.01):.4f} down={down:.4f} asymmetry_up-down={up-down:.4f} rel_up={up/f(r):.4%} rel_down={down/f(r):.4%}")
assert abs((up-down)-second*0.01**2)<1e-9
print("formal_pass=0")
