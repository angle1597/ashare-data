import math
lo,mid,hi=15.6852/4.2567,40.0906/8.3049,24.4054/4.0483
t=[]
for a,b in [(lo,mid),(mid,hi)]:
 u=0.5*math.log(b/a); corr=(1-math.tanh(u)/u)/(u*u/3); t.append(math.log(corr/(1-2*u*u/5)))
r=t[1]/t[0]; h=0.01; f=lambda x:(1-x)/(1+x)
asym=(abs(f(r-h)-f(r))-abs(f(r+h)-f(r)))*100
terms={}
for n in (2,4,6,8,10):
 d=2*math.factorial(n)/(1+r)**(n+1); terms[n]=2*d*h**n/math.factorial(n)*100
assert abs(r-0.458297)<1e-6 and abs(asym-0.012899)<1e-6
assert abs(terms[6]-2.851922e-11)<1e-15 and abs(terms[6]/asym*100-0.000000221)<1e-9
assert abs(terms[8]-1.341051e-15)<1e-20
print(f"r={r:.6f} asymmetry_pp={asym:.9f}")
for n in (2,4,6,8,10): print(f"order{n}_pp={terms[n]:.6e} share_pct={terms[n]/asym*100:.6e}")
print(f"sixth_over_eighth={terms[6]/terms[8]:.4f} remainder_after8_pp={asym-sum(terms[n] for n in (2,4,6,8)):.3e}")
print("formal_pass=0")
