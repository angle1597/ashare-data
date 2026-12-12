#!/usr/bin/env python3
"""990 three-leg 2026-08 cold-leg per-trade decomposition; descriptive only, trials=1.
Engine imported verbatim from ~/workspace/helper981/run.py via helper985 convention
(945/949/955 frozen legs, zero new parameters): cold_A 8 slots hold10 lag1 close
(gate t-1); W4 open [0.96,0.97] next-close; panic LD>=50, 3 slots hold10 t+1 close.
Sleeve 1/3 monthly rebalance prior close, drift, net tau*c (949). Panel 942 ext to
2026-12-11 (12-09..11 isST placeholder False, amount/turnover NaN, unverified).
Main cost 0.5%. 990 adds only bookkeeping: a slot-tracking replica of run_cold
(asserted eq-identical and trade-identical to imported run_cold for all 30 seeds),
Aug-2026 overlapping cold trades (16/seed, median pos13/neg3) split by entry cohort
pooled over 30 seeds, per-seed pos/neg distribution, representative seed (closest
Aug factor to 30-seed median, tie->lower seed; declared descriptive rule, not a
selection) 16-trade table by code/slot/entry/exit/full-trade net/Aug MTM contrib,
gate/candidate-pool attempts in Aug, slot occupancy, W4/panic same-month contrast
(981 TRADE口径). Assert cold Aug-2026 median factor 1.0591 (4dp, 981/985).
Offline, local npz only."""
import os, hashlib, warnings, importlib.util, collections
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location("h981", os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_cold, run_w4, run_panic, w4_events = h.Panel, h.run_cold, h.run_w4, h.run_panic, h.w4_events
combine, summarize, weekly_log, mdd, stats = h.combine, h.summarize, h.weekly_log, h.mdd, h.stats
COSTS = [0.0025, 0.005, 0.01]
def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()

def run_cold_slot(p,a,b,cost,seed):
    """Verbatim replica of 981 run_cold + slot id and attempt log (Aug window logged by caller)."""
    rng=np.random.default_rng(seed); K=8
    cap=np.full(K,1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K; entcap=[0.0]*K
    eq=np.zeros(b-a+1); trades=[]; attempts=[]
    for t in range(a,b+1):
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j] and ((p.traded[t,i] and not p.dnS[t,i]) or t==b):
                r=p.P[t,i]/p.P[ent[j],i]-1; cap[j]*=(1+r-cost)
                trades.append(dict(slot=j,ent=ent[j],exit=t,i=int(i),gross=float(r),entcap=float(entcap[j]))); hold[j]=-1
        if t<b:
            gate=bool(p.above[t-1])
            cand=[]; free=[j for j in range(K) if hold[j]<0]; pick=[]
            if gate:
                base=p.maskA[t-1]
                cand=np.where(base & p.traded[t] & ~p.luS[t])[0]
                held={x for x in hold if x>=0}
                cl=[int(i) for i in cand if i not in held]
                if free and cl:
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+10; entcap[j]=cap[j]
                cand=cl
            attempts.append(dict(t=t,gate=gate,free=list(free),ncand=len(cand),
                                 held=[int(x) for x in hold],pick=[int(i) for i in pick]))
        v=cap.copy()
        for j in range(K):
            if hold[j]>=0: v[j]=cap[j]*p.P[t,hold[j]]/p.P[ent[j],hold[j]]
        eq[t-a]=v.sum()
    return eq,trades,attempts

def main():
    ext=os.path.expanduser('~/workspace/helper942')
    p=Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a=p.di["2021-01-04"]; b=p.di["2026-12-11"]; dates=p.days[a:b+1]; ret_dates=dates[1:]
    ret_yrs=np.array([int(x[:4]) for x in ret_dates]); ret_months=[x[:7] for x in ret_dates]
    by=w4_events(p,a,b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())}")
    print("CONV990 descriptive Aug2026 cold-leg per-trade split only, trials=1, 0 new params; engine imported from helper981/run.py (945/949/955 frozen via 959/964/981/985); cold_A 8 slots hold10 lag1, gate above[t-1] (EW>MA20), cand maskA[t-1]&traded&not sealed-LU minus held, random pick among cand when cand>free; Aug MTM contrib=(end_value-base_value)/cold leg equity at prior close (2026-07-31) per seed, base=prior-close MTM if carried in else entry slot cap, end=net-of-cost exit value if exited in Aug else 2026-08-31 MTM (no exit cost yet); full-trade net=gross-cost, gross=P-ratio (Rc cumprod, |R|>25% zeroed); representative seed=closest Aug factor to 30-seed median (descriptive, declared); W4/panic counts=981 overlap口径")
    ew=np.concatenate([[1.0],np.cumprod(1+p.mret[a+1:b+1])]); ew_w=weekly_log(ew,dates)
    print(f"EW990 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)}")
    mo="2026-08"; idx=[t for t,x in enumerate(ret_months) if x==mo]
    m_start=a+idx[0]+1; m_end=a+idx[-1]+1; prior=m_start-1
    print(f"AUG990 ndays={len(idx)} {p.days[m_start]}..{p.days[m_end]} prior_close={p.days[prior]}")
    store={}
    for cost in COSTS:
        legs={}; legs_tr={}
        for leg in ("cold","w4","panic"):
            seeds=range(30) if leg in ("cold","w4") else [0]; eqs=[]
            for sd in seeds:
                if leg=="cold": eq,tr=run_cold(p,a,b,cost,sd)
                elif leg=="w4": eq,tr=run_w4(p,a,b,cost,sd,by)
                else: eq,tr,_=run_panic(p,a,b,cost,sd)
                eqs.append(eq); legs_tr.setdefault(leg,[]).append(tr)
            legs[leg]=np.array(eqs)
            tm,t10,t90=stats(legs[leg][:,-1])
            aug=np.prod(1+(legs[leg][:,1:]/legs[leg][:,:-1]-1)[:,idx],axis=1)
            print(f"LEG990 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={stats([mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={len(legs_tr[leg][0])} aug_factor_med={np.median(aug):.4f} aug_p10={np.percentile(aug,10):.4f} aug_p90={np.percentile(aug,90):.4f}")
        eqs_net=[]; turns_all=[]
        for sd in range(30):
            lr=np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,
                         legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,
                         legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
            eq,turns,_=combine(lr,dates,"eq",cost); eqs_net.append(eq); turns_all+=turns
        eqs_net=np.array(eqs_net); store[cost]=(legs,eqs_net,legs_tr)
        aug=np.prod(1+(eqs_net[:,1:]/eqs_net[:,:-1]-1)[:,idx],axis=1)
        print(f"COMBO990 eq3net cost={cost:.3%} term_med={np.median(eqs_net[:,-1]):.4f} mdd_med={stats([mdd(e) for e in eqs_net])[0]:.4f} turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30} aug_factor_med={np.median(aug):.4f} aug_p10={np.percentile(aug,10):.4f} aug_p90={np.percentile(aug,90):.4f}")
        if cost==0.005:
            summarize("eq3net cost=0.500%",eqs_net,dates,ret_yrs,ew_w)
            for leg in ("cold","w4","panic"): summarize(f"{leg} cost=0.500%",legs[leg],dates,ret_yrs,ew_w)
    cost=0.005; legs,eqs_net,legs_tr=store[cost]
    def aug_factor(eq): return float(np.prod(1+(eq[1:]/eq[:-1]-1)[idx]))
    cold_aug_seeds=np.array([aug_factor(e) for e in legs["cold"]])
    cold_aug=float(np.median(cold_aug_seeds))
    panic_aug=aug_factor(legs["panic"][0])
    w4_aug=float(np.median([aug_factor(e) for e in legs["w4"]]))
    combo_aug=float(np.median([aug_factor(e) for e in eqs_net]))
    ew_aug=aug_factor(ew)
    assert abs(cold_aug-1.0591)<5e-5, cold_aug
    assert abs(combo_aug-1.0894)<5e-5 and abs(panic_aug-1.1612)<5e-5 and abs(w4_aug-1.0621)<5e-5
    rep=int(np.argmin(np.abs(cold_aug_seeds-cold_aug)))
    print(f"ASSERT990 aug2026 cold_factor_med={cold_aug:.4f} expected981/985=1.0591 cold_p10={np.percentile(cold_aug_seeds,10):.4f} cold_p90={np.percentile(cold_aug_seeds,90):.4f} cold_min={cold_aug_seeds.min():.4f} cold_max={cold_aug_seeds.max():.4f} combo_med={combo_aug:.4f} panic={panic_aug:.4f} w4_med={w4_aug:.4f} ew={ew_aug:.4f} cold_exact_combo_contrib_approx={(cold_aug-1)/3:.4f} rep_seed={rep} rep_aug={cold_aug_seeds[rep]:.4f}")
    # slot replica identity, all 30 seeds
    slot_tr={}; attempts_rep=None; maxdiff=0.0
    for sd in range(30):
        eq_s,tr_s,att=run_cold_slot(p,a,b,cost,sd)
        eq0,tr0=run_cold(p,a,b,cost,sd)
        maxdiff=max(maxdiff,float(np.max(np.abs(eq_s-eq0))))
        assert np.max(np.abs(eq_s-eq0))<1e-12 and len(tr_s)==len(tr0)
        for d,t0 in zip(sorted(tr_s,key=lambda d:(d['ent'],d['exit'],d['i'])),sorted(tr0,key=lambda t:(t[0],t[1],t[2]))):
            assert (d['ent'],d['exit'],d['i'])==(t0[0],t0[1],t0[2]) and abs(d['gross']-t0[3])<1e-12 and abs(d['entcap']-t0[4])<1e-12
        slot_tr[sd]=tr_s
        if sd==rep: attempts_rep=att
    print(f"ASSERT990 slot_replica seeds=30 eq_maxdiff={maxdiff:.2e} ntrades_seed0={len(slot_tr[0])} identical_to_run_cold=1")
    # per-seed Aug overlap rows
    seed_rows={}
    for sd in range(30):
        leg_eq0=float(legs["cold"][sd,idx[0]]); leg_eq1=float(legs["cold"][sd,idx[-1]+1])
        assert abs(leg_eq1/leg_eq0-cold_aug_seeds[sd])<1e-12
        ov=[d for d in slot_tr[sd] if d['ent']<=m_end and d['exit']>=m_start]
        ov.sort(key=lambda d:(d['ent'],d['slot']))
        rows=[]
        for d in ov:
            i,en,x=d['i'],d['ent'],d['exit']
            base=d['entcap']*p.P[prior,i]/p.P[en,i] if en<m_start else d['entcap']
            endv=d['entcap']*(1+d['gross']-cost) if x<=m_end else d['entcap']*p.P[m_end,i]/p.P[en,i]
            rows.append(dict(**d,sd=sd,base=float(base),endv=float(endv),
                             contrib=float((endv-base)/leg_eq0),
                             kind=("carried_in+exited_aug" if en<m_start and x<=m_end else
                                   "carried_in+carried_out" if en<m_start else
                                   "entered_aug+exited_aug" if x<=m_end else "entered_aug+carried_out"),
                             aug_seg=float(endv/base-1),net=float(d['gross']-cost),leg_eq0=leg_eq0))
        assert abs(sum(r['contrib'] for r in rows)-(cold_aug_seeds[sd]-1))<1e-9
        seed_rows[sd]=rows
    def med_of(fn): return float(np.median([fn(seed_rows[sd]) for sd in range(30)]))
    ov_med=med_of(len); pos_med=med_of(lambda rs: sum(r['contrib']>0 for r in rs))
    neg_med=med_of(lambda rs: sum(r['contrib']<0 for r in rs))
    assert ov_med==16 and pos_med==13 and neg_med==3, (ov_med,pos_med,neg_med)
    assert all(len(seed_rows[sd])==16 for sd in range(30))
    print(f"COLD990 overlap_med={ov_med:.1f} overlap_all_seeds=16 entered_aug_med={med_of(lambda rs: sum(m_start<=r['ent']<=m_end for r in rs)):.1f} exited_aug_med={med_of(lambda rs: sum(m_start<=r['exit']<=m_end for r in rs)):.1f} carried_in_med={med_of(lambda rs: sum(r['ent']<m_start for r in rs)):.1f} carried_out_med={med_of(lambda rs: sum(r['exit']>m_end for r in rs)):.1f} pos_med={pos_med:.1f} neg_med={neg_med:.1f} sum_pos_med={med_of(lambda rs: sum(r['contrib'] for r in rs if r['contrib']>0)):.4f} sum_neg_med={med_of(lambda rs: sum(r['contrib'] for r in rs if r['contrib']<0)):.4f} best_med={med_of(lambda rs: max(r['contrib'] for r in rs)):.4f} worst_med={med_of(lambda rs: min(r['contrib'] for r in rs)):.4f}")
    dist=collections.Counter((sum(r['contrib']>0 for r in seed_rows[sd]),sum(r['contrib']<0 for r in seed_rows[sd])) for sd in range(30))
    print("POSNEG990 per_seed_pos_neg_dist="+" ".join(f"{k[0]}pos/{k[1]}neg:{v}seeds" for k,v in sorted(dist.items()))
          +f" pooled480 pos={sum(r['contrib']>0 for sd in range(30) for r in seed_rows[sd])} neg={sum(r['contrib']<0 for sd in range(30) for r in seed_rows[sd])}")
    # entry cohorts pooled over seeds
    allrows=[r for sd in range(30) for r in seed_rows[sd]]
    for en in sorted(set(r['ent'] for r in allrows)):
        ks=[r for r in allrows if r['ent']==en]
        syms=collections.Counter(p.syms[r['i']] for r in ks)
        print(f"COHORT990 entry={p.days[en]} per_seed_n={len(ks)//30} pooled_n={len(ks)} exits={dict(collections.Counter(p.days[r['x']] if False else p.days[r['exit']] for r in ks))} "
              f"pos={sum(r['contrib']>0 for r in ks)} neg={sum(r['contrib']<0 for r in ks)} "
              f"contrib_med={np.median([r['contrib'] for r in ks]):.4f} contrib_mean={np.mean([r['contrib'] for r in ks]):.4f} "
              f"contrib_sum_per_seed_mean={sum(r['contrib'] for r in ks)/30:.4f} full_net_med={np.median([r['net'] for r in ks]):.4f} aug_seg_med={np.median([r['aug_seg'] for r in ks]):.4f} "
              f"distinct_syms={len(syms)} top_sym={syms.most_common(1)[0][0]}x{syms.most_common(1)[0][1]}")
    kinds=collections.Counter(r['kind'] for r in allrows)
    for kind in sorted(kinds):
        ks=[r for r in allrows if r['kind']==kind]
        print(f"COLDKIND990 {kind} pooled_n={len(ks)} per_seed_n={len(ks)//30} pos={sum(r['contrib']>0 for r in ks)} neg={sum(r['contrib']<0 for r in ks)} contrib_sum_per_seed_mean={sum(r['contrib'] for r in ks)/30:.4f} contrib_med={np.median([r['contrib'] for r in ks]):.4f}")
    # representative seed逐笔
    rows=seed_rows[rep]; leg_eq0=rows[0]['leg_eq0']
    print(f"REP990 seed={rep} aug_factor={cold_aug_seeds[rep]:.4f} median={cold_aug:.4f} prior_close_eq={leg_eq0:.4f} aug31_eq={float(legs['cold'][rep,idx[-1]+1]):.4f} overlap={len(rows)} pos={sum(r['contrib']>0 for r in rows)} neg={sum(r['contrib']<0 for r in rows)} sum_contrib={sum(r['contrib'] for r in rows):.4f} sum_pos={sum(r['contrib'] for r in rows if r['contrib']>0):.4f} sum_neg={sum(r['contrib'] for r in rows if r['contrib']<0):.4f}")
    for r in rows:
        print(f"CTR990 seed={rep} slot={r['slot']} sym={p.syms[r['i']]} kind={r['kind']} cand_day={p.days[r['ent']-1]} entry={p.days[r['ent']]} entry_px_cf={p.Cf[r['ent'],r['i']]:.4f} exit={p.days[r['exit']]} exit_px_cf={p.Cf[r['exit'],r['i']]:.4f} hold_td={r['exit']-r['ent']} entcap_legunits={r['entcap']:.4f} base_value={r['base']:.4f} base_wt_prior_eq={r['base']/leg_eq0:.4f} end_value={r['endv']:.4f} full_gross={r['gross']:.4f} full_net05={r['net']:.4f} aug_seg_net_or_mtm={r['aug_seg']:.4f} aug_mtm_contrib_leg={r['contrib']:.4f} aug_combo_contrib_approx_1over3={r['contrib']/3:.4f} share_of_rep_aug_gain={r['contrib']/(cold_aug_seeds[rep]-1):.4f}")
    srt=sorted(rows,key=lambda r:-r['contrib'])
    print("COLDRANK990 " + " ".join(f"{k+1}:{p.syms[r['i']]}slot{r['slot']}={r['contrib']:.4f}/share{r['contrib']/(cold_aug_seeds[rep]-1):.4f}" for k,r in enumerate(srt))
          + f" top1_share={srt[0]['contrib']/(cold_aug_seeds[rep]-1):.4f} top3_share={sum(r['contrib'] for r in srt[:3])/(cold_aug_seeds[rep]-1):.4f} top5_share={sum(r['contrib'] for r in srt[:5])/(cold_aug_seeds[rep]-1):.4f}")
    for slot in range(8):
        ks=[r for r in rows if r['slot']==slot]
        print(f"COLDSLOT990 seed={rep} slot={slot} n_overlap={len(ks)} contrib_sum={sum(r['contrib'] for r in ks):.4f} share_of_rep_gain={sum(r['contrib'] for r in ks)/(cold_aug_seeds[rep]-1):.4f} syms={','.join(p.syms[r['i']] for r in ks)}")
    # attempts Aug (rep seed) + gate Jul29-Aug31
    for at in attempts_rep:
        if p.di['2026-07-29']<=at['t']<=m_end:
            print(f"ATTEMPT990 seed={rep} entry_day={p.days[at['t']]} gate_above_prev={int(at['gate'])} free_slots_before={at['free']} ncand_after_held_excl={at['ncand']} picks={[p.syms[i] for i in at['pick']]}")
    print("GATE990 " + " ".join(f"{p.days[t]}:{int(bool(p.above[t-1]))}/maskA_prev{int(p.maskA[t-1].sum())}" for t in range(p.di['2026-07-29'],m_end+1)))
    # occupancy rep seed + median across seeds
    occ_rep=[sum(1 for d in slot_tr[rep] if d['ent']<=t<d['exit']) for t in range(m_start,m_end+1)]
    occ_all=np.array([[sum(1 for d in slot_tr[sd] if d['ent']<=t<d['exit']) for t in range(m_start,m_end+1)] for sd in range(30)])
    print(f"OCC990 seed={rep} aug_close_held_slots_min={min(occ_rep)} max={max(occ_rep)} mean={np.mean(occ_rep):.4f} full8_days={sum(o==8 for o in occ_rep)}/{len(occ_rep)} idle_slot_days={sum(8-o for o in occ_rep)}/{8*len(occ_rep)} daily={occ_rep} occ_med_across_seeds_daily={[float(x) for x in np.median(occ_all,axis=0)]}")
    # W4/panic contrast (981口径, as 985)
    def trade_value(leg,tr,t,at_exit=False):
        en,x,i,r=tr[0],tr[1],tr[2],tr[3]
        if leg=="cold": return tr[4]*(1+r-cost) if at_exit else tr[4]*p.P[t,i]/p.P[en,i]
        if leg=="panic": return tr[4]*(1+r-cost) if at_exit else tr[4]*p.Cf[t,i]/p.Cf[en,i]
        capb,f,px=tr[4],tr[5],tr[6]
        return capb*(1+f*(r-cost)) if at_exit else capb*(1+f*(p.Cf[t,i]/px-1))
    for leg in ("cold","w4","panic"):
        nseeds=30 if leg in ("cold","w4") else 1; rows2=[]
        for sd in range(nseeds):
            trs=legs_tr[leg][sd]; ov2=[tr for tr in trs if tr[0]<=m_end and tr[1]>=m_start]
            eq0l=float(legs[leg][sd,idx[0]]); eq1l=float(legs[leg][sd,idx[-1]+1]); pnls=[]
            for tr in ov2:
                base=trade_value(leg,tr,prior) if tr[0]<m_start else tr[4]
                endv=trade_value(leg,tr,tr[1],True) if tr[1]<=m_end else trade_value(leg,tr,m_end)
                pnls.append((endv-base)/eq0l)
            assert abs(sum(pnls)-(eq1l/eq0l-1))<1e-9
            rows2.append(dict(nov=len(ov2),nent=sum(m_start<=tr[0]<=m_end for tr in trs),
                nexit=sum(m_start<=tr[1]<=m_end for tr in trs),npos=sum(v>0 for v in pnls),
                nneg=sum(v<0 for v in pnls),sumpos=sum(v for v in pnls if v>0),
                sumneg=sum(v for v in pnls if v<0),best=max(pnls) if pnls else 0.0,worst=min(pnls) if pnls else 0.0))
        def med(k): return float(np.median([r[k] for r in rows2]))
        def pc(k,q): return float(np.percentile([r[k] for r in rows2],q))
        print(f"TRADE990 {mo} {leg} nseeds={nseeds} overlap_med={med('nov'):.1f} overlap_p10={pc('nov',10):.1f} overlap_p90={pc('nov',90):.1f} entered_med={med('nent'):.1f} exited_med={med('nexit'):.1f} pos_med={med('npos'):.1f} neg_med={med('nneg'):.1f} sum_pos_legcontrib_med={med('sumpos'):.4f} sum_neg_legcontrib_med={med('sumneg'):.4f} best_legcontrib_med={med('best'):.4f} worst_legcontrib_med={med('worst'):.4f}")
    print("TRIALS990 trials=1; descriptive Aug2026 cold-leg per-trade decomposition only, 0 new parameters, 0 search, no filter/rule; engine 981/959/964 inherited 945/949/955, panel 942 ext; hist ~15000 param sets selection bias unchanged")
    print("NOTE990 cold Aug factor 1.0591 is 30-seed median (no single seed equals it; rep seed closest, its pos/neg need not equal median 13/3); Aug MTM contrib for carried-out trades excludes exit cost (not yet incurred at 08-31) and Sep price move; full_net05 uses eventual exit gross-cost, do not sum full_net across overlapping trades to get Aug factor (different entcap/base weights and cross-month segments); combo 1/3 contrib is approx (sleeve drift/rebalance cost ignored); medians across seeds not additive; pooled480 counts seed-trades, not independent trades (early cohorts same symbols all seeds, candidate pool<=8); entry_px_cf is Cf close, gross is P-ratio (bad-day zeroing may differ); 2026-12-09..11 isST placeholder unverified (942, does not affect Aug trades, affects full-window P2 cells); dividend adjustment unverified; slippage beyond fixed cost unverified; delisted final-crash completeness unverified. Paper only, no orders.")
    print("DONE990")

if __name__=="__main__":
    main()
