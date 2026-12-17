#!/usr/bin/env python3
"""5747 每日回归: K2主板等权2021-01~2026-11终值(题面应约1.41-1.44) + K1 10日+50%随机命中率(应约0.22%)。
口径核对(5606_task report/run.py原文, 2026-12-17拉取): PIT等权ALL毛/净@0.5%换手成本=1.3427/1.2569,
锚ALL毛(当日成员当日收益,含2021-01-04)=1.3631, FILT当日资格(前视)锚毛1.5171/净1.4110,
FILTsimple(主板traded&价>=3&PIT非ST)当日资格毛1.5206/净1.4095。题面1.41-1.44只对应
FILT当日资格扣0.5%成本版(~1.41)与旧宇宙ALL毛1.4387(5606/HELPER_TODO K2行记载,本地无旧宇宙名单未核实),
不是PIT可执行等权基准——本脚本分口径复算并对每个锚做偏差告警,不凑数。
K1口径(4931 run.py原文): 周五收盘t>=250且t+20<T, buyable=C[t]/C[t+10]有限&C[t]>=3&点时非ST&R[t]<0.095,
hit=Cf[t+10]/Cf[t]-1>=50%, 锚1519/687993=0.2208%。
数据: ~/workspace/18w-work v2冻结面板(SHA门同5606/4931); data-3y仅2023-12起不足以覆盖2021窗,未用。
formal_pass=0 非新候选。"""
import datetime as dt, hashlib, math, pathlib
import numpy as np
W = pathlib.Path.home()/"workspace"; WORK=W/"18w-work"; DATA=WORK/"data"
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1<<20),b''): h.update(b)
    return h.hexdigest()
for p,exp in [(DATA/'cache_full5_v2.npz','d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'),
              (WORK/'bs_aligned_v2.npz','9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf')]:
    got=sha(p); print(f'manifest {p} sha256={got} match={got==exp}')
    assert got==exp
d=np.load(DATA/'cache_full5_v2.npz',allow_pickle=False)
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
T,N=C.shape; assert (T,N)==(1500,3446)
bs=np.load(WORK/'bs_aligned_v2.npz',allow_pickle=False)
isST=bs['isST'].astype(bool); ISST=bs['isST'].astype(float)
assert list(bs['days'])==days and list(bs['syms'])==syms
Cf=C.copy()
for t in range(1,T):
    m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
