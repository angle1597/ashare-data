#!/usr/bin/env python3
"""4483 止损-8/-12/-15%对终值与回撤影响 (62爆发日变体 + 548季报epsTTM负转正x低位冷票).
机制一句: 止损只在单腿亏损有动量延续(跌了还会跌)时才增厚终值/压回撤; 若低位冷票亏损多为
 噪声均值回复, 止损只会把浮亏兑现、错过反弹并多付换手成本. 本项只判定三档预定止损相对
 无止损基线的方向, 不挑最优档改冻结规则, formal_pass=0.
止损口径(预定三档-8/-12/-15%, 不扫阈值): 触发用收盘价判定 -- 62以收盘收益连乘P[t]/P[ent]-1
 (等价复权收盘价相对入场收盘), 548以(C[t]/O[t])*(P[d]/P[t])-1 (收盘相对入场开盘);
 非盘中低价触发. 触发日收盘后才知道, T+1约束下次日才可卖: 卖出日=触发日之后第一个可卖日
 (62: traded且非跌停封死dnS近似; 548: sell=有收盘且R>-9.5%), 跌停封死/停牌顺延, 顺延期间
 价格反弹也照卖(规则已触发). 触发须在原定离场日之前(原定离场日收盘触发与原定卖出同价,不算止损腿).
 62止损离场后槽位同日收盘可再入场(按原候选规则), 548止损离场后顺序不重叠约束随实际离场日
 放宽/收紧(可接基线被阻挡的事件), 故终值差含再部署效应, 非纯截断单腿. 另报62 idle分解诊断
 (止损后槽位空至原定离场日, 非候选规则)与基线腿触发后持有到期vs止损卖出的隔离对比.
基线assert复现4480/4471: 62扣0.5%终值中位2.7307, 548=1.9259, 不符停.
回撤: 62逐种子日MTM权益曲线最大回撤中位; 548逐种子日MTM(持仓期cap*(1-f+f*Cf/O[en]),
 离场日扣成本)最大回撤中位, 另报交易因子连乘回撤(trade_dd, 同4480口径)备查.
两段/逐年: 62日历日对数收益分段exp(逐种子精确,跨种子中位); 548按入场年交易因子连乘中位.
周t: 62中位权益曲线周对数收益t; 548事件净收益(r_stop-0.5%)按ISO周等权均值t(同4480),
 另报548篮子中位日MTM曲线周t备查. 对照差t=30种子配对对数终值差t(种子非独立样本,只描述).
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
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} trials_new=6 (2 candidates x 3 prespecified stops -8/-12/-15pct vs no-stop baseline, no threshold scan, no stop adoption)")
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
def maxdd(eq):
    eq=np.asarray(eq,float); return float(np.min(eq/np.maximum.accumulate(eq)-1))
def week_t_of_curve(eq):
    wk={}
    for k,t in enumerate(range(s,e+1)):
        iso=datetime.date.fromisoformat(days[t]).isocalendar()[:2]; wk[iso]=eq[k]
    vals=np.array([wk[k] for k in wk]); wret=np.diff(np.log(vals))
    return tstat(wret),len(wret)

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
print(f"CAND62 total={sum(len(v) for v in cv.values())} cand_days={len(cv)}")
def run62(seed,cost,stop=None,idle=False):
    """stop: None or negative threshold e.g. -0.08. Returns eq, legs[(en,ex,i,factor,trigger_day_or_-1)]."""
    rng=np.random.default_rng(seed); K=8
    cap=np.full(K,1.0/K); hold_i=np.full(K,-1); ent=np.zeros(K,int); exd=np.zeros(K,int)
    trig=np.full(K,-1)  # trigger day; sell pending from trig+1
    idle_until=np.zeros(K,int)  # diagnostic: slot stays empty until original exd after stop exit
    eq=np.zeros(e-s+1); legs=[]
    for t in range(s,e+1):
        for j in range(K):
            i=hold_i[j]
            if i>=0 and (t>=exd[j] or (trig[j]>=0 and t>trig[j])) and ((traded[t,i] and not dnS[t,i]) or t==e):
                f=float(P[t,i]/P[ent[j],i]-cost); cap[j]*=f
                legs.append((int(ent[j]),t,int(i),f,int(trig[j]))); hold_i[j]=-1
                idle_until[j]=int(exd[j]) if (idle and trig[j]>=0) else t; trig[j]=-1
        if t<e and t in cv:
            free=[j for j in range(K) if hold_i[j]<0 and t>=idle_until[j]]; held=set(h for h in hold_i if h>=0)
            cl=[i for i in cv[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick): hold_i[j]=int(i); ent[j]=t; exd[j]=t+10; trig[j]=-1
        # close-based trigger check after entries; only before scheduled exit day, only traded close
        if stop is not None:
            for j in range(K):
                i=hold_i[j]
                if i>=0 and trig[j]<0 and t>ent[j] and t<exd[j] and traded[t,i] and P[t,i]/P[ent[j],i]-1<=stop:
                    trig[j]=t
        v=cap.copy()
        for j in range(K):
            if hold_i[j]>=0: v[j]=cap[j]*P[t,hold_i[j]]/P[ent[j],hold_i[j]]
        eq[t-s]=v.sum()
    return eq,legs
STOPS=[None,-0.08,-0.12,-0.15]
def slab(stop): return "none" if stop is None else f"stop{int(round(stop*100))}"
runs62={}; eqs62={}
for stop in STOPS:
    for cost in (0.0025,0.005,0.01):
        rr=[run62(sd,cost,stop) for sd in range(30)]
        runs62[(stop,cost)]=rr; eqs62[(stop,cost)]=np.array([x[0] for x in rr])
base62=float(np.median(eqs62[(None,0.005)][:,-1]))
assert abs(base62-2.7307)<0.00005, f"62 replica failed {base62}"
print(f"REPLICA_OK 62 baseline={base62:.4f}")
rdays=np.arange(s+1,e+1)
def seg62(eqs,y0,y1):
    logr=np.diff(np.log(eqs),axis=1)
    tt=np.array([t for t in rdays if y0<=yrs[t]<=y1]); cols=tt-(s+1)
    return float(np.median(np.exp(logr[:,cols].sum(axis=1))))
for stop in STOPS:
    eqs=eqs62[(stop,0.005)]; terms=eqs[:,-1]
    legs_all=[lg for _,lgs in runs62[(stop,0.005)] for lg in lgs]
    trig_legs=[lg for lg in legs_all if lg[4]>=0]
    med=np.median(eqs,axis=0); wt,nw=week_t_of_curve(med)
    dd=float(np.median([maxdd(q) for q in eqs]))
    paired=np.log(terms)-np.log(eqs62[(None,0.005)][:,-1])
    extra=""
    if trig_legs:
        rf=np.array([lg[3] for lg in trig_legs])  # factor incl cost
        defer=np.array([lg[1]-lg[4]-1 for lg in trig_legs])  # extra days beyond next day
        extra=(f" trig_share_pooled={len(trig_legs)/len(legs_all):.4f} trig_legs_pooled30={len(trig_legs)}"
               f" trig_leg_factor_med={np.median(rf):.4f} trig_leg_factor_mean={rf.mean():.4f}"
               f" trig_realized_worse_than_stop_share={float(np.mean(rf-1<stop)):.4f}"
               f" trig_defer_days_med={float(np.median(defer)):.1f} trig_deferred_share={float(np.mean(defer>0)):.4f}"
               f" trig_hold_days_med={float(np.median([lg[1]-lg[0] for lg in trig_legs])):.1f}")
    else:
        extra=" trig_share_pooled=0.0000 trig_legs_pooled30=0"
    print(f"STOP62 {slab(stop)} term_c025={np.median(eqs62[(stop,0.0025)][:,-1]):.4f} term_c05={np.median(terms):.4f} "
          f"term_c10={np.median(eqs62[(stop,0.01)][:,-1]):.4f} p10_c05={np.percentile(terms,10):.4f} p90_c05={np.percentile(terms,90):.4f} "
          f"dd_med={dd:.4f} seg2021_23={seg62(eqs,2021,2023):.4f} seg2024_26={seg62(eqs,2024,2026):.4f} "
          f"week_t={wt:.3f} nweeks={nw} legs_med={int(np.median([len(x[1]) for x in runs62[(stop,0.005)]]))} "
          f"paired_logdiff_vs_none_med={np.median(paired):.4f} paired_t={tstat(paired):.3f} seeds_better_share={float(np.mean(paired>0)):.4f}{extra}")
    print(f"YEAR62 {slab(stop)} "+" ".join(f"{y}={seg62(eqs,y,y):.4f}" for y in range(2021,2027)))

for stop in STOPS[1:]:
    rr=[run62(sd,0.005,stop,idle=True) for sd in range(30)]
    eqs_i=np.array([x[0] for x in rr]); terms_i=eqs_i[:,-1]
    paired_i=np.log(terms_i)-np.log(eqs62[(None,0.005)][:,-1])
    print(f"IDLE62 {slab(stop)} term_c05={np.median(terms_i):.4f} dd_med={float(np.median([maxdd(q) for q in eqs_i])):.4f} "
          f"legs_med={int(np.median([len(x[1]) for x in rr]))} paired_logdiff_vs_none_med={np.median(paired_i):.4f} paired_t={tstat(paired_i):.3f} "
          f"note=diagnostic_decomposition_slot_empty_until_original_exit_not_a_candidate_rule")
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
        tr=dict(en=t,ex=int(ex_all[i]),i=int(i),f=float(sh*o/CAP),r=float(C[ex_all[i],i]/o-1),
                yr=int(yrs[t]),date=days[t])
        # stop variants: trigger close before scheduled exit, sell first sellable day after trigger
        for stop in STOPS[1:]:
            trig_day=-1
            for dd_ in range(t,int(ex_all[i])):
                if traded[dd_,i] and (C[t,i]/o)*(P[dd_,i]/P[t,i])-1<=stop:
                    trig_day=dd_; break
            if trig_day>=0:
                sell_day=int(_next[min(trig_day+1,T-1),i])
                sell_day=min(sell_day,T-1)
                tr[slab(stop)]=(sell_day,float(C[sell_day,i]/o-1) if np.isfinite(C[sell_day,i]) else float(Cf[sell_day,i]/o-1),trig_day)
            else:
                tr[slab(stop)]=(int(ex_all[i]),tr['r'],-1)
        lst.append(tr)
    if lst: by[t]=lst
ev=[x for v in by.values() for x in v]
print(f"EVENTS548 total={len(ev)} days={len(by)} max_exit={days[max(x['ex'] for x in ev)]}")
for stop in STOPS[1:]:
    n_trig=sum(1 for x in ev if x[slab(stop)][2]>=0)
    print(f"EVTRIG548 {slab(stop)} events_triggered={n_trig} share={n_trig/len(ev):.4f}")
def basket548(seed,cost,stop=None):
    rng=np.random.default_rng(seed); taken=[]; free=-1; cap=1.0
    for t in sorted(by):
        if t<=free: continue
        tr=by[t][int(rng.integers(len(by[t])))]
        if stop is None: ex,r,trig_day=tr['ex'],tr['r'],-1
        else: ex,r,trig_day=tr[slab(stop)]
        taken.append(dict(en=t,ex=ex,i=tr['i'],f=tr['f'],r=r,yr=tr['yr'],date=tr['date'],trig=trig_day))
        free=ex; cap*=1+tr['f']*(r-cost)
    return cap,taken
def daily_eq548(taken,cost):
    eq=np.ones(e-s+1); cap=1.0; cursor=s
    for tr in taken:
        en,ex,i,f,r=tr['en'],tr['ex'],tr['i'],tr['f'],tr['r']
        if en>cursor: eq[cursor-s:en-s]=cap
        o=O[en,i]
        for dd_ in range(en,min(ex,e)+1):
            eq[dd_-s]=cap*(1-f+f*Cf[dd_,i]/o)
        cap*=1+f*(r-cost)
        if ex<=e: eq[ex-s]=cap
        cursor=max(cursor,ex+1)
    if cursor<=e: eq[cursor-s:]=cap
    return eq,cap
runs548={}
for stop in STOPS:
    for cost in (0.0025,0.005,0.01):
        runs548[(stop,cost)]=[basket548(sd,cost,stop) for sd in range(30)]
base548=float(np.median([x[0] for x in runs548[(None,0.005)]]))
assert abs(base548-1.9259)<0.00005, f"548 replica failed {base548}"
print(f"REPLICA_OK 548 baseline={base548:.4f}")
def seg548(stop,y0,y1):
    vals=[]
    for _,tr in runs548[(stop,0.005)]:
        f=[1+x['f']*(x['r']-0.005) for x in tr if y0<=x['yr']<=y1]
        vals.append(float(np.prod(f)) if f else 1.0)
    return float(np.median(vals))
for stop in STOPS:
    terms=np.array([x[0] for x in runs548[(stop,0.005)]])
    eqs=[]; dds=[]; tdds=[]
    for _,tr in runs548[(stop,0.005)]:
        eq,cap_end=daily_eq548(tr,0.005); eqs.append(eq); dds.append(maxdd(eq))
        teq=np.cumprod([1]+[1+x['f']*(x['r']-0.005) for x in tr]); tdds.append(maxdd(teq))
    eqs=np.array(eqs); med=np.median(eqs,axis=0); bwt,nw=week_t_of_curve(med)
    # event-week t (all events, net of 0.5%)
    wk={}
    for x in ev:
        r=x['r'] if stop is None else x[slab(stop)][1]
        wk.setdefault(datetime.date.fromisoformat(x['date']).isocalendar()[:2],[]).append(r-0.005)
    ewt=tstat([np.mean(v) for v in wk.values()])
    taken_all=[x for _,tr in runs548[(stop,0.005)] for x in tr]
    trig_legs=[x for x in taken_all if x['trig']>=0]
    paired=np.log(terms)-np.log(np.array([x[0] for x in runs548[(None,0.005)]]))
    extra=""
    if trig_legs:
        rr=np.array([x['r'] for x in trig_legs])
        defer=np.array([x['ex']-x['trig']-1 for x in trig_legs])
        extra=(f" trig_share_pooled={len(trig_legs)/len(taken_all):.4f} trig_legs_pooled30={len(trig_legs)}"
               f" trig_leg_ret_med={np.median(rr):.4f} trig_leg_ret_mean={rr.mean():.4f}"
               f" trig_realized_worse_than_stop_share={float(np.mean(rr<stop)):.4f}"
               f" trig_defer_days_med={float(np.median(defer)):.1f} trig_deferred_share={float(np.mean(defer>0)):.4f}"
               f" trig_hold_days_med={float(np.median([x['ex']-x['en'] for x in trig_legs])):.1f}")
    else:
        extra=" trig_share_pooled=0.0000 trig_legs_pooled30=0"
    print(f"STOP548 {slab(stop)} term_c025={np.median([x[0] for x in runs548[(stop,0.0025)]]):.4f} term_c05={np.median(terms):.4f} "
          f"term_c10={np.median([x[0] for x in runs548[(stop,0.01)]]):.4f} p10_c05={np.percentile(terms,10):.4f} p90_c05={np.percentile(terms,90):.4f} "
          f"dd_med_dailyMTM={float(np.median(dds)):.4f} trade_dd_med={float(np.median(tdds)):.4f} "
          f"seg2021_23={seg548(stop,2021,2023):.4f} seg2024_26={seg548(stop,2024,2026):.4f} "
          f"event_week_t={ewt:.3f} nweeks={len(wk)} basket_week_t={bwt:.3f} basket_nweeks={nw} "
          f"trades_med={int(np.median([len(x[1]) for x in runs548[(stop,0.005)]]))} "
          f"paired_logdiff_vs_none_med={np.median(paired):.4f} paired_t={tstat(paired):.3f} seeds_better_share={float(np.mean(paired>0)):.4f}{extra}")
    print(f"YEAR548 {slab(stop)} "+" ".join(f"{y}={seg548(stop,y,y):.4f}" for y in range(2021,2027)))
# ---------- 隔离诊断: 基线腿触发后若持有到原定离场 vs 次日止损卖出(无再部署) ----------
for stop in STOPS[1:]:
    rows=[]
    for _,lgs in runs62[(None,0.005)]:
        for en,ex,i,f,_ in lgs:
            trig_day=-1
            for dd_ in range(en+1,min(ex,e)):
                if traded[dd_,i] and P[dd_,i]/P[en,i]-1<=stop: trig_day=dd_; break
            if trig_day<0: continue
            sell_day=trig_day+1
            while sell_day<e and not (traded[sell_day,i] and not dnS[sell_day,i]): sell_day+=1
            rows.append((f,float(P[sell_day,i]/P[en,i]-0.005)))
    if rows:
        hold_f=np.array([r[0] for r in rows]); stop_f=np.array([r[1] for r in rows])
        print(f"DIP62 {slab(stop)} baseline_legs_triggered_pooled30={len(rows)} hold_to_sched_factor_med={np.median(hold_f):.4f} "
              f"hold_to_sched_factor_mean={hold_f.mean():.4f} stop_sell_factor_med={np.median(stop_f):.4f} "
              f"hold_beats_stop_share={float(np.mean(hold_f>stop_f)):.4f} hold_recovers_above_1_share={float(np.mean(hold_f>1)):.4f}")
for stop in STOPS[1:]:
    rows=[x for x in ev if x[slab(stop)][2]>=0]
    for x in rows:
        print(f"DIP548 {slab(stop)} date={x['date']} sym={syms[x['i']]} r_none={x['r']:.4f} r_stop={x[slab(stop)][1]:.4f} "
              f"trig_day={days[x[slab(stop)][2]]} sell_day={days[x[slab(stop)][0]]} sched_exit={days[x['ex']]}")
minret=[]
for x in ev:
    t,i=x['en'],x['i']; o=O[t,i]
    vals=[(C[t,i]/o)*(P[dd_,i]/P[t,i])-1 for dd_ in range(t,x['ex']) if traded[dd_,i]]
    if vals: minret.append(min(vals))
minret=np.array(minret)
print(f"MINRET548 events={len(minret)} min_intrahold_close_ret p5={np.percentile(minret,5):.4f} p10={np.percentile(minret,10):.4f} "
      f"med={np.median(minret):.4f} worst={minret.min():.4f} share_le_-8pct={float(np.mean(minret<=-0.08)):.4f}")
print("NOTE stop variants include redeployment (62 slot refill same close / 548 sequential unblocking); terminal diff is not pure single-leg truncation")
print("formal_pass=0 (prespecified stop-loss sensitivity audit only; no stop adopted, frozen paper-only candidates unchanged)")
