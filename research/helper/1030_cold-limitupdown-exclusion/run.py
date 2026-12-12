#!/usr/bin/env python3
"""1030 cold-pool v2 (cold_A) limit-up-unbuyable / limit-down-unsellable exclusion
comparison (paper only, no orders). Engine/panel frozen: import Panel/run_cold/
weekly_log/stats/mdd from ~/workspace/helper981/run.py; panel helper942 ext npz;
window 2021-01-04..2026-12-11; 30 seeds; costs 0.25%/0.5%/1%.
Three variants (trials=3 variants, cost tiers are sensitivity not search):
 A baseline frozen run_cold: candidates maskA[t-1] & traded[t] & ~luS[t]
   (sealed limit-up excluded; non-sealed LU allowed), gate above[t-1],
   8 slots hold 10d close exit, exit deferred while dnS (sealed limit-down)
   or not traded (suspension), forced at window end b.
 B strict exclusion: entry excludes ANY LU[t] (R>=0.095 incl non-sealed),
   exit at/after expiry on first traded day regardless of LD/dnS, i.e.
   limit-down at expiry sold at that day's close, no deferral for LD
   (suspension/not-traded still deferred: no price to sell at).
   Direction declaration: B exit is liquidity-OPTIMISTIC (assumes sealed
   limit-down close is fillable, which in reality may be unfillable) but
   price-PESSIMISTIC (forgoes any deferral rebound); net direction unverified.
   B entry is stricter (fewer candidates) than A.
 C retry-one-grid: candidate pool includes luS[t] (maskA[t-1] & traded[t]);
   a picked sealed-limit-up stock does not enter at t, its slot is reserved
   and it retries once at t+1 close (enter if traded & ~luS[t+1], expiry
   entry+10; else dropped, slot freed; no gate re-check on retry day,
   declared). Non-luS picks enter at t as A. Exit deferral as A.
B/C are copies of run_cold with only the changes above; maskA/gate/8 slots/
hold10 unchanged. A instrumented copy must reproduce run_cold exactly and
0.5% terminal median ~=1.9978 or script stops. Offline, local npz only.
2026-12-09..11 isST placeholder False / amount,turnover missing, unverified."""
import os, sys, hashlib, warnings
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
sys.path.insert(0, os.path.expanduser('~/workspace/helper981'))
from run import Panel, run_cold, weekly_log, stats, mdd, COSTS

def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()

