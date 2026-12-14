#!/usr/bin/env python3
"""3094 W4活跃度事前定义敏感性: lag1活跃阈值邻域全报(不选优)与3071周收益差. 只检验不新增过滤. paper only, formal_pass=0.
来源3089: lag1活跃=上一个交易周>=1笔W4入场(事前可知), 全样本差-0.644pp perm双侧p=0.0967,
2021-23差-0.327pp p=0.5005, 2024-26差-0.962pp p=0.1113, 两段均不显著.
原阈值>=1笔是整数笔数下界: 再往下>=0即全活跃退化、无对照组. 故邻域5档写死为嵌套的放宽/收紧:
  -2档 prev3_any: 前3个交易周合计>=1笔 (放宽窗口; 首个可用周只有前2周可查, 注明截断)
  -1档 prev2_any: 前2个交易周合计>=1笔
   0档 lag1_ge1 : 上周>=1笔 (3089原定义)
  +1档 lag1_ge2 : 上周>=2笔
  +2档 lag1_ge3 : 上周>=3笔
五档活跃集嵌套 prev3>=prev2>=ge1>=ge2>=ge3, 全部事前可知(只用本周之前入场).
每档全报: 全样本/2021-23/2024-26 的活跃周数、3071周均差(活跃-不活跃)、Welch t、置换p双侧(20000).
不选优、不挑显著档、不新增过滤、不调参. 试验计数=5档(全样本口径; 含分段共15个重叠检验), 明示多重比较.
3071/W4引擎逐字复用3089(源自3084/3071/3072), 先assert复现3089关键数字(含同RNG流复现p值), 不过即停.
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

# ---- 3094 阈值邻域 (引擎以上逐字复用3089) ----
years=np.array([datetime.date.fromisoformat(days[week_last[k]]).year for k in keys])
counts=np.array([len(w4_by_week.get(k,[])) for k in keys])          # 与keys对齐的当周W4入场笔数
count_all=np.array([len(w4_by_week.get(k,[])) for k in wkeys])      # 含首个无周收益周, 供lag回溯
print(f"W4_COUNT_PER_WEEK max={counts.max()} active_weeks={int(active.sum())} trades_in_window={int(counts.sum())}")
from collections import Counter
print(f"LAG1_COUNT_DIST {sorted(Counter(count_all[:-1].tolist()).items())}  # 上周笔数分布(全wkeys口径, 仅示离散程度)")
print(f"REPLICA_3084 active_mean%={x[active].mean()*100:.3f} inactive_mean%={x[~active].mean()*100:.3f} diff_pp={(x[active].mean()-x[~active].mean())*100:.3f}")
assert abs(x[active].mean()*100-(-0.124))<0.001 and abs(x[~active].mean()*100-0.659)<0.001

def welch(a,b):
    na,nb=len(a),len(b); va,vb=a.var(ddof=1),b.var(ddof=1)
    se=math.sqrt(va/na+vb/nb); diff=a.mean()-b.mean()
    df=(va/na+vb/nb)**2/((va/na)**2/(na-1)+(vb/nb)**2/(nb-1)) if na>1 and nb>1 else float('nan')
    return diff, diff/se if se>0 else float('nan'), df
def perm_p(rng,a,b,nperm=20000):
    obs=a.mean()-b.mean(); pool=np.concatenate([a,b]); na=len(a); n=len(pool)
    idx=np.argsort(rng.random((nperm,n)),axis=1); cnt2=0
    for s0 in range(0,nperm,2000):
        ii=idx[s0:s0+2000]
        d=pool[ii[:,:na]].mean(axis=1)-pool[ii[:,na:]].mean(axis=1)
        cnt2+=int((np.abs(d)>=abs(obs)).sum())
    return (cnt2+1)/(nperm+1)
def stats(rng,grp,mask):
    m=mask&(grp>=0); a=x[m&(grp==1)]; b=x[m&(grp==0)]
    diff,t,df=welch(a,b); p=perm_p(rng,a,b)
    return len(a),len(b),a.mean()*100,b.mean()*100,diff*100,t,p

# 样本宇宙与3089 lag1一致: keys[1:]共301周 (keys[0]无上周口径对照, 排除); p=i+1为该周在wkeys中的位置
grp_lag=np.full(len(keys),-1); grp_lag[1:]=active[:-1].astype(int)
segs=[("full",np.ones(len(keys),bool)),
      ("2021-23",np.isin(years,[2021,2022,2023])),
      ("2024-26",np.isin(years,[2024,2025,2026]))]

# ---- assert复现3089 lag1关键数字: 同RNG流(seed3089, 先按3089顺序消费同周版9个置换) ----
rng_rep=np.random.default_rng(3089)
segs9=segs+[(f"year{yr}",years==yr) for yr in range(2021,2027)]
for slab,m in segs9:  # 3089同周版9次perm_p调用, 仅为对齐RNG流
    a=x[m&(active)]; b=x[m&(~active)]; perm_p(rng_rep,a,b)
rep={}
for slab,m in segs:
    rep[slab]=stats(rng_rep,grp_lag,m)
    na,nb,am,bm,diff,t,p=rep[slab]
    print(f"REPLICA_3089_LAG1 {slab} n_act={na} n_inact={nb} act_mean%={am:+.3f} inact_mean%={bm:+.3f} diff_pp={diff:+.3f} welch_t={t:+.3f} perm_p_two={p:.4f}")
assert rep["full"][:2]==(106,195) and abs(rep["full"][4]-(-0.644))<0.001 and abs(rep["full"][6]-0.0967)<0.00005
assert rep["2021-23"][:2]==(45,105) and abs(rep["2021-23"][4]-(-0.327))<0.001 and abs(rep["2021-23"][6]-0.5005)<0.00005
assert rep["2024-26"][:2]==(61,90)  and abs(rep["2024-26"][4]-(-0.962))<0.001 and abs(rep["2024-26"][6]-0.1113)<0.00005
print("REPLICA_3089_ASSERT PASS (diff/counts/p exact under replicated RNG stream)")

# ---- 邻域5档写死全报 (fresh seed3094, 档序由松到紧, 不选优) ----
def make_grp(kind):
    g=np.full(len(keys),-1)
    for i in range(1,len(keys)):
        p=i+1  # keys[i]=wkeys[p]; 上周=count_all[p-1]
        if   kind=="prev3_any": v=int(count_all[max(0,p-3):p].sum()>=1)  # i=1时仅前2周可查(截断, 1周)
        elif kind=="prev2_any": v=int(count_all[p-2:p].sum()>=1)
        elif kind=="lag1_ge1":  v=int(count_all[p-1]>=1)
        elif kind=="lag1_ge2":  v=int(count_all[p-1]>=2)
        elif kind=="lag1_ge3":  v=int(count_all[p-1]>=3)
        g[i]=v
    return g
tiers=[("-2","prev3_any","前3周合计>=1笔(放宽)"),
       ("-1","prev2_any","前2周合计>=1笔(放宽)"),
       ("0","lag1_ge1","上周>=1笔(3089原定义)"),
       ("+1","lag1_ge2","上周>=2笔(收紧)"),
       ("+2","lag1_ge3","上周>=3笔(收紧)")]
grps={k:make_grp(k) for _,k,_ in tiers}
assert np.array_equal(grps["lag1_ge1"],grp_lag)  # 原档与3089分组逐周一致
# 嵌套性校验: 松档活跃集 ⊇ 紧档
order=[k for _,k,_ in tiers]
for a,b in zip(order,order[1:]):
    assert np.all(grps[a][1:]>=grps[b][1:]), (a,b)
print("NESTING_ASSERT PASS prev3>=prev2>=ge1>=ge2>=ge3 (active sets nested)")

rng=np.random.default_rng(3094)
results={}
for lab,kind,desc in tiers:
    for slab,m in segs:
        na,nb,am,bm,diff,t,p=stats(rng,grps[kind],m)
        results[(kind,slab)]=(na,nb,am,bm,diff,t,p)
        print(f"TIER {lab} {kind} {slab} n_act={na} n_inact={nb} act_share%={na/(na+nb)*100:.1f} act_mean%={am:+.3f} inact_mean%={bm:+.3f} diff_pp={diff:+.3f} welch_t={t:+.3f} perm_p_two={p:.4f}")
# 原档在新种子下与3089的MC差异明示
print(f"NOTE lag1_ge1 full diff_pp={results[('lag1_ge1','full')][4]:+.3f} (3089 -0.644) perm_p_two seed3094={results[('lag1_ge1','full')][6]:.4f} vs 3089 seed3089=0.0967; diff/counts identical, p differs only by MC seed")
full_diffs=[results[(k,"full")][4] for _,k,_ in tiers]
seg_diffs={slab:[results[(k,slab)][4] for _,k,_ in tiers] for slab,_ in segs}
print(f"SUMMARY full_diff_pp_by_tier={[round(v,3) for v in full_diffs]} all_negative={all(v<0 for v in full_diffs)} range_pp=[{min(full_diffs):+.3f},{max(full_diffs):+.3f}]")
for slab in ("2021-23","2024-26"):
    v=seg_diffs[slab]
    print(f"SUMMARY {slab}_diff_pp_by_tier={[round(z,3) for z in v]} all_negative={all(z<0 for z in v)} range_pp=[{min(v):+.3f},{max(v):+.3f}]")
print(f"SUMMARY full_perm_p_by_tier={[round(results[(k,'full')][6],4) for _,k,_ in tiers]} min_p={min(results[(k,'full')][6] for _,k,_ in tiers):.4f}")
print("TRIALS 5 tiers (full-sample) x 3 scopes = 15 overlapping nested tests; Bonferroni alpha 0.05/5=0.0100 per tier (0.05/15=0.0033 incl segments); no tier selected regardless of p")
print("NOTE post-hoc prior from 3084/3089 full sample; neighborhood is definition-sensitivity only, NOT true OOS, no new filter")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
