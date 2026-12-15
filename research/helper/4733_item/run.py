#!/usr/bin/env python3
"""4733 R1 pool split by market-cap quintile (diagnostic only, R1 falsified).
Frozen S9A engine verbatim from 1996: Fri pool main-board C>=3 PIT non-ST
R<9.5% LU40>=6 r20>=0 C[t+10] finite (frozen lookahead disclosed);
t+1 limit-up -> buy t+2 open rel in (-9.5%,+9.5%) 10k lot100; sell en+5
close deferred <=60d if missing/limit-down. 30 seeds single ticket.
Market cap: REAL field, not proxy: fin_bs.csv.gz totalShare (PIT by
pubDate<=Fri) * Fri close. Quintile thresholds per-Friday from main-board
universe finite C>=3 PIT non-ST finite mktcap>0 (PIT). meta.csv has no
share/mktcap field (code,name,ipoDate,outDate,type,status); bs panel has
only isST,amt; cache OHLCV. No parameter search, no selection.
Panel helper942 v3_ext to 2026-12-11 (12-09..11 isST placeholder unverified).
Paper only."""
import os, hashlib, math, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
from datetime import datetime
ITEM=4733
spec=importlib.util.spec_from_file_location("h981",os.path.expanduser("~/workspace/helper981/run.py"))
h=importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel,mdd,stats,weekly_log=h.Panel,h.mdd,h.stats,h.weekly_log
def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()
def tstat(a):
    a=np.asarray(a,float); a=a[np.isfinite(a)]
    if len(a)<2 or a.std(ddof=1)==0: return len(a),float('nan'),float('nan')
    return len(a),float(a.mean()),float(a.mean()/(a.std(ddof=1)/math.sqrt(len(a))))

