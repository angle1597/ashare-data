#!/usr/bin/env python3
"""4494 候选滚动12月超额稳定性 (62爆发日变体 + 548季报epsTTM负转正x低位冷票 vs PIT主板等权基准).
机制一句: 若候选超额只靠少数窗口/单一年份, 滚动12月超额应大面积为负、最差窗深负;
 若多数12月窗跑赢等权基准, 超额在时间上较均匀——但重叠窗不独立、样本内规则, 不作显著性宣称.
 本项只判定不改冻结规则, formal_pass=0.
口径: 滚动12月=252个交易日窗(非自然月), 窗口因子=NAV[k]/NAV[k-252](NAV0=[1]+日净值),
 区间2021-01-04..2026-11-30共1431日 -> 窗1180个(首窗2021-01-04..2022-01-14附近, 以输出为准).
候选: 复用4486基线引擎(62 t收盘->t+10收盘八槽; 548 pubDate后首日t开盘->t+4收盘顺序单票整手),
 30种子日净值; 超额逐种子逐窗算(候选窗因子/基准窗因子), 再逐窗取30种子中位得窗中位超额序列,
 分布/负占比/最差窗基于该序列(中位序列非单条可交易路径, 另报逐种子负窗占比中位).
基准: 4473/472 PIT主板等权 elig[t]=main&valid[t-1]&非ST[t-1]&Cf[t-1]>=3&valid[t],
 valid=收盘有限&|R|<=25%, 逐日等权再平衡; 成本=月度单向换手法(4473同法), 主报同档成本对同档成本,
 另报毛基准对照(对候选有利口径反向: 毛基准更高、超额更低). 基准assert复现毛1.3380/0.5%成本1.2434.
统一标准: 主板/含退市/PIT isST剔除/T+1/涨跌停成交限制(候选引擎内)/成本0.25,0.5,1%(主报0.5%),
 周t=中位净值曲线周对数收益t(含空仓周, 描述性), 两段2021-23/2024-26, 对照组=等权基准本身.
基线assert复现: 62=2.7307, 548=1.9259(扣0.5%), 不符停. formal_pass=0.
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
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} trials_new=0 (descriptive rolling excess, no new rule search)")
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
L_=e-s+1
print(f"WINDOW {days[s]}..{days[e]} days={L_} seg_split={days[t23]} universe=mainboard PIT_isST incl_delisted_in_panel roll=252td")
def tstat(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>2 and x.std(ddof=1)>0 else float('nan')
yr_end={yr:max(i for i,x in enumerate(days) if x<=f'{yr}-12-31') for yr in range(2021,2026)}
yr_end[2026]=e
def metrics(eqs):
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
                week_t=tstat(wret),nweeks=len(wret))

# ---------- PIT equal-weight benchmark (4473 canonical) ----------
valid=np.isfinite(C)&(np.abs(R)<=0.25)
elig_b=np.zeros_like(valid); elig_b[1:]=(main[None,:]&valid[:-1]&(ISST[:-1]<0.5)&(Cf[:-1]>=3)&valid[1:])
cnt_b=elig_b.sum(1)
r_b=np.where(cnt_b>0,np.where(elig_b,R,0).sum(1)/np.maximum(cnt_b,1),0.0)
print(f"BENCH_FUNNEL elig_stockdays={int(elig_b[s:e+1].sum())} per_day_mean={cnt_b[s:e+1].mean():.1f} min={int(cnt_b[s:e+1].min())} max={int(cnt_b[s:e+1].max())}")
months={}
for t in range(s,e):
    idx=np.where(elig_b[t])[0]; nxt=np.where(elig_b[t+1])[0]
    w=np.zeros(N); w[idx]=(1/len(idx))*(1+R[t,idx])/(1+r_b[t]); tgt=np.zeros(N); tgt[nxt]=1/len(nxt)
    months[days[t][:7]]=months.get(days[t][:7],0.0)+0.5*np.abs(w-tgt).sum()
print(f"BENCH_TURNOVER total_oneway={sum(months.values()):.4f} months={len(months)} method=monthly_oneway_4473")
def bench_nav(rate):
    nav=np.zeros(L_); eq=1.0
    for k,t in enumerate(range(s,e+1)):
        eq*=(1+r_b[t])
        if t==e or days[t+1][:7]!=days[t][:7]: eq*=(1-rate*months.get(days[t][:7],0.0))
        nav[k]=eq
    return nav
bench={0.0:bench_nav(0.0),0.0025:bench_nav(0.0025),0.005:bench_nav(0.005),0.01:bench_nav(0.01)}
for rate in (0.0,0.0025,0.005,0.01):
    b=bench[rate]
    print(f"BENCH rate={rate:.4f} term={b[-1]:.4f} dd={np.min(b/np.maximum.accumulate(b)-1):.4f} "
          f"seg1={b[t23-s]:.4f} seg2={b[-1]/b[t23-s]:.4f}")
assert abs(bench[0.0][-1]-1.3380)<0.00005, f"bench gross replica failed {bench[0.0][-1]}"
assert abs(bench[0.005][-1]-1.2434)<0.00005, f"bench cost replica failed {bench[0.005][-1]}"
print(f"REPLICA_OK bench gross={bench[0.0][-1]:.4f} cost05={bench[0.005][-1]:.4f}")

# ---------- 62 baseline (4486 engine, base cell only) ----------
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
def run62(seed,cost):
    K=8; rng=np.random.default_rng(seed)
    cap=np.full(K,0.125); hold_i=np.full(K,-1); ent_f=np.ones(K); exd=np.zeros(K,int)
    eq=np.zeros(L_); legs=0
    for t in range(s,e+1):
        for j in range(K):
            if hold_i[j]>=0 and t>=exd[j] and ((traded[t,hold_i[j]] and not dnS[t,hold_i[j]]) or t==e):
                cap[j]*=float(P[t,hold_i[j]]/ent_f[j]-cost); legs+=1; hold_i[j]=-1
        if t<e and t in cv:
            free=[j for j in range(K) if hold_i[j]<0]
            held=set(h for h in hold_i if h>=0)
            cl=[i for i in cv[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick):
                    hold_i[j]=int(i); exd[j]=t+10; ent_f[j]=P[t,i]
        v=cap.copy()
        for j in range(K):
            if hold_i[j]>=0: v[j]=cap[j]*P[t,hold_i[j]]/ent_f[j]
        eq[t-s]=v.sum()
    return eq,legs

# ---------- 548 baseline (4486 engine, base cell only) ----------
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
                        r=float(C[ex_all[i],i]/o-1)))
    if lst: by[t]=lst
print(f"EVENTS548 total={sum(len(v) for v in by.values())} days={len(by)}")
def run548(seed,cost):
    rng=np.random.default_rng(seed); taken=[]; free=-1
    for t in sorted(by):
        if t<=free: continue
        tr=by[t][int(rng.integers(len(by[t])))]
        taken.append(tr); free=tr['ex']
    eq=np.ones(L_); nav=1.0; prev_k=0
    for tr in taken:
        en_k=max(tr['en']-s,0); ex_k=tr['ex']-s
        if en_k>prev_k: eq[prev_k:en_k]=nav
        hi=min(ex_k,L_)
        if hi>en_k:
            tt=np.arange(tr['en'],tr['en']+(hi-en_k))
            eq[en_k:hi]=nav*(1+tr['f']*(Cf[tt,tr['i']]/tr['o']-1))
        nav_after=nav*(1+tr['f']*(tr['r']-cost))
        if ex_k<L_:
            eq[ex_k]=nav_after; prev_k=ex_k+1; nav=nav_after
        else:
            prev_k=L_; nav=nav_after
    if prev_k<L_: eq[prev_k:]=nav
    return eq,len(taken)

# ---------- rolling 252td excess ----------
WIN=252
def roll_factor(nav):
    nav0=np.concatenate([[1.0],nav])
    return nav0[WIN:]/nav0[:-WIN]   # len L_-WIN+1, window k ends day s+WIN-1+k
bench_roll={rate:roll_factor(b) for rate,b in bench.items()}
nw=len(bench_roll[0.0])
win_start=[days[s+k] for k in range(nw)]; win_end=[days[s+WIN-1+k] for k in range(nw)]
end_yr=np.array([int(x[:4]) for x in win_end])
print(f"ROLLWIN n={nw} first={win_start[0]}..{win_end[0]} last={win_start[-1]}..{win_end[-1]}")
for rate in (0.0,0.005):
    br=bench_roll[rate]
    print(f"BENCHROLL rate={rate:.4f} p10={np.percentile(br,10):.4f} med={np.median(br):.4f} p90={np.percentile(br,90):.4f} frac_lt1={(br<1).mean():.4f}")
def excess_report(tag,eqs,cost,bench_rate,label):
    cr=np.array([roll_factor(q) for q in eqs])          # seeds x windows
    exc=cr/bench_roll[bench_rate][None,:]
    med=np.median(exc,axis=0)                            # per-window seed-median excess
    neg=float((med<1).mean()); neg_seed=float(np.median((exc<1).mean(axis=1)))
    wi=int(np.argmin(med)); bi=int(np.argmax(med))
    print(f"EXCESS{tag} {label} cost={cost:.4f} bench_rate={bench_rate:.4f} nwin={nw} "
          f"p10={np.percentile(med,10):.4f} med={np.median(med):.4f} p90={np.percentile(med,90):.4f} "
          f"neg_frac={neg:.4f} neg_frac_seedmed={neg_seed:.4f} "
          f"worst={med[wi]:.4f} worst_win={win_start[wi]}..{win_end[wi]} "
          f"best={med[bi]:.4f} best_win={win_start[bi]}..{win_end[bi]} "
          f"cand_roll_med={np.median(np.median(cr,axis=0)):.4f} bench_roll_med={np.median(bench_roll[bench_rate]):.4f}")
    if label=="matched":
        for yr in range(2022,2027):
            sel=end_yr==yr
            if sel.sum():
                print(f"EXCESS{tag}_ENDYR y{yr} nwin={int(sel.sum())} med={np.median(med[sel]):.4f} "
                      f"p10={np.percentile(med[sel],10):.4f} neg_frac={(med[sel]<1).mean():.4f}")
    return med
def cand_report(tag,runner,expect):
    for cost in (0.0025,0.005,0.01):
        rr=[runner(sd,cost) for sd in range(30)]
        eqs=np.array([x[0] for x in rr]); mm=metrics(eqs)
        yrf=" ".join(f"y{yr}={mm['yrf'][yr]:.4f}" for yr in range(2021,2027))
        print(f"CAND{tag} cost={cost:.4f} term={mm['term']:.4f} p10={mm['p10']:.4f} p90={mm['p90']:.4f} "
              f"dd_med={mm['dd']:.4f} seg1={mm['seg1']:.4f} seg2={mm['seg2']:.4f} week_t={mm['week_t']:.3f} "
              f"nweeks={mm['nweeks']} legs_med={np.median([x[1] for x in rr]):.0f} {yrf}")
        if cost==0.005:
            assert abs(mm['term']-expect)<0.00005, f"{tag} replica failed {mm['term']}"
            print(f"REPLICA_OK {tag} baseline={mm['term']:.4f}")
        excess_report(tag,eqs,cost,cost,"matched")
        if cost==0.005:
            excess_report(tag,eqs,cost,0.0,"vs_gross_bench")
            # calendar-year excess (median cand year factor / bench year factor, matched cost)
            b=bench[0.005]; prev=1.0; parts=[]
            for yr in range(2021,2027):
                cur=b[yr_end[yr]-s]; parts.append(f"y{yr}={mm['yrf'][yr]/(cur/prev):.4f}"); prev=cur
            print(f"CALEXCESS{tag} cost=0.0050 "+" ".join(parts))
            # weekly excess t (median curve vs bench, descriptive only)
            med=np.median(eqs,axis=0)
            wkc={}; wkb={}
            for k,t in enumerate(range(s,e+1)):
                key=datetime.date.fromisoformat(days[t]).isocalendar()[:2]
                wkc[key]=med[k]; wkb[key]=b[k]
            dc=np.diff(np.log(np.array(list(wkc.values())))); db=np.diff(np.log(np.array(list(wkb.values()))))
            print(f"WEEKEXCESS{tag} nweeks={len(dc)} diff_t={tstat(dc-db):.3f} (descriptive, overlapping/in-sample, no significance claim)")
cand_report("62",run62,2.7307)
cand_report("548",run548,1.9259)
print("NOTE overlapping 252td windows share 251/252 days: window count is not independent sample size; neg_frac is time-share, not probability")
print("NOTE excess = per-seed window factor ratio, then per-window median over 30 seeds; median series is not a single tradable path")
print("NOTE benchmark daily-EW rebalanced index (incl idle-cash-free full exposure) vs candidates slot/sequential with idle cash: excess mixes exposure and selection")
print("formal_pass=0 (rolling excess stability audit only; frozen paper-only candidates unchanged)")
