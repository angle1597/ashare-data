import math
lo,mid,hi=15.6852/4.2567,40.0906/8.3049,24.4054/4.0483
t=[]
for a,b in [(lo,mid),(mid,hi)]:
 u=0.5*math.log(b/a); corr=(1-math.tanh(u)/u)/(u*u/3); t.append(math.log(corr/(1-2*u*u/5)))
r=t[1]/t[0]; f=lambda x: ((1+x)/0.01)**2
up,down=f(r+0.01)-f(r),f(r)-f(r-0.01); asym=up-down
su,sd=asym/up,asym/down; diff=sd-su; prod=su*sd
assert abs(prod-diff)<1e-15
print(f"share_up={su:.6%} share_down={sd:.6%} product={prod:.6e} diff={diff:.6e} diff_sq={diff*diff:.6e}")
print(f"product_over_diff={prod/diff:.6f} product_over_diff_sq={prod/(diff*diff):.4f} one_over_diff={1/diff:.4f}")
print("formal_pass=0")
