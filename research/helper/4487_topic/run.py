#!/usr/bin/env python3
"""4487 节假日前后及月末效应剔除检验 (62爆发日变体 + 548季报epsTTM负转正x低位冷票).
机制一句: 若收益靠日历窗口(节前/节后/月末月初入场), 剔除窗口入场后终值应塌向1;
 若剔除后大体保留、只保留窗口反而弱/腿太少, 收益不是日历窗口驱动. 只判定不改冻结规则.
窗口预定格(不扫阈值):
 长假 = 相邻交易日间隔>=5自然日(普通周末间隔3日、3天小长假间隔4日均不算, 只取春节/国庆等长假);
   H = 长假前最后1个交易日(节前) + 长假后首1个交易日(节后), 按入场日判定
   (62入场日=t收盘, 信号t-1; 548入场日=pubDate后首交易日开盘).
 月末月初 M = 每月最后3个交易日 + 每月首1个交易日(月末最后1日为其子集, 单腿分布另拆报).
 HM = H union M.
格/候选(预定): baseline(对照组) / excl_H / only_H / excl_M / only_M / excl_HM / only_HM.
 剔除=该窗口入场信号/腿不进槽, 现金闲置(不补位到窗口外同日其它票; 62同日候选全在同一入场日故整日剔除);
 只保留=仅窗口内入场, 其余日现金闲置. 其余规则与4485基线完全一致
 (62: 8槽每槽1/8, 持10日; 548: 顺序不重叠单票近全仓, 持5日).
单腿分布: 信号层全集(62全部候选入场, 10日收益扣0.5%, 限t+10<=e; 548全部153事件 r-0.5%),
 按窗口/补集报 n/占比/均值/中位/p10/p90/胜率/t(重叠相关, 仅描述).
统一标准: 主板/含退市/PIT isST剔除/T+1/封涨停不买跌停顺延/成本0.25,0.5,1%(主报0.5%).
指标/格: 终值中位/p10/p90(三档成本), 回撤中位, 两段因子, 周t(中位净值曲线周对数收益含空仓周),
 腿数中位, 平均仓位. 基线assert复现4485: 62=2.7307, 548=1.9259, 不符停. formal_pass=0.
复跑: python3 run.py > output.txt (只读 ~/workspace/18w-work 本地面板+fin_bs)
"""
import pathlib, datetime, warnings, bisect
from collections import defaultdict
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw
W = pathlib.Path.home() / "workspace"
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
ISST=bs['isST'].astype(float); T,N=C.shape
yrs=np.array([int(x[:4]) for x in days])
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} trials_new=12 (2 candidates x 6 prespecified cells excl/only x H/M/HM, baseline=control, no threshold scan, no optimum picking)")
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
nhist=np.cumsum(traded,0); P=np.cumprod(1+Rc,axis=0)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
hi60=np.full_like(C,np.nan)
with warnings.catch_warnings():
    warnings.simplefilter("ignore"); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1
s=days.index(next(x for x in days if x>='2021-01-04')); e=max(i for i,x in enumerate(days) if x<='2026-11-30')
t23=max(i for i,x in enumerate(days) if x<='2023-12-31')
print(f"WINDOW {days[s]}..{days[e]} days={e-s+1} seg_split={days[t23]} universe=mainboard PIT_isST<0.5 incl_delisted_in_panel")

# ---------- 日历窗口(预定格) ----------
dts=[datetime.date.fromisoformat(x) for x in days]
gap_next=np.zeros(T,int); gap_prev=np.zeros(T,int)
for t in range(T-1): gap_next[t]=(dts[t+1]-dts[t]).days
for t in range(1,T): gap_prev[t]=(dts[t]-dts[t-1]).days
H_pre=set(t for t in range(T) if gap_next[t]>=5)   # 长假前最后1日
H_post=set(t for t in range(T) if gap_prev[t]>=5)  # 长假后首1日
Hset=H_pre|H_post
bymonth=defaultdict(list)
for t in range(T): bymonth[days[t][:7]].append(t)
M_first=set(v[0] for v in bymonth.values())
M_last1=set(v[-1] for v in bymonth.values())
M_last3=set(t for v in bymonth.values() for t in v[-3:])
Mset=M_last3|M_first
HMset=Hset|Mset
def inwin(st): return sorted(t for t in st if s<=t<=e)
for nm,st in [("H_pre",H_pre),("H_post",H_post),("H",Hset),("M_first1",M_first),
              ("M_last1",M_last1),("M_last3",M_last3),("M_last3+first1",Mset),("HM",HMset)]:
    w=inwin(st); print(f"CAL {nm} days_in_window={len(w)} share={len(w)/(e-s+1):.4f}")
