import sys;sys.argv=['x','99']
exec(open('port.py').read().split('ALL=np.ones')[0])
ALL=np.ones((T,N),bool)
M=(nDNy>=50)[:,None]&ALL&(G<-.02)&buy
rng=np.random.default_rng(0);tr=[]
t=t0
while t<=t1:
    c=np.where(M[t])[0]
    if len(c):
        i=rng.choice(c);te=min(t+5,T-1);r=Cf[te,i]/O[t,i]-1;tr.append((days[t],syms[i],round(G[t,i],3),round(r,3)));t=te+1
    else: t+=1
for x in tr: print(x)
r=np.array([x[3] for x in tr]);print(len(r),r.mean(),np.median(r),np.prod(1+r-0.005))
