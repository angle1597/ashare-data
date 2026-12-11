#!/usr/bin/env python3
"""HELPER_TODO #84 EM popularity-rank jump -> next-day / 5-day returns.
Pre-declared (fixed before running, 1 primary cell):
 Primary: EM rank on trading day t <=100 AND rank[t-1 trading day]-rank[t] >=50.
 Entry T+1 open (one-word limit-up/untraded dropped), exit close entry+1 (h1,
 earliest T+1-sellable) and entry+5 (h5); limit-down/untraded exit deferred.
 Universe: main board, incl delisted, point-in-time real non-ST, close>=3,
 no |ret|>25% prior 61d, amt20>0, traded>=50/60, history>=120d.
 Costs roundtrip 0.25/0.5/1%. Controls: main-board equal weight; matched random.
 Variants (counted, >=5): jump>=30->100, jump>=100->100, jump>=50->50,
 jump>=50->200, newly-enter top100 (prev>100), level rank<=10, rank fall>=50
 out of top100 (prev<=100, now>100 and fall>=50).
 DATA LIMIT: EM getHisList returns only last 120 calendar days per stock
 (probed 2026-12-11: 2026-08-14..2026-12-11); THS hot list public endpoint is
 current snapshot only. So signal window is ~2026-08-17..2026-11-30 (panel end
 for exits), NOT 2021-26: two-segment/yearly/rolling-OOS of unified standard
 cannot be computed; reported as N/A, conclusion capped at evidence-insufficient.
 Rank timing within day t unverified (assumed known before T+1 open).
"""
import json, os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
W=os.path.expanduser("~/workspace/18w-work"); OUT=os.path.dirname(os.path.abspath(__file__))
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]; T,N=C.shape
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True); ISST=bs["isST"].astype(bool)
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
code6=[s[-6:] for s in syms]; sidx={s:i for i,s in enumerate(syms)}
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
oneword=traded&(R>=0.095)&(np.nan_to_num(O)>=Hf*0.999)&(Lf>=Hf*0.999)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); o=cs.copy(); o[w:]=cs[w:]-cs[:-w]; return o
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0); amt20=rsum(AMT,20)/20
nhist=np.cumsum(traded,0); tr60=rsum(traded.astype(float),60)
elig=main&traded&(Cf>=3)&(~ISST)&(bad60==0)&(amt20>0)&(tr60>=50)&(nhist>=120)
P=np.cumprod(1+Rc,axis=0); Popen=np.full_like(P,np.nan)
Popen[1:]=P[:-1]*(np.where(np.isfinite(O[1:]),O[1:],Cf[1:])/Cf[:-1]); Popen[0]=P[0]
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)]); lvl=np.cumprod(1+mret)

# rank matrix aligned to trading days
RANK=np.full((T,N),np.nan); day_i={x:i for i,x in enumerate(days)}
nstock=0; alldates=set()
for line in open(f"{OUT}/em_his.jsonl"):
    r=json.loads(line); j=sidx.get(r["sym"])
    if j is None: continue
    nstock+=1
    for it in r["data"]:
        alldates.add(it["calcTime"])
        if it["calcTime"] in day_i: RANK[day_i[it["calcTime"]],j]=it["rank"]
print(f"RANK stocks_fetched={nstock} main={int(main.sum())} cal_dates={min(alldates)}..{max(alldates)} ncal={len(alldates)}")
s=days.index(next(x for x in days if x>="2026-08-14"))
e=max(i for i,x in enumerate(days) if x<="2026-11-30")
# need prev trading day rank: signals from s+1
print(f"WINDOW signals {days[s+1]}..{days[e]} ({e-s} trading days) rank_cov_main={np.isfinite(RANK[s:e+1][:,main]).mean():.4f}")
prev=np.full_like(RANK,np.nan); prev[1:]=RANK[:-1]
jump=prev-RANK
def sig(cond): 
    x=elig&cond&np.isfinite(RANK)&np.isfinite(prev); x[:s+1]=False; x[e+1:]=False; return x
SIGNALS={
 "MAIN_jump50_top100":sig((RANK<=100)&(jump>=50)),
 "V_jump30_top100":sig((RANK<=100)&(jump>=30)),
 "V_jump100_top100":sig((RANK<=100)&(jump>=100)),
 "V_jump50_top50":sig((RANK<=50)&(jump>=50)),
 "V_jump50_top200":sig((RANK<=200)&(jump>=50)),
 "V_new_top100":sig((RANK<=100)&(prev>100)),
 "V_level_top10":sig(RANK<=10),
 "V_fall50_out100":sig((prev<=100)&(RANK>100)&(jump<=-50)),
}
for tag,sg in SIGNALS.items():
    idx=np.argwhere(sg); print(f"FUNNEL {tag}: cells={len(idx)} per_day={len(idx)/(e-s):.2f} uniq={len(np.unique(idx[:,1])) if len(idx) else 0} first={days[idx[:,0].min()] if len(idx) else None} last={days[idx[:,0].max()] if len(idx) else None}")