gaps=[(days[t],days[t+1],int(gap_next[t])) for t in range(s,e) if gap_next[t]>=5]
print(f"CAL long_holiday_gaps_ge5 n={len(gaps)} gaps=" + ",".join(f"{a}->{b}({g}d)" for a,b,g in gaps))
print(f"CAL gap_dist_in_window " + " ".join(f"gap{g}={int(np.sum(gap_next[s:e]==g))}" for g in sorted(set(gap_next[s:e].tolist()))))

def tstat(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>2 and x.std(ddof=1)>0 else float('nan')
def metrics(eqs, invested_list, legs_list):
    med=np.median(eqs,axis=0); wk={}
    for k,t in enumerate(range(s,e+1)):
        wk[datetime.date.fromisoformat(days[t]).isocalendar()[:2]]=med[k]
    vals=np.array(list(wk.values())); wret=np.diff(np.log(vals))
    return dict(term=float(np.median(eqs[:,-1])),p10=float(np.percentile(eqs[:,-1],10)),
                p90=float(np.percentile(eqs[:,-1],90)),
                dd=float(np.median([np.min(q/np.maximum.accumulate(q)-1) for q in eqs])),
                seg1=float(np.median(eqs[:,t23-s])),seg2=float(np.median(eqs[:,-1]/eqs[:,t23-s])),
                week_t=tstat(wret),nweeks=len(wret),
                invested=float(np.median(invested_list)),legs=float(np.median(legs_list)))
def legdist(tag, rets, inw):
    """rets/inw arrays aligned; print window vs complement descriptive distribution."""
    rets=np.asarray(rets,float); inw=np.asarray(inw,bool)
    for lab,m in [("in",inw),("out",~inw)]:
        x=rets[m]
        if len(x)==0:
            print(f"LEG {tag} {lab} n=0"); continue
        print(f"LEG {tag} {lab} n={len(x)} share={len(x)/len(rets):.4f} mean={x.mean():.4f} med={np.median(x):.4f} "
              f"p10={np.percentile(x,10):.4f} p90={np.percentile(x,90):.4f} win={np.mean(x>0):.4f} t={tstat(x):.3f}")

# ---------- 62 ----------
def pct_mats(price_floor=3.0):
    elig=main&traded&(nhist>=120)&(Cf>=price_floor)&(ISST<0.5)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
    def pct(x):
        Pp=np.full_like(x,np.nan)
        for t in range(T):
            ii=np.where(elig[t])[0]
            if len(ii)<300: continue
            o=np.argsort(np.argsort(x[t,ii])); Pp[t,ii]=(o+0.5)/len(ii)
        return Pp
    return elig,pct(r20),pct(amt20),pct(off60)
elig,pr,pa,po=pct_mats()
mask=elig&(pr>0.6)&(pa<=0.2)&(po<=0.2)
cv={}
for t in range(s,e):
    if int(mask[t-1].sum())>20: continue
    ii=np.where(mask[t-1]&traded[t]&elig[t]&~luS[t])[0]
    if len(ii): cv[t]=ii
print(f"CAND62 total={sum(len(v) for v in cv.values())} cand_days={len(cv)} cand_per_day_mean={np.mean([len(v) for v in cv.values()]):.2f}")
# 信号层单腿分布 (t+10<=e)
lt=[]; lr=[]
for t,ii in cv.items():
    if t+10>e: continue
    for i in ii:
        lt.append(t); lr.append(float(P[t+10,i]/P[t,i]-1-0.005))
lt=np.array(lt); lr=np.array(lr)
print(f"LEG62 signal_pool n={len(lr)} (t+10<=e; excluded_tail_cands={sum(len(v) for v in cv.values())-len(lr)}) ret10_net_c05")
for nm,st in [("H_pre",H_pre),("H_post",H_post),("H",Hset),("M_last1",M_last1),
              ("M_last3",M_last3),("M_first1",M_first),("M",Mset),("HM",HMset)]:
    legdist(f"62_{nm}", lr, np.array([t in st for t in lt]))

def run62(seed,cost,cvx):
    rng=np.random.default_rng(seed); K=8; w0=0.125
    cap=np.full(K,w0); hold_i=np.full(K,-1); ent=np.zeros(K,int); exd=np.zeros(K,int)
    eq=np.zeros(e-s+1); legs=0; invested=[]
    for t in range(s,e+1):
        for j in range(K):
            i=hold_i[j]
            if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e):
                cap[j]*=float(P[t,i]/P[ent[j],i]-cost); legs+=1; hold_i[j]=-1
        if t<e and t in cvx:
            free=[j for j in range(K) if hold_i[j]<0]; held=set(h for h in hold_i if h>=0)
            cl=[i for i in cvx[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick): hold_i[j]=int(i); ent[j]=t; exd[j]=t+10
        v=cap.copy()
        for j in range(K):
            if hold_i[j]>=0: v[j]=cap[j]*P[t,hold_i[j]]/P[ent[j],hold_i[j]]
        nav=v.sum(); eq[t-s]=nav
        occ=[j for j in range(K) if hold_i[j]>=0]
        invested.append(float(v[occ].sum()/nav) if occ else 0.0)
    return eq,legs,float(np.mean(invested))
CELLS=[("baseline",None,None),("excl_H",Hset,"excl"),("only_H",Hset,"only"),
       ("excl_M",Mset,"excl"),("only_M",Mset,"only"),
       ("excl_HM",HMset,"excl"),("only_HM",HMset,"only")]
tot62=sum(len(v) for v in cv.values())
res62={}
for name,st,mode in CELLS:
    if mode is None: cvx=cv; kept=tot62
    elif mode=="excl": cvx={t:v for t,v in cv.items() if t not in st}; kept=sum(len(v) for v in cvx.values())
    else: cvx={t:v for t,v in cv.items() if t in st}; kept=sum(len(v) for v in cvx.values())
    bycost={}
    for cost in (0.0025,0.005,0.01):
        rr=[run62(sd,cost,cvx) for sd in range(30)]
        bycost[cost]=metrics(np.array([x[0] for x in rr]),[x[2] for x in rr],[x[1] for x in rr])
    res62[name]=bycost; m=bycost[0.005]
    print(f"CELL62 {name} cand_kept={kept} cand_kept_share={kept/tot62:.4f} cand_removed_share={1-kept/tot62:.4f} "
          f"term_c025={bycost[0.0025]['term']:.4f} term_c05={m['term']:.4f} term_c10={bycost[0.01]['term']:.4f} "
          f"p10={m['p10']:.4f} p90={m['p90']:.4f} dd_med={m['dd']:.4f} seg1_2021_23={m['seg1']:.4f} seg2_2024_26={m['seg2']:.4f} "
          f"week_t={m['week_t']:.3f} nweeks={m['nweeks']} invested_avg={m['invested']:.4f} legs_med={m['legs']:.0f}")
base62=res62["baseline"][0.005]['term']
assert abs(base62-2.7307)<0.00005, f"62 replica failed {base62}"
print(f"REPLICA_OK 62 baseline={base62:.4f}")

# ---------- 548 ----------
fin=pd.read_csv(W/"18w-work/data/fin_bs.csv.gz",dtype={'code':str})
fin=fin.dropna(subset=['epsTTM','pubDate','statDate'])
fin['statDate']=pd.to_datetime(fin.statDate); fin['pubDate']=pd.to_datetime(fin.pubDate)
fin=fin.sort_values(['code','statDate','pubDate']).drop_duplicates(subset=['code','statDate'],keep='first')
fin['eps_prev']=fin.groupby('code').epsTTM.shift(1)
mdf=fin[(fin.statDate.dt.month.isin([3,6,9]))&(fin.epsTTM>0)&(fin.eps_prev<0)].copy()
mdf['code6']=mdf.code.str[-6:]; mdf['pub']=mdf.pubDate.dt.strftime('%Y-%m-%d')
allr=mdf[['code6','pub']].sort_values(['code6','pub'])
code_idx={}
for i,sym in enumerate(syms): code_idx.setdefault(sym[-6:],i)
pos60=np.full((T,N),np.nan)
for j0 in range(0,N,512):
    w=sw(C[:,j0:j0+512],60,axis=0)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore"); mn=np.nanmin(w,axis=2); mx=np.nanmax(w,axis=2)
    pos60[59:,j0:j0+512]=np.where(mx>mn,(C[59:,j0:j0+512]-mn)/np.where(mx>mn,mx-mn,np.nan),np.nan)
sell=np.isfinite(C)&(R>-0.095); jdx=np.arange(N)
_next=np.full((T,N),T-1,dtype=np.int32); _nxt=np.full(N,T-1,dtype=np.int32)
for _t in range(T-1,-1,-1):
    _nxt=np.where(sell[_t],_t,_nxt); _next[_t]=_nxt
CAP=10000.0
keep=[]; last={}
for c,sd in zip(allr.code6,allr.pub):
    dd=datetime.date.fromisoformat(sd)
    if c not in last or (dd-last[c]).days>180: keep.append((c,sd)); last[c]=dd
sig=np.zeros((T,N),bool)
for code,sd in keep:
    bi=bisect.bisect_right(days,sd)
    if bi<T and code in code_idx: sig[bi,code_idx[code]]=True
sig[:s]=False; sig[e+1:]=False
low=np.zeros((T,N),bool); low[61:]=(pos60[60:-1]<=0.40)&(Cf[60:-1]/Cf[40:-21]-1<=0)
sig=sig&low
by={}
for t in range(s,e+1):
    if not sig[t].any(): continue
    ex_tgt=t+5-1
    if ex_tgt>=T: continue
    ex_all=np.minimum(_next[min(ex_tgt,T-1),jdx],min(ex_tgt+60,T-1))
    ok=(ex_all<T)&np.isfinite(C[ex_all,jdx])&(R[ex_all,jdx]>-0.095)
    lst=[]
    for i in np.where(sig[t])[0]:
        o=O[t,i]
        if not np.isfinite(o) or o<=0 or ISST[t,i]>=0.5 or Cf[t-1,i]<3.0 or o>=1.095*Cf[t-1,i] or not ok[i]: continue
        sh=int(CAP//(o*100))*100
        if sh<=0: continue
        lst.append(dict(en=t,ex=int(ex_all[i]),i=int(i),o=float(o),f=float(sh*o/CAP),
                        r=float(C[ex_all[i],i]/o-1),yr=int(yrs[t]),date=days[t]))
    if lst: by[t]=lst
ev=[x for v in by.values() for x in v]
print(f"EVENTS548 total={len(ev)} days={len(by)}")
et=np.array([x['en'] for x in ev]); er=np.array([x['r']-0.005 for x in ev])
print(f"LEG548 signal_pool n={len(er)} ret5_net_c05 (all events, before sequential selection)")
for nm,st in [("H_pre",H_pre),("H_post",H_post),("H",Hset),("M_last1",M_last1),
              ("M_last3",M_last3),("M_first1",M_first),("M",Mset),("HM",HMset)]:
    legdist(f"548_{nm}", er, np.array([t in st for t in et]))

def run548(seed,cost,byx):
    rng=np.random.default_rng(seed); taken=[]; free=-1
    for t in sorted(byx):
        if t<=free: continue
        tr=byx[t][int(rng.integers(len(byx[t])))]; taken.append(tr); free=tr['ex']
    eq=np.ones(e-s+1); invested=np.zeros(e-s+1)
    nav=1.0; k=0
    for t in range(s,e+1):
        while k<len(taken) and t>=taken[k]['ex']:
            nav*=1+taken[k]['f']*(taken[k]['r']-cost); k+=1
        if k<len(taken) and taken[k]['en']<=t<taken[k]['ex']:
            tr=taken[k]; cur=nav*(1+tr['f']*(Cf[t,tr['i']]/tr['o']-1))
            eq[t-s]=cur; invested[t-s]=float(tr['f']*(Cf[t,tr['i']]/tr['o'])*nav/cur)
        else:
            eq[t-s]=nav
    # trades exiting after e (should be none material; force-close for terminal consistency)
    while k<len(taken):
        nav*=1+taken[k]['f']*(taken[k]['r']-cost); k+=1
    eq[-1]=nav
    return eq,len(taken),float(invested.mean())
tot548=len(ev); res548={}
for name,st,mode in CELLS:
    if mode is None: byx=by; kept=tot548
    elif mode=="excl": byx={t:v for t,v in by.items() if t not in st}; kept=sum(len(v) for v in byx.values())
    else: byx={t:v for t,v in by.items() if t in st}; kept=sum(len(v) for v in byx.values())
    bycost={}
    for cost in (0.0025,0.005,0.01):
        rr=[run548(sd,cost,byx) for sd in range(30)]
        bycost[cost]=metrics(np.array([x[0] for x in rr]),[x[2] for x in rr],[x[1] for x in rr])
    res548[name]=bycost; m=bycost[0.005]
    print(f"CELL548 {name} events_kept={kept} events_kept_share={kept/tot548:.4f} events_removed_share={1-kept/tot548:.4f} "
          f"term_c025={bycost[0.0025]['term']:.4f} term_c05={m['term']:.4f} term_c10={bycost[0.01]['term']:.4f} "
          f"p10={m['p10']:.4f} p90={m['p90']:.4f} dd_med={m['dd']:.4f} seg1_2021_23={m['seg1']:.4f} seg2_2024_26={m['seg2']:.4f} "
          f"week_t={m['week_t']:.3f} nweeks={m['nweeks']} invested_avg={m['invested']:.4f} legs_med={m['legs']:.0f}")
base548=res548["baseline"][0.005]['term']
assert abs(base548-1.9259)<0.00005, f"548 replica failed {base548}"
print(f"REPLICA_OK 548 baseline={base548:.4f}")
print("NOTE excl cells idle cash on removed entry days (no substitution); only cells idle cash outside window, terminal mechanically compressed by low invested share -- judge excl-vs-baseline first, only-cells as window-leg quality check with leg counts")
print("NOTE leg-distribution t-stats are descriptive only (overlapping holds / same-day clustering, not independent); calendar windows overlap each other (HM union reported separately)")
print("formal_pass=0 (holiday/month-end exclusion audit only; frozen paper-only candidates unchanged, no window rule adopted)")
