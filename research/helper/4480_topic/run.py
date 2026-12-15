#!/usr/bin/env python3
"""4480 市场状态(MA60上/下)分段后各候选表现 (62爆发日变体 + 548季报epsTTM负转正x低位冷票).
机制一句: 若收益只在MA60上方出现且与等权市场同步, 多半是beta暴露而非选股alpha;
 若MA60下方仍有正贡献且超同窗市场, 才说明候选不纯靠顺风. 本项只描述分段, 不把状态做成买入信号.
市场口径(预定, 不扫MA窗口): 面板主板等权净值. 日收益=主板且当日成交股的Rc均值
 (Rc同4471: 前收填充收益, |日收益|>25%置0), NAV连乘, MA60=NAV近60日均值(含当日).
 状态判定point-in-time: 信号/入场用判定日收盘已知状态 -- 62信号t-1用state[t-1](t收盘入场),
 548入场t开盘用state[t-1], 日收益归属用state[t-1]. state=above iff NAV>MA60 else below.
 等权净值非上证/沪深300, 日再平衡无成本不可投资, 小盘倾斜, 只作同宇宙beta参照.
分段口径: 62终值贡献=逐种子日对数收益按state[t-1]求和取exp(精确乘法分解, 跨种子中位),
 另报入场状态腿统计与only-above/only-below反事实终值(跳过另一状态入场, 槽位/RNG改变, 非可加分解);
 548终值贡献=逐种子按入场状态交易因子连乘(精确分解, 空集=1), 另报only-state反事实(顺序不重叠改变, 非可加).
周t: 62=中位权益曲线周对数收益, 按上周末state分类; 548=事件净收益按(ISO周,入场状态)等权均值t.
beta: 62日收益(中位曲线)对市场日收益回归斜率/相关, 分状态; 548事件净收益对同持有窗市场收益斜率/超额.
基线assert复现4471: 62扣0.5%终值中位2.7307, 548=1.9259, 不符停. formal_pass=0, 不选状态作信号.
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
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} trials_new=4 (2 candidates x 2 prespecified MA60 states, descriptive only, no MA-window scan, no state selection)")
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
def beta(y,x):
    y=np.asarray(y,float); x=np.asarray(x,float); ok=np.isfinite(y)&np.isfinite(x); y,x=y[ok],x[ok]
    if len(y)<10 or x.std()==0: return float('nan'),float('nan'),len(y)
    return float(np.cov(y,x,ddof=1)[0,1]/np.var(x,ddof=1)), float(np.corrcoef(y,x)[0,1]), len(y)

# ---------- 市场等权净值 + MA60 状态 ----------
mret=np.zeros(T)
for t in range(1,T):
    ii=main&traded[t]
    mret[t]=float(np.mean(Rc[t,ii])) if ii.sum()>100 else 0.0
NAV=np.cumprod(1+mret)
MA60=np.full(T,np.nan); MA60[59:]=np.convolve(NAV,np.ones(60)/60,mode='valid')
assert np.isfinite(MA60[s-1]), "MA60 not available before window"
above=NAV>MA60   # state at close of day t; used as state[t-1] for day-t decisions/returns
# return days t=s+1..e classified by state[t-1]
rdays=np.arange(s+1,e+1); rstate=above[rdays-1]
print(f"MARKET ew_mainboard_nav MA60_at_window_start={MA60[s-1]:.4f} NAV_start_close={NAV[s]:.4f} NAV_end={NAV[e]:.4f} "
      f"term_window={NAV[e]/NAV[s]:.4f} ret_days={len(rdays)} above_days={int(rstate.sum())} below_days={int((~rstate).sum())} "
      f"above_share={rstate.mean():.4f}")
for lab,mk in (("above",rstate),("below",~rstate)):
    lr=np.log1p(mret[rdays[mk]])
    print(f"MARKET_STATE {lab} days={int(mk.sum())} mean_daily_ret={mret[rdays[mk]].mean():.5f} "
          f"factor_exp_sumlog={np.exp(lr.sum()):.4f} daily_t={tstat(mret[rdays[mk]]):.3f}")
def mkt_period(y0,y1):
    tt=np.array([t for t in rdays if y0<=yrs[t]<=y1]); st=above[tt-1]
    fa=np.exp(np.log1p(mret[tt[st]]).sum()) if st.any() else 1.0
    fb=np.exp(np.log1p(mret[tt[~st]]).sum()) if (~st).any() else 1.0
    return fa,fb,int(st.sum()),int((~st).sum())
for y0,y1 in [(2021,2023),(2024,2026)]+[(y,y) for y in range(2021,2027)]:
    fa,fb,na,nb=mkt_period(y0,y1)
    print(f"MARKET_PERIOD {y0}-{y1} factor={fa*fb:.4f} above_factor={fa:.4f} below_factor={fb:.4f} above_days={na} below_days={nb}")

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
print(f"CAND62 total={sum(len(v) for v in cv.values())} cand_days={len(cv)} "
      f"cand_above={sum(len(v) for t,v in cv.items() if above[t-1])} cand_below={sum(len(v) for t,v in cv.items() if not above[t-1])} "
      f"cand_days_above={sum(1 for t in cv if above[t-1])} cand_days_below={sum(1 for t in cv if not above[t-1])}")
def run62(seed,cost,only=None):
    """only: None/'above'/'below' entry-state filter (counterfactual). Returns eq, legs[(en,ex,i,factor)]."""
    rng=np.random.default_rng(seed); K=8
    cap=np.full(K,1.0/K); hold_i=np.full(K,-1); ent=np.zeros(K,int); exd=np.zeros(K,int)
    eq=np.zeros(e-s+1); legs=[]
    for t in range(s,e+1):
        for j in range(K):
            i=hold_i[j]
            if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e):
                f=float(P[t,i]/P[ent[j],i]-cost); cap[j]*=f; legs.append((int(ent[j]),t,int(i),f)); hold_i[j]=-1
        if t<e and t in cv and (only is None or above[t-1]==(only=='above')):
            free=[j for j in range(K) if hold_i[j]<0]; held=set(h for h in hold_i if h>=0)
            cl=[i for i in cv[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick): hold_i[j]=int(i); ent[j]=t; exd[j]=t+10
        v=cap.copy()
        for j in range(K):
            if hold_i[j]>=0: v[j]=cap[j]*P[t,hold_i[j]]/P[ent[j],hold_i[j]]
        eq[t-s]=v.sum()
    return eq,legs
runs62={}; eqs62={}
for only in (None,'above','below'):
    for cost in (0.0025,0.005,0.01):
        rr=[run62(sd,cost,only) for sd in range(30)]
        runs62[(only,cost)]=rr; eqs62[(only,cost)]=np.array([x[0] for x in rr])
base62=float(np.median(eqs62[(None,0.005)][:,-1]))
assert abs(base62-2.7307)<0.00005, f"62 replica failed {base62}"
print(f"REPLICA_OK 62 baseline={base62:.4f} term_c025={np.median(eqs62[(None,0.0025)][:,-1]):.4f} term_c10={np.median(eqs62[(None,0.01)][:,-1]):.4f}")
for only in ('above','below'):
    print(f"ONLY62 {only} term_c025={np.median(eqs62[(only,0.0025)][:,-1]):.4f} term_c05={np.median(eqs62[(only,0.005)][:,-1]):.4f} "
          f"term_c10={np.median(eqs62[(only,0.01)][:,-1]):.4f} p10_c05={np.percentile(eqs62[(only,0.005)][:,-1],10):.4f} "
          f"p90_c05={np.percentile(eqs62[(only,0.005)][:,-1],90):.4f} legs_med={int(np.median([len(x[1]) for x in runs62[(only,0.005)]]))} "
          f"note=counterfactual_skip_other_state_not_additive")
# calendar-day attribution (exact per seed) + legs by entry state, cost 0.5%
eqs=eqs62[(None,0.005)]
logr=np.diff(np.log(eqs),axis=1)          # (30, e-s), column k = return day t=s+1+k
assert logr.shape[1]==len(rdays)
def attrib62(y0,y1):
    tt=np.array([t for t in rdays if y0<=yrs[t]<=y1]); cols=tt-(s+1); st=above[tt-1]
    fa=float(np.median(np.exp(logr[:,cols[st]].sum(axis=1)))) if st.any() else 1.0
    fb=float(np.median(np.exp(logr[:,cols[~st]].sum(axis=1)))) if (~st).any() else 1.0
    ft=float(np.median(np.exp(logr[:,cols].sum(axis=1))))
    return ft,fa,fb,int(st.sum()),int((~st).sum())
for y0,y1 in [(2021,2026),(2021,2023),(2024,2026)]+[(y,y) for y in range(2021,2027)]:
    ft,fa,fb,na,nb=attrib62(y0,y1)
    print(f"ATTRIB62 {y0}-{y1} factor_med={ft:.4f} above_factor_med={fa:.4f} below_factor_med={fb:.4f} "
          f"above_days={na} below_days={nb} note=calendar_state_exact_per_seed_medians_not_multiplicative")
for lab,want in (("above",True),("below",False)):
    legs=[lg for _,lgs in runs62[(None,0.005)] for lg in lgs if above[lg[0]-1]==want]
    per_seed=[sum(1 for lg in lgs if above[lg[0]-1]==want) for _,lgs in runs62[(None,0.005)]]
    f=np.array([lg[3] for lg in legs])
    print(f"LEGS62 {lab} legs_pooled30seeds={len(legs)} legs_per_seed_med={int(np.median(per_seed))} "
          f"leg_factor_mean={f.mean():.4f} leg_factor_med={np.median(f):.4f} win_rate={(f>1).mean():.4f} "
          f"mean_net_ret={f.mean()-1:.4f}")
# week t + beta, median equity curve
med=np.median(eqs,axis=0)
wk={}; wk_last_t={}
for k,t in enumerate(range(s,e+1)):
    iso=datetime.date.fromisoformat(days[t]).isocalendar()[:2]; wk[iso]=med[k]; wk_last_t[iso]=t
keys=list(wk.keys()); vals=np.array([wk[k] for k in keys])
wret=np.diff(np.log(vals))
wstate=np.array([above[wk_last_t[keys[i]]] for i in range(len(keys)-1)])  # state at prev week last day close, PIT at week start
mvals=np.array([NAV[wk_last_t[k]] for k in keys]); mwret=np.diff(np.log(mvals))
print(f"WEEK62 all week_t={tstat(wret):.3f} nweeks={len(wret)} market_week_t={tstat(mwret):.3f}")
for lab,mk in (("above",wstate),("below",~wstate)):
    print(f"WEEK62 {lab} week_t={tstat(wret[mk]):.3f} nweeks={int(mk.sum())} mean_wk_logret={wret[mk].mean():.5f} "
          f"market_week_t={tstat(mwret[mk]):.3f} market_mean_wk_logret={mwret[mk].mean():.5f}")
dret=np.diff(med)/med[:-1]
for lab,mk in (("all",np.ones(len(rdays),bool)),("above",rstate),("below",~rstate)):
    b,corr,n=beta(dret[mk],mret[rdays[mk]])
    print(f"BETA62 {lab} beta_vs_ew={b:.3f} corr={corr:.3f} n_days={n} strat_mean_daily={dret[mk].mean():.5f} mkt_mean_daily={mret[rdays[mk]].mean():.5f}")
for lab,mk in (("all",np.ones(len(rdays),bool)),("above",rstate),("below",~rstate)):
    ex=dret[mk]-mret[rdays[mk]]
    print(f"EXCESS62 {lab} mean_daily_excess={ex.mean():.5f} excess_t={tstat(ex):.3f} n_days={int(mk.sum())} note=median_curve_daily_vs_ew")
dd62=float(np.median([np.min(q/np.maximum.accumulate(q)-1) for q in eqs]))
print(f"BASE62 term_c05={base62:.4f} p10={np.percentile(eqs[:,-1],10):.4f} p90={np.percentile(eqs[:,-1],90):.4f} dd_med={dd62:.4f}")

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
        lst.append(dict(en=t,ex=int(ex_all[i]),i=int(i),f=float(sh*o/CAP),r=float(C[ex_all[i],i]/o-1),
                        yr=int(yrs[t]),date=days[t],above=bool(above[t-1]),
                        mkt=float(NAV[int(ex_all[i])]/NAV[t-1]-1)))
    if lst: by[t]=lst
ev=[x for v in by.values() for x in v]
print(f"EVENTS548 total={len(ev)} days={len(by)} events_above={sum(x['above'] for x in ev)} events_below={sum(not x['above'] for x in ev)} "
      f"days_above={sum(1 for t in by if above[t-1])} days_below={sum(1 for t in by if not above[t-1])}")
def basket548(seed,cost,only=None):
    rng=np.random.default_rng(seed); taken=[]; free=-1; cap=1.0
    for t in sorted(by):
        if t<=free: continue
        if only is not None and above[t-1]!=(only=='above'): continue
        tr=by[t][int(rng.integers(len(by[t])))]; taken.append(tr); free=tr['ex']; cap*=1+tr['f']*(tr['r']-cost)
    return cap,taken
runs548={}
for only in (None,'above','below'):
    for cost in (0.0025,0.005,0.01):
        runs548[(only,cost)]=[basket548(sd,cost,only) for sd in range(30)]
base548=float(np.median([x[0] for x in runs548[(None,0.005)]]))
assert abs(base548-1.9259)<0.00005, f"548 replica failed {base548}"
print(f"REPLICA_OK 548 baseline={base548:.4f} term_c025={np.median([x[0] for x in runs548[(None,0.0025)]]):.4f} "
      f"term_c10={np.median([x[0] for x in runs548[(None,0.01)]]):.4f}")
for only in ('above','below'):
    tt=np.array([x[0] for x in runs548[(only,0.005)]])
    print(f"ONLY548 {only} term_c025={np.median([x[0] for x in runs548[(only,0.0025)]]):.4f} term_c05={np.median(tt):.4f} "
          f"term_c10={np.median([x[0] for x in runs548[(only,0.01)]]):.4f} p10_c05={np.percentile(tt,10):.4f} p90_c05={np.percentile(tt,90):.4f} "
          f"trades_med={int(np.median([len(x[1]) for x in runs548[(only,0.005)]]))} note=counterfactual_skip_other_state_not_additive")
# entry-state exact decomposition, cost 0.5%, by period/year (empty=1)
def prod_state(y0,y1,want):
    vals=[]
    for _,tr in runs548[(None,0.005)]:
        f=[1+x['f']*(x['r']-0.005) for x in tr if y0<=x['yr']<=y1 and x['above']==want]
        vals.append(float(np.prod(f)) if f else 1.0)
    return float(np.median(vals))
def prod_all(y0,y1):
    vals=[float(np.prod([1+x['f']*(x['r']-0.005) for x in tr if y0<=x['yr']<=y1])) if any(y0<=x['yr']<=y1 for x in tr) else 1.0
          for _,tr in runs548[(None,0.005)]]
    return float(np.median(vals))
for y0,y1 in [(2021,2026),(2021,2023),(2024,2026)]+[(y,y) for y in range(2021,2027)]:
    na=sum(1 for x in ev if y0<=x['yr']<=y1 and x['above']); nb=sum(1 for x in ev if y0<=x['yr']<=y1 and not x['above'])
    print(f"ATTRIB548 {y0}-{y1} factor_med={prod_all(y0,y1):.4f} above_factor_med={prod_state(y0,y1,True):.4f} "
          f"below_factor_med={prod_state(y0,y1,False):.4f} events_above={na} events_below={nb} "
          f"note=entry_state_exact_per_seed_empty1_medians_not_multiplicative")
for lab,want in (("above",True),("below",False)):
    sub=[x for x in ev if x['above']==want]
    per_seed=[sum(1 for x in tr if x['above']==want) for _,tr in runs548[(None,0.005)]]
    net=np.array([x['r']-0.005 for x in sub]); mkt=np.array([x['mkt'] for x in sub])
    b,corr,n=beta(net,mkt)
    print(f"EV548 {lab} events={len(sub)} trades_per_seed_med={int(np.median(per_seed))} mean_net_ret={net.mean():.4f} "
          f"med_net_ret={np.median(net):.4f} win_rate={(net>0).mean():.4f} mean_mkt_same_window={mkt.mean():.4f} "
          f"mean_excess={float(np.mean(net-mkt)):.4f} beta_vs_ew_window={b:.3f} corr={corr:.3f}")
wk={}
for x in ev: wk.setdefault(datetime.date.fromisoformat(x['date']).isocalendar()[:2],[]).append(x['r']-0.005)
print(f"WEEK548 all week_t={tstat([np.mean(v) for v in wk.values()]):.3f} nweeks={len(wk)}")
for lab,want in (("above",True),("below",False)):
    wk2={}
    for x in ev:
        if x['above']==want: wk2.setdefault(datetime.date.fromisoformat(x['date']).isocalendar()[:2],[]).append(x['r']-0.005)
    print(f"WEEK548 {lab} week_t={tstat([np.mean(v) for v in wk2.values()]):.3f} nweek_state_groups={len(wk2)} "
          f"mean_wk_net={np.mean([np.mean(v) for v in wk2.values()]):.4f}")
for lab,want in (("all",None),("above",True),("below",False)):
    sub=[x for x in ev if want is None or x['above']==want]
    ex=np.array([x['r']-0.005-x['mkt'] for x in sub])
    print(f"EXCESS548 {lab} mean_event_excess={ex.mean():.4f} excess_t={tstat(ex):.3f} n_events={len(sub)} note=event_net_minus_ew_same_window_unclustered")
terms548=np.array([x[0] for x in runs548[(None,0.005)]])
dds=[]
for _,tr in runs548[(None,0.005)]:
    eq=np.cumprod([1]+[1+x['f']*(x['r']-0.005) for x in tr]); dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
print(f"BASE548 term_c05={base548:.4f} p10={np.percentile(terms548,10):.4f} p90={np.percentile(terms548,90):.4f} dd_med={float(np.median(dds)):.4f} trades_med={int(np.median([len(x[1]) for x in runs548[(None,0.005)]]))}")
print("NOTE MA60 state is descriptive segmentation only; picking the better state ex post would be a new untested timing rule (whipsaw/cash drag/turnover unpriced), not a buy signal")
print("formal_pass=0 (market-state MA60 segmentation descriptive audit only; frozen paper-only candidates unchanged, no state filter adopted)")
