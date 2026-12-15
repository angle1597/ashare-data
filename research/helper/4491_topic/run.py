#!/usr/bin/env python3
"""4491 candidate entry-day / pre-entry gain & chasing audit (62 burst-day variant + 548 epsTTM turn x low-cold).
Mechanism: if candidates are bought after large pre-entry run-ups and the highest pre-gain quintile
 earns less afterwards, the rule chases; if pre-gains are modest vs the qualified pool and later
 leg returns do not deteriorate in the top quintile, it does not. Audit only, formal_pass=0.
Timing (no lookahead in pre-gains):
 62 signal u=t-1 close known, entry t close. Pre-gains end at u: Cf[u]/Cf[u-k]-1, k=1,5,20.
    Entry-day return R[t] printed separately, labelled NOT a u-signal (frozen rule does not use it).
 548 t=first trading day after pubDate, entry t open. Pre-gains end at t-1: Cf[t-1]/Cf[t-1-k]-1.
    Entry gap O[t]/Cf[t-1]-1 and entry-day R[t] labelled not pre-entry signal (R[t] overlaps holding).
Bins: prespecified quintiles of candidate/event pre-gain distribution (no threshold scan).
 Subsequent return = actual leg price return minus 0.5% cost (62 taken legs pooled over 30 seeds +
 unique candidate hypothetical legs with same exit-deferral; 548 taken legs pooled + unique events).
 Cost 0.25/1% shifts every leg mean by exactly +0.25pp/-0.50pp vs 0.5% (additive cost), baselines
 run at all three costs. Control: same-day qualified pool (62 elig[u]; 548 broad main/PIT-nonST/>=3
 and low-cold pool on event days). Segments 2021-23 vs 2024-26 by entry date; Q5-Q1 weekly t from
 ISO-week mean leg returns (weeks containing both quintiles, candidate/event level).
Baseline assert replica: 62=2.7307, 548=1.9259 (deduct 0.5%), else stop. formal_pass=0.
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
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} trials_new=0 (audit: 2 candidates x 3 prespecified horizons x quintiles, no threshold scan)")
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
def audit(tag, pre, leg, entry_t, pool_pre, pool_name, legs_pre=None, legs_ret=None):
    """pre/pool_pre: dict k->array; leg: unique candidate/event leg net ret; entry_t: array of t idx."""
    seg = np.where(entry_t<=t23,1,2)
    wk = np.array([f"{datetime.date.fromisoformat(days[int(t)]).isocalendar()[0]}-{datetime.date.fromisoformat(days[int(t)]).isocalendar()[1]:02d}" for t in entry_t])
    for k in (1,5,20):
        x=np.asarray(pre[k],float); ok=np.isfinite(x)&np.isfinite(leg); x,lg,sg,wkk=x[ok],leg[ok],seg[ok],wk[ok]
        q=np.nanpercentile(x,[10,25,50,75,90])
        shares=" ".join(f"gt{int(th*1000)/10:g}pct={np.mean(x>th):.3f}" for th in THR[k])
        line=(f"DIST{tag} pre{k}d n={len(x)} mean={x.mean():.4f} p10={q[0]:.4f} p25={q[1]:.4f} med={q[2]:.4f} "
              f"p75={q[3]:.4f} p90={q[4]:.4f} {shares} spearman_pre_vs_leg={spearman(x,lg):.3f}")
        for pname,pd_ in pool_pre.items():
            px=np.asarray(pd_[k],float); px=px[np.isfinite(px)]
            pq=np.nanpercentile(px,[50,90])
            pshares=" ".join(f"gt{int(th*1000)/10:g}pct={np.mean(px>th):.3f}" for th in THR[k])
            line+=f" | {pname} n={len(px)} mean={px.mean():.4f} med={pq[0]:.4f} p90={pq[1]:.4f} {pshares}"
        print(line)
        edges=np.quantile(x,[0,.2,.4,.6,.8,1.0]); edges[0]-=1e-12; edges[-1]+=1e-12
        b=np.clip(np.digitize(x,edges[1:-1]),0,4)
        for qi in range(5):
            m=b==qi
            s1=lg[m&(sg==1)]; s2=lg[m&(sg==2)]
            extra=""
            if legs_pre is not None:
                lx=np.asarray(legs_pre[k],float); lok=np.isfinite(lx)
                lb=np.clip(np.digitize(lx[lok],edges[1:-1]),0,4); lm=lb==qi; lr=np.asarray(legs_ret,float)[lok][lm]
                extra=f" takenlegs30_n={lm.sum()} takenlegs_mean={lr.mean():.4f} takenlegs_med={np.median(lr):.4f}"
            print(f"BIN{tag} pre{k}d Q{qi+1} edge_lo={edges[qi]:.4f} edge_hi={edges[qi+1]:.4f} n={m.sum()} "
                  f"pre_med={np.median(x[m]):.4f} leg_mean_c05={lg[m].mean():.4f} leg_med={np.median(lg[m]):.4f} "
                  f"hit_gt0={np.mean(lg[m]>0):.3f} seg1_n={len(s1)} seg1_mean={s1.mean() if len(s1) else float('nan'):.4f} "
                  f"seg2_n={len(s2)} seg2_mean={s2.mean() if len(s2) else float('nan'):.4f}{extra}")
        # Q5-Q1 weekly paired t (candidate/event level)
        diffs=[]
        for w in sorted(set(wkk.tolist())):
            a=lg[(wkk==w)&(b==4)]; c=lg[(wkk==w)&(b==0)]
            if len(a) and len(c): diffs.append(a.mean()-c.mean())
        print(f"Q5Q1{tag} pre{k}d mean_diff={lg[b==4].mean()-lg[b==0].mean():.4f} med_diff={np.median(lg[b==4])-np.median(lg[b==0]):.4f} "
              f"weekly_paired_weeks={len(diffs)} weekly_diff_t={tstat(diffs):.3f} weekly_diff_mean={np.mean(diffs) if diffs else float('nan'):.4f}")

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
    eq=np.zeros(e-s+1); legs=0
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
        eq[t-s]=v.sum()
    return eq,legs
legs62=[]
bycost62={}
for cost in (0.0025,0.005,0.01):
    rr=[run62(sd,cost,legs62 if cost==0.005 else None) for sd in range(30)]
    eqs=np.array([x[0] for x in rr]); bycost62[cost]=metrics(eqs,[x[1] for x in rr])
report("62",bycost62)
assert abs(bycost62[0.005]['term']-2.7307)<0.00005, f"62 replica failed {bycost62[0.005]['term']}"
print(f"REPLICA_OK 62 baseline={bycost62[0.005]['term']:.4f} takenlegs30_pooled={len(legs62)}")
# unique candidates: pre-gains ending u=t-1; hypothetical leg t close -> t+10 close (dnS deferral as in sim)
ct=[]; ci=[]; cleg=[]
for t,ii in sorted(cv.items()):
    for i in ii:
        ex=min(t+10,e)
        while ex<e and not (traded[ex,i] and not dnS[ex,i]): ex+=1
        ct.append(t); ci.append(i); cleg.append(float(P[ex,i]/P[t,i]-1-0.005))
ct=np.array(ct); ci=np.array(ci); cleg=np.array(cleg)
pre62={k:Cf[ct-1,ci]/Cf[ct-1-k,ci]-1 for k in (1,5,20)}
# qualified-pool control: elig[u] on candidate days, pre-gains ending u
pool62={k:[] for k in (1,5,20)}
for t in sorted(cv):
    u=t-1; ii=np.where(elig[u])[0]
    for k in (1,5,20): pool62[k].append(Cf[u,ii]/Cf[u-k,ii]-1)
pool62={k:np.concatenate(v) for k,v in pool62.items()}
lt=np.array([x[0] for x in legs62]); li=np.array([x[1] for x in legs62]); lret=np.array([x[3] for x in legs62])
legs_pre62={k:Cf[lt-1,li]/Cf[lt-1-k,li]-1 for k in (1,5,20)}
print(f"NOTE62 mask[u] requires r20[u] pct>0.6 & amt20 pct<=0.2 & off60 pct<=0.2; pre20 ending u is that r20 (relative-momentum by construction); cand pool also filtered elig[t]&~luS[t]")
audit("62",pre62,cleg,ct,{"pool_elig_u":pool62},"elig",legs_pre62,lret)
ed=R[ct,ci]
print(f"ENTRYDAY62 R_t_NOT_u_signal n={len(ed)} mean={ed.mean():.4f} med={np.median(ed):.4f} p10={np.percentile(ed,10):.4f} p90={np.percentile(ed,90):.4f} "
      f"gt0={np.mean(ed>0):.3f} gt5pct={np.mean(ed>0.05):.3f} ge9.5pct={np.mean(ed>=0.095):.3f} spearman_entryday_vs_leg={spearman(ed,cleg):.3f}")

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
    return eq,len(taken)
legs548=[]; bycost548={}
for cost in (0.0025,0.005,0.01):
    rr=[run548(sd,cost,legs548 if cost==0.005 else None) for sd in range(30)]
    eqs=np.array([x[0] for x in rr]); bycost548[cost]=metrics(eqs,[x[1] for x in rr])
report("548",bycost548)
assert abs(bycost548[0.005]['term']-1.9259)<0.00005, f"548 replica failed {bycost548[0.005]['term']}"
print(f"REPLICA_OK 548 baseline={bycost548[0.005]['term']:.4f} takenlegs30_pooled={len(legs548)}")
et=np.array([x['en'] for x in ev]); ei=np.array([x['i'] for x in ev])
eleg=np.array([x['r']-0.005 for x in ev])
pre548={k:Cf[et-1,ei]/Cf[et-1-k,ei]-1 for k in (1,5,20)}
# controls on event days: broad qualified pool and low-cold pool, pre-gains ending t-1
poolB={k:[] for k in (1,5,20)}; poolL={k:[] for k in (1,5,20)}
for t in sorted(by):
    u=t-1
    broad=np.where(main&traded[u]&(ISST[u]<0.5)&(Cf[u]>=3.0))[0]
    lowpool=np.where(main&traded[u]&(ISST[u]<0.5)&(Cf[u]>=3.0)&(pos60[u]<=0.40)&(Cf[u]/Cf[u-20]-1<=0))[0]
    for k in (1,5,20):
        poolB[k].append(Cf[u,broad]/Cf[u-k,broad]-1)
        poolL[k].append(Cf[u,lowpool]/Cf[u-k,lowpool]-1)
poolB={k:np.concatenate(v) for k,v in poolB.items()}
poolL={k:np.concatenate(v) for k,v in poolL.items()}
lt5=np.array([x[0] for x in legs548]); li5=np.array([x[1] for x in legs548]); lret5=np.array([x[3] for x in legs548])
legs_pre548={k:Cf[lt5-1,li5]/Cf[lt5-1-k,li5]-1 for k in (1,5,20)}
print(f"NOTE548 low filter requires pos60[t-1]<=0.40 & Cf[t-1]/Cf[t-21]-1<=0, so pre20 ending t-1 <=0 by construction (max check={pre548[20].max():.4f})")
audit("548",pre548,eleg,et,{"pool_broad":poolB,"pool_lowcold":poolL},"broad",legs_pre548,lret5)
gap=np.array([x['o'] for x in ev])/Cf[et-1,ei]-1; ed5=R[et,ei]
print(f"ENTRYDAY548 gap_O_vs_prevC n={len(gap)} mean={gap.mean():.4f} med={np.median(gap):.4f} p10={np.percentile(gap,10):.4f} p90={np.percentile(gap,90):.4f} "
      f"gt0={np.mean(gap>0):.3f} gt5pct={np.mean(gap>0.05):.3f} spearman_gap_vs_leg={spearman(gap,eleg):.3f}")
print(f"ENTRYDAY548 R_t_NOT_pre_signal_overlaps_holding mean={ed5.mean():.4f} med={np.median(ed5):.4f} p90={np.percentile(ed5,90):.4f} gt0={np.mean(ed5>0):.3f} spearman_Rt_vs_leg={spearman(ed5,eleg):.3f}")
print("NOTE leg ret = price ratio-1-0.005 (62 P-chain close/close, 548 close/open); 548 whole-lot f not applied to leg ret; pooled taken legs duplicate across 30 seeds, unique candidate/event level is primary")
print("NOTE quintile edges from candidate/event pre-gain distribution, prespecified; no threshold scan, no rule change adopted")
print("formal_pass=0 (entry chasing audit only; frozen paper-only candidates unchanged)")
