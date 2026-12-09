exec(open('gdhs_port.py').read().split("import itertools")[0].replace("print('信号'","pass#"))
# small-cap regime: equal-weight return of smallest-20% MV main board vs all main board, trailing 60d
mvp=C.copy()  # proxy: price*constant shares unknown -> use R mv by quarter; simpler: use stocks in R q==0 of latest rp
ret=np.where(np.isfinite(C[1:]/C[:-1]),C[1:]/C[:-1]-1,0);ret=np.clip(ret,-0.2,0.2)
small=np.zeros((T,N),bool)
for rp,g in R[R.q==0].groupby('rp'):
    t=g.t0.min();small[t:, :]=False;small[t:,g.i.values]=True
ew_s=np.array([ret[t-1][small[t]&main].mean() if t>0 and small[t].any() else 0 for t in range(T)])
ew_a=np.array([ret[t-1][main].mean() if t>0 else 0 for t in range(T)])
rel=pd.Series(ew_s-ew_a).rolling(60).sum().values
S0=S.copy()
for th in (None,0):
  for lb in (60,):
    if th is None: S=S0
    else: S=S0[[rel[t]>th for t in S0.t0]]
    for slots,tp,sl,mh in ((2,0.2,-0.1,60),(2,0.3,None,120),(1,0.2,-0.1,60)):
        s,_=sim(slots,tp,sl,mh,('mv',True));print('风格过滤' if th is not None else '无过滤',len(S),slots,tp,sl,mh,s)
print({y:round(float(np.nanmean(rel[[i for i,d in enumerate(days) if d[:4]==y]])),3) for y in ['2021','2022','2023','2024','2025','2026']})