def run_variant(p,a,b,cost,seed,mode):
    """Copy of helper981 run_cold with mode A/B/C changes declared in docstring.
    Returns eq, trades, counts dict. A: instrumentation only, RNG identical."""
    rng=np.random.default_rng(seed); K=8
    cap=np.full(K,1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K; entcap=[0.0]*K
    pend=[-1]*K; pend_day=[-1]*K  # C only
    eq=np.zeros(b-a+1); trades=[]
    cnt=dict(cand_excl_luS=0,cand_excl_LU=0,cand_excl_LU_nonsealed=0,cand_allowed_LU_nonsealed=0,
             gate_days=0,picks=0,picks_luS=0,retry_ok=0,retry_fail=0,retry_fail_luS=0,retry_fail_nottraded=0,
             exits=0,exits_deferred=0,defer_days=0,defer_dnS_days=0,defer_nottraded_days=0,
             exits_at_expiry_LD=0,exits_at_expiry_dnS=0,exits_forced_end=0,entries=0)
    for t in range(a,b+1):
        # exits
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j]:
                if mode=='B':
                    can = p.traded[t,i] or t==b
                else:
                    can = (p.traded[t,i] and not p.dnS[t,i]) or t==b
                if can:
                    if t>exd[j]:
                        cnt['exits_deferred']+=1; cnt['defer_days']+=t-exd[j]
                    if t==exd[j] and p.LD[t,i]: cnt['exits_at_expiry_LD']+=1
                    if t==exd[j] and p.dnS[t,i]: cnt['exits_at_expiry_dnS']+=1
                    if t==b and not (p.traded[t,i] and not p.dnS[t,i]): cnt['exits_forced_end']+=1
                    r=p.P[t,i]/p.P[ent[j],i]-1; cap[j]*=(1+r-cost)
                    trades.append((ent[j],t,i,float(r),float(entcap[j]))); hold[j]=-1; cnt['exits']+=1
                else:
                    if p.dnS[t,i]: cnt['defer_dnS_days']+=1
                    if not p.traded[t,i]: cnt['defer_nottraded_days']+=1
        # C retry due today (before new picks; slot was reserved)
        if mode=='C':
            for j in range(K):
                if pend[j]>=0 and t>=pend_day[j]:
                    i=pend[j]; pend[j]=-1
                    if t<b and p.traded[t,i] and not p.luS[t,i]:
                        hold[j]=int(i); ent[j]=t; exd[j]=t+10; entcap[j]=cap[j]
                        cnt['retry_ok']+=1; cnt['entries']+=1
                    else:
                        cnt['retry_fail']+=1
                        if p.luS[t,i]: cnt['retry_fail_luS']+=1
                        if not p.traded[t,i]: cnt['retry_fail_nottraded']+=1
        # entries
        if t<b and p.above[t-1]:
            cnt['gate_days']+=1
            base=p.maskA[t-1]
            cnt['cand_excl_luS']+=int((base & p.traded[t] & p.luS[t]).sum())
            cnt['cand_excl_LU']+=int((base & p.traded[t] & p.LU[t]).sum())
            cnt['cand_excl_LU_nonsealed']+=int((base & p.traded[t] & p.LU[t] & ~p.luS[t]).sum())
            cnt['cand_allowed_LU_nonsealed']+=int((base & p.traded[t] & p.LU[t] & ~p.luS[t]).sum()) if mode!='B' else 0
            if mode=='A':
                cand=np.where(base & p.traded[t] & ~p.luS[t])[0]
            elif mode=='B':
                cand=np.where(base & p.traded[t] & ~p.LU[t])[0]
            else:  # C includes luS
                cand=np.where(base & p.traded[t])[0]
            free=[j for j in range(K) if hold[j]<0 and pend[j]<0]
            held={h for h in hold if h>=0} | {h for h in pend if h>=0}
            cl=[int(i) for i in cand if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                for j,i in zip(free,pick):
                    cnt['picks']+=1
                    if mode=='C' and p.luS[t,i]:
                        cnt['picks_luS']+=1
                        if t+1<b:
                            pend[j]=int(i); pend_day[j]=t+1
                        else:
                            cnt['retry_fail']+=1
                    else:
                        hold[j]=int(i); ent[j]=t; exd[j]=t+10; entcap[j]=cap[j]; cnt['entries']+=1
        v=cap.copy()
        for j in range(K):
            if hold[j]>=0: v[j]=cap[j]*p.P[t,hold[j]]/p.P[ent[j],hold[j]]
        eq[t-a]=v.sum()
    cnt['open_at_end']=int(sum(1 for h in hold if h>=0))
    cnt['pending_at_end']=int(sum(1 for h in pend if h>=0))
    cnt['ntrades']=len(trades)
    return eq,trades,cnt

def summarize1030(name,eqs,dates,ret_yrs,ew_w):
    eqs=np.array(eqs); rets=eqs[:,1:]/eqs[:,:-1]-1
    tm,t10,t90=stats(eqs[:,-1]); dm,d10,d90=stats([mdd(e) for e in eqs])
    seg={}
    for nm,m in (("21-23",ret_yrs<=2023),("24-26",ret_yrs>=2024)):
        seg[nm]=float(np.median([np.prod(1+rets[k,m]) for k in range(len(eqs))]))
    yrs={y:float(np.median([np.prod(1+rets[k,ret_yrs==y]) for k in range(len(eqs))])) for y in range(2021,2027)}
    ts,te=[],[]
    for k in range(len(eqs)):
        lw=weekly_log(eqs[k],dates)
        ts.append(lw.values.mean()/(lw.values.std(ddof=1)/np.sqrt(len(lw))))
        df=pd.concat([lw,ew_w],axis=1,join='inner').dropna()
        diff=(df.iloc[:,0]-df.iloc[:,1]).values
        te.append(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))))
    roll={}; med=np.median(eqs,axis=0); r=med[1:]/med[:-1]-1
    for y0 in range(2021,2025):
        m=(ret_yrs>=y0)&(ret_yrs<=y0+1); roll[f"{y0}-{y0+1}"]=float(np.prod(1+r[m]))
    print(f"CURVE1030 {name} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
          f"seg21-23={seg['21-23']:.4f} seg24-26={seg['24-26']:.4f} "
          +" ".join(f"yr{y}={yrs[y]:.4f}" for y in range(2021,2027))
          +f" weekly_t_self_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f} "
          +" ".join(f"roll{k}={v:.4f}" for k,v in roll.items()))
    return tm

