#!/usr/bin/env python3
"""4485 单票权重上限5/10%与持仓只数10/20/30敏感性 (62爆发日变体 + 548季报epsTTM负转正x低位冷票).
机制一句: 若分散(更多只数/更低单票权重)后终值大体保留而回撤下降, 收益是可分散的组合效应;
 若一分散就塌, 收益靠少数票/高集中度, 基线数字不可按组合规模外推. 本项只判定不挑最优改冻结规则.
映射(预定, 不扫): 基线为对照组.
 62基线=8槽, 每槽初始1/8=12.5%独立子账户复利(不调仓, 权重随槽净值漂移), 现金0.
   cap5/cap10=仍8槽, 每槽初始5%/10%, 其余现金闲置(隔离权重上限的现金拖累, 非满仓);
   K10/K20/K30=10/20/30槽每槽1/K满仓(单票名义10%/5%/3.33%, 隔离只数分散).
   注: cap若要求满仓则等价于槽数>=1/cap, 与K格重复, 故cap格按8槽+现金定义并明示.
 548基线=顺序不重叠单票, 每笔1万整手 f=整手市值/1万(近100%单票权重), 同一时刻1只, 空仓期现金.
   cap5/cap10=同基线交易序列(RNG同), 每笔权重cap*f, 其余现金;
   K10/K20/K30=K槽每槽1/K, 信号日随机序填满空槽(同日可多只, 允许重叠), 槽内复利.
   548事件稀疏, 实际平均持仓由数据决定, 达不到名义只数如实报.
统一标准: 主板/含退市/PIT isST剔除/T+1/封涨停不买跌停顺延/成本0.25,0.5,1%(主报0.5%).
指标/格: 终值中位/p10/p90(三档成本), 回撤中位, 两段因子(2021-23/2024-26, 日净值比),
 周t(中位净值曲线周对数收益, 含空仓周), 实际平均持仓只数(全日/有仓日), 平均单票权重
 (持仓市值/当日NAV, 持仓-日均值), 最大单票权重(逐种子最大值中位), 平均仓位, 腿数中位.
基线assert复现4480: 62=2.7307, 548=1.9259, 不符停. formal_pass=0.
复跑: python3 run.py > output.txt (只读 ~/workspace/18w-work 本地面板+fin_bs)
"""
import pathlib, datetime, warnings, bisect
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
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} trials_new=10 (2 candidates x 5 prespecified cells cap5/cap10/K10/K20/K30, baseline=control, no optimum picking)")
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
def tstat(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>2 and x.std(ddof=1)>0 else float('nan')
def metrics(eqs, stats_list, legs_list):
    """eqs (30,ndays); stats per seed dict; returns dict of cell metrics at this cost."""
    med=np.median(eqs,axis=0)
    wk={}
    for k,t in enumerate(range(s,e+1)):
        wk[datetime.date.fromisoformat(days[t]).isocalendar()[:2]]=med[k]
    vals=np.array(list(wk.values())); wret=np.diff(np.log(vals))
    dd=float(np.median([np.min(q/np.maximum.accumulate(q)-1) for q in eqs]))
    seg1=float(np.median(eqs[:,t23-s]/1.0)); seg2=float(np.median(eqs[:,-1]/eqs[:,t23-s]))
    def medstat(k): return float(np.median([x[k] for x in stats_list]))
    return dict(term=float(np.median(eqs[:,-1])),p10=float(np.percentile(eqs[:,-1],10)),
                p90=float(np.percentile(eqs[:,-1],90)),dd=dd,seg1=seg1,seg2=seg2,
                week_t=tstat(wret),nweeks=len(wret),
                avg_hold=medstat('avg_hold'),avg_hold_inv=medstat('avg_hold_inv'),
                avg_w=medstat('avg_w'),max_w=medstat('max_w'),invested=medstat('invested'),
                legs=float(np.median(legs_list)))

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
print(f"CAND62 total={sum(len(v) for v in cv.values())} cand_days={len(cv)} cand_per_day_mean={np.mean([len(v) for v in cv.values()]):.2f} cand_per_day_med={np.median([len(v) for v in cv.values()]):.1f}")
def run62(seed,cost,K,w0):
    rng=np.random.default_rng(seed); cash=1.0-K*w0
    cap=np.full(K,w0); hold_i=np.full(K,-1); ent=np.zeros(K,int); exd=np.zeros(K,int)
    eq=np.zeros(e-s+1); legs=0
    hold_days=[]; weights=[]; invested=[]
    for t in range(s,e+1):
        for j in range(K):
            i=hold_i[j]
            if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e):
                cap[j]*=float(P[t,i]/P[ent[j],i]-cost); legs+=1; hold_i[j]=-1
        if t<e and t in cv:
            free=[j for j in range(K) if hold_i[j]<0]; held=set(h for h in hold_i if h>=0)
            cl=[i for i in cv[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick): hold_i[j]=int(i); ent[j]=t; exd[j]=t+10
        v=cap.copy()
        for j in range(K):
            if hold_i[j]>=0: v[j]=cap[j]*P[t,hold_i[j]]/P[ent[j],hold_i[j]]
        nav=cash+v.sum(); eq[t-s]=nav
        occ=[j for j in range(K) if hold_i[j]>=0]
        hold_days.append(len(occ)); invested.append(float(v[occ].sum()/nav) if occ else 0.0)
        for j in occ: weights.append(float(v[j]/nav))
    hd=np.array(hold_days,float)
    stats=dict(avg_hold=float(hd.mean()),avg_hold_inv=float(hd[hd>0].mean()) if (hd>0).any() else 0.0,
               avg_w=float(np.mean(weights)) if weights else 0.0,
               max_w=float(np.max(weights)) if weights else 0.0,
               invested=float(np.mean(invested)))
    return eq,legs,stats
CONFIG62=[("baseline_K8_w12.5",8,0.125),("cap10_K8_cash20",8,0.10),("cap5_K8_cash60",8,0.05),
          ("K10_w10",10,0.10),("K20_w5",20,0.05),("K30_w3.33",30,1/30)]
res62={}
for name,K,w0 in CONFIG62:
    bycost={}
    for cost in (0.0025,0.005,0.01):
        rr=[run62(sd,cost,K,w0) for sd in range(30)]
        bycost[cost]=metrics(np.array([x[0] for x in rr]),[x[2] for x in rr],[x[1] for x in rr])
    res62[name]=bycost
    m=bycost[0.005]
    print(f"CELL62 {name} K={K} w0={w0:.4f} cash0={1-K*w0:.4f} term_c025={bycost[0.0025]['term']:.4f} term_c05={m['term']:.4f} "
          f"term_c10={bycost[0.01]['term']:.4f} p10={m['p10']:.4f} p90={m['p90']:.4f} dd_med={m['dd']:.4f} "
          f"seg1_2021_23={m['seg1']:.4f} seg2_2024_26={m['seg2']:.4f} week_t={m['week_t']:.3f} nweeks={m['nweeks']} "
          f"avg_hold={m['avg_hold']:.2f} avg_hold_inv={m['avg_hold_inv']:.2f} avg_w={m['avg_w']:.4f} max_w_med={m['max_w']:.4f} "
          f"invested_avg={m['invested']:.4f} legs_med={m['legs']:.0f}")
base62=res62["baseline_K8_w12.5"][0.005]['term']
assert abs(base62-2.7307)<0.00005, f"62 replica failed {base62}"
print(f"REPLICA_OK 62 baseline={base62:.4f}")

# ---------- 548 ----------
fin=pd.read_csv(W/"18w-work/data/fin_bs.csv.gz",dtype={'code':str})
fin=fin.dropna(subset=['epsTTM','pubDate','statDate'])
fin['statDate']=pd.to_datetime(fin.statDate); fin['pubDate']=pd.to_datetime(fin.pubDate)
fin=fin.sort_values(['code','statDate','pubDate']).drop_duplicates(subset=['code','statDate'],keep='first')
fin['eps_prev']=fin.groupby('code').epsTTM.shift(1)
m=fin[(fin.statDate.dt.month.isin([3,6,9]))&(fin.epsTTM>0)&(fin.eps_prev<0)].copy()
m['code6']=m.code.str[-6:]; m['pub']=m.pubDate.dt.strftime('%Y-%m-%d')
allr=m[['code6','pub']].sort_values(['code6','pub'])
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
farr=np.array([x['f'] for x in ev])
# concurrency if ALL events taken (supply ceiling for holdings count)
conc=np.zeros(e-s+1,int)
for x in ev:
    for t in range(x['en'],min(x['ex'],e+1)): conc[t-s]+=1
print(f"EVENTS548 total={len(ev)} days={len(by)} events_per_day_max={max(len(v) for v in by.values())} "
      f"lot_f_mean={farr.mean():.4f} lot_f_med={np.median(farr):.4f} lot_f_min={farr.min():.4f} "
      f"all_events_concurrency_avg={conc.mean():.3f} all_events_concurrency_max={conc.max()} "
      f"baseline_structure=sequential_nonoverlap_1stock_weight~f_cash_when_idle")
def run548_cap(seed,cost,capw):
    """Baseline sequential sequence (same RNG as 4480), weight=capw*f, rest cash. capw=1 is baseline."""
    rng=np.random.default_rng(seed); taken=[]; free=-1; cap=1.0
    for t in sorted(by):
        if t<=free: continue
        tr=by[t][int(rng.integers(len(by[t])))]; taken.append(tr); free=tr['ex']
        cap*=1+capw*tr['f']*(tr['r']-cost)
    # daily eq: NAV evolves multiplicatively; mark open trade at close
    eq=np.ones(e-s+1); nav=1.0; ti=0
    hold_days=[]; weights=[]; invested=[]
    # precompute nav before each trade
    navs=[]; n=1.0
    for tr in taken:
        navs.append(n); n*=1+capw*tr['f']*(tr['r']-cost)
    for t in range(s,e+1):
        cur=None; cur_nav=navs[-1]*(1+capw*taken[-1]['f']*(taken[-1]['r']-cost)) if taken else 1.0
        for k,tr in enumerate(taken):
            if t<tr['en']: cur_nav=navs[k]; break
            if tr['en']<=t<tr['ex']:
                cur=tr; cur_nav=navs[k]*(1+capw*tr['f']*(Cf[t,tr['i']]/tr['o']-1)); break
            if t==tr['ex']:
                cur_nav=navs[k]*(1+capw*tr['f']*(tr['r']-cost)); break
        else:
            cur_nav=n
        eq[t-s]=cur_nav
        if cur is not None:
            hold_days.append(1); w=capw*cur['f']*(Cf[t,cur['i']]/cur['o'])*navs[taken.index(cur)]/cur_nav
            weights.append(float(w)); invested.append(float(w))
        else:
            hold_days.append(0); invested.append(0.0)
    hd=np.array(hold_days,float)
    stats=dict(avg_hold=float(hd.mean()),avg_hold_inv=float(hd[hd>0].mean()) if (hd>0).any() else 0.0,
               avg_w=float(np.mean(weights)) if weights else 0.0,
               max_w=float(np.max(weights)) if weights else 0.0,
               invested=float(np.mean(invested)))
    assert abs(eq[-1]-cap)<1e-9, (eq[-1],cap)
    return eq,len(taken),stats
def run548_K(seed,cost,K):
    """K slots each 1/K, signal day shuffled events fill free slots, overlap allowed, slot compounding."""
    rng=np.random.default_rng(seed); w0=1.0/K
    slot_cap=np.full(K,w0); slot_tr=[None]*K
    eq=np.zeros(e-s+1); legs=0
    hold_days=[]; weights=[]; invested=[]
    for t in range(s,e+1):
        for j in range(K):
            tr=slot_tr[j]
            if tr is not None and t>=tr['ex']:
                slot_cap[j]*=1+tr['f']*(tr['r']-cost); legs+=1; slot_tr[j]=None
        if t in by:
            free=[j for j in range(K) if slot_tr[j] is None]
            held=set(tr['i'] for tr in slot_tr if tr is not None)
            cl=[tr for tr in by[t] if tr['i'] not in held]
            if free and cl:
                order=rng.permutation(len(cl))
                for j,oi in zip(free,order):
                    slot_tr[j]=cl[int(oi)]
        vals=np.zeros(K)
        for j in range(K):
            tr=slot_tr[j]
            vals[j]=slot_cap[j]*(1+tr['f']*(Cf[t,tr['i']]/tr['o']-1)) if tr is not None else slot_cap[j]
        nav=vals.sum(); eq[t-s]=nav
        occ=[j for j in range(K) if slot_tr[j] is not None]
        hold_days.append(len(occ))
        inv=0.0
        for j in occ:
            tr=slot_tr[j]; w=float(slot_cap[j]*tr['f']*(Cf[t,tr['i']]/tr['o'])/nav)
            weights.append(w); inv+=w
        invested.append(inv)
    # force-close any open at end (ex may exceed e? events ex<=... check legs+open)
    open_n=sum(1 for tr in slot_tr if tr is not None)
    hd=np.array(hold_days,float)
    stats=dict(avg_hold=float(hd.mean()),avg_hold_inv=float(hd[hd>0].mean()) if (hd>0).any() else 0.0,
               avg_w=float(np.mean(weights)) if weights else 0.0,
               max_w=float(np.max(weights)) if weights else 0.0,
               invested=float(np.mean(invested)))
    return eq,legs+open_n,stats
CONFIG548=[("baseline_seq_w~100",lambda sd,c: run548_cap(sd,c,1.0)),
           ("cap10_seq_cash90",lambda sd,c: run548_cap(sd,c,0.10)),
           ("cap5_seq_cash95",lambda sd,c: run548_cap(sd,c,0.05)),
           ("K10_w10",lambda sd,c: run548_K(sd,c,10)),
           ("K20_w5",lambda sd,c: run548_K(sd,c,20)),
           ("K30_w3.33",lambda sd,c: run548_K(sd,c,30))]
res548={}
for name,fn in CONFIG548:
    bycost={}
    for cost in (0.0025,0.005,0.01):
        rr=[fn(sd,cost) for sd in range(30)]
        bycost[cost]=metrics(np.array([x[0] for x in rr]),[x[2] for x in rr],[x[1] for x in rr])
    res548[name]=bycost; m=bycost[0.005]
    print(f"CELL548 {name} term_c025={bycost[0.0025]['term']:.4f} term_c05={m['term']:.4f} "
          f"term_c10={bycost[0.01]['term']:.4f} p10={m['p10']:.4f} p90={m['p90']:.4f} dd_med={m['dd']:.4f} "
          f"seg1_2021_23={m['seg1']:.4f} seg2_2024_26={m['seg2']:.4f} week_t={m['week_t']:.3f} nweeks={m['nweeks']} "
          f"avg_hold={m['avg_hold']:.3f} avg_hold_inv={m['avg_hold_inv']:.2f} avg_w={m['avg_w']:.4f} max_w_med={m['max_w']:.4f} "
          f"invested_avg={m['invested']:.4f} legs_med={m['legs']:.0f}")
base548=res548["baseline_seq_w~100"][0.005]['term']
assert abs(base548-1.9259)<0.00005, f"548 replica failed {base548}"
print(f"REPLICA_OK 548 baseline={base548:.4f}")
print("NOTE cap cells hold cash (62: 8 slots; 548: sequential 1 stock) so terminal mechanically shrinks toward 1; K cells are fully-invested slot diversification; compare dd/p10/week_t and seg pattern, not terminal alone")
print("NOTE 548 K cells take same-day multiple events and overlap (selection expands with K) and event supply caps actual holdings far below nominal K; 62 K cells pick more candidates per day (candidate quality dilution is part of the count effect)")
print("formal_pass=0 (weight-cap/holdings-count sensitivity audit only; frozen paper-only candidates unchanged, no optimum cell adopted)")
