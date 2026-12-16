#!/usr/bin/env python3
"""5282 换手率过滤邻域: 62冷门池换手/成交额阈值敏感审计.
冻结定义定位(5200_task引擎链, 同3071/5017爆发日版): 候选=20日涨幅分位>0.6
 +20日均成交额分位<=0.2 +相对60日高回撤分位<=0.2. 本地缓存只有OCHLV,
无流通股本/真换手率字段(未核实), 故"换手过滤"在冻结定义中即 amt20=Cf*V
20日均值的横截面分位<=0.2 这一成交额代理阈值, 本项只扰动它.
事前格(写死, 不看结果增删): 阈值 = 0.20 x [0.5,0.8,1.0,1.2,1.5]
 = [0.10,0.16,0.20,0.24,0.30], 共5格=5组参数试次入账(中心格0.20为冻结复现,
新增4格). 其余全冻结: 主板含退市,PIT逐日isST剔除,上市>=120日,价>=3,
近60日无|单日收益|>25%; T信号,T+1收盘买,8槽等权,持10日收盘卖,
封跌停/停牌顺延,信号日候选>20爆发日不进槽(爆发判定随格重算),30种子0-29,
成本0.25/0.5/1%(主判0.5%). 只审计邻域是平台还是单峰: 不选优,不改冻结,
不报过线; 任一格即便五线必要条件全过, 未跑代码末位奇偶分半前不提过线,
本项不跑分半, formal_pass=0.
依赖 ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz."""
import os, datetime as dt
import numpy as np
W=os.path.expanduser("~/workspace/18w-work")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in "OCHLV"]
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); T,N=C.shape
print(f"panel T={T} N={N} {days[0]}..{days[-1]} window 2021-01-04..2026-11-30")
print("turnover field: NOT in cache (OCHLV only, float shares unverified); frozen proxy=amt20 pctile<=0.20")
print("PREREG GRID amt_pctile_thr=[0.10,0.16,0.20,0.24,0.30] (=0.20x[0.5,0.8,1.0,1.2,1.5]) trials=5 (center=replica, 4 new)")
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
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
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
    P=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(elig[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P[t,idx]=(o+0.5)/len(idx)
    return P
pr,pa,po=pct(r20),pct(amt20),pct(off60)
base=elig&(pr>0.6)&(po<=0.2)
P=np.cumprod(1+Rc,axis=0)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
COSTS=[0.0025,0.005,0.01]
def run(mask,start="2021-01-04",end="2026-11-30",nsim=30,curve=False):
    s=days.index(next(x for x in days if x>=start)); e=max(i for i,x in enumerate(days) if x<=end)
    cands=[None]*T; burst=0; sigdays=0; cand_tot=0; cand_nb=0; cand_entry=0
    for t in range(s,e):
        sigdays+=1; nc=int(mask[t-1].sum()); cand_tot+=nc
        if nc>20: burst+=1; continue
        cand_nb+=nc
        idx=np.where(mask[t-1]&traded[t]&~luS[t]&elig[t])[0]
        cand_entry+=len(idx)
        if len(idx): cands[t]=idx
    nc_=len(COSTS); fin=np.zeros((nsim,nc_)); mdd=np.zeros((nsim,nc_)); ntr=np.zeros(nsim); curves=[]
    for k in range(nsim):
        rng=np.random.default_rng(k); cap=np.full((8,nc_),1/8); hold=[-1]*8; ent=[0]*8; exd=[0]*8
        eq=np.zeros((e-s+1,nc_)); ntl=0
        for t in range(s,e+1):
            for j in range(8):
                i=hold[j]
                if i>=0 and t>=exd[j] and (traded[t,i] and not dnS[t,i] or t==e):
                    r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+r-np.array(COSTS)); hold[j]=-1; ntl+=1
            if t<e and cands[t] is not None:
                free=[j for j in range(8) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0); cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+10
            v=cap.copy()
            for j in range(8):
                i=hold[j]
                if i>=0: v[j]=cap[j]*P[t,i]/P[ent[j],i]
            eq[t-s]=v.sum(0)
        fin[k]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[k]=(eq/pk-1).min(0); ntr[k]=ntl
        if curve: curves.append(eq)
    return dict(fin=fin,mdd=mdd,ntr=ntr,burst=burst,sigdays=sigdays,s=s,e=e,
                cand_tot=cand_tot,cand_nb=cand_nb,cand_entry=cand_entry,
                curves=np.array(curves) if curve else None)
THRS=[0.10,0.16,0.20,0.24,0.30]
rows={}
for thr in THRS:
    mask=base&(pa<=thr)
    o=run(mask,curve=(thr==0.20))
    seg1=run(mask,end="2023-12-29"); seg2=run(mask,start="2024-01-02")
    rows[thr]=(o,seg1,seg2)
    f=o['fin'][:,1]
    print(f"GRID thr={thr:.2f} scale={thr/0.20:.1f} funnel sigdays={o['sigdays']} cand_tot={o['cand_tot']} "
          f"burst_days={o['burst']} cand_nonburst={o['cand_nb']} cand_entry_elig={o['cand_entry']} "
          f"cand_per_nonburst_day={o['cand_nb']/max(o['sigdays']-o['burst'],1):.2f} trades_med={np.median(o['ntr']):.0f}")
    print(f"  cost0.25/0.5/1% med={np.median(o['fin'][:,0]):.4f}/{np.median(f):.4f}/{np.median(o['fin'][:,2]):.4f} "
          f"p10@0.5%={np.percentile(f,10):.4f} p90@0.5%={np.percentile(f,90):.4f} mdd_med@0.5%={np.median(o['mdd'][:,1]):.4f} "
          f"seg21-23@0.5%={np.median(seg1['fin'][:,1]):.4f} seg24-26@0.5%={np.median(seg2['fin'][:,1]):.4f} "
          f"seeds_below1@0.5%={int((f<1).sum())}/30")
o,seg1,seg2=rows[0.20]
base_med=float(np.median(o['fin'][:,1]))
print(f"REPLICA center thr=0.20 cost0.50% med={base_med:.4f} target3071/5017/5200=2.7307 diff={base_med-2.7307:+.6f}")
assert abs(base_med-2.7307)<5e-4,"replica fail, stop"
# center P2 extras: years, weekly t, mdd by cost
mask=base&(pa<=0.20)
for y in range(2021,2027):
    oo=run(mask,start=f"{y}-01-01",end=min(f"{y}-12-31","2026-11-30"))
    print(f"[CENTER YEAR {y}] "+" ".join(f"cost{c*100:.2f}% med={np.median(oo['fin'][:,ci]):.4f}" for ci,c in enumerate(COSTS)))
print("CENTER mdd_med "+" ".join(f"cost{c*100:.2f}%={np.median(o['mdd'][:,ci]):.4f}" for ci,c in enumerate(COSTS)))
cur=np.median(o['curves'][:,:,1],axis=0); dd=days[o['s']:o['e']+1]
lr=np.diff(np.log(cur)); br=mret[o['s']+1:o['e']+1]; wk={}
for i,x in enumerate(dd[1:]):
    key=dt.date.fromisoformat(x).isocalendar()[:2]; wk.setdefault(key,[0.0,0.0])
    wk[key][0]+=lr[i]; wk[key][1]+=br[i]
a=np.array([wk[k][0] for k in sorted(wk)]); b=np.array([wk[k][1] for k in sorted(wk)])
ex=a-b; print(f"CENTER WEEKLY cost0.50% n={len(ex)} excess_mean={ex.mean():.6f} t={ex.mean()/(ex.std(ddof=1)/np.sqrt(len(ex))):.4f} (vs mainboard EQW proxy, median curve)")
# neighborhood shape audit (descriptive only, no selection)
meds=np.array([np.median(rows[t][0]['fin'][:,1]) for t in THRS])
print("SHAPE med@0.5% by thr: "+" ".join(f"{t:.2f}:{v:.4f}" for t,v in zip(THRS,meds)))
print(f"SHAPE center={meds[2]:.4f} neighbor_min={min(meds[1],meds[3]):.4f} neighbor_max={max(meds[1],meds[3]):.4f} "
      f"all5_min={meds.min():.4f} all5_max={meds.max():.4f} center_is_max={bool(meds[2]==meds.max())} "
      f"n_grids_med_gt1.44={int((meds>1.44).sum())}/5")
suspects=[t for t in THRS if np.median(rows[t][0]['fin'][:,1])>1.44
          and np.median(rows[t][1]['fin'][:,1])>1 and np.median(rows[t][2]['fin'][:,1])>1
          and np.percentile(rows[t][0]['fin'][:,1],10)>1]
print(f"FIVE-LINE NECESSARY-CONDITION (med>1.44,both seg>1,p10>1) grids: {suspects} "
      f"(random-increment/resample lines NOT run here; no split-half run; NOT a pass claim)")
print("CONTROL mainboard-EQW/random-increment: not rerun in this audit (unverified here)")
print("TRIALS: grid=5 parameter sets (center=62 frozen replica, 4 new); cumulative historical trials unverified")
print("formal_pass=0 (neighborhood audit only, no selection, freeze unchanged, no split-half, no pass report)")
