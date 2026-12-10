exec(open('etf_mom.py').read().split('res=[]')[0])
import numpy as np
for L in [40,50,60,70,80,100]:
    row=[]
    for K in [2,3]:
        anns=[];dds=[]
        for off in range(0,20,4):
            st=R.index[R.index>='2019-07-01'][off]
            s=run(L,5,K,20,'none',start=str(st.date())); a=stats(s); anns.append(a[0]); dds.append(a[1])
        row.append(f"K{K}: ann {np.median(anns):.1f} (range {min(anns):.1f}~{max(anns):.1f}) dd {np.median(dds):.1f}")
    print(L,row)
# mkt filter version for L60
for K in [2,3]:
    anns=[]
    for off in range(0,20,4):
        st=R.index[R.index>='2019-07-01'][off]; anns.append(stats(run(60,5,K,20,'mkt',start=str(st.date())))[0])
    print('mkt L60 K',K,anns)
# yearly for best
s=run(60,5,2,20,'none'); b=bench[bench.index>='2019-07-01']; ew=R[pool][R.index>='2019-07-01'].mean(axis=1)
y=pd.DataFrame({'策略':s,'等权':ew,'300':b}).groupby(lambda d:d.year).apply(lambda x:((1+x).prod()-1)*100).round(1); print(y)
# current picks
px=(1+R[pool].fillna(0)).cumprod().where(R[pool].notna()); m=(px.shift(5)/px.shift(65)-1).iloc[-1].dropna().sort_values(ascending=False)
print(P.index[-1].date(), [(N[k],round(v*100,1)) for k,v in m.head(5).items()])
