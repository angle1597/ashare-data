import json,numpy as np,os
U=json.load(open('cache/main_universe.json'))
days=sorted({x['d'] for x in json.load(open('cache/q_sh600000.json'))}|{x['d'] for x in json.load(open('cache/q_sz000001.json'))})
di={d:i for i,d in enumerate(days)};T=len(days)
syms=[];A=[]
for u in U:
    fn=f"cache/q_{u['symbol']}.json"
    if not os.path.exists(fn): continue
    try: q=json.load(open(fn))
    except: continue
    if len(q)<130: continue
    a=np.full((5,T),np.nan)
    for x in q:
        i=di.get(x['d'])
        if i is not None: a[:,i]=[x['o'],x['c'],x['h'],x['l'],x['v']]
    A.append(a);syms.append(u['symbol'])
A=np.array(A).transpose(1,2,0)
np.savez('cache/full.npz',O=A[0],C=A[1],H=A[2],L=A[3],V=A[4],days=np.array(days),syms=np.array(syms))
print(T,len(syms),days[0],days[-1])