def main():
    ext=os.path.expanduser('~/workspace/helper942')
    p=Panel(f"{ext}/cache_full5_v3_ext.npz",f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    fin_path=os.path.expanduser('~/workspace/18w-work/data/fin_bs.csv.gz')
    meta_path=os.path.expanduser('~/workspace/18w-work/data/meta.csv')
    print(f"MANIFEST {fin_path} sha256={sha(fin_path)} bytes={os.path.getsize(fin_path)}")
    meta=pd.read_csv(meta_path); print(f"META4733 cols={list(meta.columns)} rows={len(meta)} has_mktcap_or_shares={any(c in meta.columns for c in ('totalShare','liqaShare','mktcap','marketCap'))}")
    a,b=p.di["2021-01-04"],p.di["2026-12-11"]
    dates=p.days[a:b+1]; ret_yrs=np.array([int(x[:4]) for x in dates[1:]])
    print(f"ITEM{ITEM} WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1}")
    ew=np.concatenate([[1.0],np.cumprod(1+p.mret[a+1:b+1])]); ew_w=weekly_log(ew,dates); ew_rets=ew[1:]/ew[:-1]-1
    print(f"EW term_gross={ew[-1]:.4f} mdd={mdd(ew):.4f} seg21-23={np.prod(1+ew_rets[ret_yrs<=2023]):.4f} seg24-26={np.prod(1+ew_rets[ret_yrs>=2024]):.4f} "+" ".join(f"yr{y}={np.prod(1+ew_rets[ret_yrs==y]):.4f}" for y in range(2021,2027)))
    C,O,Cf,R,isST,AMT=p.C,p.O,p.Cf,p.R,p.ISST,p.AMT
    T,N=C.shape; yrs=np.array([int(x[:4]) for x in p.days])
    # --- PIT total shares matrix from fin_bs (pubDate<=day, last published) ---
    fin=pd.read_csv(fin_path,usecols=['code','pubDate','totalShare','liqaShare'])
    print(f"FIN4733 rows={len(fin)} codes={fin.code.nunique()} pubDate {fin.pubDate.min()}..{fin.pubDate.max()} totalShare_nonnull={fin.totalShare.notna().sum()} liqaShare_nonnull={fin.liqaShare.notna().sum()}")
    sym_index={s:i for i,s in enumerate(p.syms)}  # syms like sh600000 ; fin code sh.600000
    days_arr=np.array(p.days)
    shares=np.full((T,N),np.nan); liqa=np.full((T,N),np.nan)
    fin['sym']=fin.code.str.replace('.','',regex=False)
    matched=0
    for sym,g in fin.sort_values('pubDate').groupby('sym'):
        i=sym_index.get(sym)
        if i is None: continue
        matched+=1
        g=g.dropna(subset=['totalShare'])
        if len(g)==0: continue
        idx=np.searchsorted(days_arr,g.pubDate.values,side='left')  # first panel day >=pubDate
        # fill forward from each publication
        vals=np.full(T,np.nan)
        for j,v in zip(idx,g.totalShare.values):
            if j<T: vals[j]=v
        # forward fill
        last=np.nan
        for t in range(T):
            if np.isfinite(vals[t]): last=vals[t]
            shares[t,i]=last
        g2=g.dropna(subset=['liqaShare']); vals2=np.full(T,np.nan)
        idx2=np.searchsorted(days_arr,g2.pubDate.values,side='left')
        for j,v in zip(idx2,g2.liqaShare.values):
            if j<T: vals2[j]=v
        last=np.nan
        for t in range(T):
            if np.isfinite(vals2[t]): last=vals2[t]
            liqa[t,i]=last
    print(f"FIN4733 matched_syms={matched}/{N} shares_finite_cells={np.isfinite(shares).sum()}/{T*N}")
    mktcap=C*shares  # Fri close (finite for pool/universe) * PIT totalShare
    fri=[t for t,x in enumerate(p.days) if datetime.strptime(x,'%Y-%m-%d').weekday()==4]
    entries=[t for t in fri if t>=250 and t+20<T]; ent=np.array(entries); W=len(entries)
    lu40=np.zeros((W,N),dtype=np.int32); ret20=np.full((W,N),np.nan); buyable=np.zeros((W,N),bool)
    for w,f in enumerate(entries):
        thr=np.where(isST[f-40:f],0.048,0.095)
        lu40[w]=(R[f-40:f]>=thr).sum(axis=0); ret20[w]=Cf[f]/Cf[f-20]-1
        buyable[w]=np.isfinite(C[f])&np.isfinite(C[f+10])&(C[f]>=3)&(~isST[f])
    BASE=buyable&(R[ent]<0.095)
    t1_lu=R[ent+1]>=np.where(isST[ent+1],0.048,0.095); jdx=np.arange(N)
    def defer_close(ex):
        ex=ex.copy()
        for _ in range(60):
            bad=(~np.isfinite(C[ex,jdx]))|(R[ex,jdx]<=-0.095)
            if not bad.any(): break
            ex=np.where(bad,np.minimum(ex+1,T-1),ex)
        return ex,np.isfinite(C[ex,jdx])&(R[ex,jdx]>-0.095)
    def build(pool):
        cand={}; fun=dict(sig=0,noopen=0,limdown=0,limup=0,lot0=0,exitvoid=0)
        for w,t in enumerate(entries):
            en=t+2; sig=np.where(pool[w]&np.isfinite(C[t+1])&t1_lu[w])[0]
            fun['sig']+=len(sig); lst=[]
            if len(sig):
                o=O[en]; rel=o/C[t+1]-1
                entry_ok=np.isfinite(o)&(rel>-0.095)&(rel<0.095)
                ex,ok=defer_close(np.full(N,en+5,dtype=np.int32)); ok&=entry_ok
                fun['noopen']+=int(np.sum(~np.isfinite(o[sig]))); fun['limdown']+=int(np.sum(np.isfinite(o[sig])&(rel[sig]<=-0.095)))
                fun['limup']+=int(np.sum(np.isfinite(o[sig])&(rel[sig]>=0.095))); fun['exitvoid']+=int(np.sum(entry_ok[sig]&~ok[sig]))
                for i in sig:
                    if not ok[i]: continue
                    ep=O[en,i]; sh=int(10_000//(ep*100))*100
                    if sh<=0: fun['lot0']+=1; continue
                    lst.append(dict(en=en,ex=int(ex[i]),i=int(i),f=float(sh*ep/10_000),r_entry=float(C[ex[i],i]/ep-1),yr=int(yrs[t]),fri=t,rel_open=float(rel[i])))
            cand[t]=lst
        return cand,fun
    def taken_list(cand,seed):
        rng=np.random.default_rng(seed); taken=[]; free=entries[0]
        for t in entries:
            if t+2<free or t+2>b: continue
            c=cand.get(t,[])
            if not c: continue
            tr=dict(c[int(rng.integers(len(c))) ]); taken.append(tr); free=tr['ex']+1
        return taken
    def equity(taken,cost):
        eq=np.ones(b-a+1); cap=1.0; ti=0; cur=None
        for tt in range(a,b+1):
            while ti<len(taken) and taken[ti]['en']==tt: cur=(taken[ti],cap); ti+=1
            if cur is not None:
                z,base=cur
                if tt<=z['ex']:
                    ep=O[z['en'],z['i']]; eq[tt-a]=base*(1-z['f']+z['f']*Cf[tt,z['i']]/ep)
                    if tt==z['ex']: cap=base*(1+z['f']*(z['r_entry']-cost)); eq[tt-a]=cap; cur=None
                else: cur=None; eq[tt-a]=cap
            else: eq[tt-a]=cap
        return eq
    def summarize(tag,cand,cost,seeds=range(30)):
        eqs=[];ntrs=[]
        for sd in seeds:
            tk=taken_list(cand,sd); eqs.append(equity(tk,cost)); ntrs.append(len(tk))
        eqs=np.array(eqs); tm,t10,t90=stats(eqs[:,-1]); dm,d10,d90=stats([mdd(e) for e in eqs])
        rets=eqs[:,1:]/eqs[:,:-1]-1
        seg={nm:float(np.median([np.prod(1+rets[k,m]) for k in range(len(eqs))])) for nm,m in (("21-23",ret_yrs<=2023),("24-26",ret_yrs>=2024))}
        yr={y:float(np.median([np.prod(1+rets[k,ret_yrs==y]) for k in range(len(eqs))])) for y in range(2021,2027)}
        ts=[];te=[]
        for k in range(len(eqs)):
            lw=weekly_log(eqs[k],dates); ts.append(tstat(lw.values)[2])
            df=pd.concat([lw,ew_w],axis=1,join='inner').dropna(); te.append(tstat((df.iloc[:,0]-df.iloc[:,1]).values)[2])
        print(f"{tag} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} seg21-23={seg['21-23']:.4f} seg24-26={seg['24-26']:.4f} "+" ".join(f"yr{y}={yr[y]:.4f}" for y in yr)+f" weekly_t_self_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f} ntr_med={np.median(ntrs):.1f}")
        return eqs
    def event_stats(tag,cand,cost=0.005):
        ev=[tr for v in cand.values() for tr in v]
        if not ev: print(f"{tag} events=0"); return ev
        wk={t:np.mean([tr['r_entry']-cost for tr in cand[t]]) for t in sorted({tr['fri'] for tr in ev})}
        n,mu,tv=tstat(list(wk.values())); net=np.array([tr['r_entry']-cost for tr in ev])
        print(f"{tag} events={len(ev)} indep_weeks={n} net_mean={net.mean():.4f} net_median={np.median(net):.4f} winrate={np.mean(net>0):.4f} weekly_mean={mu:.4f} weekly_t={tv:.2f}")
        return ev
    S9=BASE&(lu40>=6)&np.isfinite(ret20)&(ret20>=0)
    main_cand,fun=build(S9); ev=event_stats("FUNNEL4733",main_cand)
    print(f"FUNNEL4733 signals={fun['sig']} buyable={len(ev)} skip noopen={fun['noopen']} limdown={fun['limdown']} limup={fun['limup']} lot0={fun['lot0']} exitvoid={fun['exitvoid']} pool_fridays={W} {p.days[entries[0]]}..{p.days[entries[-1]]}")
    # anchor
    anchor={}
    for cost in (0.0025,0.005,0.01):
        anchor[cost]=summarize("R1_ALL4733",main_cand,cost); event_stats(f"EVENT_ALL@{cost:.3%}",main_cand,cost)
    print(f"ANCHOR4733 term_med_0.5pct={np.median(anchor[0.005][:,-1]):.4f} expected_1996=0.0037 match={abs(np.median(anchor[0.005][:,-1])-0.0037)<0.00005}")
    # quintile assignment PIT per Friday
    q_of={}  # (fri,i)->0..4 ; mktcap value
    univ_n=[]; thresh_rows=[]
    for t in entries:
        univ=np.isfinite(C[t])&(C[t]>=3)&(~isST[t])&np.isfinite(mktcap[t])&(mktcap[t]>0)
        vals=mktcap[t][univ]; univ_n.append(int(univ.sum()))
        if len(vals)<50: continue
        qs=np.quantile(vals,[0.2,0.4,0.6,0.8]); thresh_rows.append(qs)
        # assign all finite
        idx=np.where(np.isfinite(mktcap[t])&(mktcap[t]>0))[0]
        qq=np.searchsorted(qs,mktcap[t][idx],side='right')  # 0..4
        for i,q in zip(idx,qq): q_of[(t,int(i))]=int(q)
    print(f"UNIV4733 fridays={W} univ_n_med={np.median(univ_n):.0f} univ_n_min={min(univ_n)} univ_n_max={max(univ_n)} thresh_med_yi="+" ".join(f"{np.median(np.array(thresh_rows)[:,k])/1e8:.2f}" for k in range(4)))
    # event coverage
    ev_q=[]; missing=0
    for tr in ev:
        q=q_of.get((tr['fri'],tr['i']))
        if q is None: missing+=1
        else: ev_q.append((q,tr))
    print(f"COVER4733 events={len(ev)} with_mktcap_q={len(ev_q)} missing_mktcap={missing} missing_share={missing/max(len(ev),1):.4f}")
    for q in range(5):
        sub=[tr for qq,tr in ev_q if qq==q]
        mc=np.array([mktcap[tr['fri'],tr['i']]/1e8 for tr in sub]) if sub else np.array([np.nan])
        print(f"Q{q+1}4733 events={len(sub)} share={len(sub)/max(len(ev_q),1):.4f} mktcap_yi_med={np.nanmedian(mc):.2f} mktcap_yi_p10={np.nanpercentile(mc,10):.2f} mktcap_yi_p90={np.nanpercentile(mc,90):.2f}")
    # stratum cands (missing excluded, disclosed)
    results={}
    for q in range(5):
        cand_q={t:[tr for tr in main_cand.get(t,[]) if q_of.get((t,tr['i']))==q] for t in entries}
        print(f"--- Q{q+1} (Q1=smallest mktcap) ---")
        for cost in (0.0025,0.005,0.01):
            results[(q,cost)]=summarize(f"R1_Q{q+1}4733",cand_q,cost); event_stats(f"EVENT_Q{q+1}@{cost:.3%}",cand_q,cost)
    # random control overall (same as 1996) for P2 control column, 0.5% only + diff t
    rand_cand={}
    for w,t in enumerate(entries):
        en=t+2; lst=[]; sig=np.where(BASE[w]&np.isfinite(C[t+1]))[0]
        if len(sig):
            o=O[en]; rel=o/C[t+1]-1; entry_ok=np.isfinite(o)&(rel>-0.095)&(rel<0.095)
            ex,ok=defer_close(np.full(N,en+5,dtype=np.int32)); ok&=entry_ok
            for i in sig:
                if not ok[i]: continue
                ep=O[en,i]; sh=int(10_000//(ep*100))*100
                if sh<=0: continue
                lst.append(dict(en=en,ex=int(ex[i]),i=int(i),f=float(sh*ep/10_000),r_entry=float(C[ex[i],i]/ep-1),yr=int(yrs[t]),fri=t,rel_open=float(rel[i])))
        rand_cand[t]=lst
    reqs=summarize("RAND4733",rand_cand,0.005)
    # monotonic / small-vs-large event diff weekly? simple event net diff Q1-Q5 and Q1 vs rest
    for label,qs in [("Q1",[0]),("Q5",[4]),("Q2-Q5",[1,2,3,4]),("Q1-Q2",[0,1]),("Q4-Q5",[3,4])]:
        sub=[tr for qq,tr in ev_q if qq in qs]; net=np.array([tr['r_entry']-0.005 for tr in sub])
        print(f"GROUP4733 {label} events={len(sub)} net_mean={net.mean():.4f} net_median={np.median(net):.4f} winrate={np.mean(net>0):.4f}")
    terms_q=[float(np.median(results[(q,0.005)][:,-1])) for q in range(5)]
    print("TERMS_Q4733 "+" ".join(f"Q{q+1}={terms_q[q]:.4f}" for q in range(5))+f" best_q=Q{int(np.argmax(terms_q))+1} all_below_1={all(x<1 for x in terms_q)} monotonic_increasing={all(terms_q[i]<=terms_q[i+1] for i in range(4))} monotonic_decreasing={all(terms_q[i]>=terms_q[i+1] for i in range(4))}")
    checks=[]
    checks.append(("anchor_0.0037",abs(np.median(anchor[0.005][:,-1])-0.0037)<0.00005))
    checks.append(("funnel_eq",fun['sig']==len(ev)+fun['noopen']+fun['limdown']+fun['limup']+fun['lot0']+fun['exitvoid']))
    checks.append(("q_events_plus_missing_eq_all",len(ev_q)+missing==len(ev)))
    checks.append(("q_counts_sum",sum(len([1 for qq,_ in ev_q if qq==q]) for q in range(5))==len(ev_q)))
    checks.append(("cost_monotonic_each_q",all(np.median(results[(q,0.0025)][:,-1])>=np.median(results[(q,0.005)][:,-1])>=np.median(results[(q,0.01)][:,-1]) for q in range(5))))
    for nm,ok in checks: print(f"CHECK4733 {nm}={'PASS' if ok else 'FAIL'}")
    print(f"CHECKS4733 {sum(ok for _,ok in checks)}/{len(checks)} PASS"); assert all(ok for _,ok in checks)
    print("TRIALS4733 0 new parameters; frozen R1 diagnostic split only; quintile thresholds PIT universe, not searched")
    print("FORMAL4733 formal_pass=0 reason=R1 falsified diagnostic; no quintile claimed passing; split-half gate not triggered/no pass claim")
    print("NOTE4733 mktcap=Fri close*totalShare PIT by pubDate (stale between reports, share changes/adjustments unverified); missing mktcap events excluded from strata disclosed above; buyable C[t+10] frozen lookahead; 2026-12-09..11 isST placeholder unverified; delisted final-crash/dividend/minute fill unverified. Paper only.")
    print("DONE4733")
if __name__=="__main__": main()
