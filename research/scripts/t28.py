import numpy as np
exec(open('t27a.py').read().split("import collections")[0])
# market index: equal-weight daily return
mr=np.nanmean(np.where(np.abs(ret)<0.3,ret,np.nan),axis=1); mr[0]=0
idx=np.cumprod(1+np.nan_to_num(mr))
amt=np.nansum(C*V,axis=1)
ma20=np.array([idx[max(0,t-19):t+1].mean() for t in range(T)])
a5=np.array([amt[max(0,t-4):t+1].mean() for t in range(T)]); a20=np.array([amt[max(0,t-19):t+1].mean() for t in range(T)])
s1=idx>ma20; s2=a5>a20
# sentiment: count of limit-ups that day
nlim=lim.sum(axis=1)
def rep(sel,name):
  if len(sel)<20: print(name,'n',len(sel)); return
  n=len(sel); print(f'{name}: n={n} 先+20%={np.mean([r[5] for r in sel]):.1%} 先-8%={np.mean([r[6] for r in sel]):.1%} 最高中位={np.median([r[4] for r in sel]):.1%}')
b=[r for r in rows if r[2]]
conds={'全部':lambda t:True,'开关1(站上MA20)':lambda t:s1[t],'开关1&2':lambda t:s1[t] and s2[t],'非开关1':lambda t:not s1[t],
 '涨停数>=60':lambda t:nlim[t]>=60,'涨停数>=60&MA20':lambda t:nlim[t]>=60 and s1[t],'涨停数<30':lambda t:nlim[t]<30}
for k,f in conds.items():
  rep([r for r in b if f(r[9])],k)
  for y in range(2021,2027): rep([r for r in b if f(r[9]) and r[1]==y],'   '+str(y))
print('开关1开启天数占比',s1[260:].mean(),'开关1&2',(s1&s2)[260:].mean())
for k in types:
  rep([r for r in b if r[0]==k and s1[r[9]] and s2[r[9]]],'开关1&2 '+k)
# monthly trigger count
