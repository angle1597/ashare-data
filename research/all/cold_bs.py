import numpy as np
import re,sys
src=open('gdhs_port.py').read()
b2=open('gdhs_bt2.py').read().split("rows=[]")[0]
b2=b2.replace("d=np.load('cache/full5.npz',allow_pickle=True);O,C,H,L=[d[k].astype(float) for k in 'OCHL'];syms=[str(s) for s in d['syms']];days=[str(x) for x in d['days']]",
 "d=np.load('cache/'+SRC+'.npz',allow_pickle=True);O,C,H,L=[d[k].astype(float) for k in 'OCHL'];syms=[str(s) for s in d['syms']];days=[str(x) for x in d['days']]")
rest=src.split("\n",2)[2]  # drop import and exec
rest=rest.split("import itertools")[0]
SRC=sys.argv[1]
RCa=np.load('cache/bs_arr.npz')['RC'] if SRC=='bs_arr' else None
rest=rest.replace('sh*C[t0-1,i]','sh*(RCa[t0-1,i] if RCa is not None else C[t0-1,i])')
exec(b2+"\n"+rest)
if SRC=='bs_arr':
    last=np.load('cache/bs_arr.npz',allow_pickle=True)['last'];dl=[s[-6:] for s,l in zip(syms,last) if l<T-5]
    print('信号中后来退市/长停牌股:',S.code.isin(dl).sum(),'/',len(S))
    print('gdhs覆盖的退市股数',len(set(R.code)&set(dl)),'/',len(dl))
for rank in (('mv',True),('chg',True)):
  for slots in (1,2):
    s,_=sim(slots,0.2,-0.1,60,rank);print(SRC,slots,'只',rank[0],s)
