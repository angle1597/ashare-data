#!/usr/bin/env python3
"""1273 cold-pool v2 (62 maskA, no eps) delisting / ST-removal boundary sample impact.
Frozen: main-board 3446 incl delisted, PIT isST excl, price>=3, listed>=120d, bad60==0;
elig inner r20 pct>0.6 & off60 pct<=0.2 & amt20 pct<=0.2; gate main EW>MA20 (t-1);
t close entry (lag1), 8 slots hold10 close sell, sealed-LU excl / LD-suspension defer,
pool>free slots random pick. Engine: helper981 Panel+run_cold verbatim import.
Panel helper942 ext to 2026-12-11 (12-09..11 isST placeholder False, amount missing,
unverified). Window 2021-01-04..2026-12-11, 30 seeds, main cost 0.5%.

Definitions frozen for this item (descriptive only, NO new filter/rule):
Delisting proxy: last traded day L_i in panel (traded = C finite & V>0, engine def).
  'stopped' = L_i <= b-60 (b=2026-12-11 idx); L_i may be delisting, long suspension,
  merger/code change or data gap -- not verified against exchange delisting dates.
  Trade delist60: L_i<b and 0<=L_i-entry<=60; delist_hold: entry<=L_i<=exit and L_i<b;
  delist_ever: L_i<b (any horizon). Entry day itself is traded so L_i>=entry always.
ST gaps (trading days, panel-visible only; panel starts 2020-09-28, left-censored;
  isST 2026-12-09..11 placeholder False, right-censored):
  prev_gap = entry - last isST day strictly before entry (None = never in panel);
  next_gap = first isST day strictly after entry - entry (None = none in panel).
  Bins prev 1-20/21-60/61-120/121-250/>250/never; next <=10/<=20/<=60/<=120/ever.
Contribution per closed trade = entcap*(r-cost) (slot capital at entry); per seed the
  closed-trade contributions + unclosed MTM gain sum exactly to terminal-1 (asserted).
Zero-out path: identical picks/slots (asserted), subgroup gross set 0 whole hold,
  cost still deducted at exit -- ex-post accounting, NOT executable.
Exclusion rerun (delist only, uses future info, diagnostic): candidates banned if
  (i) delist60-at-entry (L<b & L-t<=60) or (ii) sym stopped (L<=b-60) at all times;
  slots refill from remaining pool, rng stream changes with pool size.
Pool对照 vs 1125: maskA signal cells 2021-01-04..2026-12-08, 1125 defs
  prior60=isST[sig-60:sig].any, next60=isST[sig+1:sig+61].any (recomputed, asserted
  44/151 of 8439); this item's trade gaps are entry-based (1-day shift vs 1125).
Trials=1 audit, windows predeclared, 0 search. Offline, local npz only. Paper only."""
import os, sys, hashlib, warnings
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
sys.path.insert(0, os.path.expanduser('~/workspace/helper981'))
from run import Panel, run_cold, weekly_log, mdd, stats, COSTS

def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()

