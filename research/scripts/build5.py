import json,glob,numpy as np,os
fs=sorted(glob.glob('cache/k5/*.json'))
days=sorted({x[0] for x in json.load(open('cache/k5/sh600000.json'))}|{x[0] for x in json.load(open('cache/k5/sz000001.json'))})
di={d:i for i,d in enumerate(days)};T=len(days);A=[];syms=[];nadj=0
for f in fs:
    try:q=json.load(open(f))
    except:continue
    if len(q)<130:continue
    a=np.full((5,T),np.nan)
    for d,o,h,l,c,v in q:
        i=di.get(d)
        if i is not None:a[:,i]=[o,c,h,l,v/100]
    # crude back-adjust for splits/large ex-rights: prev close -> open gap < -10.5% on main board
    C=a[1];idx=np.where(np.isfinite(C))[0]
    for k in range(1,len(idx)):
        p,t=idx[k-1],idx[k];g=a[0,t]/C[p]
        if g<0.895 and a[1,t]/C[p]<0.895:
            a[:4,:t]*=g;nadj+=1
    A.append(a);syms.append(os.path.basename(f)[:-5])
A=np.array(A).transpose(1,2,0)
np.savez('cache/full5.npz',O=A[0],C=A[1],H=A[2],L=A[3],V=A[4],days=np.array(days),syms=np.array(syms))
print(T,len(syms),days[0],days[-1],'adj',nadj)
