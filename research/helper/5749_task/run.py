#!/usr/bin/env python3
"""5749 最强候选(62冷门池冻结,终值2.7307@0.5%)参数邻域稳健性:+-20%网格终值热力表。
引擎逐字复用5605_task/run.py的62口径(SHA门/v2窗2021-01-04..2026-11-30/主板/PIT isST/
nhist>=120/bad60=0/分位mask(r20>0.6,amt20<=0.2,off60<=0.2)/信号日t-1 mask、t日收盘买/
入场日涨停封死排除/爆发日mask[t-1].sum()>20不进槽/8槽随机选/持有Hd日、停牌或跌停封死
顺延、样本末强制离场/0.5%成本/30种子),仅参数化下列量做+-20%扰动:
主网格:持有10日->8/10/12日 x 价格下限3元->2.4/3.0/3.6元(价格改elig后分位池/mask/爆发日全重算,同5605)。
单参(OAT,其余冻结,持有10/价格3):r20阈0.6->0.48/0.72,amt20阈0.2->0.16/0.24,off60阈0.2->0.16/0.24,
爆发日阈20->16/24,槽位8->6/10(6.4/9.6取整,实际-25%/+25%,明说),nhist120->96/144。
只报脚本输出,不选优不改冻结,样本内;冻结格assert复现2.7307。formal_pass=0。"""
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
_pct_cache={}
def build(floor=3.0,rthr=0.6,athr=0.2,othr=0.2,burst_thr=20,nhist_min=120):
    elig=main&traded&(nhist>=nhist_min)&(Cf>=floor)&(ISST<0.5)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
    key=(floor,nhist_min)
    if key not in _pct_cache:
        _pct_cache[key]=(pct(r20,elig),pct(amt20,elig),pct(off60,elig))
    pr,pa,po=_pct_cache[key]
    mask=elig&(pr>rthr)&(pa<=athr)&(po<=othr)
    cands={}; burst=0; maskdays=0
    for t in range(s,e):
        if mask[t-1].any(): maskdays+=1
        if int(mask[t-1].sum())>burst_thr: burst+=1; continue
        ii=np.where(mask[t-1]&traded[t]&elig[t]&~luS[t])[0]
        if len(ii): cands[t]=ii
    return elig,mask,cands,burst,maskdays
def run62(seed,cands,Hd,K=8,cost=0.005):
    rng=np.random.default_rng(seed)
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
def cell(label,cands,Hd=10,K=8):
    terms,dds,ntrs=[],[],[]
    for sd in range(30):
        eq,ntr=run62(sd,cands,Hd,K); terms.append(eq[-1]); ntrs.append(ntr)
        dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
    terms=np.array(terms); dds=np.array(dds); pool=sum(len(v) for v in cands.values())
    r=dict(med=float(np.median(terms)),p10=float(np.percentile(terms,10)),p90=float(np.percentile(terms,90)),
           dd=float(np.median(dds)),dd_worst=float(dds.min()),ntr=float(np.median(ntrs)),pool=pool)
    print(f'CELL {label} term_med={r["med"]:.4f} p10={r["p10"]:.4f} p90={r["p90"]:.4f} dd_med={r["dd"]:.4f} dd_worst_seed={r["dd_worst"]:.4f} trades_med={r["ntr"]:.0f} pool={pool}',flush=True)
    return r

# 主网格 持有8/10/12 x 价格2.4/3.0/3.6
HOLDS=(8,10,12); FLOORS=(2.4,3.0,3.6); res={}
for floor in FLOORS:
    elig,mask,cands,burst,maskdays=build(floor=floor)
    pool=sum(len(v) for v in cands.values())
    print(f'FLOOR {floor} elig_day_med={float(np.median(elig[s:e].sum(1))):.0f} mask_stockdays={int(mask[s:e].sum())} burst_days={burst} mask_days={maskdays} cand_days={len(cands)} pool={pool}',flush=True)
    for Hd in HOLDS:
        res[(Hd,floor)]=cell(f'grid hold={Hd} floor={floor}',cands,Hd)
