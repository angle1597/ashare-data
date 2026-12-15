#!/usr/bin/env python3
"""4742 成交额门槛敏感性 日均成交额>0.3/0.5/1亿 (预固定网格, trial=3+无门参照, formal_pass=0).
机制假设: 冷门低位票(近60日高回撤大、成交额低分位)若20日动量已转强, 可能处
于无人关注的底部反转早期, 资金回流时弹性大, 故可能10日内涨50%; 持有期敏感性
只诊断该效应随时间衰减/延续, 不选最优、不扫参救活、不报过线、不跑分半.
引擎复刻4721/4001冻结定义; 组合口径五档一致: 信号T收盘定候选, T+1开盘买
(开盘涨幅>=9.5%剔除, 候选>20爆发日不进新仓沿3071), 8槽等权顺序机(沿62引擎,
空槽才进、已持有不重复买、候选多于空槽时30种子随机抽取, 故终值中位/p10/p90
为30种子分布), 持有h个交易日后收盘卖(跌停封/无成交顺延<=60日, 窗口末强制
按粗复权价结算并计数), 往返成本在卖出时一次性扣除. 价格用粗复权
P=cumprod(1+clip单日收益,|r|>25%置0); 开盘粗复权价=P[T]*(O[T+1]/Cf[T]).
窗口入场2021-01-04..2026-11-30(沿3071), 两段/逐年各自重置资金1.
对照=当日elig主板等权日收益(粗复权Rc均值)复利.
"""
import math, datetime, time, pathlib
import numpy as np
t0=time.time(); W=pathlib.Path.home()/"workspace"
d=np.load(W/"18w-work/data/cache_full5_v2.npz",allow_pickle=True)
bs=np.load(W/"18w-work/bs_aligned_v2.npz",allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
ISST=bs['isST'].astype(float); T,N=C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]} trial_grid=3_plus_nogate_ref formal_pass=0")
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
# 成交额(元): 面板V单位为手(推断,未核实: 2026-12-08 sh600519 C=1502 V=40334.79,
# C*V=0.61亿不合理, C*V*100=60.6亿合理; 全市场C*V中位102万*100=1.02亿合理)
amt20_yuan=amt20*100.0
# amount缺失fail-closed: 信号日前20日(含信号日)任一日V非有限或Cf非有限 -> 无效
amt_missing_day=(~np.isfinite(V))|(~np.isfinite(C))
amt_valid=np.zeros_like(traded); amt_valid[19:]=rsum(amt_missing_day.astype(float),20)[19:]==0
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan)
for j0 in range(0,N,256):
    hi60[59:,j0:j0+256]=np.nanmax(sw(Hf[:,j0:j0+256],60,axis=0),axis=2)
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
# 开盘粗复权价
Po=np.full_like(C,np.nan); gap=np.full_like(C,np.nan)
gap[1:]=O[1:]/Cf[:-1]-1; Po[1:]=P[:-1]*(O[1:]/Cf[:-1])
# ---- 锚复现 ----
ta=days.index('2026-12-08')
anchor=[syms[i] for i in np.where(mask[ta])[0]]
print(f"ANCHOR 2026-12-08 elig={int(elig[ta].sum())} cand={len(anchor)} codes={','.join(anchor)} target_elig=2822 target=sh603900,sz001234,sz002999")
assert int(elig[ta].sum())==2822 and anchor==['sh603900','sz001234','sz002999'],"anchor mismatch, stop"
print("ANCHOR_OK=1")
for i in np.where(mask[ta])[0]:
    print(f"ANCHOR_AMT {syms[i]} amt20_yuan={amt20_yuan[ta,i]:.0f} amt_valid={int(amt_valid[ta,i])}")
