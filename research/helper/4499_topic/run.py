#!/usr/bin/env python3
"""4499 candidate drawdown / underwater recovery audit (62 burst-day variant + 548 epsTTM turn x low-cold).
Mechanism: paper-period tolerability is set not by terminal multiple but by depth x duration underwater;
a shallow-but-years-long or deep-but-brief profile breaks paper tracking differently. Audit only.
Curves: 30-seed daily median NAV per candidate at costs 0.25/0.5/1% (primary 0.5%), plus per-seed
distribution at 0.5%. Drawdown event = peak -> trough -> first day NAV >= prior peak (recovery);
unrecovered at window end = censored. Underwater day = NAV < running peak (strict). Event span =
recovery_idx-peak_idx trading days; underwater days inside = span-1 (recovery day itself not underwater).
Year/segment intra maxDD resets peak at period start (prior close prepended); underwater days in
period counted vs global running peak. Control: mainboard PIT-nonST price>=3 daily equal-weight
(no cost) NAV, same DD definitions. Baseline assert replica 62=2.7307, 548=1.9259 (0.5%). formal_pass=0.
Run: python3 run.py > output.txt (read-only local 18w-work panel + fin_bs)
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
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} trials_new=0 (drawdown audit on frozen curves, descriptive depth bands 2/5pct, no threshold scan)")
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
def spearman(x,y):
    rx=pd.Series(x).rank().to_numpy(); ry=pd.Series(y).rank().to_numpy()
    return float(np.corrcoef(rx,ry)[0,1])
yr_end={yr:max(i for i,x in enumerate(days) if x<=f'{yr}-12-31') for yr in range(2021,2026)}
yr_end[2026]=e
def metrics(eqs, legs_list):
    med=np.median(eqs,axis=0); wk={}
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
                week_t=tstat(wret),nweeks=len(wret),legs=float(np.median(legs_list)))
def report(tag,bycost):
    m=bycost[0.005]
    yrf=" ".join(f"y{yr}={m['yrf'][yr]:.4f}" for yr in range(2021,2027))
    print(f"BASE{tag} term_c025={bycost[0.0025]['term']:.4f} term_c05={m['term']:.4f} "
          f"term_c10={bycost[0.01]['term']:.4f} p10={m['p10']:.4f} p90={m['p90']:.4f} dd_med={m['dd']:.4f} "
          f"seg1_2021_23={m['seg1']:.4f} seg2_2024_26={m['seg2']:.4f} week_t={m['week_t']:.3f} nweeks={m['nweeks']} "
          f"legs_med={m['legs']:.0f} {yrf}")

THR={1:[0.0,0.05,0.095],5:[0.0,0.10,0.20],20:[0.0,0.10,0.20,0.30]}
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
def run62(seed,cost,record=None):
    K=8; w0=0.125; rng=np.random.default_rng(seed)
    cap=np.full(K,w0); hold=np.full(K,-1); ent_f=np.ones(K); exd=np.zeros(K,int); ent_t=np.zeros(K,int)
    eq=np.zeros(e-s+1); legs=0; occ=0.0
    for t in range(s,e+1):
        for j in range(K):
            if hold[j]>=0 and t>=exd[j] and ((traded[t,hold[j]] and not dnS[t,hold[j]]) or t==e):
                ratio=float(P[t,hold[j]]/ent_f[j]); cap[j]*=(ratio-cost); legs+=1
                if record is not None: record.append((ent_t[j],int(hold[j]),t,ratio-1-cost))
                hold[j]=-1
        if t<e and t in cv:
            free=[j for j in range(K) if hold[j]<0]; held=set(h for h in hold if h>=0)
            cl=[i for i in cv[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick):
                    hold[j]=int(i); exd[j]=t+10; ent_t[j]=t; ent_f[j]=P[t,i]
        v=cap.copy()
        for j in range(K):
            if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/ent_f[j]
        eq[t-s]=v.sum(); occ+=float(np.mean(hold>=0))
    return eq,legs,occ/(e-s+1)
legs62=[]; bycost62={}; eqs62={}; occ62={}
for cost in (0.0025,0.005,0.01):
    rr=[run62(sd,cost,legs62 if cost==0.005 else None) for sd in range(30)]
    eqs=np.array([x[0] for x in rr]); bycost62[cost]=metrics(eqs,[x[1] for x in rr])
    eqs62[cost]=eqs; occ62[cost]=float(np.median([x[2] for x in rr]))
report("62",bycost62)
assert abs(bycost62[0.005]['term']-2.7307)<0.00005, f"62 replica failed {bycost62[0.005]['term']}"
print(f"REPLICA_OK 62 baseline={bycost62[0.005]['term']:.4f} takenlegs30_pooled={len(legs62)}")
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
CAP=10000.0; keep=[]; last={}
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
def run548(seed,cost,record=None):
    rng=np.random.default_rng(seed); taken=[]; free=-1
    for t in sorted(by):
        if t<=free: continue
        tr=by[t][int(rng.integers(len(by[t])))]; taken.append(tr); free=tr['ex']
        if record is not None: record.append((tr['en'],tr['i'],tr['ex'],tr['r']-cost))
    eq=np.ones(e-s+1); nav=1.0; prev_k=0
    for tr in taken:
        en_k=max(tr['en']-s,0); ex_k=tr['ex']-s
        if en_k>prev_k: eq[prev_k:en_k]=nav
        hi=min(ex_k,e-s+1)
        if hi>en_k:
            tt=np.arange(tr['en'],tr['en']+(hi-en_k))
            eq[en_k:hi]=nav*(1+tr['f']*(Cf[tt,tr['i']]/tr['o']-1))
        nav_after=nav*(1+tr['f']*(tr['r']-cost))
        if ex_k<=e-s: eq[ex_k]=nav_after; prev_k=ex_k+1; nav=nav_after
        else: prev_k=e-s+1; nav=nav_after
    if prev_k<e-s+1: eq[prev_k:]=nav
    return eq,len(taken),sum(min(tr['ex'],e)-tr['en']+1 for tr in taken)/(e-s+1)
legs548=[]; bycost548={}; eqs548={}; occ548={}
for cost in (0.0025,0.005,0.01):
    rr=[run548(sd,cost,legs548 if cost==0.005 else None) for sd in range(30)]
    eqs=np.array([x[0] for x in rr]); bycost548[cost]=metrics(eqs,[x[1] for x in rr])
    eqs548[cost]=eqs; occ548[cost]=float(np.median([x[2] for x in rr]))
report("548",bycost548)
assert abs(bycost548[0.005]['term']-1.9259)<0.00005, f"548 replica failed {bycost548[0.005]['term']}"
print(f"REPLICA_OK 548 baseline={bycost548[0.005]['term']:.4f} takenlegs30_pooled={len(legs548)}")

# ---------- drawdown / underwater analysis ----------
WD=days[s:e+1]
def dd_events(eq):
    """peak->trough->recovery(>=peak) events; censored if unrecovered at end."""
    evs=[]; peak_i=0; peak_v=eq[0]; in_dd=False; trough_i=0; trough_v=eq[0]
    for i in range(1,len(eq)):
        if not in_dd:
            if eq[i]>=peak_v: peak_i,peak_v=i,eq[i]
            else: in_dd=True; trough_i,trough_v=i,eq[i]
        else:
            if eq[i]<trough_v: trough_i,trough_v=i,eq[i]
            if eq[i]>=peak_v:
                evs.append(dict(peak=peak_i,trough=trough_i,rec=i,depth=trough_v/peak_v-1,
                                span=i-peak_i,decline=trough_i-peak_i,recover=i-trough_i,censored=0))
                in_dd=False; peak_i,peak_v=i,eq[i]
    if in_dd:
        evs.append(dict(peak=peak_i,trough=trough_i,rec=len(eq)-1,depth=trough_v/peak_v-1,
                        span=(len(eq)-1)-peak_i,decline=trough_i-peak_i,
                        recover=(len(eq)-1)-trough_i,censored=1))
    return evs
def dd_stats(eq):
    rm=np.maximum.accumulate(eq); dd=eq/rm-1; uw=eq<rm-1e-12
    # longest consecutive underwater run
    best=cur=0; best_end=0
    for i,u in enumerate(uw):
        cur=cur+1 if u else 0
        if cur>best: best,best_end=cur,i
    ti=int(np.argmin(dd)); pi=int(np.argmax(eq[:ti+1]))
    evs=dd_events(eq)
    return dict(maxdd=float(dd[ti]),peak_i=pi,trough_i=ti,uw_days=int(uw.sum()),
                uw_share=float(uw.mean()),longest_uw=int(best),longest_uw_end=best_end,
                below1_days=int((eq<1.0-1e-12).sum()),end_dd=float(dd[-1]),events=evs)
def q3(x):
    x=np.asarray(x,float)
    return (float(np.median(x)),float(np.percentile(x,90)),float(np.max(x))) if len(x) else (float('nan'),)*3
def analyse(tag,eqs_by_cost,occ):
    for cost in (0.0025,0.005,0.01):
        med=np.median(eqs_by_cost[cost],axis=0); st=dd_stats(med)
        print(f"DDMED{tag} cost={cost:.4f} term_med={med[-1]:.4f} maxdd={st['maxdd']:.4f} "
              f"peak={WD[st['peak_i']]} trough={WD[st['trough_i']]} uw_days={st['uw_days']} "
              f"uw_share={st['uw_share']:.3f} longest_uw_days={st['longest_uw']} "
              f"longest_uw_end={WD[st['longest_uw_end']]} below1_days={st['below1_days']} "
              f"end_dd={st['end_dd']:.4f} n_events={len(st['events'])} "
              f"n_censored={sum(x['censored'] for x in st['events'])} exposure_med={occ[cost]:.3f}")
    med=np.median(eqs_by_cost[0.005],axis=0); st=dd_stats(med); evs=st['events']
    for label,sel in (("all",evs),("depth_le_-2pct",[x for x in evs if x['depth']<=-0.02]),
                      ("depth_le_-5pct",[x for x in evs if x['depth']<=-0.05]),
                      ("depth_le_-10pct",[x for x in evs if x['depth']<=-0.10])):
        if not sel:
            print(f"EVENTS{tag} {label} n=0"); continue
        dm=q3([x['depth'] for x in sel]); sm=q3([x['span'] for x in sel])
        rm_=q3([x['recover'] for x in sel]); dl=q3([x['decline'] for x in sel])
        print(f"EVENTS{tag} {label} n={len(sel)} depth_med={dm[0]:.4f} depth_p90shallow={dm[1]:.4f} "
              f"depth_worst={float(np.min([x['depth'] for x in sel])):.4f} "
              f"span_td_med={sm[0]:.0f} span_td_p90={sm[1]:.0f} span_td_max={sm[2]:.0f} "
              f"decline_td_med={dl[0]:.0f} decline_td_p90={dl[1]:.0f} decline_td_max={dl[2]:.0f} "
              f"recover_td_med={rm_[0]:.0f} recover_td_p90={rm_[1]:.0f} recover_td_max={rm_[2]:.0f} "
              f"censored={sum(x['censored'] for x in sel)}")
    for rank,x in enumerate(sorted(evs,key=lambda z:z['span'],reverse=True)[:5],1):
        print(f"TOPSPAN{tag} #{rank} peak={WD[x['peak']]} trough={WD[x['trough']]} "
              f"rec={'CENSORED@'+WD[x['rec']] if x['censored'] else WD[x['rec']]} depth={x['depth']:.4f} "
              f"span_td={x['span']} decline_td={x['decline']} recover_td={x['recover']}")
    for rank,x in enumerate(sorted(evs,key=lambda z:z['depth'])[:5],1):
        print(f"TOPDEPTH{tag} #{rank} peak={WD[x['peak']]} trough={WD[x['trough']]} "
              f"rec={'CENSORED@'+WD[x['rec']] if x['censored'] else WD[x['rec']]} depth={x['depth']:.4f} "
              f"span_td={x['span']} decline_td={x['decline']} recover_td={x['recover']}")
    # per-seed distribution at 0.5%
    ss=[dd_stats(q) for q in eqs_by_cost[0.005]]
    mdd=np.array([x['maxdd'] for x in ss]); luw=np.array([x['longest_uw'] for x in ss],float)
    uwsh=np.array([x['uw_share'] for x in ss]); edd=np.array([x['end_dd'] for x in ss])
    print(f"SEEDDIST{tag} cost=0.0050 nseeds=30 maxdd_med={np.median(mdd):.4f} maxdd_p10={np.percentile(mdd,10):.4f} "
          f"maxdd_worst={mdd.min():.4f} longest_uw_med={np.median(luw):.0f} longest_uw_p90={np.percentile(luw,90):.0f} "
          f"longest_uw_max={luw.max():.0f} uw_share_med={np.median(uwsh):.3f} uw_share_p90={np.percentile(uwsh,90):.3f} "
          f"end_dd_med={np.median(edd):.4f} end_underwater_seeds={int((edd<-1e-12).sum())}/30 "
          f"below1_days_med={np.median([x['below1_days'] for x in ss]):.0f}")
    # yearly + segments: intra maxDD (peak reset, prior close prepended) + global-peak underwater days
    rm=np.maximum.accumulate(med); uw=med<rm-1e-12
    bounds=[(f"y{yr}", (0 if yr==2021 else yr_end[yr-1]-s+1), yr_end[yr]-s) for yr in range(2021,2027)]
    bounds+=[("seg1_2021_23",0,t23-s),("seg2_2024_26",t23-s+1,e-s)]
    for name,a,b in bounds:
        seg_eq=np.concatenate((np.array([med[a-1] if a>0 else med[a]]),med[a:b+1]))
        srm=np.maximum.accumulate(seg_eq); sdd=seg_eq/srm-1
        suw=seg_eq[1:]<srm[1:]-1e-12
        best=cur=0
        for u in suw: cur=cur+1 if u else 0; best=max(best,cur)
        print(f"PERIOD{tag} {name} {WD[a]}..{WD[b]} days={b-a+1} factor={med[b]/(med[a-1] if a>0 else 1.0):.4f} "
              f"intra_maxdd={sdd.min():.4f} intra_longest_uw={best} "
              f"global_uw_days={int(uw[a:b+1].sum())} global_uw_share={uw[a:b+1].mean():.3f} "
              f"end_global_dd={med[b]/rm[b]-1:.4f}")
    return med
med62=analyse("62",eqs62,occ62)
med548=analyse("548",eqs548,occ548)
# control: mainboard PIT-nonST >=3 daily equal-weight, no cost
ctrl=np.ones(e-s+1); nav=1.0
for t in range(s+1,e+1):
    m=main&traded[t-1]&(ISST[t-1]<0.5)&(Cf[t-1]>=3.0)&traded[t]
    nav*=1.0+float(np.mean(Rc[t,m])); ctrl[t-s]=nav
cst=dd_stats(ctrl); cevs=cst['events']
print(f"CONTROL_EW term={ctrl[-1]:.4f} maxdd={cst['maxdd']:.4f} peak={WD[cst['peak_i']]} trough={WD[cst['trough_i']]} "
      f"uw_days={cst['uw_days']} uw_share={cst['uw_share']:.3f} longest_uw_days={cst['longest_uw']} "
      f"below1_days={cst['below1_days']} end_dd={cst['end_dd']:.4f} n_events={len(cevs)}")
for label,sel in (("all",cevs),("depth_le_-5pct",[x for x in cevs if x['depth']<=-0.05])):
    if sel:
        sm=q3([x['span'] for x in sel])
        print(f"CONTROLEVENTS {label} n={len(sel)} depth_worst={min(x['depth'] for x in sel):.4f} "
              f"span_td_med={sm[0]:.0f} span_td_p90={sm[1]:.0f} span_td_max={sm[2]:.0f}")
# weekly t of control (same construction as metrics)
wk={}
for k,t in enumerate(range(s,e+1)):
    wk[datetime.date.fromisoformat(days[t]).isocalendar()[:2]]=ctrl[k]
print(f"CONTROL_EW week_t={tstat(np.diff(np.log(np.array(list(wk.values()))))):.3f} nweeks={len(wk)-1}")
print("NOTE median NAV curve is pointwise median of 30 seeds, not a tradable path; per-seed distribution printed alongside")
print("NOTE 548 exposure<1 (cash between sparse events) mechanically shallows DD; 62 exposure=mean slot occupancy")
print("NOTE depth bands 2/5/10pct are descriptive only, no rule change / no threshold scan")
print("formal_pass=0 (drawdown recovery audit only; frozen paper-only candidates unchanged)")
