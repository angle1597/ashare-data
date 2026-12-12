#!/usr/bin/env python3
"""1206 limit-up unfillable audit for epscold. Candidate mask_eps[t-1]&traded[t],
baseline excludes luS[t] (sealed limit-up proxy). Audit yearly excluded share,
event counterfactual (delayed to next buyable close, labelled approx), and
portfolio reruns: base / delayed-queue (luS picks reserved, entry at first
traded&~luS close s>t, exit s+10 dnS-deferred) / naive-include at t close
(INVALID unfillable upper bound, diagnostic only). Anchors epscold
2.3912/1.9868/1.3652 asserted. 30 seeds, panel 942 ext to 2026-12-11,
window 2021-01-04..2026-12-11, costs .25/.5/1%. trials=1, 0 new params
(delay rule is audit convention, not searched). Paper only."""
import os,sys,hashlib,warnings,importlib.util
warnings.filterwarnings('ignore')
if os.path.isdir('/tmp/pylibs'): sys.path.insert(0,'/tmp/pylibs')
import numpy as np,pandas as pd
spec=importlib.util.spec_from_file_location("eng981",os.path.expanduser("~/workspace/helper981/run.py"))
eng=importlib.util.module_from_spec(spec);spec.loader.exec_module(eng)
def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()
def med(v): return float(np.median(np.asarray(v,float)))
def pct(v,q): return float(np.percentile(np.asarray(v,float),q))
def q3(v): return med(v),pct(v,10),pct(v,90)

def next_buyable(p,t,i,b):
    s=t+1
    while s<=b and not (p.traded[s,i] and not p.luS[s,i]): s+=1
    return s if s<=b else None
def exit_day(p,en,i,b):
    x=min(en+10,b)
    while x<b and not (p.traded[x,i] and not p.dnS[x,i]): x+=1
    return x

