import math
lo,mid,hi=15.6852/4.2567,40.0906/8.3049,24.4054/4.0483
t=[]
for a,b in [(lo,mid),(mid,hi)]:
 u=0.5*math.log(b/a); corr=(1-math.tanh(u)/u)/(u*u/3); t.append(math.log(corr/(1-2*u*u/5)))
r=t[1]/t[0]; h=0.01
terms={}
for n in (2,4,6,8,10,12):
 d=2*math.factorial(n)/(1+r)**(n+1); terms[n]=2*d*h**n/math.factorial(n)*100
 assert abs(terms[n]-400*h**n/(1+r)**(n+1))<1e-18*max(1,terms[n])
assert abs(r-0.458297)<1e-6
const=((1+r)/h)**2
assert abs(const-21266.3090)<1e-3
print(f"r={r:.6f} h={h} const_ratio={const:.4f}")
for a,b in [(2,4),(4,6),(6,8),(8,10),(10,12)]:
 ratio=terms[a]/terms[b]; assert abs(ratio-const)<1e-6
 print(f"order{a}_pp={terms[a]:.6e} ratio_{a}_over_{b}={ratio:.4f}")
print(f"order12_pp={terms[12]:.6e}")
print("formal_pass=0")
