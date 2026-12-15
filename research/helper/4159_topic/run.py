#!/usr/bin/env python3
"""4159 纸面期(12-14起)逐日收益 vs 回测分布95%区间. paper only, formal_pass=0.
冻结引擎=3071变体(4010逐字信号层+引擎:8槽+T+1收盘买+Hd10+0.5%往返+30种子+爆发日>20不进槽),
先复现终值中位2.7307 assert. 回测逐日收益=30种子净值日收益 pooled(seed-days)与逐日跨种子中位两口径;
95%区间=[p2.5,p97.5]. 纸面: 12-14/12-15正式信号0 fail-closed(isST缺失,见4141), 纸面0/30, 逐日收益0.
注意: 纸面空仓0收益与回测(多为持仓)分布对比仅为形式落点, 不构成策略验证."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path.home()/".local/lib/python3.12/site-packages"))
import numpy as np
W = pathlib.Path.home()/"workspace"
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV'); ISST=bs['isST'].astype(float).copy()
T,N=C.shape; print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0); Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(ISST<0.5)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
    P_=np.full_like(x,np.nan)
    for t in range(T):
        ii=np.where(elig[t])[0]
        if len(ii)<300: continue
        o=np.argsort(np.argsort(x[t,ii])); P_[t,ii]=(o+0.5)/len(ii)
    return P_
mask=elig&(pct(r20)>0.6)&(pct(amt20)<=0.2)&(pct(off60)<=0.2)
P=np.cumprod(1+Rc,axis=0)
s=days.index(next(x for x in days if x>='2021-01-04')); e=max(i for i,x in enumerate(days) if x<='2026-11-30')
print(f"FULL {days[s]}..{days[e]} days={e-s+1} burst_days={sum(int(mask[t].sum())>20 for t in range(s,e))}")
cands={}
for t in range(s,e):
    if int(mask[t-1].sum())>20: continue
    ii=np.where(mask[t-1]&traded[t]&elig[t]&~luS[t])[0]
    if len(ii): cands[t]=ii
def run(seed,cost=0.005,Hd=10):
    rng=np.random.default_rng(seed); K=8
    cap=np.full(K,1.0/K); hold=np.full(K,-1); ent=np.zeros(K,int); exd=np.zeros(K,int); cap_ent=np.zeros(K)
    eq=np.zeros(e-s+1); trades=[]; nheld=np.zeros(e-s+1,int)
    for t in range(s,e+1):
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e):
                r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+r-cost); hold[j]=-1
                trades.append((ent[j],t,int(i),r-cost))
        if t<e and t in cands:
            free=[j for j in range(K) if hold[j]<0]; held=set(h for h in hold if h>=0)
            cl=[i for i in cands[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick):
                    hold[j]=int(i); ent[j]=t; exd[j]=t+Hd; cap_ent[j]=cap[j]
        v=cap.copy()
        for j in range(K):
            if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
        eq[t-s]=v.sum(); nheld[t-s]=int((hold>=0).sum())
    return eq,trades,nheld
eqs=[]; ntr=[]; helds=[]
for sd in range(30):
    eq,tr,nh=run(sd); eqs.append(eq); ntr.append(len(tr)); helds.append(nh)
eqs=np.array(eqs); helds=np.array(helds); terms=eqs[:,-1]
print(f"REPLICA med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} trades_med={np.median(ntr):.0f} target=2.7307")
assert abs(np.median(terms)-2.7307)<0.00005
dret=eqs[:,1:]/eqs[:,:-1]-1  # 30 x (days-1)
pool=dret.ravel(); med_day=np.median(dret,axis=0)
for lab,x in [('POOLED_SEEDDAYS',pool),('MEDIAN_SEED_DAY',med_day)]:
    q=np.percentile(x,[0.5,2.5,5,25,50,75,95,97.5,99.5])
    print(f"{lab} n={len(x)} mean={x.mean():.6f} sd={x.std():.6f} p0.5={q[0]:.6f} p2.5={q[1]:.6f} p5={q[2]:.6f} p25={q[3]:.6f} p50={q[4]:.6f} p75={q[5]:.6f} p95={q[6]:.6f} p97.5={q[7]:.6f} p99.5={q[8]:.6f} zero_share={(x==0).mean():.4f} neg_share={(x<0).mean():.4f} pctile_of_0={(x<0).mean()*100:.2f}")
# 持仓日 vs 空仓日(全8槽空) 分开: 纸面为空仓, 应与空仓日比(恒0)
held_next=helds[:,1:]
print(f"HELD_SLOTS mean={held_next.mean():.4f} seeddays_allcash={(held_next==0).mean():.4f} seeddays_full8={(held_next==8).mean():.4f}")
print(f"ALLCASH_DAY_RET n={int((held_next==0).sum())} unique={sorted(set(np.round(pool[held_next.ravel()==0],10)))[:5]}")
# 2日滚动累计分布(pooled)
r2=(eqs[:,2:]/eqs[:,:-2]-1).ravel(); q=np.percentile(r2,[2.5,50,97.5])
print(f"ROLL2D n={len(r2)} p2.5={q[0]:.6f} p50={q[1]:.6f} p97.5={q[2]:.6f} pctile_of_0={(r2<0).mean()*100:.2f}")
# 逐年日收益95%区间(pooled)
yrs=np.array([days[s+1+i][:4] for i in range(dret.shape[1])])
for y in sorted(set(yrs)):
    x=dret[:,yrs==y].ravel(); q=np.percentile(x,[2.5,50,97.5])
    print(f"YEAR {y} n={len(x)} p2.5={q[0]:.6f} p50={q[1]:.6f} p97.5={q[2]:.6f} mean={x.mean():.6f}")
# 纸面期
print("PAPER start=2026-12-14 legs=0/30 formal_entries=0 nav=1.000000")
for dt in ['2026-12-14','2026-12-15']:
    print(f"PAPER_DAY {dt} ret=0.000000 cum=0.000000 in95_pooled={bool(np.percentile(pool,2.5)<=0<=np.percentile(pool,97.5))} in95_median={bool(np.percentile(med_day,2.5)<=0<=np.percentile(med_day,97.5))} note=空仓fail-closed非持仓收益")
print("VERDICT 落95%区间内但为空仓恒0,检验无信息量;纸面0/30未启动,不构成验证 formal_pass=0")
