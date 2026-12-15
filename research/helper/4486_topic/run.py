#!/usr/bin/env python3
"""4486 T+1开盘/收盘成交假设差异 (62爆发日变体 + 548季报epsTTM负转正x低位冷票).
机制一句: 若收益主要来自信号后首个可成交时点到基线成交价之间的跳空/日内段, 换开盘/延迟一天成交
 终值应明显塌陷; 若各成交价假设下终值大体保留, 收益在持有期主体段、不是成交价假设造的.
 本项只判定不挑最优改冻结规则, formal_pass=0.
记号: 62信号日u=t-1收盘已知(mask[u]), 基线t收盘入场. 548 pubDate后首交易日=t, 基线t开盘入场
 (pubDate无盘中时刻: 若披露在pub日盘后, t开盘可执行; 若披露时刻晚于t开盘则基线不可执行, 未核实).
预定格(每候选基线+5变体, 不扫):
 62: base tC->(t+10)C | early_open tO->(t+10)C(同离场日,多t日内段) |
     delay_open (t+1)O->(t+11)C | delay_close (t+1)C->(t+11)C (延迟格离场同步+1, 持有10夜不变,
     槽位在t预留、t+1才成交, 延迟期间槽闲置) |
     exit_open tC->(t+10)O(少离场日日内段) | open_open tO->(t+10)O(开盘到开盘10日)
 548: base tO->(t+4)C(持5日含入场日) | t_close tC->(t+4)C(同离场日,少入场日日内段) |
     delay_open (t+1)O->(t+5)C | delay_close (t+1)C->(t+5)C (离场同步+1, 持5日不变) |
     exit_open tO->(t+4)O | open_open5 tO->(t+5)O(开盘到开盘5夜)
成交限制: 同日格入场封死(收盘封涨停luS/开盘O>=1.095*昨收)从候选池剔除可替补(成交时点已知);
 延迟格t选定后t+1封死/不可成交=该笔失败不替补(替补需预知次日封板, 属前视), 槽释放并计数.
 离场收盘跌停封死顺延(62 dnS/548收盘R<=-9.5%); 离场开盘跌停封死(O<=0.905*昨收)顺延至下一可卖开盘.
 开盘价异常|O/C-1|>25%视为不可成交(入场剔除/失败, 离场顺延), 计数打印. 同信号/候选集只换成交价与日期.
统一标准: 主板/含退市/PIT isST剔除/T+1/成本0.25,0.5,1%(主报0.5%), 8槽(62)/顺序单票整手(548)结构不变.
指标/格: 终值中位/p10/p90(三档), 回撤中位, 两段, 逐年因子中位, 周t(中位净值曲线周对数收益含空仓周),
 配对种子log终值差t(vs基线, 30种子), 腿数中位, 入场失败中位(延迟格).
基线assert复现: 62=2.7307, 548=1.9259, 不符停. formal_pass=0.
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
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} trials_new=10 (2 candidates x 5 prespecified exec-price cells, baseline=control, no optimum picking)")
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
nhist=np.cumsum(traded,0); P=np.cumprod(1+Rc,axis=0)
# open adjusted factor: Po = P * O/Cf (same-day open/close ratio on close-return chain)
open_ok=traded&np.isfinite(O)&(O>0)&(Cf>0)&(np.abs(O/np.where(Cf>0,Cf,np.nan)-1)<=0.25)
Po=np.where(open_ok,P*np.where(Cf>0,O/np.where(Cf>0,Cf,1.0),1.0),P)
prevCf=np.vstack([Cf[:1],Cf[:-1]])
openLU=open_ok&(O>=1.095*prevCf)          # open sealed limit-up approx: cannot buy
openLD=open_ok&(O<=0.905*prevCf)          # open sealed limit-down approx: cannot sell
print(f"OPEN_DIAG traded={int(traded.sum())} open_bad_ratio_gt25={int((traded&~open_ok).sum())} openLU_cells={int(openLU.sum())} openLD_cells={int(openLD.sum())}")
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
yr_end={yr:max(i for i,x in enumerate(days) if x<=f'{yr}-12-31') for yr in range(2021,2026)}
yr_end[2026]=e
def metrics(eqs, legs_list, fail_list):
    med=np.median(eqs,axis=0)
    wk={}
    for k,t in enumerate(range(s,e+1)):
        wk[datetime.date.fromisoformat(days[t]).isocalendar()[:2]]=med[k]
    vals=np.array(list(wk.values())); wret=np.diff(np.log(vals))
    dd=float(np.median([np.min(q/np.maximum.accumulate(q)-1) for q in eqs]))
    seg1=float(np.median(eqs[:,t23-s])); seg2=float(np.median(eqs[:,-1]/eqs[:,t23-s]))
    yrf={}; prev=np.ones(eqs.shape[0])
    for yr in range(2021,2027):
        cur=eqs[:,yr_end[yr]-s]; yrf[yr]=float(np.median(cur/prev)); prev=cur
    return dict(term=float(np.median(eqs[:,-1])),p10=float(np.percentile(eqs[:,-1],10)),
                p90=float(np.percentile(eqs[:,-1],90)),dd=dd,seg1=seg1,seg2=seg2,yrf=yrf,
                week_t=tstat(wret),nweeks=len(wret),
                legs=float(np.median(legs_list)),fails=float(np.median(fail_list)))
def report(tag,name,bycost,base_terms=None):
    m=bycost[0.005]
    pdiff=""
    if base_terms is not None:
        pdiff=f" paired_logdiff_t_vs_base={tstat(np.log(m['terms']/base_terms)):.3f} paired_med_ratio={np.median(m['terms']/base_terms):.4f}"
    yrf=" ".join(f"y{yr}={m['yrf'][yr]:.4f}" for yr in range(2021,2027))
    print(f"CELL{tag} {name} term_c025={bycost[0.0025]['term']:.4f} term_c05={m['term']:.4f} "
          f"term_c10={bycost[0.01]['term']:.4f} p10={m['p10']:.4f} p90={m['p90']:.4f} dd_med={m['dd']:.4f} "
          f"seg1_2021_23={m['seg1']:.4f} seg2_2024_26={m['seg2']:.4f} week_t={m['week_t']:.3f} nweeks={m['nweeks']} "
          f"legs_med={m['legs']:.0f} entry_fail_med={m['fails']:.0f}{pdiff} {yrf}")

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
# spec: (name, entry_delta, entry_price, exit_delta_from_t, exit_price)
SPEC62=[("base_tC_t10C",0,'C',10,'C'),("early_open_tO_t10C",0,'O',10,'C'),
        ("delay_open_t1O_t11C",1,'O',11,'C'),("delay_close_t1C_t11C",1,'C',11,'C'),
        ("exit_open_tC_t10O",0,'C',10,'O'),("open_open_tO_t10O",0,'O',10,'O')]
def run62(seed,cost,spec):
    _,delta,ep,xdelta,xp=spec; K=8; w0=0.125
    rng=np.random.default_rng(seed)
    cap=np.full(K,w0); state=np.zeros(K,int)  # 0 free 1 pending 2 holding
    hold_i=np.full(K,-1); ent_day=np.zeros(K,int); ent_f=np.ones(K); exd=np.zeros(K,int)
    eq=np.zeros(e-s+1); legs=0; fails=0
    for t in range(s,e+1):
        # exits first (original order: exit then same-day entry)
        for j in range(K):
            if state[j]!=2 or t<exd[j]: continue
            i=hold_i[j]
            if xp=='C':
                if (traded[t,i] and not dnS[t,i]) or t==e:
                    cap[j]*=float(P[t,i]/ent_f[j]-cost); legs+=1; state[j]=0; hold_i[j]=-1
            else:
                if (open_ok[t,i] and not openLD[t,i]):
                    cap[j]*=float(Po[t,i]/ent_f[j]-cost); legs+=1; state[j]=0; hold_i[j]=-1
                elif t==e:
                    cap[j]*=float(P[t,i]/ent_f[j]-cost); legs+=1; state[j]=0; hold_i[j]=-1
        # pending delayed entries execute today; sealed/untradable = fail, no substitute
        for j in range(K):
            if state[j]!=1 or ent_day[j]!=t: continue
            i=hold_i[j]
            ok=(traded[t,i] and ISST[t,i]<0.5 and Cf[t-1,i]>=3.0 and
                (not luS[t,i] if ep=='C' else (open_ok[t,i] and not openLU[t,i])))
            if ok:
                state[j]=2; ent_f[j]=P[t,i] if ep=='C' else Po[t,i]
            else:
                state[j]=0; hold_i[j]=-1; fails+=1
        # new decisions on signal t-1 candidates
        if t<e and t in cv:
            free=[j for j in range(K) if state[j]==0]
            held=set(h for h in hold_i if h>=0)
            cl=[i for i in cv[t] if i not in held]
            if delta==0:  # exec price known today: sealed excluded, substitute allowed
                if ep=='C': cl=[i for i in cl if not luS[t,i]]
                else: cl=[i for i in cl if open_ok[t,i] and not openLU[t,i]]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick):
                    hold_i[j]=int(i); exd[j]=t+xdelta
                    if delta==0:
                        state[j]=2; ent_day[j]=t; ent_f[j]=P[t,i] if ep=='C' else Po[t,i]
                    else:
                        state[j]=1; ent_day[j]=t+1
        v=cap.copy()
        for j in range(K):
            if state[j]==2: v[j]=cap[j]*P[t,hold_i[j]]/ent_f[j]
        eq[t-s]=v.sum()
    return eq,legs,fails
res62={}
for spec in SPEC62:
    bycost={}
    for cost in (0.0025,0.005,0.01):
        rr=[run62(sd,cost,spec) for sd in range(30)]
        eqs=np.array([x[0] for x in rr])
        mm=metrics(eqs,[x[1] for x in rr],[x[2] for x in rr]); mm['terms']=eqs[:,-1]
        bycost[cost]=mm
    res62[spec[0]]=bycost
    report("62",spec[0],bycost,None if spec[0].startswith("base") else res62["base_tC_t10C"][0.005]['terms'])
base62=res62["base_tC_t10C"][0.005]['term']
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
def next_arr(okmat):
    _next=np.full((T,N),T-1,dtype=np.int32); _nxt=np.full(N,T-1,dtype=np.int32)
    for _t in range(T-1,-1,-1):
        _nxt=np.where(okmat[_t],_t,_nxt); _next[_t]=_nxt
    return _next
_next=next_arr(sell)
_nextO=next_arr(open_ok&~openLD)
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
print(f"EVENTS548 total={len(ev)} days={len(by)} events_per_day_max={max(len(v) for v in by.values())}")
def lot_f(price):
    sh=int(CAP//(price*100))*100
    return float(sh*price/CAP) if sh>0 else 0.0
def exit_close(tgt,i):
    ex=int(min(_next[min(tgt,T-1),i],min(tgt+60,T-1)))
    return ex if (ex<T and np.isfinite(C[ex,i]) and R[ex,i]>-0.095) else None
def exit_open(tgt,i):
    ex=int(min(_nextO[min(tgt,T-1),i],min(tgt+60,T-1)))
    return ex if (ex<T and open_ok[ex,i] and not openLD[ex,i]) else None
# variant trade builder: returns dict(en,ex,i,entry_raw,f,r) or ('FAIL',free_day) or None(drop pre-draw)
def build548(spec,tr):
    name=spec; t=tr['en']; i=tr['i']
    if name=="base_tO_t4C":
        return dict(en=t,ex=tr['ex'],i=i,entry_raw=tr['o'],f=tr['f'],r=tr['r'])
    if name=="t_close_tC_t4C":  # sealed close known at exec: pre-draw drop (substitute)
        if luS[t,i] or not traded[t,i]: return None
        p=float(Cf[t,i]); f=lot_f(p)
        if f<=0: return None
        return dict(en=t,ex=tr['ex'],i=i,entry_raw=p,f=f,r=float(C[tr['ex'],i]/p-1))
    if name in ("delay_open_t1O_t5C","delay_close_t1C_t5C"):
        en=t+1
        if en>=T: return ('FAIL',en)
        if name.endswith("t1O_t5C"):
            if not (open_ok[en,i] and not openLU[en,i] and ISST[en,i]<0.5 and Cf[en-1,i]>=3.0):
                return ('FAIL',en)
            p=float(O[en,i])
        else:
            if not (traded[en,i] and not luS[en,i] and ISST[en,i]<0.5 and Cf[en-1,i]>=3.0):
                return ('FAIL',en)
            p=float(Cf[en,i])
        f=lot_f(p); ex=exit_close(t+5,i)
        if f<=0 or ex is None: return ('FAIL',en)
        return dict(en=en,ex=ex,i=i,entry_raw=p,f=f,r=float(C[ex,i]/p-1))
    if name in ("exit_open_tO_t4O","open_open5_tO_t5O"):
        tgt=t+4 if name.startswith("exit_open") else t+5
        ex=exit_open(tgt,i)
        if ex is None: return ('FAIL',t)
        return dict(en=t,ex=ex,i=i,entry_raw=tr['o'],f=tr['f'],r=float(O[ex,i]/tr['o']-1))
    raise ValueError(name)
SPEC548=["base_tO_t4C","t_close_tC_t4C","delay_open_t1O_t5C","delay_close_t1C_t5C",
         "exit_open_tO_t4O","open_open5_tO_t5O"]
# prebuild variant lists per signal day (FAIL entries kept for delay cells: drawn then fail)
by_var={}
for name in SPEC548:
    bb={}
    for t,lst in by.items():
        out=[]
        for tr in lst:
            b=build548(name,tr)
            if b is not None: out.append(b)
        if out: bb[t]=out
    by_var[name]=bb
    nfail=sum(1 for v in bb.values() for b in v if isinstance(b,tuple))
    print(f"VAR548 {name} listed={sum(len(v) for v in bb.values())} days={len(bb)} fail_flagged={nfail}")
def run548(seed,cost,name):
    rng=np.random.default_rng(seed); taken=[]; free=-1; fails=0
    bb=by_var[name]
    for t in sorted(bb):
        if t<=free: continue
        b=bb[t][int(rng.integers(len(bb[t])))]
        if isinstance(b,tuple):
            fails+=1; free=b[1]; continue
        taken.append(b); free=b['ex']
    eq=np.ones(e-s+1); nav=1.0; prev_k=0
    for tr in taken:
        en_k=max(tr['en']-s,0); ex_k=tr['ex']-s
        if en_k>prev_k: eq[prev_k:en_k]=nav
        hi=min(ex_k,e-s+1)
        if hi>en_k:
            tt=np.arange(tr['en'],tr['en']+(hi-en_k))
            eq[en_k:hi]=nav*(1+tr['f']*(Cf[tt,tr['i']]/tr['entry_raw']-1))
        nav_after=nav*(1+tr['f']*(tr['r']-cost))
        if ex_k<=e-s:
            eq[ex_k]=nav_after; prev_k=ex_k+1; nav=nav_after
        else:
            prev_k=e-s+1; nav=nav_after
    if prev_k<e-s+1: eq[prev_k:]=nav
    return eq,len(taken),fails
res548={}
for name in SPEC548:
    bycost={}
    for cost in (0.0025,0.005,0.01):
        rr=[run548(sd,cost,name) for sd in range(30)]
        eqs=np.array([x[0] for x in rr])
        mm=metrics(eqs,[x[1] for x in rr],[x[2] for x in rr]); mm['terms']=eqs[:,-1]
        bycost[cost]=mm
    res548[name]=bycost
    report("548",name,bycost,None if name.startswith("base") else res548["base_tO_t4C"][0.005]['terms'])
base548=res548["base_tO_t4C"][0.005]['term']
assert abs(base548-1.9259)<0.00005, f"548 replica failed {base548}"
print(f"REPLICA_OK 548 baseline={base548:.4f}")
print("NOTE 62 delay cells reserve slot at t and execute t+1 (slot idle 1d, sealed at t+1 = fail no substitute); same-day cells exclude sealed at exec and substitute; exit_open frees slot same day for close entry")
print("NOTE 548 delay cells draw then fail if sealed at t+1 (no substitute, next signal after entry day); t_close drops sealed-close pre-draw (substitute); open-exit slot free only after exit day (next signal > ex)")
print("NOTE pubDate has no intraday time: 548 base t-open assumes disclosure known before t open; 62 signal u=t-1 close known, t open/close both executable, delay cells are pure delay cost")
print("formal_pass=0 (exec-price assumption audit only; frozen paper-only candidates unchanged, no optimum cell adopted)")
