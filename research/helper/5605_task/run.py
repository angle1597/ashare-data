#!/usr/bin/env python3
"""5605 62参数邻域:持有天数7/10/15/20 x 价格下限3/4/5元 热力表(终值中位/最大回撤中位@0.5%,30种子)。
复用5592前~140行62引擎数据口径:SHA门/v2窗2021-01-04..2026-11-30/主板/PIT isST/nhist>=120/bad60=0/
分位mask(r20>0.6, amt20<=0.2, off60<=0.2)/信号日t-1 mask、t日收盘买(次日收盘买)/入场日涨停封死排除/
爆发日mask[t-1].sum()>20不进槽/8槽随机选/持有Hd日、停牌或跌停封死顺延至可卖日、样本末强制离场/0.5%成本。
价格下限改elig(Cf>=floor)后pct分位池与mask、爆发日判定全部随之重算(非仅入场过滤)。
只报告不选优不改冻结;冻结格=(10日,3元) assert复现终值中位2.7307。formal_pass=0。"""
import hashlib, pathlib, time
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw

t0=time.time(); W=pathlib.Path.home()/"workspace"; WORK=W/"18w-work"; DATA=WORK/"data"
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1<<20),b''): h.update(b)
    return h.hexdigest()
assert sha(DATA/'cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(WORK/'bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
print('SHA GATE PASSED v2',flush=True)
d=np.load(DATA/'cache_full5_v2.npz',allow_pickle=False)
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
T,N=C.shape; assert (T,N)==(1500,3446)
bs=np.load(WORK/'bs_aligned_v2.npz',allow_pickle=False)
ISST=bs['isST'].astype(float); assert list(bs['days'])==days and list(bs['syms'])==syms
Cf=C.copy()
for t in range(1,T):
    m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
s=days.index('2021-01-04'); e=days.index('2026-11-30')
print(f'v2 T={T} N={N} window {days[s]}..{days[e]}',flush=True)
main=np.array([x[2:5] in ('600','601','603','605','000','001','002','003') for x in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
P_coarse=np.cumprod(1+Rc,axis=0)
def pct(x,elig):
    P_=np.full_like(x,np.nan)
    for t in range(T):
        ii=np.where(elig[t])[0]
        if len(ii)<300: continue
        o=np.argsort(np.argsort(x[t,ii])); P_[t,ii]=(o+0.5)/len(ii)
    return P_
def build(floor):
    elig=main&traded&(nhist>=120)&(Cf>=floor)&(ISST<0.5)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
    mask=elig&(pct(r20,elig)>0.6)&(pct(amt20,elig)<=0.2)&(pct(off60,elig)<=0.2)
    cands={}; burst=0; maskdays=0
    for t in range(s,e):
        if mask[t-1].any(): maskdays+=1
        if int(mask[t-1].sum())>20: burst+=1; continue
        ii=np.where(mask[t-1]&traded[t]&elig[t]&~luS[t])[0]
        if len(ii): cands[t]=ii
    return elig,mask,cands,burst,maskdays
def run62(seed,cands,Hd,cost=0.005):
    rng=np.random.default_rng(seed); K=8
    cap=np.full(K,1.0/K); hold=np.full(K,-1); ent=np.zeros(K,int); exd=np.zeros(K,int)
    eq=np.zeros(e-s+1); ntr=0
    for t in range(s,e+1):
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e):
                cap[j]*=P_coarse[t,i]/P_coarse[ent[j],i]-cost; ntr+=1; hold[j]=-1
        if t<e and t in cands:
            free=[j for j in range(K) if hold[j]<0]; held=set(h for h in hold if h>=0)
            cl=[i for i in cands[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
        v=cap.copy()
        for j in range(K):
            if hold[j]>=0: v[j]=cap[j]*P_coarse[t,hold[j]]/P_coarse[ent[j],hold[j]]
        eq[t-s]=v.sum()
    return eq,ntr

HOLDS=(7,10,15,20); FLOORS=(3,4,5); res={}
for floor in FLOORS:
    elig,mask,cands,burst,maskdays=build(floor)
    pool=sum(len(v) for v in cands.values())
    elig_day_med=float(np.median(elig[s:e].sum(1))); mask_tot=int(mask[s:e].sum())
    print(f'FLOOR {floor} elig_day_med={elig_day_med:.0f} mask_stockdays={mask_tot} burst_days={burst} mask_days={maskdays} cand_days={len(cands)} pool={pool}',flush=True)
    for Hd in HOLDS:
        terms,dds,ntrs=[],[],[]
        for sd in range(30):
            eq,ntr=run62(sd,cands,Hd); terms.append(eq[-1]); ntrs.append(ntr)
            dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
        terms=np.array(terms); dds=np.array(dds)
        res[(Hd,floor)]=dict(med=float(np.median(terms)),p10=float(np.percentile(terms,10)),p90=float(np.percentile(terms,90)),
                             dd=float(np.median(dds)),dd_worst=float(dds.min()),ntr=float(np.median(ntrs)),pool=pool)
        r=res[(Hd,floor)]
        print(f'CELL hold={Hd} floor={floor} term_med={r["med"]:.4f} p10={r["p10"]:.4f} p90={r["p90"]:.4f} dd_med={r["dd"]:.4f} dd_worst_seed={r["dd_worst"]:.4f} trades_med={r["ntr"]:.0f} pool={pool}',flush=True)
frozen=res[(10,3)]
assert abs(frozen['med']-2.7307)<5e-5, frozen
print(f'FROZEN CELL (10,3) term_med={frozen["med"]:.4f} dd_med={frozen["dd"]:.4f} pool={frozen["pool"]} ASSERT 2.7307 OK',flush=True)
for name,key,fmt in [('TERM_MED','med','{:.4f}'),('DD_MED','dd','{:.4f}'),('TRADES_MED','ntr','{:.0f}')]:
    print(f'HEAT {name} rows=hold cols=floor3/4/5')
    for Hd in HOLDS:
        print(f'HEAT {name} hold={Hd} '+' '.join(fmt.format(res[(Hd,f)][key]) for f in FLOORS))
peak=max(res,key=lambda k:res[k]['med']); print(f'PEAK_CELL hold={peak[0]} floor={peak[1]} term_med={res[peak]["med"]:.4f} dd_med={res[peak]["dd"]:.4f} (in-sample descriptive only)')
rank=sorted(res,key=lambda k:-res[k]['med']); print('RANK frozen_pos=' + str(rank.index((10,3))+1) + '/12 order=' + ','.join(f'{h}d/{f}y:{res[(h,f)]["med"]:.4f}' for h,f in rank))
# monotonicity descriptive checks
for f in FLOORS:
    v=[res[(h,f)]['med'] for h in HOLDS]; print(f'MONO floor={f} hold_curve='+' '.join(f'{x:.4f}' for x in v))
for h in HOLDS:
    v=[res[(h,f)]['med'] for f in FLOORS]; print(f'MONO hold={h} floor_curve='+' '.join(f'{x:.4f}' for x in v))
print(f'ELAPSED {time.time()-t0:.1f}s'); print('DONE formal_pass=0')