def run_cold_log(p,a,b,cost,seed):
    """run_cold copy + entry log + open positions at end; asserted identical eq/trades."""
    rng=np.random.default_rng(seed); K=8
    cap=np.full(K,1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K; entcap=[0.0]*K
    eq=np.zeros(b-a+1); trades=[]; entries=[]
    for t in range(a,b+1):
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j] and ((p.traded[t,i] and not p.dnS[t,i]) or t==b):
                r=p.P[t,i]/p.P[ent[j],i]-1; cap[j]*=(1+r-cost)
                trades.append((ent[j],t,i,float(r),float(entcap[j]))); hold[j]=-1
        if t<b and p.above[t-1]:
            cand=np.where(p.maskA[t-1] & p.traded[t] & ~p.luS[t])[0]
            free=[j for j in range(K) if hold[j]<0]; held={h for h in hold if h>=0}
            cl=[int(i) for i in cand if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                for j,i in zip(free,pick):
                    hold[j]=int(i); ent[j]=t; exd[j]=t+10; entcap[j]=cap[j]
                    entries.append((t,int(i),float(cap[j])))
        v=cap.copy()
        for j in range(K):
            if hold[j]>=0: v[j]=cap[j]*p.P[t,hold[j]]/p.P[ent[j],hold[j]]
        eq[t-a]=v.sum()
    open_pos=[(ent[j],hold[j],float(entcap[j])) for j in range(K) if hold[j]>=0]
    return eq,trades,entries,open_pos

def run_cold_zero(p,a,b,cost,seed,zero_keys):
    """run_cold copy; (entry,sym) in zero_keys: gross 0 whole hold, cap*=(1-cost) at exit."""
    rng=np.random.default_rng(seed); K=8
    cap=np.full(K,1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K; entcap=[0.0]*K
    eq=np.zeros(b-a+1); trades=[]
    for t in range(a,b+1):
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j] and ((p.traded[t,i] and not p.dnS[t,i]) or t==b):
                r=p.P[t,i]/p.P[ent[j],i]-1
                cap[j]*=(1.0-cost) if (ent[j],i) in zero_keys else (1+r-cost)
                trades.append((ent[j],t,i,float(r),float(entcap[j]))); hold[j]=-1
        if t<b and p.above[t-1]:
            cand=np.where(p.maskA[t-1] & p.traded[t] & ~p.luS[t])[0]
            free=[j for j in range(K) if hold[j]<0]; held={h for h in hold if h>=0}
            cl=[int(i) for i in cand if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                for j,i in zip(free,pick):
                    hold[j]=int(i); ent[j]=t; exd[j]=t+10; entcap[j]=cap[j]
        v=cap.copy()
        for j in range(K):
            if hold[j]>=0 and (ent[j],hold[j]) not in zero_keys:
                v[j]=cap[j]*p.P[t,hold[j]]/p.P[ent[j],hold[j]]
        eq[t-a]=v.sum()
    return eq,trades

def run_cold_ban(p,a,b,cost,seed,ban):
    """run_cold copy; ban(t)->bool array over syms excluded from candidates at entry t."""
    rng=np.random.default_rng(seed); K=8
    cap=np.full(K,1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K; entcap=[0.0]*K
    eq=np.zeros(b-a+1); trades=[]
    for t in range(a,b+1):
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j] and ((p.traded[t,i] and not p.dnS[t,i]) or t==b):
                r=p.P[t,i]/p.P[ent[j],i]-1; cap[j]*=(1+r-cost)
                trades.append((ent[j],t,i,float(r),float(entcap[j]))); hold[j]=-1
        if t<b and p.above[t-1]:
            cand=np.where(p.maskA[t-1] & p.traded[t] & ~p.luS[t] & ~ban(t))[0]
            free=[j for j in range(K) if hold[j]<0]; held={h for h in hold if h>=0}
            cl=[int(i) for i in cand if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                for j,i in zip(free,pick):
                    hold[j]=int(i); ent[j]=t; exd[j]=t+10; entcap[j]=cap[j]
        v=cap.copy()
        for j in range(K):
            if hold[j]>=0: v[j]=cap[j]*p.P[t,hold[j]]/p.P[ent[j],hold[j]]
        eq[t-a]=v.sum()
    return eq,trades

def curve_stats(eqs,dates,ret_yrs,ew_w):
    eqs=np.array(eqs); rets=eqs[:,1:]/eqs[:,:-1]-1
    tm,t10,t90=stats(eqs[:,-1]); dm,d10,d90=stats([mdd(e) for e in eqs])
    seg={}; seg10={}; seg90={}
    for nm,m in (("21-23",ret_yrs<=2023),("24-26",ret_yrs>=2024)):
        vals=[np.prod(1+rets[k,m]) for k in range(len(eqs))]
        seg[nm],seg10[nm],seg90[nm]=stats(vals)
    yrs={y:float(np.median([np.prod(1+rets[k,ret_yrs==y]) for k in range(len(eqs))]))
         for y in range(2021,2027)}
    ts=[];te=[]
    for k in range(len(eqs)):
        lw=weekly_log(eqs[k],dates)
        ts.append(lw.values.mean()/(lw.values.std(ddof=1)/np.sqrt(len(lw))))
        df=pd.concat([lw,ew_w],axis=1,join='inner').dropna(); diff=(df.iloc[:,0]-df.iloc[:,1]).values
        te.append(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))))
    med=np.median(eqs,axis=0); r=med[1:]/med[:-1]-1; roll={}
    for y0 in range(2021,2025):
        m=(ret_yrs>=y0)&(ret_yrs<=y0+1); roll[f"{y0}-{y0+1}"]=float(np.prod(1+r[m]))
    return dict(term=(tm,t10,t90),tmin=float(eqs[:,-1].min()),tmax=float(eqs[:,-1].max()),
                mdd=(dm,d10,d90),seg=seg,seg10=seg10,seg90=seg90,yrs=yrs,
                t_self=float(np.median(ts)),t_ew=float(np.median(te)),roll=roll)

