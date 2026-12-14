#!/usr/bin/env python3
"""3084 W4与3071候选相关性: 只检验不做组合优化/不调参. paper only, formal_pass=0.
3071侧: 逐字复用3071引擎信号层+组合引擎(爆发日不进槽版, 8槽持10日, 成本0.5%),
  30种子逐日中位净值曲线 -> ISO周收益(周末交易日净值比-1).
W4侧: 复用3072/3062定义: t涨停ret>=9.8%, 前2日无涨停, rp60<=0.5, PIT非ST, C>=3,
  t+1开盘低开[-4%,-3%]买, t+2收盘卖, 净扣0.5%. 逐周收益=该ISO周(按入场日)
  全部W4交易净收益等权均值, 无信号周=0现金(事件均值口径, 非组合复利, 注明).
窗口对齐 2021-01-04..2026-11-30 (3071窗口); W4入场且卖出均在窗口内.
重叠: W4入场日 vs 3071 seed0实际进槽日/股票 (中位曲线无单一进槽集, 故seed0注明),
  另报W4入场股落在3071当日候选集(cand_v)数作参照.
"""
import sys, os, math, datetime, time
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np, pathlib
from collections import defaultdict
t0=time.time(); W=pathlib.Path.home()/"workspace"
d=np.load(W/"18w-work/data/cache_full5_v2.npz",allow_pickle=True)
bs=np.load(W/"18w-work/bs_aligned_v2.npz",allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
ISST=bs['isST'].astype(float).copy(); isST=bs['isST']
T,N=C.shape; print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")

# ---- 3071信号层 verbatim ----
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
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
P_coarse=np.cumprod(1+Rc,axis=0)
s=days.index(next(x for x in days if x>='2021-01-04'))
e=max(i for i,x in enumerate(days) if x<='2026-11-30')
print(f"WINDOW {days[s]}..{days[e]} days={e-s+1}")

def cand_lists(s_,e_,skip_burst=False):
    out={}
    for t in range(s_,e_):
        if skip_burst and int(mask[t-1].sum())>20: continue
        mm=mask[t-1]&traded[t]&elig[t]&~luS[t]
        ii=np.where(mm)[0]
        if len(ii): out[t]=ii
    return out
def run(seed,cost,s_,e_,cands,Pmat):
    rng=np.random.default_rng(seed); K,Hd=8,10
    cap=np.full(K,1.0/K); hold=np.full(K,-1); ent=np.zeros(K,int); exd=np.zeros(K,int)
    eq=np.zeros(e_-s_+1); entries=[]  # (entry_t, stock_idx)
    for t in range(s_,e_+1):
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e_):
                r=Pmat[t,i]/Pmat[ent[j],i]-1; cap[j]*=(1+r-cost); hold[j]=-1
        if t<e_ and t in cands:
            free=[j for j in range(K) if hold[j]<0]
            held=set(h for h in hold if h>=0)
            cl=[i for i in cands[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick):
                    hold[j]=int(i); ent[j]=t; exd[j]=t+Hd; entries.append((t,int(i)))
        v=cap.copy()
        for j in range(K):
            if hold[j]>=0: v[j]=cap[j]*Pmat[t,hold[j]]/Pmat[ent[j],hold[j]]
        eq[t-s_]=v.sum()
    return eq,entries

cand_v=cand_lists(s,e,skip_burst=True)
curves=[]; seed0_entries=None; terms=[]
for sd in range(30):
    eq,en=run(sd,0.005,s,e,cand_v,P_coarse); curves.append(eq); terms.append(eq[-1])
    if sd==0: seed0_entries=en
med_curve=np.median(curves,axis=0)
print(f"3071_REPLICA terminal_med_of_seeds={np.median(terms):.4f} target=2.7307 median_curve_terminal={med_curve[-1]:.4f} seed0_entries={len(seed0_entries)} seed0_entry_days={len(set(t for t,_ in seed0_entries))}")
assert abs(np.median(terms)-2.7307)<0.00005

# ---- W4 (3072 verbatim信号) ----
ret=np.full_like(C,np.nan); ret[1:]=C[1:]/C[:-1]-1
limit=ret>=0.098
w4_all=[]  # (limit_t, entry_t=t+1, stock, net)
for t in range(60,len(days)-2):
    if days[t][:4]<"2021": continue
    cand=np.where(limit[t]&~limit[t-1]&~limit[t-2])[0]
    if len(cand)==0: continue
    w=C[t-59:t+1][:,cand]; lo=np.nanmin(w,axis=0); hi=np.nanmax(w,axis=0)
    rp=(C[t,cand]-lo)/np.where(hi>lo,hi-lo,np.nan)
    keep=rp<=0.5; cand=cand[keep]
    if len(cand)==0: continue
    gap=O[t+1,cand]/C[t,cand]-1
    filt=(~isST[t,cand])&(C[t,cand]>=3)&np.isfinite(O[t+1,cand])&np.isfinite(C[t+2,cand])&(O[t+1,cand]>0)
    fin=np.where((gap>=-0.04)&(gap<=-0.03)&filt)[0]
    for j in fin:
        jj=int(cand[j]); w4_all.append((t,t+1,jj,C[t+2,jj]/O[t+1,jj]-1-0.005))
n21_25=sum(1 for x in w4_all if days[x[0]][:4]<='2025'); n26=sum(1 for x in w4_all if days[x[0]][:4]=='2026')
print(f"W4_REPLICA all2021-26 n={len(w4_all)} (3072 target 198) 2021-25={n21_25} (121) 2026={n26} (77) net_mean%={np.mean([x[3] for x in w4_all])*100:.3f}")
w4=[x for x in w4_all if s<=x[1] and x[1]+1<=e]  # entry in window, exit t+2<=e
print(f"W4_IN_WINDOW n={len(w4)} excluded={len(w4_all)-len(w4)} entry_days={len(set(x[1] for x in w4))} net_mean%={np.mean([x[3] for x in w4])*100:.3f} net_med%={np.median([x[3] for x in w4])*100:.3f}")

# ---- 逐周收益对齐 ----
# ISO周键按交易日; 3071周收益=本周最后交易日中位净值/上周最后交易日-1 (首周无上周, 丢弃)
week_last={}
for t in range(s,e+1):
    iso=datetime.date.fromisoformat(days[t]).isocalendar(); week_last[(iso[0],iso[1])]=t
wkeys=sorted(week_last)
r3071={}; prev=None
for k in wkeys:
    v=med_curve[week_last[k]-s]
    if prev is not None: r3071[k]=v/prev-1
    prev=v
w4_by_week=defaultdict(list)
for lt,et,jj,net in w4:
    iso=datetime.date.fromisoformat(days[et]).isocalendar(); w4_by_week[(iso[0],iso[1])].append(net)
keys=[k for k in wkeys if k in r3071]
x=np.array([r3071[k] for k in keys])
y=np.array([np.mean(w4_by_week[k]) if k in w4_by_week else 0.0 for k in keys])
active=np.array([k in w4_by_week for k in keys])
print(f"WEEKS n={len(keys)} {keys[0]}..{keys[-1]} w4_active_weeks={int(active.sum())} w4_zero_weeks={int((~active).sum())}")
print(f"WEEKLY_STATS 3071 mean%={x.mean()*100:.3f} std%={x.std(ddof=1)*100:.3f} | W4(allwk,0fill) mean%={y.mean()*100:.3f} std%={y.std(ddof=1)*100:.3f} | W4(active) mean%={y[active].mean()*100:.3f} std%={y[active].std(ddof=1)*100:.3f}")

def pear(a,b): return float(np.corrcoef(a,b)[0,1]) if len(a)>2 and a.std()>0 and b.std()>0 else float('nan')
def spear(a,b):
    ra=np.argsort(np.argsort(a)).astype(float); rb=np.argsort(np.argsort(b)).astype(float)
    # ties: average ranks
    for arr,r in [(a,ra),(b,rb)]:
        _,inv,cnt=np.unique(arr,return_inverse=True,return_counts=True)
        sums=np.zeros(len(cnt)); np.add.at(sums,inv,r); r[:]= (sums/cnt)[inv]
    return pear(ra,rb)
def corr_line(lab,a,b):
    print(f"CORR {lab} n={len(a)} pearson={pear(a,b):+.4f} spearman={spear(a,b):+.4f}")
corr_line("full_all_weeks_W4zero_fill",x,y)
corr_line("full_W4active_weeks_only",x[active],y[active])
for yr in range(2021,2027):
    m=np.array([datetime.date.fromisoformat(days[week_last[k]]) .year==yr for k in keys])
    corr_line(f"year{yr}_all",x[m],y[m])
    corr_line(f"year{yr}_W4active",x[m&active],y[m&active])
# 分段
for lab,yrs in [('2021-23',{2021,2022,2023}),('2024-26',{2024,2025,2026})]:
    m=np.array([datetime.date.fromisoformat(days[week_last[k]]).year in yrs for k in keys])
    corr_line(f"seg{lab}_all",x[m],y[m]); corr_line(f"seg{lab}_W4active",x[m&active],y[m&active])

# 同涨同跌
def sign_stats(lab,a,b):
    both_pos=int(((a>0)&(b>0)).sum()); both_neg=int(((a<0)&(b<0)).sum())
    opp=int(((a>0)&(b<0)).sum()+((a<0)&(b>0)).sum()); zero=int(((a==0)|(b==0)).sum())
    n=len(a); nz=n-zero
    print(f"SIGN {lab} n={n} both_pos={both_pos} both_neg={both_neg} same_sign={both_pos+both_neg} ({(both_pos+both_neg)/n*100:.1f}% of all, {(both_pos+both_neg)/nz*100:.1f}% of nonzero) opposite={opp} zero_involved={zero}")
sign_stats("all_weeks",x,y); sign_stats("W4active_weeks",x[active],y[active])

# ---- 同日信号重叠 ----
w4_days=set(et for _,et,_,_ in w4); s0_days=set(t for t,_ in seed0_entries)
cand_days=set(cand_v.keys())
print(f"OVERLAP_DAYS W4_entry_days={len(w4_days)} 3071seed0_entry_days={len(s0_days)} intersect={len(w4_days&s0_days)} ({len(w4_days&s0_days)/len(w4_days)*100:.1f}% of W4 days, {len(w4_days&s0_days)/len(s0_days)*100:.1f}% of 3071seed0 days)")
print(f"OVERLAP_DAYS_CAND 3071_cand_days(nonburst,has cand)={len(cand_days)} W4days_in_cand_days={len(w4_days&cand_days)} ({len(w4_days&cand_days)/len(w4_days)*100:.1f}% of W4 days)")
s0_by_day=defaultdict(set)
for t,i in seed0_entries: s0_by_day[t].add(i)
same_stock=[(et,jj) for _,et,jj,_ in w4 if jj in s0_by_day.get(et,set())]
in_cand=[(et,jj) for _,et,jj,_ in w4 if et in cand_v and jj in set(int(v) for v in cand_v[et])]
print(f"OVERLAP_STOCKS W4_trades={len(w4)} same_day_same_stock_as_3071seed0_entry={len(same_stock)} W4_stock_in_3071_cand_that_day={len(in_cand)}")
if same_stock: print("SAME_STOCK_LIST "+" ".join(f"{days[t]}:{syms[i]}" for t,i in same_stock))
# W4入场日3071周收益分布参照
print(f"W4DAY_3071WEEKRET active_weeks_3071mean%={x[active].mean()*100:.3f} inactive_weeks_3071mean%={x[~active].mean()*100:.3f}")
# 逐年重叠
for yr in range(2021,2027):
    wd={t for t in w4_days if days[t][:4]==str(yr)}; sd_={t for t in s0_days if days[t][:4]==str(yr)}
    print(f"OVERLAP_YEAR {yr} W4days={len(wd)} 3071seed0days={len(sd_)} intersect={len(wd&sd_)}")
print("TRIALS 1 correlation test set; no combination, no weight/threshold scan, no parameter tuning")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
