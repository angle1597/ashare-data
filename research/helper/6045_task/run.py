import math
lo,mid,hi=15.6852/4.2567,40.0906/8.3049,24.4054/4.0483
t=[]
for a,b in [(lo,mid),(mid,hi)]:
 u=0.5*math.log(b/a); corr=(1-math.tanh(u)/u)/(u*u/3); t.append(math.log(corr/(1-2*u*u/5)))
r=t[1]/t[0]; f=lambda x: ((1+x)/0.01)**2
up,down=f(r+0.01)-f(r),f(r)-f(r-0.01); asym=up-down; quad=1.0
assert abs(asym-2.0)<1e-9
print(f"r={r:.6f} up={up:.4f} down={down:.4f} asymmetry={asym:.4f} quad={quad:.4f}")
print(f"asym_over_up={asym/up:.6%} asym_over_down={asym/down:.6%} quad_over_up={quad/up:.6%} quad_over_down={quad/down:.6%}")
print(f"asym_over_up_plus_down={asym/(up+down):.6%}")
print("formal_pass=0")