s=days.index('2021-01-04'); e=days.index('2026-11-30')
yrs=np.array([int(x[:4]) for x in days])
main=np.array([x[2:5] in ('600','601','603','605','000','001','002','003') for x in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
print(f'panel T={T} N={N} {days[0]}..{days[-1]} window {days[s]}..{days[e]} main={int(main.sum())}')
print('funnel ALL日成员中位/最小/最大:', end=' ')
ns_all=(main&traded)[s:e+1].sum(axis=1); print(f'{np.median(ns_all):.0f}/{ns_all.min()}/{ns_all.max()}')
def maxdd(nav):
    nav=np.asarray(nav,float); return float(np.min(nav/np.maximum.accumulate(nav)-1))
def ew(mask, mode, cost):
    """mode pit: NAV=1于s收盘,收盘定成员次日收益; anchor:当日成员当日收益含s日。成本=cost*单边换手。"""
    nav=np.zeros(e-s+1); turns=[]
    def target(t):
        idx=np.where(mask[t])[0]; w=np.zeros(N)
        if len(idx): w[idx]=1.0/len(idx)
        return w
    if mode=='pit':
        w=target(s); nav[0]=1.0-cost*0.5 if w.sum()>0 else 1.0; turns.append(0.5)
        for t in range(s+1,e+1):
            r=float(w@Rc[t]); drift=w*(1+Rc[t]); tot=drift.sum()
            drift=drift/tot if tot>0 else drift
            w_new=target(t); turn=0.5*float(np.abs(w_new-drift).sum()); turns.append(turn)
            nav[t-s]=nav[t-s-1]*(1+r)*(1-cost*turn); w=w_new
    else:
        g=1.0; w_prev=None
        for t in range(s,e+1):
            idx=np.where(mask[t])[0]; w=target(t)
            r=float(Rc[t,idx].mean()) if len(idx) else 0.0
            if w_prev is None: turn=0.5 if len(idx) else 0.0
            else:
                drift=w_prev*(1+Rc[t]); tot=drift.sum(); drift=drift/tot if tot>0 else drift
                turn=0.5*float(np.abs(w-drift).sum())
            turns.append(turn); g*=(1+r)*(1-cost*turn); nav[t-s]=g; w_prev=w
    return nav, np.array(turns)
mask_all=main&traded
mask_filts=main&traded&(Cf>=3)&(ISST<0.5)
# elig_base需nhist/bad60/r20/off60/amt20, 同5606
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
Hf=np.where(np.isfinite(H),H,Cf); hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
mask_filt=main&traded&(nhist>=120)&(Cf>=3)&(ISST<0.5)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
anchors={}  # (tag,cost)->期望终值(5606 output.txt原文)
specs=[('EW_ALL_PIT',mask_all,'pit',0.0,1.3427),('EW_ALL_PIT',mask_all,'pit',0.0025,None),
       ('EW_ALL_PIT',mask_all,'pit',0.005,1.2569),('EW_ALL_PIT',mask_all,'pit',0.01,None),
       ('EW_FILT_PIT',mask_filt,'pit',0.0,1.3518),('EW_FILT_PIT',mask_filt,'pit',0.005,1.2573),
       ('EW_ALL_ANCHOR',mask_all,'anchor',0.0,1.3631),('EW_ALL_ANCHOR',mask_all,'anchor',0.005,1.2760),
       ('EW_FILT_ANCHOR',mask_filt,'anchor',0.0,1.5171),('EW_FILT_ANCHOR',mask_filt,'anchor',0.005,1.4110),
       ('EW_FILTsimple_ANCHOR',mask_filts,'anchor',0.0,1.5206),('EW_FILTsimple_ANCHOR',mask_filts,'anchor',0.005,1.4095)]
navs={}
alerts=0
for tag,mask,mode,cost,exp in specs:
    nav,turns=ew(mask,mode,cost); navs[(tag,cost)]=nav
    dd=maxdd(np.concatenate([[1.0],nav]))
    line=f'K2 {tag} cost={cost:.4f} term={nav[-1]:.4f} dd={dd:.4f} turn_sum={turns.sum():.2f}'
    if exp is not None:
        dev=nav[-1]-exp; ok=abs(dev)<5e-5
        line+=f' anchor5606={exp:.4f} dev={dev:+.4f} {"OK" if ok else "ALERT偏差"}'
        alerts+=0 if ok else 1
    print(line)
# 题面带检查
pit_net=navs[('EW_ALL_PIT',0.005)][-1]; filt_net=navs[('EW_FILT_ANCHOR',0.005)][-1]
print(f'BAND 题面1.41-1.44: PIT_ALL净@0.5%={pit_net:.4f} in_band={1.41<=pit_net<=1.44} (可执行口径不在带内=口径差异告警,非数据漂移)')
print(f'BAND 题面1.41-1.44: FILT当日资格锚净@0.5%={filt_net:.4f} in_band={1.41<=filt_net<=1.44} (含当日收盘信息前视,不可作基准)')
print('BAND 旧宇宙ALL毛1.4387: 本地无旧宇宙名单,未核实(5606/HELPER_TODO K2行记载)')
# 逐年/两段/周t (PIT ALL 净@0.5%)
nav=navs[('EW_ALL_PIT',0.005)]; prev=1.0; seg={}
for y in range(2021,2027):
    ye=max(t for t in range(s,e+1) if yrs[t]==y); v=nav[ye-s]
    print(f'YEAR EW_ALL_PIT_net@0.5% {y} yearend={v:.4f} subprod={v/prev:.4f}'); seg[y]=v; prev=v
print(f'SEGMENT EW_ALL_PIT_net 21-23={seg[2023]:.4f} 24-26={nav[-1]/seg[2023]:.4f}')
wk={}
for t in range(s,e+1):
    y,w,_=dt.date.fromisoformat(days[t]).isocalendar(); wk[(y,w)]=nav[t-s]
keys=sorted(wk); lr=np.array([math.log(wk[keys[i]]/wk[keys[i-1]]) for i in range(1,len(keys))])
print(f'WEEKLY EW_ALL_PIT_net weeks={len(lr)} mean_logret={lr.mean():.5f} t_vs0={lr.mean()/(lr.std(ddof=1)/math.sqrt(len(lr))):.2f}')
# K1
fri=[t for t,x in enumerate(days) if dt.datetime.strptime(x,'%Y-%m-%d').weekday()==4]
ent=np.array([t for t in fri if t>=250 and t+20<T])
m1=np.isfinite(C[ent]); m2=m1&np.isfinite(C[ent+10]); m3=m2&(C[ent]>=3)
m4=m3&~isST[ent]; buy=m4&(R[ent]<0.095)
ret10=Cf[ent+10]/Cf[ent]-1; hit=buy&(ret10>=0.5)
n,h=int(buy.sum()),int(hit.sum())
print(f'K1 funnel fridays={len(fri)} ent_weeks={len(ent)} {days[ent[0]]}..{days[ent[-1]]} Cfin={int(m1.sum())} +C10fin={int(m2.sum())} +price>=3={int(m3.sum())} +nonST={int(m4.sum())} +buyable={n}')
ok=(h==1519 and n==687993); alerts+=0 if ok else 1
print(f'K1 hit={h}/{n}={h/n*100:.4f}% anchor4931=1519/687993=0.2208% dev_pp={h/n*100-0.2208:+.4f} {"OK" if ok else "ALERT偏差"}')
eyrs=np.array([int(days[t][:4]) for t in ent])
for y in range(2021,2027):
    m=eyrs==y
    if m.any(): print(f'K1 YEAR {y} n={int(buy[m].sum())} hit={int(hit[m].sum())} rate={hit[m].sum()/max(buy[m].sum(),1)*100:.4f}%')
for lab,m in [('2021-23',eyrs<=2023),('2024-26',eyrs>=2024)]:
    print(f'K1 SEGMENT {lab} n={int(buy[m].sum())} hit={int(hit[m].sum())} rate={hit[m].sum()/buy[m].sum()*100:.4f}%')
for c in (0.0025,0.005,0.01):
    hh=int((buy&(ret10>=0.5+c)).sum()); print(f'K1 cost_thresh c={c:.2%} hit={hh} rate={hh/n*100:.4f}%')
wk_rate=hit.sum(1)/np.maximum(buy.sum(1),1)*100
print(f'K1 weekly_rate% weeks={len(ent)} mean={wk_rate.mean():.4f} t_vs0={wk_rate.mean()/(wk_rate.std(ddof=1)/math.sqrt(len(ent))):.2f} (重叠窗仅描述)')
print('K1 0.217%旧宇宙: 本地无旧名单未重算,未核实(4931引用0.2166%,与+0.0051pp宇宙扩大说法不一致)')
print(f'REGRESSION alerts_vs_anchors={alerts} (0=与5606/4931锚零漂移; 题面带口径差异另行告警见BAND行)')
print('formal_pass=0')
print('DONE 5747')
