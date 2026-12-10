import pandas as pd,numpy as np
d=pd.read_parquet('cache/daily_bs.parquet')
d=d[d.code.str[3:].str.startswith(('600','601','603','605','000','001','002','003'))]
d=d[d.tradestatus==1]
days=sorted(d.date.unique());di={x:i for i,x in enumerate(days)}
syms=sorted(d.code.unique());si={x:i for i,x in enumerate(syms)}
T,N=len(days),len(syms)
ti=d.date.map(di).values;ci=d.code.map(si).values
def mk(): return np.full((T,N),np.nan)
O,H,L,C,V,ST,RC=mk(),mk(),mk(),mk(),mk(),mk(),mk()
g=(1+d.pctChg.fillna(0)/100).values
d=d.assign(g=g,ti=ti,ci=ci).sort_values(['ci','ti'])
d['cum']=d.groupby('ci').g.cumprod()
f=d.cum/d.close
O[d.ti,d.ci]=d.open*f;H[d.ti,d.ci]=d.high*f;L[d.ti,d.ci]=d.low*f;C[d.ti,d.ci]=d.cum;RC[d.ti,d.ci]=d.close;V[d.ti,d.ci]=d.volume;ST[d.ti,d.ci]=d.isST
last=d.groupby('ci').ti.max()
np.savez('cache/bs_arr.npz',O=O,C=C,RC=RC,H=H,L=L,V=V,ST=ST,days=np.array(days),syms=np.array(syms),last=last.reindex(range(N)).values)
print(T,N,(last<T-5).sum())
