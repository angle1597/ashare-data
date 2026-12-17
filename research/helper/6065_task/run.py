import math
lo,mid,hi=15.6852/4.2567,40.0906/8.3049,24.4054/4.0483
t=[]
for a,b in [(lo,mid),(mid,hi)]:
 u=0.5*math.log(b/a); corr=(1-math.tanh(u)/u)/(u*u/3); t.append(math.log(corr/(1-2*u*u/5)))
r=t[1]/t[0]; h=0.01; f=lambda x: ((1+x)/h)**2
up,down=f(r+h)-f(r),f(r)-f(r-h); asym=up-down
su,sd=asym/up,asym/down; diff=sd-su; prod=su*sd
ratio=prod/(diff*diff); even=((1+r)/h)**2
assert abs(ratio-(even-0.25))<1e-9 and abs(asym-2)<1e-12
print(f"r={r:.6f} product_over_diff_sq={ratio:.4f} even_ratio={even:.4f} diff={ratio-even:.4f}")
print(f"identity: 1/diff=((1+r)/h)^2-1/4, quarter={0.25:.4f}=(h/(2h))^2, asym={asym:.6f}")
print("formal_pass=0")
