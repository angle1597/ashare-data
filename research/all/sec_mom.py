import numpy as np,pickle,collections
d=np.load('cache/full5.npz',allow_pickle=True);C=d['C'].astype(float);H_=d['H'].astype(float);L=d['L'].astype(float);V=d['V'].astype(float)
syms=[str(s) for s in d['syms']];days=[str(x)[:10] for x in d['days']];T,N=C.shape
mem=pickle.load(open('cache/bk_members.pkl','rb'))
code=lambda s:s[-6:]
ind=np.full(N,-1);bn=[b for b in mem if b not in('综合行业','交通运输')]
s2i={code(s):i for i,s in enumerate(syms)}
for k,b in enumerate(bn):
    for s in mem[b]:
        if code(s) in s2i: ind[s2i[code(s)]]=k
main=np.array([code(s)[:3] in('600','601','603','605','000','001','002','003') for s in syms])
print('有行业的主板股',(main&(ind>=0)).sum(),'/',main.sum(),days[0],days[-1])
ret=C[1:]/C[:-1]-1;ret=np.vstack([np.full((1,N),np.nan),ret]);ret[np.abs(ret)>0.25]=np.nan
def mom(n,t): return C[t]/C[t-n]-1
import sys
Hh=int(sys.argv[1]) if len(sys.argv)>1 else 20;starts=list(range(130,T-Hh-2,Hh))
def fwd(t): 
    a=C[t+1];b=C[t+1+Hh];return b/a-1   # buy at close t+1
uplim=lambda t: (C[t]/C[t-1]-1)>0.095  # skip stocks limit-up on signal day (often unbuyable)
res=collections.defaultdict(list);yr=[]
for t in starts:
    yr.append(days[t][:4])
    m20=mom(20,t);m60=mom(60,t);fr=fwd(t)
    ok=main&(ind>=0)&np.isfinite(m20)&np.isfinite(m60)&np.isfinite(fr)&(C[t]>=3)&~uplim(t)
    base=np.nanmean(fr[ok])
    # industry momentum (equal-weight of members' 20d)
    im20=np.array([np.nanmean(m20[ok&(ind==k)]) if (ok&(ind==k)).sum()>=5 else np.nan for k in range(len(bn))])
    im60=np.array([np.nanmean(m60[ok&(ind==k)]) if (ok&(ind==k)).sum()>=5 else np.nan for k in range(len(bn))])
    top3=np.argsort(-np.nan_to_num(im20,nan=-9))[:3];top3_60=np.argsort(-np.nan_to_num(im60,nan=-9))[:3]
    bot3=np.argsort(np.nan_to_num(im20,nan=9))[:3]
    insec=ok&np.isin(ind,top3);insec60=ok&np.isin(ind,top3_60)
    def pick(mask,score,k=10,asc=False):
        idx=np.where(mask)[0];
        if len(idx)==0: return np.nan
        o=idx[np.argsort(score[idx])] if asc else idx[np.argsort(-score[idx])];return np.nanmean(fr[o[:k]])-base
    res['强板块(20日前3)里最强10只'].append(pick(insec,m20))
    res['强板块(60日前3)里最强10只'].append(pick(insec60,m60))
    res['强板块里全部个股'].append(np.nanmean(fr[insec])-base)
    res['全市场最强10只(不看板块)'].append(pick(ok,m20))
    res['强板块里最弱10只(补涨)'].append(pick(insec,m20,asc=True))
    res['弱板块里最强10只'].append(pick(ok&np.isin(ind,bot3),m20))
    res['弱板块(20日后3)全部'].append(np.nanmean(fr[ok&np.isin(ind,bot3)])-base)
yr=np.array(yr)
print('每期20日，买入=信号次日收盘，基准=主板(有行业,≥3元)等权，未扣成本；期数',len(starts))
for k,v in res.items():
    v=np.array(v);by={y:np.nansum(v[yr==y])*100 for y in sorted(set(yr))}
    print(f"{k:18s} 每期超额{np.nanmean(v)*100:+.2f}% 年化约{np.nanmean(v)*12.6*100:+.1f}% 胜率{np.nanmean(v>0)*100:.0f}% |"," ".join(f"{y}:{x:+.0f}" for y,x in by.items()))
