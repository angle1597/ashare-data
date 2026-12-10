import numpy as np,pandas as pd
z=np.load('cache/full.npz',allow_pickle=True); C,H,L,V=z['C'],z['H'],z['L'],z['V']; days=z['days']; syms=list(z['syms'])
j=syms.index('sh601595') if 'sh601595' in syms else None; print('上海电影 idx',j)
if j is not None:
    c=C[:,j]; 
    for t in range(len(days)-90,len(days),3): print(days[t],round(c[t],2),int(V[t,j]))
