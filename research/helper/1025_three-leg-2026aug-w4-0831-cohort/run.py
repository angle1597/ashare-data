#!/usr/bin/env python3
"""1025 three-leg 2026-08 W4-leg remaining positive-part 08-31 cohort composition: sh605006/sh600714 picked seeds (sh603045 zero positive) vs 07-31 carried-in contrast, on top of 1020 anchors (other_rest mean 0.0042 = 08-31 0.0028 + 07-31 0.0014; 07-31 positive part is NOT zero); descriptive only, trials=1.
Engine imported verbatim from ~/workspace/helper981/run.py via 985/990 convention
(945/949/955 frozen legs, zero new parameters): cold_A 8 slots hold10 lag1 close
(gate t-1); W4 prev-day limit-up, no limit-up t-2, rp60<=0.5, open/prev-close in
[0.96,0.97] buy at open, sell next close (limit-down defer), single ticket,
1wan 100-share lot fraction f; panic LD>=50, 3 slots hold10 t+1 close. Sleeve
1/3 monthly rebalance prior close, drift, net tau*c (949). Panel 942 ext to
2026-12-11 (12-09..11 isST placeholder False, amount/turnover NaN, unverified).
Main cost 0.5%. 1025 adds only three-cohort share per-seed distribution and remaining-positive-part (pos_sum minus three cohorts) composition bookkeeping on top of inherited 1015 08-24 cohort-composition / 1010 concentration bookkeeping: positive-part
per cohort (only contrib>0 seed-trades /30) vs cohort net mean, two-cohort
(08-05+08-26) share of positive contribution at mean level and per seed,
HHI/effective-N, and cross-seed dispersion (sd/IQR/p10/p90/range/CV/corr)
of c0805/c0826/their sum/shares; plus inherited Aug overlap/cohort/event
bookkeeping from 981/995/1000/1005 for reconciliation.
Aug MTM contrib=(end_value-base_value)/W4 leg equity at prior close
(2026-07-31) per seed, base=prior-close MTM if carried in else entry cap,
end=net-of-cost exit value if exited in Aug else 2026-08-31 MTM (no exit cost
yet); full-trade net05=gross-0.005. Assert W4 Aug median factor 1.0621 (981).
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

def main():
    ext=os.path.expanduser('~/workspace/helper942')
    p=Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a=p.di["2021-01-04"]; b=p.di["2026-12-11"]; dates=p.days[a:b+1]; ret_dates=dates[1:]
    ret_yrs=np.array([int(x[:4]) for x in ret_dates]); ret_months=[x[:7] for x in ret_dates]
    by=w4_events(p,a,b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1025 descriptive Aug2026 W4-leg remaining positive-part 08-31 cohort composition (sh605006 15/30 + sh600714 9/30 picked, sh603045 6/30 zero positive) vs 07-31 carried-in (pos_part 0.0014 NOT zero, sh603171 9/30; true-zero cohorts 08-10/08-13/08-19/08-21) and per-seed remaining composition, on 1020 anchors other_rest=0.0042=0.0028+0.0014, only, trials=1, 0 new params; engine imported from helper981/run.py (945/949/955 frozen via 959/964/981/985/990); W4 prev LU & no LU t-2 & rp60(t-1)<=0.5 & open/prevclose in [0.96,0.97] buy open, sell next close (LD defer), single ticket seed pick among same-day signals, f=1wan 100-share lot fraction (f=0 unbuyable but still occupies the ticket in engine); entry blocked while holding and on exit day (t<=free_after); Aug MTM contrib=(end-base)/W4 leg equity 2026-07-31 per seed, base=prior-close MTM if carried in else entry cap, end=net-of-cost exit value if exited in Aug else 2026-08-31 MTM (no exit cost yet); left=Aug entry & full gross<=-0.05 (977/981); representative seed=closest Aug factor to median (descriptive, declared); cold/panic counts=981 overlap口径")
    ew=np.concatenate([[1.0],np.cumprod(1+p.mret[a+1:b+1])]); ew_w=weekly_log(ew,dates)
    print(f"EW1025 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)}")
    mo="2026-08"; idx=[t for t,x in enumerate(ret_months) if x==mo]
    m_start=a+idx[0]+1; m_end=a+idx[-1]+1; prior=m_start-1
    print(f"AUG1025 ndays={len(idx)} {p.days[m_start]}..{p.days[m_end]} prior_close={p.days[prior]}")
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
            print(f"LEG1025 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={stats([mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={len(legs_tr[leg][0])} aug_factor_med={np.median(aug):.4f} aug_p10={np.percentile(aug,10):.4f} aug_p90={np.percentile(aug,90):.4f} aug_mean={np.mean(aug):.4f} aug_min={aug.min():.4f} aug_max={aug.max():.4f}")
        eqs_net=[]; turns_all=[]
        for sd in range(30):
            lr=np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,
                         legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,
                         legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
            eq,turns,_=combine(lr,dates,"eq",cost); eqs_net.append(eq); turns_all+=turns
        eqs_net=np.array(eqs_net); store[cost]=(legs,eqs_net,legs_tr)
        aug=np.prod(1+(eqs_net[:,1:]/eqs_net[:,:-1]-1)[:,idx],axis=1)
        print(f"COMBO1025 eq3net cost={cost:.3%} term_med={np.median(eqs_net[:,-1]):.4f} mdd_med={stats([mdd(e) for e in eqs_net])[0]:.4f} turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30} aug_factor_med={np.median(aug):.4f} aug_p10={np.percentile(aug,10):.4f} aug_p90={np.percentile(aug,90):.4f}")
        if cost==0.005:
            summarize("eq3net cost=0.500%",eqs_net,dates,ret_yrs,ew_w)
            for leg in ("cold","w4","panic"): summarize(f"{leg} cost=0.500%",legs[leg],dates,ret_yrs,ew_w)
    cost=0.005; legs,eqs_net,legs_tr=store[cost]
    def aug_factor(eq): return float(np.prod(1+(eq[1:]/eq[:-1]-1)[idx]))
    w4_aug_seeds=np.array([aug_factor(e) for e in legs["w4"]])
    w4_aug=float(np.median(w4_aug_seeds))
    cold_aug=float(np.median([aug_factor(e) for e in legs["cold"]]))
    panic_aug=aug_factor(legs["panic"][0])
    combo_aug=float(np.median([aug_factor(e) for e in eqs_net]))
    ew_aug=aug_factor(ew)
    assert abs(w4_aug-1.0621)<5e-5, w4_aug
    assert abs(combo_aug-1.0894)<5e-5 and abs(panic_aug-1.1612)<5e-5 and abs(cold_aug-1.0591)<5e-5
    rep=int(np.argmin(np.abs(w4_aug_seeds-w4_aug)))
    print(f"ASSERT1025 aug2026 w4_factor_med={w4_aug:.4f} expected981=1.0621 w4_p10={np.percentile(w4_aug_seeds,10):.4f} w4_p90={np.percentile(w4_aug_seeds,90):.4f} w4_mean={np.mean(w4_aug_seeds):.4f} w4_min={w4_aug_seeds.min():.4f} w4_max={w4_aug_seeds.max():.4f} seeds_gt1={int((w4_aug_seeds>1).sum())}/30 combo_med={combo_aug:.4f} cold_med={cold_aug:.4f} panic={panic_aug:.4f} ew={ew_aug:.4f} w4_combo_contrib_approx={(w4_aug-1)/3:.4f} rep_seed={rep} rep_aug={w4_aug_seeds[rep]:.4f}")
    # per-seed W4 Aug overlap rows (981 trade_value口径)
    seed_rows={}
    for sd in range(30):
        leg_eq0=float(legs["w4"][sd,idx[0]]); leg_eq1=float(legs["w4"][sd,idx[-1]+1])
        assert abs(leg_eq1/leg_eq0-w4_aug_seeds[sd])<1e-12
        ov=[tr for tr in legs_tr["w4"][sd] if tr[0]<=m_end and tr[1]>=m_start]
        ov.sort(key=lambda tr:tr[0])
        rows=[]
        for tr in ov:
            en,x,i,gross,capb,f,px=tr
            base=capb*(1+f*(p.Cf[prior,i]/px-1)) if en<m_start else capb
            endv=capb*(1+f*(gross-cost)) if x<=m_end else capb*(1+f*(p.Cf[m_end,i]/px-1))
            rows.append(dict(sd=sd,ent=en,exit=x,i=int(i),gross=float(gross),capb=float(capb),
                             f=float(f),px=float(px),base=float(base),endv=float(endv),
                             contrib=float((endv-base)/leg_eq0),aug_seg=float(endv/base-1),
                             net=float(gross-cost),leg_eq0=leg_eq0,
                             left=bool(m_start<=en<=m_end and gross<=-0.05),
                             kind=("carried_in+exited_aug" if en<m_start and x<=m_end else
                                   "carried_in+carried_out" if en<m_start else
                                   "entered_aug+exited_aug" if x<=m_end else "entered_aug+carried_out")))
        assert abs(sum(r['contrib'] for r in rows)-(w4_aug_seeds[sd]-1))<1e-9
        seed_rows[sd]=rows
    def med_of(fn): return float(np.median([fn(seed_rows[sd]) for sd in range(30)]))
    ov_med=med_of(len); pos_med=med_of(lambda rs: sum(r['contrib']>0 for r in rs))
    neg_med=med_of(lambda rs: sum(r['contrib']<0 for r in rs))
    zero_med=med_of(lambda rs: sum(r['contrib']==0 for r in rs))
    assert ov_med==8 and pos_med==4 and neg_med==3, (ov_med,pos_med,neg_med)
    print(f"W4_1025 overlap_med={ov_med:.1f} overlap_dist={dict(collections.Counter(len(seed_rows[sd]) for sd in range(30)))} entered_aug_med={med_of(lambda rs: sum(m_start<=r['ent']<=m_end for r in rs)):.1f} exited_aug_med={med_of(lambda rs: sum(m_start<=r['exit']<=m_end for r in rs)):.1f} carried_in_med={med_of(lambda rs: sum(r['ent']<m_start for r in rs)):.1f} carried_out_med={med_of(lambda rs: sum(r['exit']>m_end for r in rs)):.1f} pos_med={pos_med:.1f} neg_med={neg_med:.1f} zero_med={zero_med:.1f} sum_pos_med={med_of(lambda rs: sum(r['contrib'] for r in rs if r['contrib']>0)):.4f} sum_neg_med={med_of(lambda rs: sum(r['contrib'] for r in rs if r['contrib']<0)):.4f} sum_pos_mean={np.mean([sum(r['contrib'] for r in seed_rows[sd] if r['contrib']>0) for sd in range(30)]):.4f} sum_neg_mean={np.mean([sum(r['contrib'] for r in seed_rows[sd] if r['contrib']<0) for sd in range(30)]):.4f} best_med={med_of(lambda rs: max(r['contrib'] for r in rs)):.4f} worst_med={med_of(lambda rs: min(r['contrib'] for r in rs)):.4f}")
    dist=collections.Counter((sum(r['contrib']>0 for r in seed_rows[sd]),sum(r['contrib']<0 for r in seed_rows[sd]),sum(r['contrib']==0 for r in seed_rows[sd])) for sd in range(30))
    allrows=[r for sd in range(30) for r in seed_rows[sd]]
    print("POSNEG1025 per_seed_pos_neg_zero_dist="+" ".join(f"{k[0]}pos/{k[1]}neg/{k[2]}zero:{v}seeds" for k,v in sorted(dist.items()))
          +f" pooled{len(allrows)} pos={sum(r['contrib']>0 for r in allrows)} neg={sum(r['contrib']<0 for r in allrows)} zero={sum(r['contrib']==0 for r in allrows)}")
    # kind split pooled
    for kind in sorted(set(r['kind'] for r in allrows)):
        ks=[r for r in allrows if r['kind']==kind]
        print(f"KIND1025 {kind} pooled_n={len(ks)} per_seed_n_mean={len(ks)/30:.4f} per_seed_n_dist={dict(collections.Counter(sum(r['kind']==kind for r in seed_rows[sd]) for sd in range(30)))} pos={sum(r['contrib']>0 for r in ks)} neg={sum(r['contrib']<0 for r in ks)} zero={sum(r['contrib']==0 for r in ks)} contrib_sum_per_seed_mean={sum(r['contrib'] for r in ks)/30:.4f} contrib_med={np.median([r['contrib'] for r in ks]):.4f}")
    # entry cohorts pooled (seed-trades, not independent)
    for en in sorted(set(r['ent'] for r in allrows)):
        ks=[r for r in allrows if r['ent']==en]
        syms=collections.Counter(p.syms[r['i']] for r in ks)
        print(f"COHORT1025 entry={p.days[en]} pooled_n={len(ks)} seeds_entering={len(set(r['sd'] for r in ks))} exits={dict(collections.Counter(p.days[r['exit']] for r in ks))} pos={sum(r['contrib']>0 for r in ks)} neg={sum(r['contrib']<0 for r in ks)} zero={sum(r['contrib']==0 for r in ks)} left_n={sum(r['left'] for r in ks)} contrib_med={np.median([r['contrib'] for r in ks]):.4f} contrib_mean={np.mean([r['contrib'] for r in ks]):.4f} contrib_sum_per_seed_mean={sum(r['contrib'] for r in ks)/30:.4f} full_net_med={np.median([r['net'] for r in ks]):.4f} distinct_syms={len(syms)} syms={dict(syms)}")
    # distinct picked trades pooled
    groups={}
    for r in allrows: groups.setdefault((r['ent'],r['exit'],r['i']),[]).append(r)
    print(f"PICK1025 distinct_picked_overlap_trades={len(groups)} pooled_seed_trades={len(allrows)}")
    for (en,x,i),ks in sorted(groups.items()):
        r0=ks[0]
        print(f"PICK1025 entry={p.days[en]} exit={p.days[x]} sym={p.syms[i]} kind={r0['kind']} left={int(r0['left'])} picked_seeds={len(ks)}/30 prevclose={p.Cf[en-1,i]:.4f} open_px={r0['px']:.4f} open_ratio={r0['px']/p.Cf[en-1,i]:.4f} rp60_prev={p.rp60[en-1,i]:.4f} f={r0['f']:.4f} full_gross={r0['gross']:.4f} full_net05={r0['net']:.4f} aug_seg_med={np.median([r['aug_seg'] for r in ks]):.4f} contrib_leg_med={np.median([r['contrib'] for r in ks]):.4f} contrib_leg_mean={np.mean([r['contrib'] for r in ks]):.4f} contrib_leg_min={min(r['contrib'] for r in ks):.4f} contrib_leg_max={max(r['contrib'] for r in ks):.4f} contrib_sum_over_seeds={sum(r['contrib'] for r in ks):.4f}")
    # event layer 15 signals + picked classification
    evs=[]
    for en in sorted(by):
        if p.days[en][:7]!=mo: continue
        for (i,op,x) in by[en]:
            px=float(p.O[en,i]); sh=int(10100//(px*100))*100; f=sh*px/10100 if sh>0 else 0.0
            evs.append(dict(en=en,i=i,sym=p.syms[i],op=op,x=x,px=px,
                            gross=float(p.Cf[x,i]/px-1),f=float(f)))
    left=[e for e in evs if e['gross']<=-0.05]; non=[e for e in evs if e['gross']>-0.05]
    assert len(evs)==15 and len(left)==7 and len(non)==8, (len(evs),len(left))
    def logsum(es): return float(np.sum(np.log1p(np.array([e['f'] for e in es])*(np.array([e['gross'] for e in es])-0.005)))) if es else 0.0
    for name,es in (("all15",evs),("left7",left),("nonleft8",non)):
        print(f"EVENT1025 w4_aug {name} n={len(es)} gross_med={np.median([e['gross'] for e in es]):.4f} gross_mean={np.mean([e['gross'] for e in es]):.4f} logsum_net05={logsum(es):.4f} f0_n={sum(e['f']==0 for e in es)} ever_picked={sum(any(tr[0]==e['en'] and tr[2]==e['i'] for sd in range(30) for tr in legs_tr['w4'][sd]) for e in es)} total_picks_across_seeds={sum(1 for e in es for sd in range(30) for tr in legs_tr['w4'][sd] if tr[0]==e['en'] and tr[2]==e['i'])}")
    sig_days=sorted(set(e['en'] for e in evs))
    print(f"SIGNAL1025 aug_signal_days={len(sig_days)} signals={len(evs)} per_day="+" ".join(f"{p.days[en]}:{sum(e['en']==en for e in evs)}" for en in sig_days))
    for e in sorted(evs,key=lambda e:(e['en'],e['sym'])):
        cls=collections.Counter()
        for sd in range(30):
            trs=legs_tr['w4'][sd]
            if any(tr[0]==e['en'] and tr[2]==e['i'] for tr in trs): cls['picked']+=1
            elif any(tr[0]==e['en'] for tr in trs): cls['other_same_day']+=1
            elif any(tr[0]<e['en']<=tr[1] for tr in trs): cls['blocked_holding_or_exitday']+=1
            else: cls['other_unclassified']+=1
        assert sum(cls.values())==30
        ks=[r for r in allrows if r['ent']==e['en'] and r['i']==e['i']]
        print(f"EV1025 entry={p.days[e['en']]} exit={p.days[e['x']]} sym={e['sym']} left={int(e['gross']<=-0.05)} gross={e['gross']:.4f} f={e['f']:.4f} open_ratio={e['op']:.4f} rp60_prev={p.rp60[e['en']-1,e['i']]:.4f} picked={cls['picked']}/30 other_same_day={cls['other_same_day']} blocked_holding_or_exitday={cls['blocked_holding_or_exitday']} other_unclassified={cls['other_unclassified']} contrib_leg_med_if_picked={np.median([r['contrib'] for r in ks]) if ks else float('nan'):.4f} contrib_sum_over_seeds={sum(r['contrib'] for r in ks):.4f}")
    # per-seed left vs nonleft-Aug vs carried split
    def grp_stats(name,fn):
        ns=np.array([sum(fn(r) for r in seed_rows[sd]) for sd in range(30)],float)
        cs=np.array([sum(r['contrib'] for r in seed_rows[sd] if fn(r)) for sd in range(30)])
        print(f"LEFT1025 {name} n_med={np.median(ns):.4f} n_mean={np.mean(ns):.4f} n_p10={np.percentile(ns,10):.4f} n_p90={np.percentile(ns,90):.4f} n_min={ns.min():.4f} n_max={ns.max():.4f} total_picks={int(ns.sum())} contrib_med={np.median(cs):.4f} contrib_mean={np.mean(cs):.4f} contrib_p10={np.percentile(cs,10):.4f} contrib_p90={np.percentile(cs,90):.4f} contrib_min={cs.min():.4f} contrib_max={cs.max():.4f} combo_approx_med={np.median(cs)/3:.4f}")
        return ns,cs
    nleft,cleft=grp_stats("left_aug_entry_gross_le_-0.05",lambda r:r['left'])
    grp_stats("left_effective_f_gt0",lambda r:r['left'] and r['f']>0)
    grp_stats("nonleft_aug_entry",lambda r:m_start<=r['ent']<=m_end and not r['left'])
    grp_stats("carried_in_jul_entry",lambda r:r['ent']<m_start)
    grp_stats("other_nonleft_plus_carried",lambda r:not r['left'])
    neg_sums=np.array([sum(r['contrib'] for r in seed_rows[sd] if r['contrib']<0) for sd in range(30)])
    print(f"LEFT1025 left_share_of_neg_contrib_med={np.median(cleft/neg_sums):.4f} seeds_picking_left={int((nleft>0).sum())}/30 seeds_picking_ge2left={int((nleft>=2).sum())}/30 total_left_picks={int(nleft.sum())} left_ever_picked_distinct={sum(1 for e in left if any(tr[0]==e['en'] and tr[2]==e['i'] for sd in range(30) for tr in legs_tr['w4'][sd]))}/7 nonleft_ever_picked_distinct={sum(1 for e in non if any(tr[0]==e['en'] and tr[2]==e['i'] for sd in range(30) for tr in legs_tr['w4'][sd]))}/8")
    assert abs(np.median(cleft)-(-0.1736))<5e-5 and np.median(nleft)==3
    # representative seed逐笔
    rows=seed_rows[rep]; leg_eq0=rows[0]['leg_eq0']
    print(f"REP1025 seed={rep} aug_factor={w4_aug_seeds[rep]:.4f} median={w4_aug:.4f} prior_close_eq={leg_eq0:.4f} aug31_eq={float(legs['w4'][rep,idx[-1]+1]):.4f} overlap={len(rows)} pos={sum(r['contrib']>0 for r in rows)} neg={sum(r['contrib']<0 for r in rows)} zero={sum(r['contrib']==0 for r in rows)} left_n={sum(r['left'] for r in rows)} sum_contrib={sum(r['contrib'] for r in rows):.4f} sum_pos={sum(r['contrib'] for r in rows if r['contrib']>0):.4f} sum_neg={sum(r['contrib'] for r in rows if r['contrib']<0):.4f} sum_left={sum(r['contrib'] for r in rows if r['left']):.4f}")
    for r in rows:
        print(f"WTR1025 seed={rep} sym={p.syms[r['i']]} kind={r['kind']} left={int(r['left'])} entry={p.days[r['ent']]} exit={p.days[r['exit']]} hold_td={r['exit']-r['ent']} prevclose={p.Cf[r['ent']-1,r['i']]:.4f} open_px={r['px']:.4f} open_ratio={r['px']/p.Cf[r['ent']-1,r['i']]:.4f} rp60_prev={p.rp60[r['ent']-1,r['i']]:.4f} f={r['f']:.4f} capb_legunits={r['capb']:.4f} base_value={r['base']:.4f} base_wt_prior_eq={r['base']/leg_eq0:.4f} end_value={r['endv']:.4f} full_gross={r['gross']:.4f} full_net05={r['net']:.4f} aug_seg_net_or_mtm={r['aug_seg']:.4f} aug_mtm_contrib_leg={r['contrib']:.4f} aug_combo_contrib_approx_1over3={r['contrib']/3:.4f} share_of_rep_aug_gain={r['contrib']/(w4_aug_seeds[rep]-1):.4f}")
    srt=sorted(rows,key=lambda r:-r['contrib'])
    print("RANK1025 "+" ".join(f"{k+1}:{p.syms[r['i']]}@{p.days[r['ent']]}={r['contrib']:.4f}/share{r['contrib']/(w4_aug_seeds[rep]-1):.4f}" for k,r in enumerate(srt))
          +f" top1_share={srt[0]['contrib']/(w4_aug_seeds[rep]-1):.4f} top2_share={sum(r['contrib'] for r in srt[:2])/(w4_aug_seeds[rep]-1):.4f} worst_share={srt[-1]['contrib']/(w4_aug_seeds[rep]-1):.4f}")
    # occupancy Aug close (held if ent<=t<exit), rep + across seeds
    occ=np.array([[sum(1 for r in seed_rows[sd] if r['ent']<=t<r['exit']) for t in range(m_start,m_end+1)] for sd in range(30)])
    print(f"OCC1025 aug_days={m_end-m_start+1} held_close_days_per_seed_dist={dict(collections.Counter(int(x) for x in occ.sum(axis=1)))} idle_close_days_med={float(np.median((1-occ).sum(axis=1))):.1f} rep_daily_held={list(occ[rep])} med_across_seeds_daily={[float(x) for x in np.median(occ,axis=0)]}")
    # cold/panic contrast (981口径, as 985/990)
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
                nneg=sum(v<0 for v in pnls),nzero=sum(v==0 for v in pnls),
                sumpos=sum(v for v in pnls if v>0),sumneg=sum(v for v in pnls if v<0),
                best=max(pnls) if pnls else 0.0,worst=min(pnls) if pnls else 0.0))
        def med(k): return float(np.median([r[k] for r in rows2]))
        def pc(k,q): return float(np.percentile([r[k] for r in rows2],q))
        print(f"TRADE1025 {mo} {leg} nseeds={nseeds} overlap_med={med('nov'):.1f} overlap_p10={pc('nov',10):.1f} overlap_p90={pc('nov',90):.1f} entered_med={med('nent'):.1f} exited_med={med('nexit'):.1f} pos_med={med('npos'):.1f} neg_med={med('nneg'):.1f} zero_med={med('nzero'):.1f} sum_pos_legcontrib_med={med('sumpos'):.4f} sum_neg_legcontrib_med={med('sumneg'):.4f} best_legcontrib_med={med('best'):.4f} worst_legcontrib_med={med('worst'):.4f}")

    # ---- inherited 1010/1015 focus: concentration of 2026-08-05 + 2026-08-26 cohorts in positive contribution, seed dispersion ----
    en_a=p.di["2026-08-05"]; en_b=p.di["2026-08-26"]
    def c_of(sd,en):
        ks=[r for r in seed_rows[sd] if r['ent']==en]
        assert len(ks)==1, (sd,p.days[en],len(ks))
        return ks[0]['contrib']
    ca=np.array([c_of(sd,en_a) for sd in range(30)])
    cb=np.array([c_of(sd,en_b) for sd in range(30)])
    c2=ca+cb
    assert abs(ca.mean()-0.1817)<5e-5 and abs(cb.mean()-0.0638)<5e-5
    assert (ca>0).all() and (cb>0).all()
    pos_sums=np.array([sum(r['contrib'] for r in seed_rows[sd] if r['contrib']>0) for sd in range(30)])
    neg_sums=np.array([sum(r['contrib'] for r in seed_rows[sd] if r['contrib']<0) for sd in range(30)])
    net_gain=w4_aug_seeds-1
    assert np.max(np.abs(pos_sums+neg_sums-net_gain))<1e-9
    def dist(name,x):
        print(f"DIST1025 {name} mean={x.mean():.4f} med={np.median(x):.4f} sd_pop={x.std():.4f} sd_samp={x.std(ddof=1):.4f} cv_pop={x.std()/x.mean() if x.mean()!=0 else float('nan'):.4f} p10={np.percentile(x,10):.4f} p25={np.percentile(x,25):.4f} p75={np.percentile(x,75):.4f} p90={np.percentile(x,90):.4f} iqr={np.percentile(x,75)-np.percentile(x,25):.4f} min={x.min():.4f} max={x.max():.4f} range={x.max()-x.min():.4f} distinct_4dp={len(set(np.round(x,4)))}")
    dist("c0805",ca); dist("c0826",cb); dist("c_two_sum",c2)
    dist("pos_sum_all8",pos_sums); dist("neg_sum_all8",neg_sums); dist("net_gain",net_gain)
    dist("share_0805_of_pos",ca/pos_sums); dist("share_0826_of_pos",cb/pos_sums)
    dist("share_two_of_pos",c2/pos_sums); dist("share_rest_pos_of_pos",(pos_sums-c2)/pos_sums)
    dist("rest_pos_sum",pos_sums-c2); dist("rest_net_ex_two",net_gain-c2)
    print(f"CORR1025 corr_c0805_c0826={np.corrcoef(ca,cb)[0,1]:.4f} corr_c_two_pos_sum={np.corrcoef(c2,pos_sums)[0,1]:.4f} corr_share_two_net_gain={np.corrcoef(c2/pos_sums,net_gain)[0,1]:.4f} corr_c_two_net_gain={np.corrcoef(c2,net_gain)[0,1]:.4f}")
    # cohort-level: net mean vs positive-part per-seed mean (pos part counts only contrib>0 seed-trades in cohort, /30)
    cohort_rows=[]
    for en in sorted(set(r['ent'] for r in allrows)):
        ks=[r for r in allrows if r['ent']==en]
        net_mean=sum(r['contrib'] for r in ks)/30
        pos_part=sum(r['contrib'] for r in ks if r['contrib']>0)/30
        neg_part=sum(r['contrib'] for r in ks if r['contrib']<0)/30
        cohort_rows.append((p.days[en],net_mean,pos_part,neg_part,len(ks),sum(r['contrib']>0 for r in ks)))
        print(f"COHORTPOS1025 entry={p.days[en]} pooled_n={len(ks)} pos_n={sum(r['contrib']>0 for r in ks)} neg_n={sum(r['contrib']<0 for r in ks)} zero_n={sum(r['contrib']==0 for r in ks)} net_mean_per_seed={net_mean:.4f} pos_part_per_seed_mean={pos_part:.4f} neg_part_per_seed_mean={neg_part:.4f}")
    tot_pos_part=sum(r[2] for r in cohort_rows)
    tot_pos_cohort_net=sum(r[1] for r in cohort_rows if r[1]>0)
    two_pos_part=sum(r[2] for r in cohort_rows if r[0] in ("2026-08-05","2026-08-26"))
    two_net=sum(r[1] for r in cohort_rows if r[0] in ("2026-08-05","2026-08-26"))
    assert abs(tot_pos_part-pos_sums.mean())<1e-9
    assert abs(two_pos_part-c2.mean())<1e-9 and abs(two_net-c2.mean())<1e-9
    print(f"CONC1025 pos_part_total_per_seed_mean={tot_pos_part:.4f} two_pos_part_mean={two_pos_part:.4f} share_two_of_pos_part_meanlevel={two_pos_part/tot_pos_part:.4f} share_0805_of_pos_part={ca.mean()/tot_pos_part:.4f} share_0826_of_pos_part={cb.mean()/tot_pos_part:.4f} rest_pos_part_mean={tot_pos_part-two_pos_part:.4f} share_rest_pos={1-two_pos_part/tot_pos_part:.4f} pos_cohort_net_total={tot_pos_cohort_net:.4f} two_net_mean={two_net:.4f} share_two_of_pos_cohort_net={two_net/tot_pos_cohort_net:.4f} net_gain_mean={net_gain.mean():.4f} two_over_net_gain_mean={two_net/net_gain.mean():.4f} neg_sum_mean={neg_sums.mean():.4f}")
    # HHI across cohorts on positive-part shares (mean level) and per-seed across positive trades
    shares_pospart=np.array([r[2]/tot_pos_part for r in cohort_rows])
    hhi_cohort=float((shares_pospart**2).sum())
    shares_netpos=np.array([max(r[1],0)/tot_pos_cohort_net for r in cohort_rows])
    hhi_net=float((shares_netpos**2).sum())
    hhi_seed=[]
    for sd in range(30):
        ps=np.array([r['contrib'] for r in seed_rows[sd] if r['contrib']>0])
        hhi_seed.append(float(((ps/ps.sum())**2).sum()))
    hhi_seed=np.array(hhi_seed)
    print(f"HHI1025 cohort_pos_part_hhi={hhi_cohort:.4f} eff_n_cohort_pos_part={1/hhi_cohort:.4f} cohort_pos_net_hhi={hhi_net:.4f} eff_n_cohort_pos_net={1/hhi_net:.4f} per_seed_pos_trade_hhi_med={np.median(hhi_seed):.4f} per_seed_pos_trade_hhi_mean={hhi_seed.mean():.4f} per_seed_hhi_p10={np.percentile(hhi_seed,10):.4f} per_seed_hhi_p90={np.percentile(hhi_seed,90):.4f} per_seed_hhi_min={hhi_seed.min():.4f} per_seed_hhi_max={hhi_seed.max():.4f} eff_n_pos_trades_med={np.median(1/hhi_seed):.4f}")
    for d,nm,pp,np_,n,pn in sorted(cohort_rows,key=lambda r:-r[2]):
        print(f"POSRANK1025 entry={d} pos_part={pp:.4f} share_of_pos_part={pp/tot_pos_part:.4f} net_mean={nm:.4f} neg_part={np_:.4f} pooled_n={n} pos_n={pn}")
    # symbol split inside two cohorts (queue-mean parts, 1000/1005口径)
    for (en,x,i),ks in sorted([kv for kv in groups.items() if kv[0][0] in (en_a,en_b)]):
        part=sum(r['contrib'] for r in ks)/30
        print(f"SYM1025 entry={p.days[en]} sym={p.syms[i]} picked={len(ks)}/30 contrib_med={np.median([r['contrib'] for r in ks]):.4f} contrib_mean_picked={np.mean([r['contrib'] for r in ks]):.4f} queue_mean_part={part:.4f} share_of_pos_part_total={part/tot_pos_part:.4f} share_of_two={part/two_pos_part:.4f}")
    # per-seed rows + share bands
    sh2=c2/pos_sums
    for sd in range(30):
        sym_a=[r for r in seed_rows[sd] if r['ent']==en_a][0]
        print(f"SEED1025 seed={sd} sym0805={p.syms[sym_a['i']]} c0805={ca[sd]:.4f} c0826={cb[sd]:.4f} c_two={c2[sd]:.4f} pos_sum={pos_sums[sd]:.4f} neg_sum={neg_sums[sd]:.4f} net_gain={net_gain[sd]:.4f} share_two_of_pos={sh2[sd]:.4f} share_0805_of_pos={ca[sd]/pos_sums[sd]:.4f} share_0826_of_pos={cb[sd]/pos_sums[sd]:.4f} rest_pos={pos_sums[sd]-c2[sd]:.4f} hhi_pos={hhi_seed[sd]:.4f}")
    print(f"BAND1025 share_two_of_pos gt0.90={int((sh2>0.90).sum())}/30 gt0.85={int((sh2>0.85).sum())}/30 gt0.80={int((sh2>0.80).sum())}/30 lt0.75={int((sh2<0.75).sum())}/30 min_seed={int(np.argmin(sh2))} max_seed={int(np.argmax(sh2))} c_two_min_seed={int(np.argmin(c2))} c_two_max_seed={int(np.argmax(c2))} seeds_net_gain_le0={int((net_gain<=0).sum())}/30 seeds_two_gt_net_gain={int((c2>net_gain).sum())}/30 seeds_rest_net_neg={int(((net_gain-c2)<0).sum())}/30")
    # bimodality of c0805 by picked symbol
    for (en,x,i),ks in sorted([kv for kv in groups.items() if kv[0][0]==en_a]):
        cs=np.array([r['contrib'] for r in ks])
        print(f"BIMODAL1025 sym={p.syms[i]} n={len(ks)} c0805_med={np.median(cs):.4f} mean={cs.mean():.4f} sd_pop={cs.std():.4f} min={cs.min():.4f} max={cs.max():.4f} range={cs.max()-cs.min():.4f}")
    print(f"EX1025 ex_two_factor_arith_med={np.median(1+net_gain-c2):.4f} ex_two_factor_arith_mean={np.mean(1+net_gain-c2):.4f} ex_two_seeds_gt1={int(((1+net_gain-c2)>1).sum())}/30 combo_approx_two_mean={c2.mean()/3:.4f} combo_approx_0805_mean={ca.mean()/3:.4f} combo_approx_0826_mean={cb.mean()/3:.4f}")
    en_c=p.di["2026-08-24"]
    in24=np.array([any(r['ent']==en_c for r in seed_rows[sd]) for sd in range(30)])
    assert in24.sum()==13
    for name,mask in (("entered_0824",in24),("not_entered_0824",~in24)):
        print(f"GROUP1025 {name} n_seeds={int(mask.sum())} share_two_of_pos_med={np.median(sh2[mask]):.4f} share_two_of_pos_mean={sh2[mask].mean():.4f} share_two_min={sh2[mask].min():.4f} share_two_max={sh2[mask].max():.4f} rest_pos_med={np.median((pos_sums-c2)[mask]):.4f} rest_pos_mean={(pos_sums-c2)[mask].mean():.4f} c_two_med={np.median(c2[mask]):.4f} net_gain_med={np.median(net_gain[mask]):.4f} seeds_share_gt090={int((sh2[mask]>0.90).sum())}/{int(mask.sum())}")

    # ---- inherited 1015 focus: 2026-08-24 cohort composition, pos_part 0.0423 decomposition, bimodal-share relation ----
    rows24={sd:[r for r in seed_rows[sd] if r['ent']==en_c] for sd in range(30)}
    assert all(len(rows24[sd])==(1 if in24[sd] else 0) for sd in range(30))
    c24=np.array([rows24[sd][0]['contrib'] if in24[sd] else 0.0 for sd in range(30)])
    assert (c24[in24]>0).all() and (c24[~in24]==0).all()
    assert set(p.syms[rows24[sd][0]['i']] for sd in range(30) if in24[sd])=={"sh603095"}
    assert set(p.days[rows24[sd][0]['exit']] for sd in range(30) if in24[sd])=={"2026-08-25"}
    pos_part24=float(c24.sum()/30); entered_mean24=float(c24[in24].mean()); entered_med24=float(np.median(c24[in24]))
    assert abs(pos_part24-0.0423)<5e-5 and abs(entered_mean24-0.0976)<5e-5 and abs(entered_med24-0.0959)<5e-5
    assert abs(pos_part24-(13/30)*entered_mean24)<1e-12
    share24=c24/pos_sums; other_rest=pos_sums-c2-c24; share_three=(c2+c24)/pos_sums; share_other=other_rest/pos_sums
    assert np.min(other_rest)>=-1e-12
    assert np.max(np.abs(sh2+share24+share_other-1))<1e-12
    base_wt24=np.array([rows24[sd][0]['capb']/rows24[sd][0]['leg_eq0'] if in24[sd] else np.nan for sd in range(30)])
    aug_seg24=np.array([rows24[sd][0]['aug_seg'] if in24[sd] else np.nan for sd in range(30)])
    f24=np.array([rows24[sd][0]['f'] if in24[sd] else np.nan for sd in range(30)])
    assert np.max(np.abs(c24[in24]-base_wt24[in24]*aug_seg24[in24]))<1e-12
    print(f"DECOMP1025 entry=2026-08-24 sym=sh603095 exit=2026-08-25 entered={int(in24.sum())}/30 entered_frac={in24.mean():.4f} entered_contrib_mean={entered_mean24:.4f} entered_contrib_med={entered_med24:.4f} contrib_sum_over_seeds={c24.sum():.4f} pos_part_per_seed_mean={pos_part24:.4f} decomp_frac_x_entered_mean={(13/30)*entered_mean24:.4f} share_of_pos_part_total={pos_part24/tot_pos_part:.4f} rest_pos_part_mean={tot_pos_part-two_pos_part:.4f} share_of_rest_pos_part={pos_part24/(tot_pos_part-two_pos_part):.4f} other_rest_pos_mean={other_rest.mean():.4f} three_cohort_pos_part_mean={two_pos_part+pos_part24:.4f} share_three_of_pos_part_meanlevel={(two_pos_part+pos_part24)/tot_pos_part:.4f} combo_approx_pos_part_1over3={pos_part24/3:.4f}")
    dist("c0824_entered13",c24[in24]); dist("c0824_all30_zero_inflated",c24)
    dist("share_0824_of_pos_entered13",share24[in24]); dist("share_0824_of_pos_all30",share24)
    dist("share_three_0805_0826_0824_of_pos_all30",share_three)
    dist("share_three_entered13",share_three[in24]); dist("share_three_not_entered17",share_three[~in24])
    dist("other_rest_pos_entered13",other_rest[in24]); dist("other_rest_pos_not_entered17",other_rest[~in24])
    dist("base_wt_capb_over_leg_eq0_entered13",base_wt24[in24])
    dist("share_two_ex0824_denom_entered13",c2[in24]/(pos_sums[in24]-c24[in24]))
    print(f"IDENT1025 f_entered_distinct={len(set(np.round(f24[in24],4)))} f={np.median(f24[in24]):.4f} aug_seg_entered_distinct={len(set(np.round(aug_seg24[in24],4)))} aug_seg={np.median(aug_seg24[in24]):.4f} gross_distinct={len(set(round(rows24[sd][0]['gross'],4) for sd in range(30) if in24[sd]))} full_net05={np.median([rows24[sd][0]['net'] for sd in range(30) if in24[sd]]):.4f} corr_c0824_base_wt_entered={np.corrcoef(c24[in24],base_wt24[in24])[0,1]:.4f}")
    for name,mask in (("entered_0824",in24),("not_entered_0824",~in24)):
        print(f"GROUP24_1025 {name} n_seeds={int(mask.sum())} c0824_mean={c24[mask].mean():.4f} c0824_med={np.median(c24[mask]):.4f} share_two_med={np.median(sh2[mask]):.4f} share_two_mean={sh2[mask].mean():.4f} share_two_min={sh2[mask].min():.4f} share_two_max={sh2[mask].max():.4f} share_0824_med={np.median(share24[mask]):.4f} share_0824_mean={share24[mask].mean():.4f} share_three_med={np.median(share_three[mask]):.4f} share_three_mean={share_three[mask].mean():.4f} share_three_min={share_three[mask].min():.4f} share_three_max={share_three[mask].max():.4f} other_rest_pos_med={np.median(other_rest[mask]):.4f} other_rest_pos_mean={other_rest[mask].mean():.4f} pos_sum_med={np.median(pos_sums[mask]):.4f} c_two_med={np.median(c2[mask]):.4f} net_gain_med={np.median(net_gain[mask]):.4f} net_gain_mean={net_gain[mask].mean():.4f}")
    print(f"GAP1025 share_two_med_gap_not_minus_entered={np.median(sh2[~in24])-np.median(sh2[in24]):.4f} share_three_med_gap_not_minus_entered={np.median(share_three[~in24])-np.median(share_three[in24]):.4f} share_two_ex0824denom_med_entered={np.median(c2[in24]/(pos_sums[in24]-c24[in24])):.4f} share_two_med_not={np.median(sh2[~in24]):.4f} entered_share_two_lt075={int((sh2[in24]<0.75).sum())}/13 not_share_two_gt090={int((sh2[~in24]>0.90).sum())}/17 entered_share_three_gt090={int((share_three[in24]>0.90).sum())}/13 not_share_three_gt090={int((share_three[~in24]>0.90).sum())}/17 all_share_three_gt090={int((share_three>0.90).sum())}/30")
    # entry chain: 08-19 pick -> 08-21 entry/block -> 08-24 entry/block
    en_0819=p.di["2026-08-19"]; en_0821=p.di["2026-08-21"]
    chain=collections.Counter()
    for sd in range(30):
        sym19=[p.syms[r['i']] for r in seed_rows[sd] if r['ent']==en_0819]
        assert len(sym19)==1
        in21=any(r['ent']==en_0821 for r in seed_rows[sd])
        chain[(sym19[0],int(in21),int(in24[sd]))]+=1
        assert in21==(not in24[sd])
        assert (sym19[0]=="sh600367")==bool(in24[sd]) and (sym19[0]=="sz001366")==bool(not in24[sd])
    for k in sorted(chain):
        print(f"CHAIN1025 sym0819={k[0]} entered_0821={k[1]} entered_0824={k[2]} n_seeds={chain[k]}")
    c0819=np.array([[r['contrib'] for r in seed_rows[sd] if r['ent']==en_0819][0] for sd in range(30)])
    c0821=np.array([sum(r['contrib'] for r in seed_rows[sd] if r['ent']==en_0821) for sd in range(30)])
    print(f"CHAIN1025 entered0824_c0819_med={np.median(c0819[in24]):.4f} not_c0819_med={np.median(c0819[~in24]):.4f} entered0824_c0821_med={np.median(c0821[in24]):.4f} not_c0821_med={np.median(c0821[~in24]):.4f} entered0824_seeds={sorted(int(sd) for sd in range(30) if in24[sd])} not_seeds={sorted(int(sd) for sd in range(30) if not in24[sd])}")
    # per-trade rows for the 13 entered seeds
    ranks24=[]
    for sd in range(30):
        if not in24[sd]: continue
        r=rows24[sd][0]; sym_a=[x for x in seed_rows[sd] if x['ent']==en_a][0]
        pos_sorted=sorted([x['contrib'] for x in seed_rows[sd] if x['contrib']>0],reverse=True)
        rank=pos_sorted.index(r['contrib'])+1; ranks24.append(rank)
        print(f"TRADE24_1025 seed={sd} sym0805={p.syms[sym_a['i']]} c0805={ca[sd]:.4f} c0826={cb[sd]:.4f} c_two={c2[sd]:.4f} c0824={c24[sd]:.4f} base_wt={base_wt24[sd]:.4f} f={r['f']:.4f} aug_seg={r['aug_seg']:.4f} full_gross={r['gross']:.4f} full_net05={r['net']:.4f} pos_sum={pos_sums[sd]:.4f} share_two={sh2[sd]:.4f} share_0824={share24[sd]:.4f} share_three={share_three[sd]:.4f} other_rest_pos={other_rest[sd]:.4f} neg_sum={neg_sums[sd]:.4f} net_gain={net_gain[sd]:.4f} rank_among_pos={rank} n_pos={len(pos_sorted)}")
    print(f"RANK24_1025 rank_among_pos_dist={dict(collections.Counter(ranks24))} c0824_gt_c0826={int((c24[in24]>cb[in24]).sum())}/13 c0824_lt_c0805={int((c24[in24]<ca[in24]).sum())}/13")
    # subgroup by 08-05 pick, within entered / not
    for name,mask in (("entered_0824",in24),("not_entered_0824",~in24)):
        for sym in ("sh600105","sz001267"):
            m=np.array([bool(mask[sd]) and p.syms[[r for r in seed_rows[sd] if r['ent']==en_a][0]['i']]==sym for sd in range(30)])
            if m.sum()==0: continue
            print(f"SUB24_1025 {name} sym0805={sym} n_seeds={int(m.sum())} c0805_med={np.median(ca[m]):.4f} c0824_med={np.median(c24[m]):.4f} share_two_med={np.median(sh2[m]):.4f} share_two_min={sh2[m].min():.4f} share_two_max={sh2[m].max():.4f} share_0824_med={np.median(share24[m]):.4f} share_three_med={np.median(share_three[m]):.4f} pos_sum_med={np.median(pos_sums[m]):.4f} net_gain_med={np.median(net_gain[m]):.4f}")
    print(f"CORR24_1025 corr_c0824all_share_two={np.corrcoef(c24,sh2)[0,1]:.4f} corr_c0824all_pos_sum={np.corrcoef(c24,pos_sums)[0,1]:.4f} corr_c0824all_net_gain={np.corrcoef(c24,net_gain)[0,1]:.4f} corr_c0824all_c_two={np.corrcoef(c24,c2)[0,1]:.4f} corr_c0824entered_share_two={np.corrcoef(c24[in24],sh2[in24])[0,1]:.4f} corr_c0824entered_c_two={np.corrcoef(c24[in24],c2[in24])[0,1]:.4f} corr_share0824_share_two_all={np.corrcoef(share24,sh2)[0,1]:.4f} corr_share0824_share_two_entered={np.corrcoef(share24[in24],sh2[in24])[0,1]:.4f}")
    ex_share=c2[in24]/(pos_sums[in24]-c24[in24]); ex_net=net_gain[in24]-c24[in24]
    print(f"EX24_1025 entered_share_two_ex0824denom_med={np.median(ex_share):.4f} mean={ex_share.mean():.4f} min={ex_share.min():.4f} max={ex_share.max():.4f} entered_net_ex0824_arith_med={np.median(ex_net):.4f} mean={ex_net.mean():.4f} min={ex_net.min():.4f} max={ex_net.max():.4f} entered_net_ex0824_gt0={int((ex_net>0).sum())}/13 entered_net_gt0={int((net_gain[in24]>0).sum())}/13 not_net_gt0={int((net_gain[~in24]>0).sum())}/17")

    # ---- 1025 focus: three-cohort share per-seed distribution + remaining positive-part composition ----
    c3=c2+c24; share_other=other_rest/pos_sums
    assert np.max(np.abs(c3+other_rest-pos_sums))<1e-12
    assert np.max(np.abs(share_three+share_other-1))<1e-12
    # 1015 anchors
    assert abs(pos_part24-0.0423)<5e-5 and int(in24.sum())==13
    gap_three_med=float(np.median(share_three[~in24])-np.median(share_three[in24]))
    assert abs(gap_three_med-0.0001)<5e-5, gap_three_med
    assert abs(np.median(share_three)-0.9851)<5e-5 and abs(share_three.mean()-0.9857)<5e-5
    assert abs(other_rest.mean()-0.0042)<5e-5 and int((share_three>0.90).sum())==30
    print(f"ANCHOR1025 pos_part0824={pos_part24:.4f} entered0824={int(in24.sum())}/30 share_three_med_entered={np.median(share_three[in24]):.4f} share_three_med_not={np.median(share_three[~in24]):.4f} share_three_med_gap_not_minus_entered={gap_three_med:.4f} share_three_med_all30={np.median(share_three):.4f} share_three_mean_all30={share_three.mean():.4f} other_rest_mean={other_rest.mean():.4f} seeds_share_three_gt090={int((share_three>0.90).sum())}/30")
    dist("c_three_sum_all30",c3); dist("c_three_entered13",c3[in24]); dist("c_three_not17",c3[~in24])
    dist("share_other_rest_of_pos_all30",share_other)
    dist("share_other_entered13",share_other[in24]); dist("share_other_not17",share_other[~in24])
    dist("other_rest_pos_all30",other_rest)
    # within-three composition (normalized by c3) + per-seed three-cohort HHI
    w05,w26,w24=ca/c3,cb/c3,c24/c3
    assert np.max(np.abs(w05+w26+w24-1))<1e-12
    dist("within_three_w0805_all30",w05); dist("within_three_w0826_all30",w26); dist("within_three_w0824_all30",w24)
    dist("within_three_w0824_entered13",w24[in24])
    hhi3=w05**2+w26**2+w24**2
    dist("hhi_within_three_all30",hhi3); dist("eff_n_within_three_all30",1/hhi3)
    # sorted share_three + bands + duplicates (identical rounded paths)
    order=np.argsort(share_three)
    print("SORT1025 share_three_asc="+" ".join(f"{int(sd)}:{share_three[sd]:.4f}" for sd in order))
    print("SORT1025 share_other_desc="+" ".join(f"{int(sd)}:{share_other[sd]:.4f}" for sd in order[::-1]))
    print("SORT1025 other_rest_desc="+" ".join(f"{int(sd)}:{other_rest[sd]:.4f}" for sd in np.argsort(-other_rest)))
    for th in (0.90,0.95,0.97,0.98,0.985,0.99,0.995):
        print(f"BAND1025 share_three_gt{th:.3f}={int((share_three>th).sum())}/30 entered={int((share_three[in24]>th).sum())}/13 not={int((share_three[~in24]>th).sum())}/17")
    print(f"BAND1025 share_three_eq1={int((share_three>=1-1e-12).sum())}/30 seeds_eq1={sorted(int(sd) for sd in range(30) if share_three[sd]>=1-1e-12)} other_rest_eq0={int((other_rest<=1e-12).sum())}/30 share_three_min_seed={int(np.argmin(share_three))} share_three_min={share_three.min():.4f} other_rest_max_seed={int(np.argmax(other_rest))} other_rest_max={other_rest.max():.4f} deciles_share_three="+" ".join(f"p{q}={np.percentile(share_three,q):.4f}" for q in range(0,101,10)))
    key_groups=collections.Counter(tuple(np.round([share_three[sd],other_rest[sd],c3[sd],pos_sums[sd]],4)) for sd in range(30))
    print(f"DUP1025 distinct_share_three_4dp={len(set(np.round(share_three,4)))} distinct_other_rest_4dp={len(set(np.round(other_rest,4)))} distinct_key_tuple_groups={len(key_groups)} dup_group_sizes={dict(collections.Counter(key_groups.values()))}")
    # remaining positive part by source cohort (positive part per seed; net printed separately)
    other_ens=sorted(set(r['ent'] for r in allrows if r['ent'] not in (en_a,en_b,en_c)))
    src_pos={}; src_net={}; src_sym={}
    for en in other_ens:
        pos_arr=np.array([sum(max(r['contrib'],0.0) for r in seed_rows[sd] if r['ent']==en) for sd in range(30)])
        net_arr=np.array([sum(r['contrib'] for r in seed_rows[sd] if r['ent']==en) for sd in range(30)])
        src_pos[en]=pos_arr; src_net[en]=net_arr
        ks=[r for r in allrows if r['ent']==en]
        print(f"SRC1025 entry={p.days[en]} pooled_n={len(ks)} pos_n={sum(r['contrib']>0 for r in ks)} neg_n={sum(r['contrib']<0 for r in ks)} zero_n={sum(r['contrib']==0 for r in ks)} pos_part_mean={pos_arr.mean():.4f} share_of_other_rest_meanlevel={pos_arr.mean()/other_rest.mean() if other_rest.mean()>0 else float('nan'):.4f} share_of_pos_part_total={pos_arr.mean()/tot_pos_part:.4f} net_mean={net_arr.mean():.4f} neg_part_mean={np.minimum(net_arr,0).mean() if False else sum(r['contrib'] for r in ks if r['contrib']<0)/30:.4f} seeds_pos={int((pos_arr>0).sum())}/30 pos_med_all30={np.median(pos_arr):.4f} pos_max={pos_arr.max():.4f}")
        dist(f"src_pos_{p.days[en]}",pos_arr)
    assert np.max(np.abs(sum(src_pos.values())-other_rest))<1e-12
    en_0731=p.di["2026-07-31"]; en_0831=p.di["2026-08-31"]
    assert abs(src_pos[en_0731].mean()-0.0014)<5e-5 and abs(src_pos[en_0831].mean()-0.0028)<5e-5
    assert all(src_pos[en].sum()==0 for en in other_ens if en not in (en_0731,en_0831))
    print(f"SRC1025 other_rest_mean={other_rest.mean():.4f} decomp_0731={src_pos[en_0731].mean():.4f} decomp_0831={src_pos[en_0831].mean():.4f} decomp_others=0.0000 share_0731_of_other={src_pos[en_0731].mean()/other_rest.mean():.4f} share_0831_of_other={src_pos[en_0831].mean()/other_rest.mean():.4f} three_pos_part_mean={c3.mean():.4f} share_three_meanlevel={c3.mean()/tot_pos_part:.4f} share_other_meanlevel={other_rest.mean()/tot_pos_part:.4f} combo_approx_other_1over3={other_rest.mean()/3:.4f}")
    # distinct positive picks inside remaining part
    for (en,x,i),ks in sorted(groups.items()):
        if en in (en_a,en_b,en_c): continue
        pos_ks=[r for r in ks if r['contrib']>0]
        part=sum(r['contrib'] for r in pos_ks)/30
        print(f"SRCPICK1025 entry={p.days[en]} exit={p.days[x]} sym={p.syms[i]} picked={len(ks)}/30 pos_seeds={len(pos_ks)} contrib_med_picked={np.median([r['contrib'] for r in ks]):.4f} contrib_min={min(r['contrib'] for r in ks):.4f} contrib_max={max(r['contrib'] for r in ks):.4f} pos_part_mean={part:.4f} share_of_other={part/other_rest.mean() if other_rest.mean()>0 else float('nan'):.4f} share_of_pos_part_total={part/tot_pos_part:.4f} net_mean_part={sum(r['contrib'] for r in ks)/30:.4f}")
    # per-seed source classification
    def src_class(sd):
        a=src_pos[en_0731][sd]>0; b=src_pos[en_0831][sd]>0
        return "both_0731_0831" if a and b else "0731_only" if a else "0831_only" if b else "none"
    cls=[src_class(sd) for sd in range(30)]
    for name in ("none","0731_only","0831_only","both_0731_0831"):
        m=np.array([c==name for c in cls])
        if m.sum()==0:
            print(f"CLASS1025 {name} n_seeds=0"); continue
        print(f"CLASS1025 {name} n_seeds={int(m.sum())} entered0824={int((m&in24).sum())} not0824={int((m&~in24).sum())} share_three_med={np.median(share_three[m]):.4f} share_three_min={share_three[m].min():.4f} share_three_max={share_three[m].max():.4f} other_rest_med={np.median(other_rest[m]):.4f} other_rest_mean={other_rest[m].mean():.4f} other_rest_max={other_rest[m].max():.4f} seeds={sorted(int(sd) for sd in range(30) if m[sd])}")
    # group by carried-in / carried-out pick
    for en,label in ((en_0731,"sym0731"),(en_0831,"sym0831")):
        for sym in sorted(set(p.syms[r['i']] for r in allrows if r['ent']==en)):
            m=np.array([any(r['ent']==en and p.syms[r['i']]==sym for r in seed_rows[sd]) for sd in range(30)])
            print(f"SYM1025 {label}={sym} n_seeds={int(m.sum())} src_pos_mean={src_pos[en][m].mean():.4f} src_pos_med={np.median(src_pos[en][m]):.4f} src_net_med={np.median(src_net[en][m]):.4f} share_three_med={np.median(share_three[m]):.4f} other_rest_med={np.median(other_rest[m]):.4f} other_rest_mean={other_rest[m].mean():.4f}")
    # per-seed rows sorted by share_three ascending
    for sd in order:
        sd=int(sd)
        sym=lambda en: next((p.syms[r['i']] for r in seed_rows[sd] if r['ent']==en),"-")
        print(f"THREE1025 seed={sd} entered0824={int(in24[sd])} sym0805={sym(en_a)} sym0731={sym(en_0731)} sym0831={sym(en_0831)} c0805={ca[sd]:.4f} c0826={cb[sd]:.4f} c0824={c24[sd]:.4f} c_three={c3[sd]:.4f} pos_sum={pos_sums[sd]:.4f} share_three={share_three[sd]:.4f} share_other={share_other[sd]:.4f} other_rest={other_rest[sd]:.4f} src0731_pos={src_pos[en_0731][sd]:.4f} src0831_pos={src_pos[en_0831][sd]:.4f} src_class={cls[sd]} n_pos={sum(r['contrib']>0 for r in seed_rows[sd])} neg_sum={neg_sums[sd]:.4f} net_gain={net_gain[sd]:.4f}")
    print(f"CORR1025 corr_share_three_other_rest={np.corrcoef(share_three,other_rest)[0,1]:.4f} corr_share_three_pos_sum={np.corrcoef(share_three,pos_sums)[0,1]:.4f} corr_share_three_c_three={np.corrcoef(share_three,c3)[0,1]:.4f} corr_share_three_net_gain={np.corrcoef(share_three,net_gain)[0,1]:.4f} corr_other_rest_pos_sum={np.corrcoef(other_rest,pos_sums)[0,1]:.4f} corr_other_rest_net_gain={np.corrcoef(other_rest,net_gain)[0,1]:.4f} corr_src0731_src0831={np.corrcoef(src_pos[en_0731],src_pos[en_0831])[0,1]:.4f}")
    print(f"EX1025 ex_three_factor_arith_med={np.median(1+net_gain-c3):.4f} ex_three_factor_arith_mean={np.mean(1+net_gain-c3):.4f} ex_three_seeds_gt1={int(((1+net_gain-c3)>1).sum())}/30 other_net_all_cohorts_mean={sum(src_net[en].mean() for en in other_ens):.4f} other_net_med={np.median(sum(src_net.values())):.4f}")
    # ---- 1025 focus: remaining positive part 08-31 cohort composition (sh605006/sh600714 picked seeds, sh603045 zero positive) vs 07-31 carried-in ----
    # NOTE correction: 07-31 positive part is NOT zero (1020 anchor 0.0014, sh603171 9/30); true-zero cohorts are 08-10/08-13/08-19/08-21.
    assert abs(src_pos[en_0831].mean()-0.0028)<5e-5 and abs(src_pos[en_0731].mean()-0.0014)<5e-5
    assert abs(other_rest.mean()-0.0042)<5e-5
    assert abs(src_pos[en_0831].mean()/other_rest.mean()-0.6642)<5e-5
    assert abs(src_pos[en_0731].mean()/other_rest.mean()-0.3358)<5e-5
    def row_of(sd,en):
        ks=[r for r in seed_rows[sd] if r['ent']==en]
        assert len(ks)==1, (sd,p.days[en],len(ks))
        return ks[0]
    def sym_of(sd,en): return p.syms[row_of(sd,en)['i']]
    c0831=np.array([row_of(sd,en_0831)['contrib'] for sd in range(30)])
    c0731=np.array([row_of(sd,en_0731)['contrib'] for sd in range(30)])
    pos0831=np.maximum(c0831,0.0); pos0731=np.maximum(c0731,0.0)
    assert np.max(np.abs(pos0831-src_pos[en_0831]))<1e-12 and np.max(np.abs(pos0731-src_pos[en_0731]))<1e-12
    assert np.max(np.abs(pos0831+pos0731-other_rest))<1e-12
    syms0831=[sym_of(sd,en_0831) for sd in range(30)]
    syms0731=[sym_of(sd,en_0731) for sd in range(30)]
    assert collections.Counter(syms0831)=={"sh605006":15,"sh600714":9,"sh603045":6}
    assert collections.Counter(syms0731)=={"sh600702":9,"sh603171":9,"sh605033":7,"sh600418":5}
    print(f"ANCHOR1025 other_rest_mean={other_rest.mean():.4f} other_rest_med={np.median(other_rest):.4f} src0831_pos_mean={pos0831.mean():.4f} share0831_of_other={pos0831.mean()/other_rest.mean():.4f} src0731_pos_mean={pos0731.mean():.4f} share0731_of_other={pos0731.mean()/other_rest.mean():.4f} src0731_pos_is_zero=0 src0731_pos_seeds={int((pos0731>0).sum())}/30 src0831_pos_seeds={int((pos0831>0).sum())}/30 net0831_mean={c0831.mean():.4f} net0731_mean={c0731.mean():.4f} neg0731_mean={np.minimum(c0731,0).mean():.4f} neg0831_mean={np.minimum(c0831,0).mean():.4f}")
    # per-symbol 08-31 (and 07-31 contrast): picked-seed contrib / base_wt / aug_seg identity, decomposition, shares
    for en,label in ((en_0831,"0831"),(en_0731,"0731")):
        for sym in sorted(set(sym_of(sd,en) for sd in range(30))):
            m=np.array([sym_of(sd,en)==sym for sd in range(30)])
            rows=[row_of(sd,en) for sd in range(30) if m[sd]]
            cs=np.array([r['contrib'] for r in rows]); bw=np.array([r['base']/r['leg_eq0'] for r in rows])
            seg=np.array([r['aug_seg'] for r in rows]); ps=np.maximum(cs,0.0)
            assert np.max(np.abs(cs-bw*seg))<1e-9
            # aug_seg constant per symbol (same px/f/MTM-or-exit price); contrib variation = base_wt only
            assert len(set(np.round(seg,10)))==1, (label,sym,seg)
            pos_all30=np.array([max(row_of(sd,en)['contrib'],0.0) if sym_of(sd,en)==sym else 0.0 for sd in range(30)])
            net_all30=np.array([row_of(sd,en)['contrib'] if sym_of(sd,en)==sym else 0.0 for sd in range(30)])
            r0=rows[0]
            share_other_seed=np.array([pos_all30[sd]/other_rest[sd] if other_rest[sd]>0 else 0.0 for sd in range(30)])
            share_pos_seed=np.array([pos_all30[sd]/pos_sums[sd] for sd in range(30)])
            print(f"SYM1025 entry={p.days[en]} sym={sym} picked={int(m.sum())}/30 picked_frac={m.mean():.4f} pos_seeds={int((cs>0).sum())} neg_seeds={int((cs<0).sum())} zero_seeds={int((cs==0).sum())} seeds={sorted(int(sd) for sd in range(30) if m[sd])} exit={p.days[r0['exit']]} prevclose={p.Cf[en-1,r0['i']]:.4f} open_px={r0['px']:.4f} open_ratio={r0['px']/p.Cf[en-1,r0['i']]:.4f} rp60_prev={p.rp60[en-1,r0['i']]:.4f} f={r0['f']:.4f} aug31_close={p.Cf[m_end,r0['i']]:.4f} aug_mtm_ret_close_over_open={p.Cf[m_end,r0['i']]/r0['px']-1:.4f} aug_seg={seg[0]:.4f} full_gross={r0['gross']:.4f} full_net05={r0['net']:.4f} contrib_picked_mean={cs.mean():.4f} contrib_picked_med={np.median(cs):.4f} contrib_picked_sd={cs.std():.4f} contrib_picked_p10={np.percentile(cs,10):.4f} contrib_picked_p90={np.percentile(cs,90):.4f} contrib_picked_min={cs.min():.4f} contrib_picked_max={cs.max():.4f} contrib_picked_range={cs.max()-cs.min():.4f} distinct_contrib_4dp={len(set(np.round(cs,4)))} base_wt_mean={bw.mean():.4f} base_wt_med={np.median(bw):.4f} base_wt_min={bw.min():.4f} base_wt_max={bw.max():.4f} corr_contrib_base_wt={np.corrcoef(cs,bw)[0,1] if cs.std()>0 and bw.std()>0 else float('nan'):.4f} pos_part_mean_all30={pos_all30.mean():.4f} decomp_frac_x_picked_pos_mean={m.mean()*ps.mean():.4f} share_of_other_rest={pos_all30.mean()/other_rest.mean():.4f} share_of_pos_part_total={pos_all30.mean()/tot_pos_part:.4f} net_mean_part_all30={net_all30.mean():.4f} share_of_other_seed_med_picked={np.median(share_other_seed[m]):.4f} share_of_pos_seed_med_picked={np.median(share_pos_seed[m]):.4f} other_rest_med_picked={np.median(other_rest[m]):.4f} other_rest_mean_picked={other_rest[m].mean():.4f} share_three_med_picked={np.median(share_three[m]):.4f} net_gain_med_picked={np.median(net_gain[m]):.4f} entered0824_picked={int((m&in24).sum())}/{int(m.sum())}")
            dist(f"contrib_picked_{label}_{sym}",cs)
            dist(f"pos_all30_zeroinfl_{label}_{sym}",pos_all30)
            dist(f"base_wt_picked_{label}_{sym}",bw)
    # explicit zero-positive check sh603045 + true-zero cohorts contrast
    m045=np.array([s=="sh603045" for s in syms0831])
    assert (c0831[m045]<0).all() and pos0831[m045].sum()==0
    print(f"ZERO1025 sym0831=sh603045 picked={int(m045.sum())}/30 pos_seeds=0 pos_part_mean=0.0000 contrib_picked_med={np.median(c0831[m045]):.4f} contrib_picked_mean={c0831[m045].mean():.4f} net_mean_part={c0831[m045].sum()/30:.4f} other_rest_mean_picked={other_rest[m045].mean():.4f} other_rest_max_picked={other_rest[m045].max():.4f} seeds_other_rest_gt0={int((other_rest[m045]>0).sum())}/{int(m045.sum())} note=other_rest_for_these_seeds_comes_only_from_0731_if_sh603171")
    for en in other_ens:
        print(f"ZERO1025 cohort entry={p.days[en]} pos_part_mean={src_pos[en].mean():.4f} pos_seeds={int((src_pos[en]>0).sum())}/30 net_mean={src_net[en].mean():.4f} is_true_zero_pos={int(src_pos[en].sum()==0)}")
    # within-other_rest fractions per seed (other_rest>0: 25 seeds)
    has=other_rest>0
    w0831=np.where(has,pos0831/np.where(has,other_rest,1.0),0.0)
    w0731=np.where(has,pos0731/np.where(has,other_rest,1.0),0.0)
    assert int(has.sum())==25 and np.max(np.abs((w0831+w0731)[has]-1))<1e-12
    dist("other_rest_pos_all30_1025",other_rest); dist("pos0831_all30",pos0831); dist("pos0731_all30",pos0731)
    dist("w0831_within_other_has25",w0831[has]); dist("w0731_within_other_has25",w0731[has])
    hhi_other=(w0831**2+w0731**2)[has]
    dist("hhi_within_other_has25",hhi_other); dist("eff_n_within_other_has25",1/hhi_other)
    print(f"WITHIN1025 has_other={int(has.sum())}/30 w0831_eq1={int((w0831[has]>=1-1e-12).sum())} w0731_eq1={int((w0731[has]>=1-1e-12).sum())} both_pos={int(((pos0831>0)&(pos0731>0)).sum())} only0831={int(((pos0831>0)&(pos0731==0)).sum())} only0731={int(((pos0831==0)&(pos0731>0)).sum())} none={int(((pos0831==0)&(pos0731==0)).sum())} w0831_med_has={np.median(w0831[has]):.4f} w0831_mean_has={w0831[has].mean():.4f}")
    for th in (0.002,0.004,0.006,0.008):
        print(f"BAND1025 other_rest_gt{th:.3f}={int((other_rest>th).sum())}/30 pos0831_gt{th:.3f}={int((pos0831>th).sum())}/30 pos0731_gt{th:.3f}={int((pos0731>th).sum())}/30")
    # cross-tabs: 08-31 sym x 07-31 pos / entered0824 / sym0805 ; and 07-31 sym x 08-31 sym counts
    for sym in ("sh605006","sh600714","sh603045"):
        m=np.array([s==sym for s in syms0831])
        for name,mm in (("0731pos_sh603171",pos0731>0),("0731nonpos",pos0731==0),("entered0824",in24),("not0824",~in24)):
            mm2=m&mm
            if mm2.sum()==0:
                print(f"CROSS1025 sym0831={sym} x={name} n=0"); continue
            print(f"CROSS1025 sym0831={sym} x={name} n={int(mm2.sum())} seeds={sorted(int(sd) for sd in range(30) if mm2[sd])} pos0831_med={np.median(pos0831[mm2]):.4f} pos0731_med={np.median(pos0731[mm2]):.4f} other_rest_med={np.median(other_rest[mm2]):.4f} other_rest_mean={other_rest[mm2].mean():.4f} share_three_med={np.median(share_three[mm2]):.4f} net_gain_med={np.median(net_gain[mm2]):.4f}")
        for sym05 in ("sh600105","sz001267"):
            mm2=np.array([bool(m[sd]) and sym_of(sd,en_a)==sym05 for sd in range(30)])
            print(f"CROSS1025 sym0831={sym} sym0805={sym05} n={int(mm2.sum())} other_rest_med={np.median(other_rest[mm2]) if mm2.sum() else float('nan'):.4f} pos0831_med={np.median(pos0831[mm2]) if mm2.sum() else float('nan'):.4f}")
    for s31 in sorted(set(syms0831)):
        for s0731 in sorted(set(syms0731)):
            n=sum(1 for sd in range(30) if syms0831[sd]==s31 and syms0731[sd]==s0731)
            print(f"XTAB1025 sym0831={s31} sym0731={s0731} n={n}")
    # rank of 08-31 / 07-31 positive trade among that seed's positive trades
    for en,label in ((en_0831,"0831"),(en_0731,"0731")):
        ranks=[]
        for sd in range(30):
            r=row_of(sd,en)
            if r['contrib']<=0: continue
            pos_sorted=sorted([x['contrib'] for x in seed_rows[sd] if x['contrib']>0],reverse=True)
            ranks.append(pos_sorted.index(r['contrib'])+1)
        print(f"RANK1025 entry={p.days[en]} pos_seeds={len(ranks)} rank_among_pos_dist={dict(collections.Counter(ranks))} rank_med={np.median(ranks) if ranks else float('nan'):.4f} rank_min={min(ranks) if ranks else -1} rank_max={max(ranks) if ranks else -1}")
    # ratios sh605006 vs sh600714 (picked medians / means / freq)
    m6=np.array([s=="sh605006" for s in syms0831]); m714=np.array([s=="sh600714" for s in syms0831])
    print(f"RATIO1025 sh605006_vs_sh600714 picked_freq_ratio={m6.sum()/m714.sum():.4f} contrib_picked_med_ratio={np.median(c0831[m6])/np.median(c0831[m714]):.4f} contrib_picked_mean_ratio={c0831[m6].mean()/c0831[m714].mean():.4f} pos_part_mean_ratio={(pos0831[m6].sum()/30)/(pos0831[m714].sum()/30):.4f} aug_seg_ratio={row_of(int(np.where(m6)[0][0]),en_0831)['aug_seg']/row_of(int(np.where(m714)[0][0]),en_0831)['aug_seg']:.4f} share_of_other_sh605006={(pos0831[m6].sum()/30)/other_rest.mean():.4f} share_of_other_sh600714={(pos0831[m714].sum()/30)/other_rest.mean():.4f}")
    print(f"CORR1025 corr_pos0831_other_rest={np.corrcoef(pos0831,other_rest)[0,1]:.4f} corr_pos0731_other_rest={np.corrcoef(pos0731,other_rest)[0,1]:.4f} corr_pos0831_pos0731={np.corrcoef(pos0831,pos0731)[0,1]:.4f} corr_pos0831_share_three={np.corrcoef(pos0831,share_three)[0,1]:.4f} corr_pos0731_share_three={np.corrcoef(pos0731,share_three)[0,1]:.4f} corr_c0831_net_gain={np.corrcoef(c0831,net_gain)[0,1]:.4f} corr_c0731_net_gain={np.corrcoef(c0731,net_gain)[0,1]:.4f} corr_other_rest_net_gain={np.corrcoef(other_rest,net_gain)[0,1]:.4f}")
    # per-seed remaining composition table, sorted other_rest desc then seed
    for sd in sorted(range(30),key=lambda s:(-other_rest[s],s)):
        print(f"REST1025 seed={sd} sym0831={syms0831[sd]} c0831={c0831[sd]:.4f} pos0831={pos0831[sd]:.4f} sym0731={syms0731[sd]} c0731={c0731[sd]:.4f} pos0731={pos0731[sd]:.4f} other_rest={other_rest[sd]:.4f} w0831={w0831[sd]:.4f} w0731={w0731[sd]:.4f} share_other_of_pos={share_other[sd]:.4f} share_three={share_three[sd]:.4f} entered0824={int(in24[sd])} sym0805={sym_of(sd,en_a)} pos_sum={pos_sums[sd]:.4f} net_gain={net_gain[sd]:.4f} src_class={cls[sd]}")
    # duplicate paths in (sym0831,pos0831,sym0731,pos0731,other_rest) rounded
    key2=collections.Counter((syms0831[sd],round(float(pos0831[sd]),4),syms0731[sd],round(float(pos0731[sd]),4),round(float(other_rest[sd]),4)) for sd in range(30))
    print(f"DUP1025 distinct_rest_key_groups={len(key2)} dup_group_sizes={dict(collections.Counter(key2.values()))} distinct_pos0831_4dp={len(set(np.round(pos0831,4)))} distinct_pos0731_4dp={len(set(np.round(pos0731,4)))} distinct_other_rest_4dp={len(set(np.round(other_rest,4)))}")
    print("TRIALS1025 trials=1; descriptive Aug2026 W4-leg remaining positive-part 08-31 cohort composition (sh605006/sh600714 picked seeds, sh603045 zero positive) vs 07-31 carried-in and per-seed remaining composition only, 0 new parameters, 0 search, no filter/rule; engine 981/959/964 inherited 945/949/955, queue口径 995/1000/1005/1010/1015, left definition 977/981, panel 942 ext; hist ~15000 param sets selection bias unchanged")
    print("NOTE1025 1025 focus: other_rest per seed = pos0831+pos0731 asserted (all other cohorts pos=0); 07-31 pos_part=0.0014 is NOT zero (only sh603171 9/30 positive, other 3 syms zero positive, cohort net mean -0.0229); 08-31 pos_part=0.0028 = sh605006 0.0023 + sh600714 0.0005 + sh603045 0.0000, cohort net mean +0.0003 after sh603045 negative part; per-symbol aug_seg is constant (same open/f/Aug31 MTM or exit price) so picked-seed contrib variation is base_wt=base/leg_eq0 only (base=capb for 08-31 entry, 07-31 MTM for carried-in), contrib=base_wt*aug_seg asserted; 08-31 Aug MTM excludes exit cost and Sep move (sh605006 Aug MTM positive but full gross to 09-01 negative, sh600714 both positive, sh603045 both negative) so Aug positive part must not be read as full-trade profit; within-other fractions w0831/w0731 defined only for 25 seeds with other_rest>0. Inherited: three-cohort share = (c0805+c0826+c0824)/per-seed pos_sum (c0824=0 for 17 not-entered seeds); remaining positive part other_rest = pos_sum - three-cohort sum = sum of contrib>0 seed-trades in all other entry cohorts that seed (only 2026-07-31 carried-in and 2026-08-31 carried-out can be >0; 08-10/08-13/08-19/08-21 positive parts are 0), asserted per seed; other_rest is a positive-part only, its source cohorts net means are printed separately and can be negative (07-31) so other_rest must not be read as net contribution; share_other=1-share_three by construction. 08-24: pos_part 0.0423=(13/30)*entered-mean contrib; entered c0824 variation is cap-path base weight only (same sym/price/f/gross); share_two+share_0824+share_other_rest=1 per seed by construction; ex-0824 denominator/net arithmetic assumes zero return and no replacement trade, not tradable; entry chain 08-19 pick -> 08-21 entry/block -> 08-24 entry/block is engine blocking bookkeeping, not a filter/rule. Positive contribution has two declared levels: (i) mean level pos_part = per-seed mean of sum of contrib>0 seed-trades (cohort pos_part counts only positive seed-trades in that cohort /30, so a net-negative cohort can still have pos_part>0; distinct from positive cohort net-mean total, both printed); (ii) per-seed share = (c0805+c0826)/that seed pos_sum, distribution over 30 seeds (seeds not independent, same signals/prices, differ by same-day pick and cap path); c0805/c0826 both >0 for 30/30 seeds so their pos_part equals net mean; HHI=sum of squared shares, eff_n=1/HHI, descriptive only; ex-two arithmetic assumes zero return and no replacement trade, not tradable; share of net gain not used per-seed because 9/30 seeds net_gain<=0 (see BAND1025) making ratio sign-unstable, mean-level two/net_gain_mean printed only; combo 1/3 approx ignores drift/rebalance; medians not additive; pooled seed-trades not independent; carried-in base 07-31 MTM, carried-out Aug MTM excludes exit cost/Sep move; 2026-12-09..11 isST placeholder unverified (942, does not affect Aug, affects full-window P2); dividend adjustment unverified; slippage/auction fill beyond fixed cost unverified; delisted final-crash completeness unverified. Paper only, no orders.")
    print("DONE1025")

if __name__=="__main__":
    main()
