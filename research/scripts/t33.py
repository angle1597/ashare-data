exec(open('t29c.py').read().split("S=ap(S)")[0])
S=ap(S)
S=S[S.ap<0.2]
eq=np.nanmean(np.where(np.isfinite(C[1:]/C[:-1]),C[1:]/C[:-1]-1,np.nan)*np.where(main,1,np.nan),axis=1)
idx=np.concatenate([[1],np.cumprod(1+np.nan_to_num(eq))]);ma20=pd.Series(idx).rolling(20).mean().values
on=lambda t: idx[t-1]>ma20[t-1]
stat(S,'低成交额冷门池')
stat(S[[on(t) for t in S.t0]],'  +等权指数>MA20')
stat(S[[not on(t) for t in S.t0]],'  指数<MA20')
tr=S[S.t0.map(lambda t:days[t][:4]<='2024')];te=S[S.t0.map(lambda t:days[t][:4]>='2025')]
stat(tr,'训练≤2024');stat(te,'样本外2025-26')
stat(te[[on(t) for t in te.t0]],'样本外+开关')