print(f"FUNNEL elig_cells={int(elig[s+1:e+1].sum())} elig_per_day={elig[s+1:e+1].sum()/(e-s):.1f} top100_cells={int((elig[s+1:e+1]&(RANK[s+1:e+1]<=100)).sum())}")

def events(sg,Hd):
    ts,js=np.where(sg); rows=[]; dropped=dict(no_entry=0,oneword=0,exit_beyond=0)
    for t,j in zip(ts,js):
        en=t+1
        if en>T-1 or not traded[en,j]: dropped["no_entry"]+=1; continue
        if oneword[en,j]: dropped["oneword"]+=1; continue
        if en+Hd>T-1: dropped["exit_beyond"]+=1; continue
        ex=en+Hd; defer=0
        while ex<T-1 and defer<20 and (dnS[ex,j] or not traded[ex,j]): ex+=1; defer+=1
        rows.append(dict(sig_day=days[t],entry_day=days[en],exit_day=days[ex],code=code6[j],t=int(t),en=int(en),ex=int(ex),j=int(j),
            rank=float(RANK[t,j]),prev_rank=float(prev[t,j]),gross=float(P[ex,j]/Popen[en,j]-1),
            bench=float(lvl[ex]/lvl[en-1]-1),defer=defer,sig_ret=float(R[t,j]),gap=float(O[en,j]/Cf[t,j]-1) if np.isfinite(O[en,j]) else 0.0))
    return pd.DataFrame(rows),dropped
def wk_t(df,col):
    if not len(df): return dict(n_weeks=0,mean=None,t=None)
    wk=df.groupby(df.entry_day.map(lambda x:dt.date.fromisoformat(x).isocalendar()[:2]))[col].mean()
    if len(wk)<3 or wk.std(ddof=1)==0: return dict(n_weeks=len(wk),mean=round(float(wk.mean()),5),t=None)
    tt,pp=stats.ttest_1samp(wk,0); return dict(n_weeks=len(wk),mean=round(float(wk.mean()),5),t=round(float(tt),3),p=round(float(pp),4))
def ev_stats(df):
    if not len(df): return dict(n=0)
    out=dict(n=len(df),uniq=int(df.code.nunique()),entry_weeks=int(df.entry_day.map(lambda x:dt.date.fromisoformat(x).isocalendar()[:2]).nunique()),
      gross_mean=round(float(df.gross.mean()),5),gross_med=round(float(df.gross.median()),5),
      net025=round(float((df.gross-.0025).mean()),5),net05=round(float((df.gross-.005).mean()),5),net10=round(float((df.gross-.01).mean()),5),
      win05=round(float(((df.gross-.005)>0).mean()),4),bench_mean=round(float(df.bench.mean()),5),
      excess05=round(float((df.gross-.005-df.bench).mean()),5),defer_share=round(float((df.defer>0).mean()),4),
      wk_net05=wk_t(df.assign(v=df.gross-.005),"v"),wk_excess05=wk_t(df.assign(v=df.gross-.005-df.bench),"v"),
      breakeven=round(float(df.gross.mean()),5),sig_ret_mean=round(float(df.sig_ret.mean()),5),gap_mean=round(float(df.gap.mean()),5))
    df=df.copy(); df["ym"]=df.entry_day.str[:7]
    out["monthly"]={k:dict(n=len(g),net05=round(float((g.gross-.005).mean()),5)) for k,g in df.groupby("ym")}
    half=df.entry_day<"2026-10-01"
    out["half_AugSep"]=dict(n=int(half.sum()),net05=round(float((df[half].gross-.005).mean()),5) if half.any() else None)
    out["half_OctNov"]=dict(n=int((~half).sum()),net05=round(float((df[~half].gross-.005).mean()),5) if (~half).any() else None)
    k=int(np.floor(.05*len(df))); tr=df.nsmallest(len(df)-k,"gross") if k else df
    out["trim_best5_net05"]=round(float((tr.gross-.005).mean()),5)
    return out
RES={"event":{},"portfolio":{}}; rows=[]; main_trades={}
for tag,sg in SIGNALS.items():
    for Hd in (1,5):
        df,dr=events(sg,Hd); st=ev_stats(df); st["dropped"]=dr; RES["event"][f"{tag}_h{Hd}"]=st
        print(f"EVENT {tag} h{Hd}: {st}",flush=True)
        rows.append(dict(arm=tag,hold=Hd,n=st.get("n"),gross_mean=st.get("gross_mean"),net05=st.get("net05"),win05=st.get("win05"),
            wk_t=(st.get("wk_net05") or {}).get("t"),wk_excess_t=(st.get("wk_excess05") or {}).get("t")))
        if tag=="MAIN_jump50_top100": main_trades[Hd]=df; df.drop(columns=["t","en","ex","j"]).to_csv(f"{OUT}/trades_MAIN_h{Hd}.csv",index=False)