def fmt_curve(tag,s,extra=""):
    tm,t10,t90=s['term']; dm,d10,d90=s['mdd']
    return (f"{tag} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} min={s['tmin']:.4f} max={s['tmax']:.4f} "
            f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
            f"seg21-23={s['seg']['21-23']:.4f} seg21-23_p10={s['seg10']['21-23']:.4f} seg21-23_p90={s['seg90']['21-23']:.4f} "
            f"seg24-26={s['seg']['24-26']:.4f} seg24-26_p10={s['seg10']['24-26']:.4f} seg24-26_p90={s['seg90']['24-26']:.4f} "
            +" ".join(f"yr{y}={s['yrs'][y]:.4f}" for y in range(2021,2027))
            +f" weekly_t_self_med={s['t_self']:.2f} vsEW_t_med={s['t_ew']:.2f} "
            +" ".join(f"roll{k}={v:.4f}" for k,v in s['roll'].items())+extra)

def main():
    ext=os.path.expanduser('~/workspace/helper942')
    p=Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST1273 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a=p.di["2021-01-04"]; b=p.di["2026-12-11"]; dates=p.days[a:b+1]; ret_dates=dates[1:]
    ret_yrs=np.array([int(x[:4]) for x in ret_dates]); T,N=p.traded.shape
    print(f"WINDOW1273 {dates[0]}..{dates[-1]} ndays={b-a+1} nrets={len(ret_dates)} main={int(p.main.sum())} panel={p.days[0]}..{p.days[-1]} T={T}")
    print("CONV1273 cold-v2=62 maskA no-eps; gate EW>MA20 t-1; t close entry lag1; 8slot hold10 close; sealedLU excl/LD-susp defer; pool>free rng.choice; "
          "delist proxy L=last traded day in panel (C finite & V>0); stopped=L<=b-60; prev_gap=entry-lastST_before_entry; next_gap=firstST_after_entry-entry; "
          "contrib=entcap*(r-cost) sums to terminal-1 with unclosed MTM (asserted); zero-out=same picks gross0 cost kept; excl rerun uses future info diagnostic; trials=1 descriptive")
    ew=np.concatenate([[1.0],np.cumprod(1+p.mret[a+1:b+1])]); ew_w=weekly_log(ew,dates)
    print(f"EW1273 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)} weekly_t_self={ew_w.values.mean()/(ew_w.values.std(ddof=1)/np.sqrt(len(ew_w))):.2f}")
    def factors(eqs,keys):
        rets=eqs[:,1:]/eqs[:,:-1]-1; out={}
        for k in sorted(set(keys)):
            m=np.array([x==k for x in keys]); out[k]=np.prod(1+rets[:,m],axis=1)
        return out
    ew_y=factors(ew[None,:],[x[:4] for x in ret_dates])
    print("EWYEAR1273 "+" ".join(f"yr{y}={ew_y[str(y)][0]:.4f}" for y in range(2021,2027)))
    store={}
    for cost in COSTS:
        eqs=[]; ntr=[]; alltr=[]
        for sd in range(30):
            eq,tr=run_cold(p,a,b,cost,sd); eqs.append(eq); ntr.append(len(tr)); alltr.append(tr)
        eqs=np.array(eqs); store[cost]=(eqs,alltr)
        s=curve_stats(eqs,dates,ret_yrs,ew_w)
        print(fmt_curve(f"CURVE1273 cold cost={cost:.3%}",s,
              f" ntr_med={np.median(ntr):.1f} ntr_seed0={ntr[0]} ntr_min={min(ntr)} ntr_max={max(ntr)}"))
    eqs,alltr=store[0.005]; cost=0.005
    tm=float(np.median(eqs[:,-1])); ntr_med=float(np.median([len(t) for t in alltr]))
    print(f"ANCHOR1273 term_med_0.5={tm:.4f} expected~1.9978 diff={tm-1.9978:+.4f} ntr_med={ntr_med:.1f} expected~686.0 ntr_seed0={len(alltr[0])} expected~687")
    assert abs(tm-1.9978)<5e-5 and ntr_med==686.0 and len(alltr[0])==687
    reqs=[]; rntr=[]
    for sd in range(30):
        eq,tr=run_cold(p,a,b,0.005,sd,rand=True); reqs.append(eq); rntr.append(len(tr))
    rs=curve_stats(np.array(reqs),dates,ret_yrs,ew_w)
    print(fmt_curve("RAND1273 elig-random cost=0.500%",rs,f" ntr_med={np.median(rntr):.1f}"))
    # ---- panel delisting proxy / ST censoring facts ----
    last=np.full(N,-1); first=np.full(N,-1)
    for i in range(N):
        idx=np.where(p.traded[:,i])[0]
        if len(idx): last[i]=idx[-1]; first[i]=idx[0]
    stopped=np.where((last>=0)&(last<=b-60))[0]
    from collections import Counter
    yrs_stop=Counter(p.days[last[i]][:4] for i in stopped)
    cf_last=np.array([p.Cf[last[i],i] for i in stopped])
    r_last20=np.array([p.P[last[i],i]/p.P[max(last[i]-20,0),i]-1 for i in stopped])
    bad_last20=int(sum(int(p.bad[max(last[i]-20,0):last[i]+1,i].sum()) for i in stopped))
    print(f"PANEL1273 syms={N} last_traded_eq_b={int((last==b).sum())} last_lt_b_traded={int(((last>=0)&(last<b)).sum())} never_traded={int((last<0).sum())} "
          f"stopped_L_le_b-60={len(stopped)} stopped_by_last_year="+" ".join(f"{y}:{yrs_stop[y]}" for y in sorted(yrs_stop))
          +f" stopped_Cf_last_lt3={int((cf_last<3).sum())} lt1={int((cf_last<1).sum())} Cf_last_med={np.median(cf_last):.4f} "
          f"P_ret_last20_med={np.median(r_last20):.4f} p10={np.percentile(r_last20,10):.4f} min={r_last20.min():.4f} bad_cells_last20_sum={bad_last20} "
          f"stopped_everST={int(p.ISST[:,stopped].any(0).sum())} stopped_ST_at_L={int(sum(bool(p.ISST[last[i],i]) for i in stopped))}")
    print(f"STCENSOR1273 isST_count {p.days[b-3]}={int(p.ISST[b-3].sum())} {p.days[b-2]}={int(p.ISST[b-2].sum())} {p.days[b-1]}={int(p.ISST[b-1].sum())} {p.days[b]}={int(p.ISST[b].sum())} "
          f"panel_start={p.days[0]} isST_day0={int(p.ISST[0].sum())} everST_syms={int(p.ISST.any(0).sum())}")
    # ST gap matrices (panel-visible)
    idx_grid=np.arange(T)[:,None]
    last_st_before=np.full((T,N),-10**9)
    cur=np.full(N,-10**9)
    for t in range(T):
        last_st_before[t]=cur
        cur=np.where(p.ISST[t],t,cur)
    first_st_after=np.full((T,N),10**9)
    cur=np.full(N,10**9)
    for t in range(T-1,-1,-1):
        first_st_after[t]=cur
        cur=np.where(p.ISST[t],t,cur)
    def classify(ent,ex,i):
        L=int(last[i]); pg=ent-int(last_st_before[ent,i]); ng=int(first_st_after[ent,i])-ent
        return dict(ent=ent,ex=ex,i=i,L=L,dL=L-ent,
                    prev_gap=(pg if pg<10**8 else None),next_gap=(ng if ng<10**8 else None))
    # entries log + contribution identity
    all_entries=[]; contrib_tot=[]
    for sd in range(30):
        eq2,tr2,ent2,open2=run_cold_log(p,a,b,cost,sd)
        assert np.array_equal(eqs[sd],eq2) and tr2==alltr[sd]
        all_entries.append(ent2)
        # contribution identity: closed sum + unclosed MTM gain == eq[-1]-1 (slot telescoping)
        ct=sum(cap*(r-cost) for _,_,_,r,cap in tr2); contrib_tot.append(ct)
        uncl=sum(cap*(p.P[b,i]/p.P[e,i]-1) for e,i,cap in open2)
        assert abs(ct+uncl-(eq2[-1]-1))<1e-9,(sd,ct,uncl,eq2[-1])
        assert len(ent2)==len(tr2)+len(open2)
    print(f"ENTRIES1273 entries_med={np.median([len(e) for e in all_entries]):.1f} closed_med={ntr_med:.1f} "
          f"unclosed_at_end_med={np.median([len(e)-len(alltr[sd]) for sd,e in enumerate(all_entries)]):.1f} "
          f"contrib_sum_med={np.median(contrib_tot):.4f} contrib_identity_assert=closed_sum+unclosed_MTM_gain==terminal-1 30/30 logcopy_assert=eq+trades identical 30/30")
    recs=[]
    for sd in range(30):
        for ent,ex,i,r,cap in alltr[sd]:
            d=classify(ent,ex,i); d.update(sd=sd,r=r,cap=cap,contrib=cap*(r-cost)); recs.append(d)
    def group_line(tag,name,sel):
        ns=[];sh=[];ct=[];gm=[];win=[]
        for sd in range(30):
            sub=[x for x in recs if x['sd']==sd and sel(x)]; n_all=len(alltr[sd])
            ns.append(len(sub)); sh.append(len(sub)/n_all); ct.append(sum(x['contrib'] for x in sub))
            gm.append(np.mean([x['r'] for x in sub]) if sub else np.nan)
            win.append(np.mean([x['r']-cost>0 for x in sub]) if sub else np.nan)
        uniq={(x['ent'],x['i']) for x in recs if sel(x)}; usym={x['i'] for x in recs if sel(x)}
        def ms(v,f="{:.4f}"):
            v=np.array(v,float); v=v[np.isfinite(v)]
            return (f.format(np.median(v))+"/"+f.format(np.percentile(v,10))+"/"+f.format(np.percentile(v,90))) if len(v) else "nan"
        print(f"{tag} {name} n_med/p10/p90={ms(ns,'{:.1f}')} n_min={min(ns)} n_max={max(ns)} share_closed_med={np.median(sh):.4f} "
              f"contrib_med/p10/p90={ms(ct)} gross_mean_med={ms(gm)} net_win_med={ms(win)} uniq_entries_pooled={len(uniq)} uniq_syms={len(usym)}")
        return sel
    print("GROUP1273 cols: n/share/contrib/gross_mean/net_win are per-seed (30 seeds) median/p10/p90; contrib=entcap*(r-0.5%) additive to terminal-1")
    group_line("DELIST1273","hold_L_in_[entry,exit]_L<b",lambda x:x['L']<b and x['ent']<=x['L']<=x['ex'])
    group_line("DELIST1273","dL<=60_L<b",lambda x:x['L']<b and x['dL']<=60)
    group_line("DELIST1273","dL<=60_L<=b-60",lambda x:x['L']<=b-60 and x['dL']<=60)
    group_line("DELIST1273","dL_61-250_L<b",lambda x:x['L']<b and 61<=x['dL']<=250)
    group_line("DELIST1273","ever_L<b",lambda x:x['L']<b)
    dl=[x for x in recs if x['L']<b]
    print(f"DELIST1273 ever_dL_min={min(x['dL'] for x in dl)} dL_p10_pooled={np.percentile([x['dL'] for x in dl],10):.1f} dL_med_pooled={np.median([x['dL'] for x in dl]):.1f} "
          f"nearest_unique=" + ",".join(f"{p.syms[x['i']]}@{p.days[x['ent']]}->L{p.days[x['L']]}(dL{x['dL']},r{x['r']:.4f})"
          for x in sorted({(x['ent'],x['i']):x for x in dl}.values(),key=lambda x:x['dL'])[:5]))
    for lo,hi in [(1,20),(21,60),(61,120),(121,250)]:
        group_line("PREVST1273",f"prev_gap_{lo}-{hi}",lambda x,lo=lo,hi=hi:x['prev_gap'] is not None and lo<=x['prev_gap']<=hi)
    group_line("PREVST1273","prev_gap_>250",lambda x:x['prev_gap'] is not None and x['prev_gap']>250)
    group_line("PREVST1273","prev_never_panel",lambda x:x['prev_gap'] is None)
    group_line("PREVST1273","prev_gap<=60",lambda x:x['prev_gap'] is not None and x['prev_gap']<=60)
    group_line("PREVST1273","prev_gap<=120",lambda x:x['prev_gap'] is not None and x['prev_gap']<=120)
    group_line("PREVST1273","prev_ever_panel",lambda x:x['prev_gap'] is not None)
    group_line("NEXTST1273","next_gap<=10",lambda x:x['next_gap'] is not None and x['next_gap']<=10)
    group_line("NEXTST1273","during_hold_entry<firstST<=exit",lambda x:x['next_gap'] is not None and x['ent']+x['next_gap']<=x['ex'])
    group_line("NEXTST1273","next_gap<=20",lambda x:x['next_gap'] is not None and x['next_gap']<=20)
    group_line("NEXTST1273","next_gap<=60",lambda x:x['next_gap'] is not None and x['next_gap']<=60)
    group_line("NEXTST1273","next_gap<=120",lambda x:x['next_gap'] is not None and x['next_gap']<=120)
    group_line("NEXTST1273","next_ever_panel",lambda x:x['next_gap'] is not None)
    group_line("NEXTST1273","ST_on_entry_day",lambda x:bool(p.ISST[x['ent'],x['i']]))
    # unique-event detail for small groups
    for name,sel in [("prev_gap<=60",lambda x:x['prev_gap'] is not None and x['prev_gap']<=60),
                     ("next_gap<=10",lambda x:x['next_gap'] is not None and x['next_gap']<=10)]:
        u=sorted({(x['ent'],x['i']):x for x in recs if sel(x)}.values(),key=lambda x:x['ent'])
        print(f"EVENTS1273 {name} uniq={len(u)} "+" ".join(
            f"{p.syms[x['i']]}@{p.days[x['ent']]}(r{x['r']:.4f},prev{x['prev_gap']},next{x['next_gap']})" for x in u))
    # pool-level对照 1125 + delist cells
    sig_hi=p.di["2026-12-08"]
    rows,cols=np.where(p.maskA[a-1:sig_hi+1]); sig=rows+a-1
    pgap=sig-last_st_before[sig,cols]; ngap=first_st_after[sig,cols]-sig
    prior60=int((pgap<=60).sum()); prior20=int((pgap<=20).sum())
    next60=int((ngap<=60).sum()); next20=int((ngap<=20).sum())
    print(f"POOL1273 maskA_cells_sig_{p.days[a-1]}..{p.days[sig_hi]} n={len(cols)} uniq_syms={len(np.unique(cols))} "
          f"ST_prior20={prior20} ST_prior60={prior60} ({prior60/len(cols):.4f}) ST_next20={next20} ST_next60={next60} ({next60/len(cols):.4f}) "
          f"1125对照 prior60=44/8439 next60=151/8439")
    assert len(cols)==8439 and prior60==44 and next60==151
    rows2,cols2=np.where(p.maskA[a-1:b]); sig2=rows2+a-1; ent2=sig2+1
    dLp=last[cols2]-ent2; m_dl=last[cols2]<b
    rows3,cols3=np.where(p.elig[a-1:b]); ent3=rows3+a; dLe=last[cols3]-ent3; m_e=last[cols3]<b
    print(f"POOL1273 maskA_cells_fullwindow n={len(cols2)} cells_L<b={int(m_dl.sum())} cells_dL<=60_L<b={int(((dLp<=60)&m_dl).sum())} "
          f"min_dL_L<b={int(dLp[m_dl].min())} elig_cells={len(cols3)} elig_cells_L<b={int(m_e.sum())} elig_cells_dL<=60_L<b={int(((dLe<=60)&m_e).sum())}")
    # zero-out paths
    for name,sel in [("delist60",lambda x:x['L']<b and x['dL']<=60),
                     ("delist_ever",lambda x:x['L']<b),
                     ("prev_gap<=60",lambda x:x['prev_gap'] is not None and x['prev_gap']<=60),
                     ("prev_gap<=120",lambda x:x['prev_gap'] is not None and x['prev_gap']<=120),
                     ("next_gap<=60",lambda x:x['next_gap'] is not None and x['next_gap']<=60)]:
        zeqs=[]
        for sd in range(30):
            keys={(x['ent'],x['i']) for x in recs if x['sd']==sd and sel(x)}
            zeq,ztr=run_cold_zero(p,a,b,cost,sd,keys)
            assert [(t[0],t[1],t[2]) for t in ztr]==[(t[0],t[1],t[2]) for t in alltr[sd]]
            zeqs.append(zeq)
        zs=curve_stats(np.array(zeqs),dates,ret_yrs,ew_w)
        ratio=np.array(zeqs)[:,-1]/eqs[:,-1]
        print(fmt_curve(f"ZERO1273 {name} cost=0.500%",zs,
              f" term_ratio_zeroed_over_orig_med={np.median(ratio):.4f} picks_assert=identical 30/30"))
    # exclusion reruns (future info, diagnostic)
    ban60=lambda t:(last<b)&(last-t<=60)&(last>=t)
    beqs=[];bntr=[]
    for sd in range(30):
        eq,tr=run_cold_ban(p,a,b,cost,sd,ban60); beqs.append(eq); bntr.append(len(tr))
    bs_=curve_stats(np.array(beqs),dates,ret_yrs,ew_w)
    print(fmt_curve("EXCL1273 ban_delist60_at_entry cost=0.500%",bs_,
          f" ntr_med={np.median(bntr):.1f} identical_to_orig={bool(np.array_equal(np.array(beqs),eqs))}"))
    stopped_mask=np.zeros(N,bool); stopped_mask[stopped]=True
    beqs=[];bntr=[]
    for sd in range(30):
        eq,tr=run_cold_ban(p,a,b,cost,sd,lambda t:stopped_mask); beqs.append(eq); bntr.append(len(tr))
    bs_=curve_stats(np.array(beqs),dates,ret_yrs,ew_w)
    print(fmt_curve("EXCL1273 ban_stopped_syms_L<=b-60 cost=0.500%",bs_,
          f" ntr_med={np.median(bntr):.1f} banned_syms={len(stopped)}"))
    print("TRIALS1273 trials=1 audit; predeclared windows prev/next 20/60/120/250, delist hold/60/ever, zero-out 5 groups, excl rerun 2; 0 new parameters, 0 search, no new filter/rule; "
          "rule frozen 62 maskA, engine 981, panel 942 ext; hist ~15000 param-set selection bias not removed")
    print("NOTE1273 delist proxy L=last traded day, not verified vs exchange delisting dates (long suspension/merger/code-change/data-gap indistinguishable); "
          "final-crash completeness unverified: Cf ffill after L, engine P clips |R|>25% days to 0 (bad), slot held into delisting would stick to window end (0 cases); "
          "fixed 3446 sym set construction/survivorship unverified (77 never traded in panel, staggered first-trade, pre-panel delisted coverage unverified); "
          "ST gaps panel-visible only (left-censor 2020-09-28, isST placeholder False 2026-12-09..11 right-censor, amount missing unverified); "
          "zero-out/excl are ex-post diagnostics using future info, NOT executable filters; seeds overlap, not independent; pseudo-OOS. Paper only, no orders.")
    print("DONE1273")

if __name__=="__main__":
    main()