def run_variant(p,mask,a,b,cost,seed,mode):
    rng=np.random.default_rng(seed);K=8
    cap=np.full(K,1.0/K);hold=[-1]*K;ent=[0]*K;exd=[0]*K;pend=[-1]*K
    eq=np.zeros(b-a+1);trades=[];lu_picks=[]
    for t in range(a,b+1):
        for j in range(K):
            i=hold[j]
            if i>=0 and pend[j]>=0 and t>=pend[j]: ent[j]=pend[j];exd[j]=pend[j]+10;pend[j]=-1
            if i>=0 and pend[j]<0 and t>=exd[j] and ((p.traded[t,i] and not p.dnS[t,i]) or t==b):
                r=p.P[t,i]/p.P[ent[j],i]-1;cap[j]*=(1+r-cost)
                trades.append((ent[j],t,i,float(r)));hold[j]=-1
        if t<b and p.above[t-1]:
            base=mask[t-1]&p.traded[t]
            cand=np.where(base if mode!='base' else base&~p.luS[t])[0]
            free=[j for j in range(K) if hold[j]<0];held={h for h in hold if h>=0}
            cl=[int(i) for i in cand if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                for j,i in zip(free,pick):
                    hold[j]=int(i);ent[j]=t;exd[j]=t+10;pend[j]=-1
                    if p.luS[t,i]:
                        lu_picks.append((t,int(i)))
                        if mode=='delayed':
                            s=next_buyable(p,t,i,b)
                            if s is None: pend[j]=b+1  # never fills, cash to end
                            else: pend[j]=s
        v=cap.copy()
        for j in range(K):
            if hold[j]>=0 and pend[j]<0: v[j]=cap[j]*p.P[t,hold[j]]/p.P[ent[j],hold[j]]
            elif hold[j]>=0 and pend[j]>=0 and t>=pend[j]: v[j]=cap[j]*p.P[t,hold[j]]/p.P[pend[j],hold[j]]
        eq[t-a]=v.sum()
    return eq,trades,lu_picks

def main():
    ext=os.path.expanduser('~/workspace/helper942')
    p=eng.Panel(f"{ext}/cache_full5_v3_ext.npz",f"{ext}/bs_aligned_v3_ext.npz")
    fin_path=os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files+[fin_path]: print(f"MANIFEST1206 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a=p.di["2021-01-04"];b=p.di["2026-12-11"]
    dates=p.days[a:b+1];ret_yrs=np.array([int(x[:4]) for x in dates[1:]])
    print(f"WINDOW1206 {dates[0]}..{dates[-1]} ndays={b-a+1} panel={p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())} placeholder_2026-12-09..11_isST_False_unverified")
    print("CONV1206 epscold mask_eps[t-1]&traded[t]&~luS[t] base (luS=traded&R>=0.095&Cf>=Hf*0.999 sealed proxy,981); gate above[t-1],8slot hold10 close,dnS defer; delayed-queue=pool incl luS,luS pick slot reserved cash,entry first traded&~luS close s>t (approx fill,queue priority unverified),exit s+10; naive=pool incl luS entry t close INVALID unfillable diagnostic; event delayed same s/exit,ideal=t close hold10; trials=1 audit,0 searched params")
    fin=pd.read_parquet(fin_path,columns=['code','pubDate','epsTTM'])
    fin['epsTTM']=pd.to_numeric(fin['epsTTM'],errors='coerce');fin['pubDate']=fin['pubDate'].astype(str)
    fin=fin.sort_values(['code','pubDate'])
    days_arr=np.array(p.days);eps=np.full((p.T,p.N),np.nan);sym_idx={s:i for i,s in enumerate(p.syms)}
    for code,g in fin.groupby('code'):
        sym=code.replace('.','')
        if sym not in sym_idx: continue
        k=np.searchsorted(g['pubDate'].values,days_arr,side='right')-1
        vals=g['epsTTM'].values.astype(float)
        eps[:,sym_idx[sym]]=np.where(k>=0,vals[np.maximum(k,0)],np.nan)
    mask_eps=p.maskA&np.isfinite(eps)&(eps>0)
    print(f"POOL1206 maskA_cells_window={int(p.maskA[a:b+1].sum())} eps_cells={int(mask_eps[a:b+1].sum())}")
    ew=np.concatenate([[1.0],np.cumprod(1+p.mret[a+1:b+1])]);ew_w=eng.weekly_log(ew,dates)
    print(f"EW1206 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")
    eng.summarize("mainboardEW",ew[None,:],dates,ret_yrs,ew_w)

    # ---- yearly pool audit (gate-open entry days primary; all days check) ----
    years=list(range(2021,2027))
    ev={y:dict(ideal=[],delayed=[],filled=[],delay=[],never=0) for y in years}
    for scope in ("gate","all"):
        for y in years+[0]:
            pre=tr=lu=nt=days=days_lu=0
            for t in range(a,b):
                if y and int(p.days[t][:4])!=y: continue
                if scope=="gate" and not p.above[t-1]: continue
                m=mask_eps[t-1];days+=1
                pre+=int(m.sum());tr+=int((m&p.traded[t]).sum());lu+=int((m&p.traded[t]&p.luS[t]).sum())
                nt+=int((m&~p.traded[t]).sum());days_lu+=int(bool((m&p.traded[t]&p.luS[t]).any()))
            print(f"POOL1206 scope={scope} yr={y or 'ALL'} entry_days={days} mask_prev_cells={pre} traded_cells={tr} luS_excluded={lu} luS_share_of_traded={lu/tr if tr else float('nan'):.4f} luS_share_of_mask={lu/pre if pre else float('nan'):.4f} nottraded={nt} nottraded_share={nt/pre if pre else float('nan'):.4f} days_with_luS={days_lu} days_with_luS_share={days_lu/days if days else float('nan'):.4f} avg_traded_per_day={tr/days if days else float('nan'):.2f} avg_luS_per_day={lu/days if days else float('nan'):.2f}")
    # event returns gate scope
    for t in range(a,b):
        if not p.above[t-1]: continue
        y=int(p.days[t][:4]);m=mask_eps[t-1]&p.traded[t]
        for i in np.where(m&~p.luS[t])[0]:
            x=exit_day(p,t,int(i),b);ev[y]['filled'].append(p.P[x,i]/p.P[t,i]-1)
        for i in np.where(m&p.luS[t])[0]:
            i=int(i);x=exit_day(p,t,i,b);ev[y]['ideal'].append(p.P[x,i]/p.P[t,i]-1)
            s=next_buyable(p,t,i,b)
            if s is None: ev[y]['never']+=1;continue
            ev[y]['delay'].append(s-t);xs=exit_day(p,s,i,b)
            ev[y]['delayed'].append(p.P[xs,i]/p.P[s,i]-1)
    for y in years+[0]:
        if y: d=ev[y]
        else: d={k:(sum((ev[yy][k] for yy in years),[]) if isinstance(ev[years[0]][k],list) else sum(ev[yy][k] for yy in years)) for k in ev[years[0]]}
        idl=np.array(d['ideal']);dly=np.array(d['delayed']);fil=np.array(d['filled']);dl=np.array(d['delay'],float)
        # paired ideal for delayed subset: first len(dly) not valid if never interleaved; recompute diff approx via means labelled
        print(f"EVENT1206 yr={y or 'ALL'} n_luS={len(idl)} n_delayed_filled={len(dly)} never_buyable_before_end={d['never']} n_filled_pool={len(fil)} delay_days_med={med(dl) if len(dl) else float('nan'):.1f} delay_mean={np.mean(dl) if len(dl) else float('nan'):.2f} delay_p90={pct(dl,90) if len(dl) else float('nan'):.1f} delay_max={dl.max() if len(dl) else float('nan'):.0f} share_delay1={np.mean(dl==1) if len(dl) else float('nan'):.4f} ideal_gross_med={med(idl) if len(idl) else float('nan'):.4f} ideal_mean={np.mean(idl) if len(idl) else float('nan'):.4f} delayed_gross_med={med(dly) if len(dly) else float('nan'):.4f} delayed_mean={np.mean(dly) if len(dly) else float('nan'):.4f} filled_gross_med={med(fil) if len(fil) else float('nan'):.4f} filled_mean={np.mean(fil) if len(fil) else float('nan'):.4f} delayed_minus_filled_mean={np.mean(dly)-np.mean(fil) if len(dly) and len(fil) else float('nan'):+.4f} delayed_minus_ideal_mean={np.mean(dly)-np.mean(idl) if len(dly) and len(idl) else float('nan'):+.4f} delayed_win={np.mean(dly>0) if len(dly) else float('nan'):.4f} filled_win={np.mean(fil>0) if len(fil) else float('nan'):.4f}")
    # paired delayed-ideal exact
    diffs=[];diffs_y={y:[] for y in years}
    for t in range(a,b):
        if not p.above[t-1]: continue
        y=int(p.days[t][:4]);m=mask_eps[t-1]&p.traded[t]&p.luS[t]
        for i in np.where(m)[0]:
            i=int(i);s=next_buyable(p,t,i,b)
            if s is None: continue
            ri=p.P[exit_day(p,t,i,b),i]/p.P[t,i]-1;rd=p.P[exit_day(p,s,i,b),i]/p.P[s,i]-1
            diffs.append(rd-ri);diffs_y[y].append(rd-ri)
    for y in years:
        d=np.array(diffs_y[y]);print(f"PAIRED1206 yr={y} n={len(d)} delayed_minus_ideal_med={med(d) if len(d) else float('nan'):+.4f} mean={np.mean(d) if len(d) else float('nan'):+.4f} p10={pct(d,10) if len(d) else float('nan'):+.4f} p90={pct(d,90) if len(d) else float('nan'):+.4f}")
    d=np.array(diffs);print(f"PAIRED1206 yr=ALL n={len(d)} delayed_minus_ideal_med={med(d):+.4f} mean={np.mean(d):+.4f} p10={pct(d,10):+.4f} p90={pct(d,90):+.4f}")

    # ---- portfolio reruns ----
    exp={0.0025:2.3912,0.005:1.9868,0.01:1.3652}
    store={}
    for cost in eng.COSTS:
        store[cost]={}
        for mode in ("base","delayed","naive"):
            eqs=[];ntr=[];nlu=[];lu_y={y:[] for y in years}
            for sd in range(30):
                eq,tr,lp=run_variant(p,mask_eps,a,b,cost,sd,mode)
                eqs.append(eq);ntr.append(len(tr));nlu.append(len(lp))
                for y in years: lu_y[y].append(sum(1 for t,i in lp if int(p.days[t][:4])==y))
            eqs=np.array(eqs);store[cost][mode]=eqs
            tm,t10,t90=q3(eqs[:,-1]);dm,d10,d90=q3([eng.mdd(e) for e in eqs])
            if mode=="base": assert abs(tm-exp[cost])<5e-5,(cost,tm)
            print(f"LEG1206 {mode} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} ntr_med={med(ntr):.1f} luS_picks_med={med(nlu):.1f} luS_picks_min={min(nlu)} luS_picks_max={max(nlu)} luS_pick_share_med={med(np.array(nlu)/np.maximum(ntr,1)):.4f} seeds_gt1={int((eqs[:,-1]>1).sum())}/30 seeds_ge2={int((eqs[:,-1]>=2).sum())}/30"+(f" expected={exp[cost]:.4f}" if mode=="base" else ""))
            print(f"LUPICK1206 {mode} cost={cost:.3%} by_entry_year_med="+"/".join(f"{y}:{med(lu_y[y]):.1f}" for y in years))
        base=store[cost]["base"]
        for mode in ("delayed","naive"):
            e=store[cost][mode];ratio=e[:,-1]/base[:,-1]
            print(f"CMP1206 {mode}_vs_base cost={cost:.3%} term_ratio_medfac={med(e[:,-1])/med(base[:,-1]):.4f} paired_ratio_med={med(ratio):.4f} p10={pct(ratio,10):.4f} p90={pct(ratio,90):.4f} seeds_ge_base={int((e[:,-1]>=base[:,-1]).sum())}/30 logdiff_med={med(np.log(e[:,-1]/base[:,-1])):+.4f}")
    print("ASSERT1206 epscold base 0.25/0.5/1%=2.3912/1.9868/1.3652 match 4dp")
    for mode in ("base","delayed","naive"):
        eng.summarize(f"epscold-{mode} cost=0.500%",store[0.005][mode],dates,ret_yrs,ew_w)
    # paired weekly t vs base and EW already in summarize vsEW
    for mode in ("delayed","naive"):
        ts=[]
        for k in range(30):
            lw=eng.weekly_log(store[0.005][mode][k],dates);rw=eng.weekly_log(store[0.005]["base"][k],dates)
            df=pd.concat([lw,rw],axis=1,join='inner').dropna();dd=(df.iloc[:,0]-df.iloc[:,1]).values
            ts.append(dd.mean()/(dd.std(ddof=1)/np.sqrt(len(dd))))
        print(f"WEEKT1206 {mode}_vs_base paired_weekly_logdiff_t_med={med(ts):.2f} p10={pct(ts,10):.2f} p90={pct(ts,90):.2f} nweeks={len(df)}")
    # random control anchor-ish: orig elig rand cold 0.5 (engine rand pool, label)
    p.maskA=p.maskA  # unchanged orig
    reqs=[]
    for sd in range(30):
        eq,_=eng.run_cold(p,a,b,0.005,sd,rand=True);reqs.append(eq)
    reqs=np.array(reqs);print(f"RAND1206 rand-cold-elig cost=0.500% term_med={med(reqs[:,-1]):.4f} p10={pct(reqs[:,-1],10):.4f} p90={pct(reqs[:,-1],90):.4f} mdd_med={med([eng.mdd(e) for e in reqs]):.4f} (engine rand pool unfiltered elig,not tradable control)")
    eng.summarize("rand-cold cost=0.500%",reqs,dates,ret_yrs,ew_w)
    print("TRIALS1206 trials=1; audit only,0 searched parameters,delay/naive are declared counterfactual conventions not strategies; eps frozen1132,engine981, panel942ext; hist ~15000 param sets bias not removed")
    print("NOTE1206 luS is sealed proxy (close at high,R>=9.5%),intraday queue/fill unverified; delayed fill at next buyable close assumes queue priority and full fill unverified,slot cash drag included,exit shifted s+10; naive t-close fill impossible for sealed names,diagnostic upper bound only; event pools overlap/not independent,gate-open days only primary; eps PIT pubDate<=t-1 same-day timing unverified; 2026 incomplete to12-11,2021 from01-04; 2026-12-09..11 isST placeholder/amount NaN unverified; delisted final crash,dividend,slippage beyond cost unverified; pseudo-OOS true OOS unverified. Paper only,no orders.")
    print("DONE1206")
if __name__=="__main__": main()