s=days.index(next(x for x in days if x>='2021-01-04'))
e=max(i for i,x in enumerate(days) if x<='2026-11-30')
print(f"WINDOW entry {days[s]}..{days[e]} days={e-s+1}")
cn=np.array([int(mask[t].sum()) for t in range(s-1,e)])
print(f"FUNNEL signal_days={len(cn)} cand/day median={np.median(cn):.1f} mean={cn.mean():.2f} zero_days={int((cn==0).sum())} burst_gt20={int((cn>20).sum())} elig/day_median={np.median([int(elig[t].sum()) for t in range(s,e+1)]):.0f}")
# 入场候选表(全窗): T-1信号, 爆发日(门前候选>20, 沿3071)跳过, T日elig复核+有成交
# +开盘涨幅<9.5%+开盘价有限; 成交额门在信号日T-1判定: amt20_yuan>门槛 且 amt_valid
GATES=[('nogate',0.0),('gt0.3yi',3e7),('gt0.5yi',5e7),('gt1yi',1e8)]
cand_by_gate={}
for glab,thr in GATES:
    cand={}
    n_sig=0; n_after=0; n_missing_excl=0; amt_list=[]
    for t in range(s,e+1):
        if int(mask[t-1].sum())>20: continue
        mm=mask[t-1]&elig[t]&traded[t]&np.isfinite(O[t])&(gap[t]<0.095)
        ii0=np.where(mm)[0]; n_sig+=len(ii0)
        keep=[]
        for i in ii0:
            if not amt_valid[t-1,i]:
                n_missing_excl+=1; continue
            if amt20_yuan[t-1,i]>thr:
                keep.append(i); amt_list.append(amt20_yuan[t-1,i])
        n_after+=len(keep)
        if keep: cand[t]=np.array(keep)
    cand_by_gate[glab]=cand
    a=np.array(amt_list) if amt_list else np.array([np.nan])
    print(f"GATE {glab} thr_yuan={thr:.0f} entry_cand_before_gate={n_sig} after_gate={n_after} "
          f"keep_ratio={n_after/max(n_sig,1):.4f} amount_missing_excluded={n_missing_excl} "
          f"entry_days_with_cand={len(cand)} amt20_yuan_p10={np.nanpercentile(a,10):.0f} "
          f"median={np.nanpercentile(a,50):.0f} p90={np.nanpercentile(a,90):.0f}")
    # 容量估算(未核实): 单票仓位<=amt20的x%, 8槽满仓; 用p10(保守)/中位候选额
    for x in (0.05,0.10):
        print(f"CAPACITY_EST {glab} single_le_{x:.0%}_amt20 slots=8 cap_by_p10_yuan={8*x*np.nanpercentile(a,10):.0f} "
              f"cap_by_median_yuan={8*x*np.nanpercentile(a,50):.0f} cap_by_threshold_floor_yuan={8*x*thr:.0f} unverified=1")

def run(seed,cost,s_,e_,h,cand):
    rng=np.random.default_rng(seed); K=8
    cap=np.full(K,1.0/K); hold=np.full(K,-1); ent=np.zeros(K,int); exd=np.zeros(K,int)
    eq=np.zeros(e_-s_+1); ntr=0; forced=0; deferred=0
    for t in range(s_,e_+1):
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j]:
                sellable=(traded[t,i] and not dnS[t,i])
                if sellable or t>=exd[j]+60 or t==e_:
                    if not sellable: forced+=1
                    if t>exd[j]: deferred+=1
                    r=P[t,i]/Po[ent[j],i]-1; cap[j]*=(1+r-cost); hold[j]=-1; ntr+=1
        if t<e_ and t in cand:
            free=[j for j in range(K) if hold[j]<0]
            held=set(x for x in hold if x>=0)
            cl=[i for i in cand[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick):
                    hold[j]=int(i); ent[j]=t; exd[j]=t+h
        v=cap.copy()
        for j in range(K):
            if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/Po[ent[j],hold[j]]
        eq[t-s_]=v.sum()
    return eq,ntr,forced,deferred

def stats(cost,s_,e_,h,cand,seeds=range(30)):
    terms=[];dds=[];curves=[];ntrs=[];fr=[];df=[]
    for sd in seeds:
        eq,ntr,f,dfr=run(sd,cost,s_,e_,h,cand)
        terms.append(eq[-1]);curves.append(eq);ntrs.append(ntr);fr.append(f);df.append(dfr)
        dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
    terms=np.array(terms)
    return dict(med=float(np.median(terms)),p10=float(np.percentile(terms,10)),
        p90=float(np.percentile(terms,90)),dd=float(np.median(dds)),
        dd_worst=float(np.min(dds)),ntr=float(np.median(ntrs)),
        forced=float(np.median(fr)),deferred=float(np.median(df)),
        curve=np.median(curves,axis=0))
# 对照 elig等权
ew=np.zeros(T)
for t in range(s,e+1):
    ii=np.where(elig[t])[0]; ew[t]=Rc[t,ii].mean() if len(ii) else 0.0
def bench(s_,e_):
    nav=np.cumprod(1+ew[s_:e_+1])
    return float(nav[-1]),float(np.min(nav/np.maximum.accumulate(nav)-1)),nav
def weekly(curve,s_,e_):
    wk={}
    for t in range(s_,e_+1):
        wk[datetime.date.fromisoformat(days[t]).isocalendar()[:2]]=curve[t-s_]
    return np.diff(np.log(np.array([wk[k] for k in sorted(wk)])))
def tstat(x):
    return float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x)))) if len(x)>2 and x.std(ddof=1)>0 else float('nan')