def main():
    ext=os.path.expanduser('~/workspace/helper942')
    p=Panel(f"{ext}/cache_full5_v3_ext.npz",f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a=p.di["2021-01-04"]; b=p.di["2026-12-11"]
    dates=p.days[a:b+1]; ret_dates=dates[1:]
    ret_yrs=np.array([int(x[:4]) for x in ret_dates])
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1}")
    print("CONV1030 cold_A frozen maskA/gate t-1/8slots hold10 close; A=~luS entry + dnS/nottraded exit deferral (run_cold); "
          "B=~LU entry (incl non-sealed) + LD expiry forced close sell no deferral (suspension still deferred; liquidity-optimistic/price-pessimistic, net unverified); "
          "C=luS picks reserved slot retry once t+1 close (traded&~luS, no gate recheck, expiry entry+10, else drop), exit as A; "
          "30 seeds, costs 0.25/0.5/1%; panel 942 ext, 2026-12-09..11 isST placeholder False amount/turnover missing unverified; trials=3 variants")
    ew=np.concatenate([[1.0],np.cumprod(1+p.mret[a+1:b+1])]); ew_w=weekly_log(ew,dates)
    print(f"EW1030 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)}")
    # baseline reconciliation first
    base_eqs=[]
    for sd in range(30):
        eq,tr=run_cold(p,a,b,0.005,sd); base_eqs.append(eq)
    base_med=float(np.median(np.array(base_eqs)[:,-1]))
    print(f"BASECHECK1030 run_cold cost=0.500% term_med={base_med:.4f} expected~=1.9978 diff={base_med-1.9978:+.4f}")
    assert abs(base_med-1.9978)<5e-5, "baseline mismatch, stop"
    for mode in ("A","B","C"):
        for cost in COSTS:
            eqs=[]; cnts=[]
            for sd in range(30):
                eq,tr,cnt=run_variant(p,a,b,cost,sd,mode); eqs.append(eq); cnts.append(cnt)
                if mode=="A" and cost==0.005:
                    assert np.max(np.abs(eq-base_eqs[sd]))<1e-12, ("A != run_cold",sd)
            eqs=np.array(eqs)
            summarize1030(f"{mode} cost={cost:.3%}",eqs,dates,ret_yrs,ew_w)
            keys=cnts[0].keys()
            parts=[]
            for k in keys:
                v=np.array([c[k] for c in cnts],float)
                parts.append(f"{k}_med={np.median(v):.1f}({v.min():.0f}..{v.max():.0f})")
            print(f"COUNT1030 {mode} cost={cost:.3%} "+" ".join(parts))
            if mode=="A" and cost==0.005:
                print("ASSERT1030 A instrumented copy == run_cold all 30 seeds maxdiff<1e-12; baseline 0.5% med matches 1.9978")
    print("TRIALS1030 trials=3 variants (A baseline/B strict/C retry-one-grid) x 3 cost tiers sensitivity; 0 parameter search, no selection, no pass claim; "
          "maskA/gate/8slots/hold10 frozen from 981/945 lineage; hist ~15000 param sets selection bias not removed")
    print("NOTE1030 candidate exclusion counts are candidate stock-days on gate days (deterministic, same all seeds) not picks; "
          "picks/entries/exits/deferrals are per-seed medians with range; B/C candidate pool size differs from A so RNG picks diverge by seed (paired seeds, not identical picks); "
          "2026-12-09..11 isST placeholder unverified; delisted final-crash completeness unverified; dividend adjustment unverified; "
          "slippage beyond fixed cost unverified; sealed limit-up/down fillability beyond declared rules unverified. Paper only, no orders.")
    print("DONE1030")

if __name__=="__main__":
    main()
