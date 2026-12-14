#!/usr/bin/env python3
"""3089 W4活跃周3071弱势复核: 3084事后分组的样本外式分段检验. 只检验不新增过滤. paper only, formal_pass=0.
3071侧: 逐字复用3071引擎信号层+组合引擎(爆发日不进槽版, 8槽持10日, 成本0.5%),
  30种子逐日中位净值曲线 -> ISO周收益(周末交易日净值比-1).
W4侧: 复用3072/3062定义: t涨停ret>=9.8%, 前2日无涨停, rp60<=0.5, PIT非ST, C>=3,
  t+1开盘低开[-4%,-3%]买, t+2收盘卖, 净扣0.5%. 逐周收益=该ISO周(按入场日)
  全部W4交易净收益等权均值, 无信号周=0现金(事件均值口径, 非组合复利, 注明).
窗口对齐 2021-01-04..2026-11-30 (3071窗口); W4入场且卖出均在窗口内.
3084事后分组: W4活跃周(该ISO周>=1笔W4入场)3071周均-0.124% vs 无信号周+0.659%.
本项: (A)同周活跃=复现口径, 入场在周内才知, 非周初事前量, 不可作整周过滤;
(B)上周活跃(lag1)=上一个交易周>=1笔W4入场, 本周首个交易日前全知, 事前可知.
两分组均: 全样本/2021-23/2024-26/逐年 均值差(active-inactive)+Welch t+置换p(20000,seed3089);
前段定方向->后段单侧检验, 及反向对照; 逐年留一方向一致性. 全报不挑段, 不扫阈值(活跃= >=1笔固定).
样本外式分段 != 真OOS: 假设本身来自3084全样本事后观察, 分段只能查稳定性.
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

# ---- 3089 分组检验 ----
years=np.array([datetime.date.fromisoformat(days[week_last[k]]).year for k in keys])
counts=np.array([len(w4_by_week.get(k,[])) for k in keys])
print(f"W4_COUNT_PER_WEEK max={counts.max()} active_weeks={int(active.sum())} trades_in_window={int(counts.sum())}")
# 复现3084事后分组数字
print(f"REPLICA_3084 active_mean%={x[active].mean()*100:.3f} inactive_mean%={x[~active].mean()*100:.3f} diff_pp={(x[active].mean()-x[~active].mean())*100:.3f}")
assert abs(x[active].mean()*100-(-0.124))<0.001 and abs(x[~active].mean()*100-0.659)<0.001

rng=np.random.default_rng(3089)
def welch(a,b):
    # a=active, b=inactive; return diff, t, approx df
    na,nb=len(a),len(b); va,vb=a.var(ddof=1),b.var(ddof=1)
    se=math.sqrt(va/na+vb/nb); diff=a.mean()-b.mean()
    df=(va/na+vb/nb)**2/((va/na)**2/(na-1)+(vb/nb)**2/(nb-1)) if na>1 and nb>1 else float('nan')
    return diff, diff/se if se>0 else float('nan'), df
def perm_p(a,b,nperm=20000):
    # two-sided + one-sided(negative direction, 3084 hypothesis: active weaker)
    obs=a.mean()-b.mean(); pool=np.concatenate([a,b]); na=len(a); n=len(pool)
    idx=np.argsort(rng.random((nperm,n)),axis=1)
    # chunk to bound memory
    cnt2=cnt_neg=0
    for s0 in range(0,nperm,2000):
        ii=idx[s0:s0+2000]
        pa=pool[ii[:,:na]].mean(axis=1); pb=pool[ii[:,na:]].mean(axis=1); d=pa-pb
        cnt2+=int((np.abs(d)>=abs(obs)).sum()); cnt_neg+=int((d<=obs).sum())
    return (cnt2+1)/(nperm+1),(cnt_neg+1)/(nperm+1)
def test_line(group_lab,seg_lab,mask,grp,do_perm=True):
    m=mask & np.isfinite(grp.astype(float))
    a=x[m&(grp==1)]; b=x[m&(grp==0)]
    if len(a)<2 or len(b)<2:
        print(f"TEST {group_lab} {seg_lab} n_act={len(a)} n_inact={len(b)} INSUFFICIENT"); return None
    diff,t,df=welch(a,b)
    p2=pneg=float('nan')
    if do_perm: p2,pneg=perm_p(a,b)
    print(f"TEST {group_lab} {seg_lab} n_act={len(a)} n_inact={len(b)} act_mean%={a.mean()*100:+.3f} inact_mean%={b.mean()*100:+.3f} diff_pp={diff*100:+.3f} act_med%={np.median(a)*100:+.3f} inact_med%={np.median(b)*100:+.3f} welch_t={t:+.3f} df={df:.1f} perm_p_two={p2:.4f} perm_p_neg={pneg:.4f}")
    return diff

grp_contemp=active.astype(int)
grp_lag=np.full(len(keys),-1); grp_lag[1:]=active[:-1].astype(int)  # -1=首周未知, 排除
segs=[("full",np.ones(len(keys),bool)),
      ("2021-23",np.isin(years,[2021,2022,2023])),
      ("2024-26",np.isin(years,[2024,2025,2026]))]
segs+=[(f"year{yr}",years==yr) for yr in range(2021,2027)]
diffs={}
for glab,grp in [("CONTEMP_same_week_NOT_exante",grp_contemp),("LAG1_prev_week_exante",grp_lag)]:
    for slab,m in segs:
        diffs[(glab,slab)]=test_line(glab,slab,m,grp)
    # 前定方向->后检验 / 反向 (方向只取训练段diff符号; 单侧p按该方向由perm_p_neg或其补数近似注明)
    for tr,te in [("2021-23","2024-26"),("2024-26","2021-23")]:
        dtr,dte=diffs[(glab,tr)],diffs[(glab,te)]
        print(f"SEGMENT_OOS_STYLE {glab} train={tr} train_diff_pp={dtr*100:+.3f} -> test={te} test_diff_pp={dte*100:+.3f} sign_agree={bool(np.sign(dtr)==np.sign(dte))}")
    # 逐年留一: 其余年份diff方向 vs 留出年diff方向
    agree=0; tot=0
    for yr in range(2021,2027):
        mtr=(years!=yr); mte=(years==yr)
        a=x[mtr&(grp==1)]; b=x[mtr&(grp==0)]; dtr=a.mean()-b.mean()
        dte=diffs[(glab,f"year{yr}")]
        if dte is None: continue
        tot+=1; ok=bool(np.sign(dtr)==np.sign(dte)); agree+=ok
        print(f"LOYO {glab} holdout={yr} train_diff_pp={dtr*100:+.3f} holdout_diff_pp={dte*100:+.3f} sign_agree={ok}")
    print(f"LOYO_SUMMARY {glab} sign_agree={agree}/{tot}")
print("TRIALS 2 groupings (contemp replication + lag1 ex-ante) x fixed active>=1 threshold; segments/years all reported, overlapping not independent; no threshold scan, no new filter, no combination")
print("NOTE post-hoc prior from 3084 full sample; segment split is stability check, NOT true OOS")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
