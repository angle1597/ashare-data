import numpy as np
src=open('cyqbt.py').read().split("for hold in")[0]
src=src.replace('cache/full.npz','cache/full5.npz').replace('cache/cyq.npz','cache/cyq5.npz')
exec(src)
ev_src=open('cyqev.py').read().split("for hold in [5")[0].split('\n',1)[1].replace('cache/events.pkl','cache/events5.pkl')
exec(ev_src)
with np.errstate(all='ignore'):
    import pandas as pd
    v20=pd.DataFrame(V).rolling(20).mean().values;v250=pd.DataFrame(V).rolling(250,min_periods=120).mean().values
    VR=v20/v250
    q90=np.nanpercentile(np.where(main[None,:],VR,np.nan),90,axis=1)[:,None]
    q10=np.nanpercentile(np.where(main[None,:],VR,np.nan),10,axis=1)[:,None]
def run(S,name,pick='PR'):
    S=S.copy();S[:250]=False;hold,sl,tp=10,0.08,0.20
    eq=1.0;t=250;tr=[];peak=1;mdd=0
    while t<T-hold-1:
        c=np.where(S[t])[0]
        c=[i for i in c if np.isfinite(O[t+1,i]) and O[t+1,i]<C[t,i]*1.095]
        if not c: t+=1;continue
        key=(lambda i:PR[t,i]) if pick=='PR' else (lambda i:VR[t,i])
        i=min(c,key=key);o=O[t+1,i];r=None
        for j in range(t+2,t+1+hold):
            if L[j,i]<=o*(1-sl): r=-sl;break
            if H[j,i]>=o*(1+tp): r=tp;break
        if r is None: r=C[j,i]/o-1
        r-=0.003;eq*=1+r;tr.append((days[t+1],r));peak=max(peak,eq);mdd=min(mdd,eq/peak-1);t=j
    x=np.array([a[1] for a in tr]);yrs=(T-250)/242
    print(f'== {name}: 笔数{len(x)} 胜率{(x>0).mean()*100:.0f}% 每笔{x.mean()*100:.2f}% 总{(eq-1)*100:.0f}% 年化{(eq**(1/yrs)-1)*100:.0f}% 最大回撤{mdd*100:.0f}%')
    for y in['2021','2022','2023','2024','2025','2026']:
        xy=np.array([a[1] for a in tr if a[0][:4]==y])
        if len(xy): print(' ',y,len(xy),f'胜{(xy>0).mean()*100:.0f}% 复利{(np.prod(1+xy)-1)*100:.0f}%')
    # event-level (all signals, not portfolio)
    R=fwd(10,0.20,0.08);SS=S&np.isfinite(R);ts,ii=np.where(SS);xr=R[ts,ii]
    base=np.nanmean(np.where(main[None,:],R,np.nan),1)
    print('  全部信号',len(xr),f'胜{(xr>0).mean()*100:.0f}% 均{xr.mean()*100:.2f}% 超额{(xr-base[ts]).mean()*100:.2f}%')
    for y in['2021','2022','2023','2024','2025','2026']:
        m=np.array([days[t][:4]==y for t in ts])
        if m.sum(): print('   ',y,m.sum(),f'胜{(xr[m]>0).mean()*100:.0f}% 超额{(xr[m]-base[ts[m]]).mean()*100:.2f}%')
print('E per year',{y:int(E[[i for i,d in enumerate(days) if d[:4]==y]].sum()) for y in['2021','2022','2023','2024','2025','2026']})
S27=E&(PR<0.10)&main[None,:]&low
run(S27,'v2.7 回购增持+获利盘<10%')
run(S27&~(VR>=q90),'v2.9 再排除放量前10%')
run(S27&(VR<=q10),'v2.9 只取冷门后10%')
