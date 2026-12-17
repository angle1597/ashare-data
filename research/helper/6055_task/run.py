import math
lo,mid,hi=15.6852/4.2567,40.0906/8.3049,24.4054/4.0483
t=[]
for a,b in [(lo,mid),(mid,hi)]:
 u=0.5*math.log(b/a); corr=(1-math.tanh(u)/u)/(u*u/3); t.append(math.log(corr/(1-2*u*u/5)))
r=t[1]/t[0]; f=lambda x: ((1+x)/0.01)**2
up,down=f(r+0.01)-f(r),f(r)-f(r-0.01); asym=up-down
su,sd=asym/up,asym/down; diff=sd-su
assert abs(diff/su-sd)<1e-15 and abs(diff/sd-su)<1e-15
print(f"share_up={su:.6%} share_down={sd:.6%} diff_pp={diff*100:.6f}")
print(f"diff_over_share_up={diff/su:.6%} equals_share_down={sd:.6%}")
print(f"diff_over_share_down={diff/sd:.6%} equals_share_up={su:.6%}")
print("formal_pass=0")