frozen=res[(10,3.0)]
assert abs(frozen['med']-2.7307)<5e-5, frozen
print(f'FROZEN CELL (10,3.0) term_med={frozen["med"]:.4f} dd_med={frozen["dd"]:.4f} pool={frozen["pool"]} ASSERT 2.7307 OK',flush=True)
for name,key,fmt in [('TERM_MED','med','{:.4f}'),('DD_MED','dd','{:.4f}'),('TRADES_MED','ntr','{:.0f}')]:
    print(f'HEAT {name} rows=hold8/10/12 cols=floor2.4/3.0/3.6')
    for Hd in HOLDS:
        print(f'HEAT {name} hold={Hd} '+' '.join(fmt.format(res[(Hd,f)][key]) for f in FLOORS))
vals=np.array([res[k]['med'] for k in res])
print(f'GRID_SUMMARY n=9 min={vals.min():.4f} max={vals.max():.4f} median={np.median(vals):.4f} frozen=2.7307 range_ratio_max_min={vals.max()/vals.min():.4f} cells_ge_1.44={int((vals>=1.44).sum())}/9 cells_ge_2.0={int((vals>=2.0).sum())}/9')
rank=sorted(res,key=lambda k:-res[k]['med'])
print('RANK frozen_pos='+str(rank.index((10,3.0))+1)+'/9 order='+','.join(f'{h}d/{f}y:{res[(h,f)]["med"]:.4f}' for h,f in rank))
for Hd in HOLDS:
    v=[res[(Hd,f)]['med'] for f in FLOORS]
    print(f'DELTA hold={Hd} floor-20%_vs_frozen_col={v[0]/v[1]-1:+.4f} floor+20%_vs_frozen_col={v[2]/v[1]-1:+.4f}')
for f in FLOORS:
    v=[res[(h,f)]['med'] for h in HOLDS]
    print(f'DELTA floor={f} hold-20%_vs_10d={v[0]/v[1]-1:+.4f} hold+20%_vs_10d={v[2]/v[1]-1:+.4f}')

# 单参 +-20% (OAT)
print('OAT_BEGIN base=hold10 floor3.0 rthr0.6 athr0.2 othr0.2 burst20 K8 nhist120')
oat={}
def oat_cell(name,kw,Hd=10,K=8):
    elig,mask,cands,burst,maskdays=build(**kw)
    print(f'OAT_BUILD {name} mask_stockdays={int(mask[s:e].sum())} burst_days={burst} cand_days={len(cands)} pool={sum(len(v) for v in cands.values())}',flush=True)
    oat[name]=cell(f'oat {name}',cands,Hd,K)
oat_cell('rthr0.48(-20%)',dict(rthr=0.48)); oat_cell('rthr0.72(+20%)',dict(rthr=0.72))
oat_cell('athr0.16(-20%)',dict(athr=0.16)); oat_cell('athr0.24(+20%)',dict(athr=0.24))
oat_cell('othr0.16(-20%)',dict(othr=0.16)); oat_cell('othr0.24(+20%)',dict(othr=0.24))
oat_cell('burst16(-20%)',dict(burst_thr=16)); oat_cell('burst24(+20%)',dict(burst_thr=24))
oat_cell('nhist96(-20%)',dict(nhist_min=96)); oat_cell('nhist144(+20%)',dict(nhist_min=144))
_,_,base_cands,_,_=build()
oat['K6(-25%_rounded)']=cell('oat K6(-25%_rounded)',base_cands,10,6)
oat['K10(+25%_rounded)']=cell('oat K10(+25%_rounded)',base_cands,10,10)
for name,r in oat.items():
    print(f'OAT_DELTA {name} term_med={r["med"]:.4f} vs_frozen={r["med"]/2.7307-1:+.4f} dd_med={r["dd"]:.4f}')
ov=np.array([r['med'] for r in oat.values()])
print(f'OAT_SUMMARY n={len(oat)} min={ov.min():.4f} max={ov.max():.4f} median={np.median(ov):.4f} cells_ge_1.44={int((ov>=1.44).sum())}/{len(oat)}')
print(f'ELAPSED {time.time()-t0:.1f}s'); print('DONE formal_pass=0')