bt,bdd,bnav=bench(s,e); wb=weekly(bnav,s,e)
print(f"BENCH elig_EW terminal={bt:.4f} mdd={bdd:.4f} weekly_n={len(wb)} weekly_t={tstat(wb):.4f}")
segs=[('2021-23','2021-01-04','2023-12-31'),('2024-26','2024-01-01','2026-11-30')]
seg_idx=[]
for lab,a,b in segs:
    ss=days.index(next(x for x in days if x>=a)); ee=max(i for i,x in enumerate(days) if x<=b)
    seg_idx.append((lab,ss,ee)); t_,d_,_=bench(ss,ee)
    print(f"BENCH_SEG {lab} {days[ss]}..{days[ee]} terminal={t_:.4f} mdd={d_:.4f}")
year_idx=[]
for y in range(2021,2027):
    ss=days.index(next(x for x in days if x>=f'{y}-01-01'))
    ee=max(i for i,x in enumerate(days) if x<=(f'{y}-12-31' if y<2026 else '2026-11-30'))
    year_idx.append((y,ss,ee)); t_,d_,_=bench(ss,ee)
    print(f"BENCH_YEAR {y} {days[ss]}..{days[ee]} terminal={t_:.4f} mdd={d_:.4f}")

h=10
for glab,thr in GATES:
    cand=cand_by_gate[glab]
    r={c:stats(c,s,e,h,cand) for c in (0.0025,0.005,0.01)}
    m=r[0.005]; ws=weekly(m['curve'],s,e); mm=min(len(ws),len(wb)); diff=ws[:mm]-wb[:mm]
    print(f"GATE_RESULT {glab} h={h} cost0.25 med={r[0.0025]['med']:.4f} cost0.5 med={m['med']:.4f} p10={m['p10']:.4f} p90={m['p90']:.4f} cost1 med={r[0.01]['med']:.4f} mdd_med={m['dd']:.4f} mdd_worst={m['dd_worst']:.4f} trades_med={m['ntr']:.0f} forced_med={m['forced']:.0f} deferred_med={m['deferred']:.0f} excess_vs_bench={m['med']/bt-1:+.4f}")
    print(f"WEEKLY {glab} n={mm} strat_mean={ws[:mm].mean():.5f} t={tstat(ws[:mm]):.4f} bench_mean={wb[:mm].mean():.5f} excess_mean={diff.mean():.5f} diff_t={tstat(diff):.4f}")
    segvals=[]
    for lab,ss,ee in seg_idx:
        rs=stats(0.005,ss,ee,h,cand); segvals.append(rs['med'])
        print(f"SEG {glab} {lab} med={rs['med']:.4f} p10={rs['p10']:.4f} p90={rs['p90']:.4f} mdd_med={rs['dd']:.4f} trades_med={rs['ntr']:.0f}")
    print(f"SEG_SIGN {glab} seg1_gt1={int(segvals[0]>1)} seg2_gt1={int(segvals[1]>1)} same_sign_vs1={int((segvals[0]-1)*(segvals[1]-1)>0)}")
    for y,ss,ee in year_idx:
        ry=stats(0.005,ss,ee,h,cand)
        print(f"YEAR {glab} {y} med={ry['med']:.4f} p10={ry['p10']:.4f} mdd_med={ry['dd']:.4f} trades_med={ry['ntr']:.0f}")
print(f"DONE elapsed={time.time()-t0:.1f}s formal_pass=0 trial=3_plus_nogate_ref note=sensitivity_only_no_optimum_selection")
