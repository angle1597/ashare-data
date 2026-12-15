#!/usr/bin/env python3
"""4482 持有期5/10/20/40日网格与终值中位 (62爆发日变体 + 548季报epsTTM负转正x低位冷票).
机制一句: 若边际是短寿命催化/冷反弹, 拉长持有只摊薄单腿收益并加beta与槽位占用成本;
 若是慢漂移, 拉长才多捕获. 但终值中位同时被换手次数/复利频率/槽位阻挡混杂
 (短持=腿多成本多但复利次数多, 长持=腿少), 故只描述网格、不挑最高格改冻结参数.
基线以4480引擎为准: 62持10日(信号t-1,t收盘入场,8槽,爆发日候选>20不进槽),
 548持5日(pubDate后首交易日开盘买,单只1万整手顺序不重叠; 非20日).
网格: 两候选各H in {5,10,20,40}, 共8格(2格为基线复现, 6格新增试验); 入场规则/候选集
 不变, 只改退出目标日: 62 exd=t+H(跌停顺延, 窗末强制平), 548 ex_tgt=t+H-1
 (跌停顺延至+60日封顶, 同4480; ex_tgt>=面板末的事件不入, 退出可越过窗末至面板末).
 62槽位结构随H自然变化(占用时长/腿数/空槽), 548顺序不重叠阻挡随H变化, 均如实报.
统一标准: 主板, 含面板内退市, 点时isST<0.5剔真实ST, T+1, 封涨停不买/跌停顺延卖(近似),
 成本0.25/0.5/1%(主报0.5%), 按周等权t, 两段(2021-23/2024-26), 对照=面板主板等权净值(同4480).
基线assert复现: 62 H10扣0.5%终值中位2.7307, 548 H5=1.9259, 不符停. formal_pass=0.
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
HOLDS=(5,10,20,40)
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} trials_new=6 grid_cells=8 (2 candidates x 4 prespecified holds 5/10/20/40, 2 cells baseline replica, descriptive only, no hold selection)")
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
print(f"WINDOW {days[s]}..{days[e]} days={e-s+1} universe=mainboard PIT_isST<0.5 incl_delisted_in_panel")
def tstat(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>2 and x.std(ddof=1)>0 else float('nan')

# ---------- 对照: 面板主板等权净值 (同4480) ----------
mret=np.zeros(T)
for t in range(1,T):
    ii=main&traded[t]
    mret[t]=float(np.mean(Rc[t,ii])) if ii.sum()>100 else 0.0
NAV=np.cumprod(1+mret)
print(f"CONTROL ew_mainboard term_window={NAV[e]/NAV[s]:.4f} note=daily_rebalanced_no_cost_not_investable_same_universe_beta_ref")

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
print(f"CAND62 total={sum(len(v) for v in cv.values())} cand_days={len(cv)} note=candidate_set_identical_all_holds")
def run62(seed,cost,hold):
    rng=np.random.default_rng(seed); K=8
    cap=np.full(K,1.0/K); hold_i=np.full(K,-1); ent=np.zeros(K,int); exd=np.zeros(K,int)
    eq=np.zeros(e-s+1); legs=[]; occ=[]
    for t in range(s,e+1):
        for j in range(K):
            i=hold_i[j]
            if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e):
                f=float(P[t,i]/P[ent[j],i]-cost); cap[j]*=f; legs.append((int(ent[j]),t,int(i),f)); hold_i[j]=-1
        if t<e and t in cv:
            free=[j for j in range(K) if hold_i[j]<0]; held=set(h for h in hold_i if h>=0)
            cl=[i for i in cv[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick): hold_i[j]=int(i); ent[j]=t; exd[j]=t+hold
        occ.append(int((hold_i>=0).sum()))
        v=cap.copy()
        for j in range(K):
            if hold_i[j]>=0: v[j]=cap[j]*P[t,hold_i[j]]/P[ent[j],hold_i[j]]
        eq[t-s]=v.sum()
    return eq,legs,float(np.mean(occ))
for hold in HOLDS:
    eqs={}; runs={}
    for cost in (0.0025,0.005,0.01):
        rr=[run62(sd,cost,hold) for sd in range(30)]
        runs[cost]=rr; eqs[cost]=np.array([x[0] for x in rr])
    term=np.median(eqs[0.005][:,-1])
    if hold==10:
        assert abs(term-2.7307)<0.00005, f"62 replica failed {term}"
        print(f"REPLICA_OK 62 hold=10 baseline={term:.4f}")
    eq=eqs[0.005]; logr=np.diff(np.log(eq),axis=1); rdays=np.arange(s+1,e+1)
    def period(y0,y1):
        cols=np.array([t-(s+1) for t in rdays if y0<=yrs[t]<=y1])
        return float(np.median(np.exp(logr[:,cols].sum(axis=1))))
    med=np.median(eq,axis=0)
    wk={}
    for k,t in enumerate(range(s,e+1)):
        wk[datetime.date.fromisoformat(days[t]).isocalendar()[:2]]=med[k]
    wret=np.diff(np.log(np.array(list(wk.values()))))
    dret=np.diff(med)/med[:-1]; excess=dret-mret[rdays]
    legs=[lg for _,lgs,_ in runs[0.005] for lg in lgs]
    f=np.array([lg[3] for lg in legs]); actual=np.array([lg[1]-lg[0] for lg in legs],float)
    dd=float(np.median([np.min(q/np.maximum.accumulate(q)-1) for q in eq]))
    print(f"HOLD62 hold={hold} term_c025={np.median(eqs[0.0025][:,-1]):.4f} term_c05={term:.4f} term_c10={np.median(eqs[0.01][:,-1]):.4f} "
          f"p10_c05={np.percentile(eq[:,-1],10):.4f} p90_c05={np.percentile(eq[:,-1],90):.4f} dd_med={dd:.4f} "
          f"legs_med={int(np.median([len(x[1]) for x in runs[0.005]]))} actual_hold_med={np.median(actual):.1f} occ_slots_mean={np.median([x[2] for x in runs[0.005]]):.2f} "
          f"leg_factor_mean={f.mean():.4f} leg_win_rate={(f>1).mean():.4f} "
          f"period_2021_2023={period(2021,2023):.4f} period_2024_2026={period(2024,2026):.4f} "
          f"week_t={tstat(wret):.3f} nweeks={len(wret)} excess_t_vs_ew={tstat(excess):.3f} mean_daily_excess={excess.mean():.5f}")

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
def build548(hold):
    by={}
    for t in range(s,e+1):
        if not sig[t].any(): continue
        ex_tgt=t+hold-1
        if ex_tgt>=T: continue
        ex_all=np.minimum(_next[min(ex_tgt,T-1),jdx],min(ex_tgt+60,T-1))
        ok=(ex_all<T)&np.isfinite(C[ex_all,jdx])&(R[ex_all,jdx]>-0.095)
        lst=[]
        for i in np.where(sig[t])[0]:
            o=O[t,i]
            if not np.isfinite(o) or o<=0 or ISST[t,i]>=0.5 or Cf[t-1,i]<3.0 or o>=1.095*Cf[t-1,i] or not ok[i]: continue
            sh=int(CAP//(o*100))*100
            if sh<=0: continue
            lst.append(dict(en=t,ex=int(ex_all[i]),i=int(i),f=float(sh*o/CAP),r=float(C[ex_all[i],i]/o-1),
                            yr=int(yrs[t]),date=days[t],
                            mkt=float(NAV[int(ex_all[i])]/NAV[t-1]-1)))
        if lst: by[t]=lst
    return by
for hold in HOLDS:
    by=build548(hold); ev=[x for v in by.values() for x in v]
    def basket(seed,cost):
        rng=np.random.default_rng(seed); taken=[]; free=-1; cap=1.0
        for t in sorted(by):
            if t<=free: continue
            tr=by[t][int(rng.integers(len(by[t])))]; taken.append(tr); free=tr['ex']; cap*=1+tr['f']*(tr['r']-cost)
        return cap,taken
    runs={cost:[basket(sd,cost) for sd in range(30)] for cost in (0.0025,0.005,0.01)}
    terms=np.array([x[0] for x in runs[0.005]]); term=float(np.median(terms))
    if hold==5:
        assert abs(term-1.9259)<0.00005, f"548 replica failed {term}"
        print(f"REPLICA_OK 548 hold=5 baseline={term:.4f} note=baseline_hold_is_5d_per_4480_engine_not_20d")
    def period(y0,y1):
        vals=[]
        for _,tr in runs[0.005]:
            ff=[1+x['f']*(x['r']-0.005) for x in tr if y0<=x['yr']<=y1]
            vals.append(float(np.prod(ff)) if ff else 1.0)
        return float(np.median(vals))
    dds=[]
    for _,tr in runs[0.005]:
        eq=np.cumprod([1]+[1+x['f']*(x['r']-0.005) for x in tr]); dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
    wk={}
    for x in ev: wk.setdefault(datetime.date.fromisoformat(x['date']).isocalendar()[:2],[]).append(x['r']-0.005)
    net=np.array([x['r']-0.005 for x in ev]); excess=net-np.array([x['mkt'] for x in ev])
    actual=np.array([x['ex']-x['en']+1 for x in ev],float)
    print(f"HOLD548 hold={hold} events={len(ev)} event_days={len(by)} term_c025={np.median([x[0] for x in runs[0.0025]]):.4f} term_c05={term:.4f} "
          f"term_c10={np.median([x[0] for x in runs[0.01]]):.4f} p10_c05={np.percentile(terms,10):.4f} p90_c05={np.percentile(terms,90):.4f} "
          f"dd_med={float(np.median(dds)):.4f} trades_med={int(np.median([len(x[1]) for x in runs[0.005]]))} actual_hold_med={np.median(actual):.1f} "
          f"ev_mean_net_ret={net.mean():.4f} ev_med_net_ret={np.median(net):.4f} ev_win_rate={(net>0).mean():.4f} "
          f"period_2021_2023={period(2021,2023):.4f} period_2024_2026={period(2024,2026):.4f} "
          f"week_t={tstat([np.mean(v) for v in wk.values()]):.3f} nweeks={len(wk)} excess_t_vs_ew={tstat(excess):.3f} mean_event_excess={excess.mean():.4f}")
print("NOTE terminal median across holds is confounded by turnover/compounding frequency and slot/blocking structure; highest cell is not a parameter change without preregistration+five-line+odd/even split-half")
print("formal_pass=0 (holding-period grid descriptive audit only; frozen paper-only candidates unchanged, no hold selected)")