# matched random control main h1/h5
rng=np.random.default_rng(84)
for Hd,df in main_trades.items():
    means=[]
    for rep in range(20):
        vals=[]
        for en,cnt in df.groupby("en").size().items():
            pool=np.where(elig[en-1]&~SIGNALS["MAIN_jump50_top100"][en-1]&traded[en]&~oneword[en])[0]
            if not len(pool): continue
            pick=rng.choice(pool,min(cnt,len(pool)),replace=False); ex=min(en+Hd,T-1)
            vals.extend((P[ex,pick]/Popen[en,pick]-1-.005).tolist())
        means.append(float(np.mean(vals)))
    rec=dict(reps=20,rand_net05_mean=round(float(np.mean(means)),5),rand_sd=round(float(np.std(means)),5),
        signal_net05=round(float((df.gross-.005).mean()),5),diff=round(float((df.gross-.005).mean()-np.mean(means)),5))
    RES["event"][f"MAIN_h{Hd}_random"]=rec; print(f"RANDOM MAIN h{Hd}: {rec}")
for Hd,df in main_trades.items():
    for lab,sub in (("best10",df.nlargest(10,"gross")),("worst10",df.nsmallest(10,"gross"))):
        recs=[dict(entry=r.entry_day,code=r.code,rank=r.rank,prev_rank=r.prev_rank,gross=round(float(r.gross),4),defer=int(r.defer)) for r in sub.itertuples()]
        RES["event"][f"MAIN_h{Hd}_{lab}"]=recs; print(f"{lab.upper()} MAIN h{Hd}: {recs}")
# bench window
lv=lvl[e]/lvl[s]; pk=np.maximum.accumulate(lvl[s:e+1]/lvl[s])
print(f"BENCH main_equal_weight {days[s]}..{days[e]} fin={lv:.4f} mdd={(lvl[s:e+1]/lvl[s]/pk-1).min():.4f}")
RES["bench"]=dict(fin=round(float(lv),4),mdd=round(float((lvl[s:e+1]/lvl[s]/pk-1).min()),4),start=days[s],end=days[e])
# portfolio 8 slots main h5/h1, 30 seeds (short window; descriptive only)
def run_port(sg,Hd,nsim=30,K=8,costs=(.0025,.005,.01)):
    cands={}
    for t in range(s+1,e):
        en=t+1; idx=np.where(sg[t]&traded[en]&~oneword[en])[0]
        if len(idx): cands[en]=idx
    fin=np.zeros((nsim,len(costs))); mdd=np.zeros_like(fin); ntr=np.zeros(nsim); expo=np.zeros(nsim)
    for k in range(nsim):
        rng=np.random.default_rng(k); cap=np.full((K,len(costs)),1/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
        eq=[]; exps=[]; nt=0
        for t in range(s+1,e+1):
            for jj in range(K):
                i=hold[jj]
                if i>=0 and t>=exd[jj] and ((traded[t,i] and not dnS[t,i]) or t==e):
                    r=P[t,i]/Popen[ent[jj],i]-1; cap[jj]*=(1+r-np.array(costs)); hold[jj]=-1; nt+=1
            if t in cands and t<e:
                free=[jj for jj in range(K) if hold[jj]<0]; held=set(h for h in hold if h>=0)
                cl=[int(i) for i in cands[t] if i not in held]
                if free and cl:
                    for jj,i in zip(free,rng.choice(cl,min(len(free),len(cl)),replace=False)):
                        hold[jj]=i; ent[jj]=t; exd[jj]=t+Hd
            v=cap.copy()
            for jj in range(K):
                if hold[jj]>=0: v[jj]=cap[jj]*(P[t,hold[jj]]/Popen[ent[jj],hold[jj]])
            eq.append(v.sum(0)); exps.append(sum(1 for h in hold if h>=0)/K)
        eq=np.array(eq); fin[k]=eq[-1]; mdd[k]=(eq/np.maximum.accumulate(eq,0)-1).min(0); ntr[k]=nt; expo[k]=np.mean(exps)
    return fin,mdd,ntr,expo
for Hd in (1,5):
    fin,mdd,ntr,expo=run_port(SIGNALS["MAIN_jump50_top100"],Hd)
    rec=dict(fin_med={str(c):round(float(np.median(fin[:,i])),4) for i,c in enumerate((.0025,.005,.01))},
        fin_p10_05=round(float(np.percentile(fin[:,1],10)),4),fin_p90_05=round(float(np.percentile(fin[:,1],90)),4),
        mdd_med_05=round(float(np.median(mdd[:,1])),4),ntr_med=int(np.median(ntr)),expo_med=round(float(np.median(expo)),4))
    RES["portfolio"][f"MAIN_h{Hd}"]=rec; print(f"PORT MAIN h{Hd} 8slot30seed: {rec}")
pd.DataFrame(rows).to_csv(f"{OUT}/summary.csv",index=False)
json.dump(RES,open(f"{OUT}/results.json","w"),ensure_ascii=False,indent=1)
print("TRIALS event_cells=16 (8 arms x h1/h5) + random20x2 + port2x30seeds; no other search")
