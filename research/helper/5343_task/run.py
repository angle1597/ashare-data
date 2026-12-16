#!/usr/bin/env python3
"""5343 参数邻域稳定性: 62候选(终值2.7307@0.5%)关键参数±20%网格热力表.
沿5282(amt20分位阈值邻域)/5283(价格阈值邻域)已有维度做二维网格:
 amt20分位阈值 0.20x[0.8,1.0,1.2]=[0.16,0.20,0.24]
 价格阈值(Cf粗复权) 3.0x[0.8,1.0,1.2]=[2.4,3.0,3.6]元
共3x3=9格=9组参数试次入账(中心格=冻结复现; (0.16,3.0)/(0.24,3.0)两格5282已跑,
其余6格为本项新增; 历史累计试次未核实). 事前写死, 不看结果增删.
冻结其余全不变(5200引擎链,3071/5017爆发日版): 主板含退市,PIT逐日isST剔除,
上市>=120日,近60日无|单日收益|>25%,候选=r20分位>0.6+amt20分位<=阈值+off60分位<=0.2
(elig含价阈值且为分位宇宙, 改价阈值三处同改、分位与爆发日随格重算, 同5283);
T信号,T+1收盘买,8槽等权,持10日收盘卖,封跌停/停牌顺延,信号日候选>20爆发日不进槽,
30种子0-29,成本0.25/0.5/1%(主判0.5%).
只记录事实: 邻域审计非选优, 不扫阈值救活, 不改冻结, 不报过线;
随机增量/重抽线未跑, 代码末位奇偶分半未跑, formal_pass=0.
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
print("PREREG GRID amt_pctile_thr=[0.16,0.20,0.24] (=0.20x[0.8,1.0,1.2]) x price_thr_yuan=[2.4,3.0,3.6] (=3.0x[0.8,1.0,1.2]) cells=9 trials=9 (center=frozen replica; 2 cells run in 5282, 6 new)")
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
P=np.cumprod(1+Rc,axis=0)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
COSTS=[0.0025,0.005,0.01]
def elig_of(pthr):
    return main&traded&(nhist>=120)&(Cf>=pthr)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x,elig):
    Pp=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(elig[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); Pp[t,idx]=(o+0.5)/len(idx)
    return Pp
def run(mask,elig,start="2021-01-04",end="2026-11-30",nsim=30,curve=False):
    s=days.index(next(x for x in days if x>=start)); e=max(i for i,x in enumerate(days) if x<=end)
    cands=[None]*T; burst=sigdays=cand_tot=cand_nb=cand_entry=0
    for t in range(s,e):
        sigdays+=1; nc=int(mask[t-1].sum()); cand_tot+=nc
        if nc>20: burst+=1; continue
        cand_nb+=nc
        idx=np.where(mask[t-1]&traded[t]&~luS[t]&elig[t])[0]
        cand_entry+=len(idx)
        if len(idx): cands[t]=idx
    fin=np.zeros((nsim,3)); mdd=np.zeros((nsim,3)); ntr=np.zeros(nsim); curves=[]
    for k in range(nsim):
        rng=np.random.default_rng(k); cap=np.full((8,3),1/8); hold=[-1]*8; ent=[0]*8; exd=[0]*8
        eq=np.zeros((e-s+1,3)); ntl=0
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
AMTS=[0.16,0.20,0.24]; PRICES=[2.4,3.0,3.6]
rows={}
for pthr in PRICES:
    elig=elig_of(pthr); pr,pa,po=pct(r20,elig),pct(amt20,elig),pct(off60,elig)
    base=elig&(pr>0.6)&(po<=0.2)
    for athr in AMTS:
        mask=base&(pa<=athr)
        center=(athr==0.20 and pthr==3.0)
        o=run(mask,elig,curve=center)
        seg1=run(mask,elig,end="2023-12-29"); seg2=run(mask,elig,start="2024-01-02")
        rows[(athr,pthr)]=(o,seg1,seg2,mask,elig)
        f=o['fin'][:,1]
        print(f"GRID amt_thr={athr:.2f} price_thr={pthr:.1f} funnel sigdays={o['sigdays']} cand_tot={o['cand_tot']} "
              f"burst_days={o['burst']} cand_nonburst={o['cand_nb']} cand_entry_elig={o['cand_entry']} "
              f"cand_per_nonburst_day={o['cand_nb']/max(o['sigdays']-o['burst'],1):.2f} trades_med={np.median(o['ntr']):.0f}")
        print(f"  cost0.25/0.5/1% med={np.median(o['fin'][:,0]):.4f}/{np.median(f):.4f}/{np.median(o['fin'][:,2]):.4f} "
              f"p10@0.5%={np.percentile(f,10):.4f} p90@0.5%={np.percentile(f,90):.4f} mdd_med@0.5%={np.median(o['mdd'][:,1]):.4f} "
              f"seg21-23@0.5%={np.median(seg1['fin'][:,1]):.4f} seg24-26@0.5%={np.median(seg2['fin'][:,1]):.4f} "
              f"seeds_below1@0.5%={int((f<1).sum())}/30")
o,seg1,seg2,mask_c,elig_c=rows[(0.20,3.0)]
base_med=float(np.median(o['fin'][:,1]))
print(f"REPLICA center amt=0.20 price=3.0 cost0.50% med={base_med:.4f} target62=2.7307 diff={base_med-2.7307:+.6f}")
assert abs(base_med-2.7307)<5e-4,"replica fail, stop"
# heat tables (facts only)
for lab,fn in [("HEAT terminal_med@0.5%",lambda r:np.median(r[0]['fin'][:,1])),
               ("HEAT terminal_med@0.25%",lambda r:np.median(r[0]['fin'][:,0])),
               ("HEAT terminal_med@1%",lambda r:np.median(r[0]['fin'][:,2])),
               ("HEAT p10@0.5%",lambda r:np.percentile(r[0]['fin'][:,1],10)),
               ("HEAT seg21-23@0.5%",lambda r:np.median(r[1]['fin'][:,1])),
               ("HEAT seg24-26@0.5%",lambda r:np.median(r[2]['fin'][:,1])),
               ("HEAT burst_days",lambda r:r[0]['burst'])]:
    print(lab+" rows=amt_thr cols=price_thr[2.4,3.0,3.6]")
    for athr in AMTS:
        vals=[fn(rows[(athr,p)]) for p in PRICES]
        fmt="{:.0f}" if "burst" in lab else "{:.4f}"
        print(f"  amt={athr:.2f}: "+" ".join(fmt.format(v) for v in vals))
meds=np.array([[np.median(rows[(a,p)][0]['fin'][:,1]) for p in PRICES] for a in AMTS])
print(f"SHAPE med@0.5% center={meds[1,1]:.4f} min={meds.min():.4f} max={meds.max():.4f} "
      f"center_is_max={bool(meds[1,1]==meds.max())} n_cells_med_gt1.44={int((meds>1.44).sum())}/9 "
      f"neighbor8_min={np.delete(meds.ravel(),4).min():.4f} neighbor8_max={np.delete(meds.ravel(),4).max():.4f} "
      f"center_over_neighbor8_max={meds[1,1]/np.delete(meds.ravel(),4).max():.4f}")
suspects=[(a,p) for a in AMTS for p in PRICES
          if np.median(rows[(a,p)][0]['fin'][:,1])>1.44
          and np.median(rows[(a,p)][1]['fin'][:,1])>1 and np.median(rows[(a,p)][2]['fin'][:,1])>1
          and np.percentile(rows[(a,p)][0]['fin'][:,1],10)>1]
print(f"FIVE-LINE NECESSARY-CONDITION (med>1.44,both seg>1,p10>1) cells: {suspects} count={len(suspects)}/9 "
      f"(random-increment/resample lines NOT run; no split-half run; NOT a pass claim)")
# center P2 extras
for y in range(2021,2027):
    oo=run(mask_c,elig_c,start=f"{y}-01-01",end=min(f"{y}-12-31","2026-11-30"))
    print(f"[CENTER YEAR {y}] "+" ".join(f"cost{c*100:.2f}% med={np.median(oo['fin'][:,ci]):.4f}" for ci,c in enumerate(COSTS)))
print("CENTER mdd_med "+" ".join(f"cost{c*100:.2f}%={np.median(o['mdd'][:,ci]):.4f}" for ci,c in enumerate(COSTS)))
cur=np.median(o['curves'][:,:,1],axis=0); dd=days[o['s']:o['e']+1]
lr=np.diff(np.log(cur)); br=mret[o['s']+1:o['e']+1]; wk={}
for i,x in enumerate(dd[1:]):
    key=dt.date.fromisoformat(x).isocalendar()[:2]; wk.setdefault(key,[0.0,0.0])
    wk[key][0]+=lr[i]; wk[key][1]+=br[i]
a=np.array([wk[k][0] for k in sorted(wk)]); b=np.array([wk[k][1] for k in sorted(wk)])
ex=a-b; print(f"CENTER WEEKLY cost0.50% n={len(ex)} excess_mean={ex.mean():.6f} t={ex.mean()/(ex.std(ddof=1)/np.sqrt(len(ex))):.4f} (vs mainboard EQW proxy, median curve)")
print("CONTROL mainboard-EQW/random-increment: not rerun in this audit (unverified here)")
print("TRIALS: grid=9 parameter sets (center=62 frozen replica, 2 cells previously in 5282, 6 new); cumulative historical trials unverified")
print("formal_pass=0 (neighborhood audit only, facts only, no selection, freeze unchanged, no split-half, no pass report)")
