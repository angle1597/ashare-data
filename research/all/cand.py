exec(open('gdhs_port.py').read().split("import itertools")[0].replace("print('信号'","pass#"))
print('last day',days[-1],T)
ret=np.clip(np.where(np.isfinite(C[1:]/C[:-1]),C[1:]/C[:-1]-1,0),-.2,.2)
# recent signals (window 20 trading days)
Rr=R.copy();Rr['mv']=[sh for sh in Rr.mv]
# recompute current mv with latest close
last=T-1
import glob
sh={}
for f in sorted(glob.glob('cache/gdhs/*.pkl')):
    g=pd.read_pickle(f)
    for code,s in zip(g['代码'],g['总股本']): sh[code]=s
Rr['mv_now']=[sh.get(c,np.nan)*C[last,i] for c,i in zip(Rr.code,Rr.i)]
cur=Rr[(Rr.t0>=T-45)&(Rr.rp=="20260930")]
print(len(cur))
print(cur[(cur.n<1e4)&(cur.chg<-10)].sort_values('mv')[['rp','code','n','chg','mv','q','dv','t0']].to_string())
print(R[R.rp==R.rp.max()].shape, R.rp.max())
# style switch
small=np.zeros(N,bool)
rp=R.rp.max();g=R[(R.rp==rp)]
# smallest 20% by current mv across all main with price
mvall=np.array([sh.get(s,np.nan) for s in syms])*C[last]
ok=main&np.isfinite(mvall)
thr=np.nanpercentile(mvall[ok],20);sm=ok&(mvall<=thr)
ew_s=[np.nanmean(ret[t-1][sm]) for t in range(T-60,T)];ew_a=[np.nanmean(ret[t-1][main]) for t in range(T-60,T)]
print('rel60',np.sum(ew_s)-np.sum(ew_a))
print('---')
ew_s=[np.nansum(np.where(sm,np.nan_to_num(ret[t-1]),0))/sm.sum() for t in range(T-60,T)]
ew_a=[np.nansum(np.where(main,np.nan_to_num(ret[t-1]),0))/main.sum() for t in range(T-60,T)]
print('rel60',sum(ew_s)-sum(ew_a),sum(ew_s),sum(ew_a))
g=pd.read_pickle('cache/gdhs/20260930.pkl').set_index('代码')
for c in ['001225','001259','603151']:
    i=c2i[c];t0=int(R[(R.rp=='20260930')&(R.code==c)].t0.iloc[0])
    print(c,g.loc[c,'名称'],days[t0],'open',O[t0,i],'now',C[last,i],C[last,i]/O[t0,i]-1,'mvnow亿',sh[c]*C[last,i]/1e8)
print('===',ok.sum(),thr)
mm=mvall[ok];mm=mm[np.isfinite(mm)];thr=np.percentile(mm,20);sm=ok&np.isfinite(mvall)&(mvall<=thr)
ew_s=[np.mean(np.nan_to_num(ret[t-1])[sm]) for t in range(T-60,T)]
print('rel60',sum(ew_s)-sum(ew_a),sum(ew_s),sum(ew_a),sm.sum())
