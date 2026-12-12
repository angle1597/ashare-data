#!/usr/bin/env python3
"""1005 three-leg 2026-08 W4-leg 2026-08-26 second cohort decomposition vs 2026-08-05; descriptive only, trials=1.
Engine imported verbatim from ~/workspace/helper981/run.py via 985/990 convention
(945/949/955 frozen legs, zero new parameters): cold_A 8 slots hold10 lag1 close
(gate t-1); W4 prev-day limit-up, no limit-up t-2, rp60<=0.5, open/prev-close in
[0.96,0.97] buy at open, sell next close (limit-down defer), single ticket,
1wan 100-share lot fraction f; panic LD>=50, 3 slots hold10 t+1 close. Sleeve
1/3 monthly rebalance prior close, drift, net tau*c (949). Panel 942 ext to
2026-12-11 (12-09..11 isST placeholder False, amount/turnover NaN, unverified).
Main cost 0.5%. 1005 adds only bookkeeping on the 2026-08-26 cohort (1000 queue mean +0.0638, second-largest): picked seeds per symbol, prevclose/open ratio, contribution decomposition, vs 2026-08-05 cohort (+0.1817) and rest-of-August trades; plus W4 Aug-2026 overlapping trades
(8/seed median, 981口径) pos/neg/zero split pooled over 30 seeds and by entry
cohort, distinct picked trades with picked-seed counts, representative seed
(closest Aug factor to 30-seed median, tie->lower seed; declared descriptive
rule, not a selection) 8-trade table, and event-layer left-tail 7 (Aug entry,
full-trade gross<=-0.05, 977/981) vs actually-picked contrast incl. per-seed
classification picked / other-same-day / blocked-by-holding-or-exit-day.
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
    print("CONV1005 descriptive Aug2026 W4-leg per-trade split only, trials=1, 0 new params; engine imported from helper981/run.py (945/949/955 frozen via 959/964/981/985/990); W4 prev LU & no LU t-2 & rp60(t-1)<=0.5 & open/prevclose in [0.96,0.97] buy open, sell next close (LD defer), single ticket seed pick among same-day signals, f=1wan 100-share lot fraction (f=0 unbuyable but still occupies the ticket in engine); entry blocked while holding and on exit day (t<=free_after); Aug MTM contrib=(end-base)/W4 leg equity 2026-07-31 per seed, base=prior-close MTM if carried in else entry cap, end=net-of-cost exit value if exited in Aug else 2026-08-31 MTM (no exit cost yet); left=Aug entry & full gross<=-0.05 (977/981); representative seed=closest Aug factor to median (descriptive, declared); cold/panic counts=981 overlap口径")
    ew=np.concatenate([[1.0],np.cumprod(1+p.mret[a+1:b+1])]); ew_w=weekly_log(ew,dates)
    print(f"EW1005 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)}")
    mo="2026-08"; idx=[t for t,x in enumerate(ret_months) if x==mo]
    m_start=a+idx[0]+1; m_end=a+idx[-1]+1; prior=m_start-1
    print(f"AUG1005 ndays={len(idx)} {p.days[m_start]}..{p.days[m_end]} prior_close={p.days[prior]}")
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
            print(f"LEG1005 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={stats([mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={len(legs_tr[leg][0])} aug_factor_med={np.median(aug):.4f} aug_p10={np.percentile(aug,10):.4f} aug_p90={np.percentile(aug,90):.4f} aug_mean={np.mean(aug):.4f} aug_min={aug.min():.4f} aug_max={aug.max():.4f}")
        eqs_net=[]; turns_all=[]
        for sd in range(30):
            lr=np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,
                         legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,
                         legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
            eq,turns,_=combine(lr,dates,"eq",cost); eqs_net.append(eq); turns_all+=turns
        eqs_net=np.array(eqs_net); store[cost]=(legs,eqs_net,legs_tr)
        aug=np.prod(1+(eqs_net[:,1:]/eqs_net[:,:-1]-1)[:,idx],axis=1)
        print(f"COMBO1005 eq3net cost={cost:.3%} term_med={np.median(eqs_net[:,-1]):.4f} mdd_med={stats([mdd(e) for e in eqs_net])[0]:.4f} turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30} aug_factor_med={np.median(aug):.4f} aug_p10={np.percentile(aug,10):.4f} aug_p90={np.percentile(aug,90):.4f}")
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
    print(f"ASSERT1005 aug2026 w4_factor_med={w4_aug:.4f} expected981=1.0621 w4_p10={np.percentile(w4_aug_seeds,10):.4f} w4_p90={np.percentile(w4_aug_seeds,90):.4f} w4_mean={np.mean(w4_aug_seeds):.4f} w4_min={w4_aug_seeds.min():.4f} w4_max={w4_aug_seeds.max():.4f} seeds_gt1={int((w4_aug_seeds>1).sum())}/30 combo_med={combo_aug:.4f} cold_med={cold_aug:.4f} panic={panic_aug:.4f} ew={ew_aug:.4f} w4_combo_contrib_approx={(w4_aug-1)/3:.4f} rep_seed={rep} rep_aug={w4_aug_seeds[rep]:.4f}")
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
    print(f"W4_1005 overlap_med={ov_med:.1f} overlap_dist={dict(collections.Counter(len(seed_rows[sd]) for sd in range(30)))} entered_aug_med={med_of(lambda rs: sum(m_start<=r['ent']<=m_end for r in rs)):.1f} exited_aug_med={med_of(lambda rs: sum(m_start<=r['exit']<=m_end for r in rs)):.1f} carried_in_med={med_of(lambda rs: sum(r['ent']<m_start for r in rs)):.1f} carried_out_med={med_of(lambda rs: sum(r['exit']>m_end for r in rs)):.1f} pos_med={pos_med:.1f} neg_med={neg_med:.1f} zero_med={zero_med:.1f} sum_pos_med={med_of(lambda rs: sum(r['contrib'] for r in rs if r['contrib']>0)):.4f} sum_neg_med={med_of(lambda rs: sum(r['contrib'] for r in rs if r['contrib']<0)):.4f} sum_pos_mean={np.mean([sum(r['contrib'] for r in seed_rows[sd] if r['contrib']>0) for sd in range(30)]):.4f} sum_neg_mean={np.mean([sum(r['contrib'] for r in seed_rows[sd] if r['contrib']<0) for sd in range(30)]):.4f} best_med={med_of(lambda rs: max(r['contrib'] for r in rs)):.4f} worst_med={med_of(lambda rs: min(r['contrib'] for r in rs)):.4f}")
    dist=collections.Counter((sum(r['contrib']>0 for r in seed_rows[sd]),sum(r['contrib']<0 for r in seed_rows[sd]),sum(r['contrib']==0 for r in seed_rows[sd])) for sd in range(30))
    allrows=[r for sd in range(30) for r in seed_rows[sd]]
    print("POSNEG1005 per_seed_pos_neg_zero_dist="+" ".join(f"{k[0]}pos/{k[1]}neg/{k[2]}zero:{v}seeds" for k,v in sorted(dist.items()))
          +f" pooled{len(allrows)} pos={sum(r['contrib']>0 for r in allrows)} neg={sum(r['contrib']<0 for r in allrows)} zero={sum(r['contrib']==0 for r in allrows)}")
    # kind split pooled
    for kind in sorted(set(r['kind'] for r in allrows)):
        ks=[r for r in allrows if r['kind']==kind]
        print(f"KIND1005 {kind} pooled_n={len(ks)} per_seed_n_mean={len(ks)/30:.4f} per_seed_n_dist={dict(collections.Counter(sum(r['kind']==kind for r in seed_rows[sd]) for sd in range(30)))} pos={sum(r['contrib']>0 for r in ks)} neg={sum(r['contrib']<0 for r in ks)} zero={sum(r['contrib']==0 for r in ks)} contrib_sum_per_seed_mean={sum(r['contrib'] for r in ks)/30:.4f} contrib_med={np.median([r['contrib'] for r in ks]):.4f}")
    # entry cohorts pooled (seed-trades, not independent)
    for en in sorted(set(r['ent'] for r in allrows)):
        ks=[r for r in allrows if r['ent']==en]
        syms=collections.Counter(p.syms[r['i']] for r in ks)
        print(f"COHORT1005 entry={p.days[en]} pooled_n={len(ks)} seeds_entering={len(set(r['sd'] for r in ks))} exits={dict(collections.Counter(p.days[r['exit']] for r in ks))} pos={sum(r['contrib']>0 for r in ks)} neg={sum(r['contrib']<0 for r in ks)} zero={sum(r['contrib']==0 for r in ks)} left_n={sum(r['left'] for r in ks)} contrib_med={np.median([r['contrib'] for r in ks]):.4f} contrib_mean={np.mean([r['contrib'] for r in ks]):.4f} contrib_sum_per_seed_mean={sum(r['contrib'] for r in ks)/30:.4f} full_net_med={np.median([r['net'] for r in ks]):.4f} distinct_syms={len(syms)} syms={dict(syms)}")
    # distinct picked trades pooled
    groups={}
    for r in allrows: groups.setdefault((r['ent'],r['exit'],r['i']),[]).append(r)
    print(f"PICK1005 distinct_picked_overlap_trades={len(groups)} pooled_seed_trades={len(allrows)}")
    for (en,x,i),ks in sorted(groups.items()):
        r0=ks[0]
        print(f"PICK1005 entry={p.days[en]} exit={p.days[x]} sym={p.syms[i]} kind={r0['kind']} left={int(r0['left'])} picked_seeds={len(ks)}/30 prevclose={p.Cf[en-1,i]:.4f} open_px={r0['px']:.4f} open_ratio={r0['px']/p.Cf[en-1,i]:.4f} rp60_prev={p.rp60[en-1,i]:.4f} f={r0['f']:.4f} full_gross={r0['gross']:.4f} full_net05={r0['net']:.4f} aug_seg_med={np.median([r['aug_seg'] for r in ks]):.4f} contrib_leg_med={np.median([r['contrib'] for r in ks]):.4f} contrib_leg_mean={np.mean([r['contrib'] for r in ks]):.4f} contrib_leg_min={min(r['contrib'] for r in ks):.4f} contrib_leg_max={max(r['contrib'] for r in ks):.4f} contrib_sum_over_seeds={sum(r['contrib'] for r in ks):.4f}")
    # event layer 15 signals + picked classification
    evs=[]
    for en in sorted(by):
        if p.days[en][:7]!=mo: continue
        for (i,op,x) in by[en]:
            px=float(p.O[en,i]); sh=int(10050//(px*100))*100; f=sh*px/10050 if sh>0 else 0.0
            evs.append(dict(en=en,i=i,sym=p.syms[i],op=op,x=x,px=px,
                            gross=float(p.Cf[x,i]/px-1),f=float(f)))
    left=[e for e in evs if e['gross']<=-0.05]; non=[e for e in evs if e['gross']>-0.05]
    assert len(evs)==15 and len(left)==7 and len(non)==8, (len(evs),len(left))
    def logsum(es): return float(np.sum(np.log1p(np.array([e['f'] for e in es])*(np.array([e['gross'] for e in es])-0.005)))) if es else 0.0
    for name,es in (("all15",evs),("left7",left),("nonleft8",non)):
        print(f"EVENT1005 w4_aug {name} n={len(es)} gross_med={np.median([e['gross'] for e in es]):.4f} gross_mean={np.mean([e['gross'] for e in es]):.4f} logsum_net05={logsum(es):.4f} f0_n={sum(e['f']==0 for e in es)} ever_picked={sum(any(tr[0]==e['en'] and tr[2]==e['i'] for sd in range(30) for tr in legs_tr['w4'][sd]) for e in es)} total_picks_across_seeds={sum(1 for e in es for sd in range(30) for tr in legs_tr['w4'][sd] if tr[0]==e['en'] and tr[2]==e['i'])}")
    sig_days=sorted(set(e['en'] for e in evs))
    print(f"SIGNAL1005 aug_signal_days={len(sig_days)} signals={len(evs)} per_day="+" ".join(f"{p.days[en]}:{sum(e['en']==en for e in evs)}" for en in sig_days))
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
        print(f"EV1005 entry={p.days[e['en']]} exit={p.days[e['x']]} sym={e['sym']} left={int(e['gross']<=-0.05)} gross={e['gross']:.4f} f={e['f']:.4f} open_ratio={e['op']:.4f} rp60_prev={p.rp60[e['en']-1,e['i']]:.4f} picked={cls['picked']}/30 other_same_day={cls['other_same_day']} blocked_holding_or_exitday={cls['blocked_holding_or_exitday']} other_unclassified={cls['other_unclassified']} contrib_leg_med_if_picked={np.median([r['contrib'] for r in ks]) if ks else float('nan'):.4f} contrib_sum_over_seeds={sum(r['contrib'] for r in ks):.4f}")
    # per-seed left vs nonleft-Aug vs carried split
    def grp_stats(name,fn):
        ns=np.array([sum(fn(r) for r in seed_rows[sd]) for sd in range(30)],float)
        cs=np.array([sum(r['contrib'] for r in seed_rows[sd] if fn(r)) for sd in range(30)])
        print(f"LEFT1005 {name} n_med={np.median(ns):.4f} n_mean={np.mean(ns):.4f} n_p10={np.percentile(ns,10):.4f} n_p90={np.percentile(ns,90):.4f} n_min={ns.min():.4f} n_max={ns.max():.4f} total_picks={int(ns.sum())} contrib_med={np.median(cs):.4f} contrib_mean={np.mean(cs):.4f} contrib_p10={np.percentile(cs,10):.4f} contrib_p90={np.percentile(cs,90):.4f} contrib_min={cs.min():.4f} contrib_max={cs.max():.4f} combo_approx_med={np.median(cs)/3:.4f}")
        return ns,cs
    nleft,cleft=grp_stats("left_aug_entry_gross_le_-0.05",lambda r:r['left'])
    grp_stats("left_effective_f_gt0",lambda r:r['left'] and r['f']>0)
    grp_stats("nonleft_aug_entry",lambda r:m_start<=r['ent']<=m_end and not r['left'])
    grp_stats("carried_in_jul_entry",lambda r:r['ent']<m_start)
    grp_stats("other_nonleft_plus_carried",lambda r:not r['left'])
    neg_sums=np.array([sum(r['contrib'] for r in seed_rows[sd] if r['contrib']<0) for sd in range(30)])
    print(f"LEFT1005 left_share_of_neg_contrib_med={np.median(cleft/neg_sums):.4f} seeds_picking_left={int((nleft>0).sum())}/30 seeds_picking_ge2left={int((nleft>=2).sum())}/30 total_left_picks={int(nleft.sum())} left_ever_picked_distinct={sum(1 for e in left if any(tr[0]==e['en'] and tr[2]==e['i'] for sd in range(30) for tr in legs_tr['w4'][sd]))}/7 nonleft_ever_picked_distinct={sum(1 for e in non if any(tr[0]==e['en'] and tr[2]==e['i'] for sd in range(30) for tr in legs_tr['w4'][sd]))}/8")
    assert abs(np.median(cleft)-(-0.1736))<5e-5 and np.median(nleft)==3
    # representative seed逐笔
    rows=seed_rows[rep]; leg_eq0=rows[0]['leg_eq0']
    print(f"REP1005 seed={rep} aug_factor={w4_aug_seeds[rep]:.4f} median={w4_aug:.4f} prior_close_eq={leg_eq0:.4f} aug31_eq={float(legs['w4'][rep,idx[-1]+1]):.4f} overlap={len(rows)} pos={sum(r['contrib']>0 for r in rows)} neg={sum(r['contrib']<0 for r in rows)} zero={sum(r['contrib']==0 for r in rows)} left_n={sum(r['left'] for r in rows)} sum_contrib={sum(r['contrib'] for r in rows):.4f} sum_pos={sum(r['contrib'] for r in rows if r['contrib']>0):.4f} sum_neg={sum(r['contrib'] for r in rows if r['contrib']<0):.4f} sum_left={sum(r['contrib'] for r in rows if r['left']):.4f}")
    for r in rows:
        print(f"WTR1005 seed={rep} sym={p.syms[r['i']]} kind={r['kind']} left={int(r['left'])} entry={p.days[r['ent']]} exit={p.days[r['exit']]} hold_td={r['exit']-r['ent']} prevclose={p.Cf[r['ent']-1,r['i']]:.4f} open_px={r['px']:.4f} open_ratio={r['px']/p.Cf[r['ent']-1,r['i']]:.4f} rp60_prev={p.rp60[r['ent']-1,r['i']]:.4f} f={r['f']:.4f} capb_legunits={r['capb']:.4f} base_value={r['base']:.4f} base_wt_prior_eq={r['base']/leg_eq0:.4f} end_value={r['endv']:.4f} full_gross={r['gross']:.4f} full_net05={r['net']:.4f} aug_seg_net_or_mtm={r['aug_seg']:.4f} aug_mtm_contrib_leg={r['contrib']:.4f} aug_combo_contrib_approx_1over3={r['contrib']/3:.4f} share_of_rep_aug_gain={r['contrib']/(w4_aug_seeds[rep]-1):.4f}")
    srt=sorted(rows,key=lambda r:-r['contrib'])
    print("RANK1005 "+" ".join(f"{k+1}:{p.syms[r['i']]}@{p.days[r['ent']]}={r['contrib']:.4f}/share{r['contrib']/(w4_aug_seeds[rep]-1):.4f}" for k,r in enumerate(srt))
          +f" top1_share={srt[0]['contrib']/(w4_aug_seeds[rep]-1):.4f} top2_share={sum(r['contrib'] for r in srt[:2])/(w4_aug_seeds[rep]-1):.4f} worst_share={srt[-1]['contrib']/(w4_aug_seeds[rep]-1):.4f}")
    # occupancy Aug close (held if ent<=t<exit), rep + across seeds
    occ=np.array([[sum(1 for r in seed_rows[sd] if r['ent']<=t<r['exit']) for t in range(m_start,m_end+1)] for sd in range(30)])
    print(f"OCC1005 aug_days={m_end-m_start+1} held_close_days_per_seed_dist={dict(collections.Counter(int(x) for x in occ.sum(axis=1)))} idle_close_days_med={float(np.median((1-occ).sum(axis=1))):.1f} rep_daily_held={list(occ[rep])} med_across_seeds_daily={[float(x) for x in np.median(occ,axis=0)]}")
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
        print(f"TRADE1005 {mo} {leg} nseeds={nseeds} overlap_med={med('nov'):.1f} overlap_p10={pc('nov',10):.1f} overlap_p90={pc('nov',90):.1f} entered_med={med('nent'):.1f} exited_med={med('nexit'):.1f} pos_med={med('npos'):.1f} neg_med={med('nneg'):.1f} zero_med={med('nzero'):.1f} sum_pos_legcontrib_med={med('sumpos'):.4f} sum_neg_legcontrib_med={med('sumneg'):.4f} best_legcontrib_med={med('best'):.4f} worst_legcontrib_med={med('worst'):.4f}")

    # ---- 1005 focus: 2026-08-26 cohort (1000 queue mean +0.0638, second-largest) vs 08-05 ----
    en05=p.di["2026-08-26"]
    rows05=[r for r in allrows if r['ent']==en05]
    assert len(rows05)==30 and len(set(r['sd'] for r in rows05))==30
    qmean=float(np.mean([r['contrib'] for r in rows05]))
    assert abs(qmean-0.0638)<5e-5, qmean
    sig05=[e for e in evs if e['en']==en05]
    print(f"FOCUS1005 entry=2026-08-26 signals_that_day={len(sig05)} syms={[e['sym'] for e in sig05]} pooled_seed_trades={len(rows05)} seeds_entering={len(set(r['sd'] for r in rows05))}/30 exits={dict(collections.Counter(p.days[r['exit']] for r in rows05))} pos={sum(r['contrib']>0 for r in rows05)} neg={sum(r['contrib']<0 for r in rows05)} zero={sum(r['contrib']==0 for r in rows05)} contrib_med={np.median([r['contrib'] for r in rows05]):.4f} contrib_mean_queue={qmean:.4f} contrib_min={min(r['contrib'] for r in rows05):.4f} contrib_max={max(r['contrib'] for r in rows05):.4f} contrib_p10={np.percentile([r['contrib'] for r in rows05],10):.4f} contrib_p90={np.percentile([r['contrib'] for r in rows05],90):.4f} combo_approx_mean={qmean/3:.4f}")
    for (en,x,i),ks in sorted([kv for kv in groups.items() if kv[0][0]==en05]):
        r0=ks[0]; seeds=sorted(r['sd'] for r in ks)
        wts=np.array([r['capb']/r['leg_eq0'] for r in ks]); cs=np.array([r['contrib'] for r in ks])
        # contrib identity: (capb/leg_eq0)*f*(gross-cost)
        assert np.max(np.abs(cs-wts*r0['f']*(r0['gross']-cost)))<1e-12
        sh=int(10050//(r0['px']*100))*100
        print(f"DECOMP1005 sym={p.syms[i]} picked_seeds={len(ks)}/30 seed_list={seeds} entry={p.days[en]} exit={p.days[x]} prev2_close_date={p.days[en-2]} prev2_close={p.Cf[en-2,i]:.4f} prevclose_date={p.days[en-1]} prevclose={p.Cf[en-1,i]:.4f} prev_day_ret={p.R[en-1,i]:.4f} prev_day_LU={int(bool(p.LU[en-1,i]))} prev2_LU={int(bool(p.LU[en-2,i]))} open_px={r0['px']:.4f} open_ratio={r0['px']/p.Cf[en-1,i]:.4f} open_vs_prev2={r0['px']/p.Cf[en-2,i]-1:.4f} exit_close={p.Cf[x,i]:.4f} exit_vs_prevclose={p.Cf[x,i]/p.Cf[en-1,i]-1:.4f} rp60_prev={p.rp60[en-1,i]:.4f} shares_per_1wan={sh} f={r0['f']:.4f} full_gross={r0['gross']:.4f} full_net05={r0['net']:.4f} aug_seg={r0['aug_seg']:.4f} wt_capb_over_legEq0731_med={np.median(wts):.4f} wt_min={wts.min():.4f} wt_max={wts.max():.4f} leg_eq0731_picked_med={np.median([r['leg_eq0'] for r in ks]):.4f} leg_eq0731_min={min(r['leg_eq0'] for r in ks):.4f} leg_eq0731_max={max(r['leg_eq0'] for r in ks):.4f} contrib_med={np.median(cs):.4f} contrib_mean={np.mean(cs):.4f} contrib_min={cs.min():.4f} contrib_max={cs.max():.4f} contrib_sum={cs.sum():.4f} queue_mean_part={cs.sum()/30:.4f} queue_mean_share={cs.sum()/30/qmean:.4f}")
        augs=np.array([w4_aug_seeds[sd] for sd in seeds])
        rests=np.array([sum(r['contrib'] for r in seed_rows[sd] if r['ent']!=en05) for sd in seeds])
        print(f"GROUP1005 sym={p.syms[i]} n_seeds={len(seeds)} aug_factor_med={np.median(augs):.4f} aug_factor_mean={np.mean(augs):.4f} aug_gt1={int((augs>1).sum())}/{len(seeds)} rest7_contrib_med={np.median(rests):.4f} rest7_contrib_mean={np.mean(rests):.4f} contrib26_med={np.median(cs):.4f}")
    for sd in range(30):
        r=[r for r in seed_rows[sd] if r['ent']==en05][0]
        rest=sum(q['contrib'] for q in seed_rows[sd] if q['ent']!=en05)
        print(f"SEEDROW1005 seed={sd} sym={p.syms[r['i']]} contrib26={r['contrib']:.4f} rest7_contrib={rest:.4f} aug_factor={w4_aug_seeds[sd]:.4f} leg_eq0731={r['leg_eq0']:.4f} capb={r['capb']:.4f} wt={r['capb']/r['leg_eq0']:.4f}")
    rests_all=np.array([sum(r['contrib'] for r in seed_rows[sd] if r['ent']!=en05) for sd in range(30)])
    c05=np.array([[r for r in seed_rows[sd] if r['ent']==en05][0]['contrib'] for sd in range(30)])
    pos_sums=np.array([sum(r['contrib'] for r in seed_rows[sd] if r['contrib']>0) for sd in range(30)])
    neg_sums=np.array([sum(r['contrib'] for r in seed_rows[sd] if r['contrib']<0) for sd in range(30)])
    print(f"REST1005 rest7_per_seed_n=7 rest_contrib_med={np.median(rests_all):.4f} rest_contrib_mean={np.mean(rests_all):.4f} rest_p10={np.percentile(rests_all,10):.4f} rest_p90={np.percentile(rests_all,90):.4f} rest_min={rests_all.min():.4f} rest_max={rests_all.max():.4f} seeds_rest_neg={int((rests_all<0).sum())}/30 c26_med={np.median(c05):.4f} c26_mean={np.mean(c05):.4f} c26_share_of_pos_sum_med={np.median(c05/pos_sums):.4f} c26_over_abs_neg_sum_med={np.median(c05/np.abs(neg_sums)):.4f} aug_gain_med={np.median(w4_aug_seeds-1):.4f} aug_gain_mean={np.mean(w4_aug_seeds-1):.4f} c26_mean_over_aug_gain_mean={np.mean(c05)/np.mean(w4_aug_seeds-1):.4f} ex26_aug_factor_arith_med={np.median(1+rests_all):.4f} ex26_aug_factor_arith_mean={np.mean(1+rests_all):.4f} ex26_seeds_gt1={int(((1+rests_all)>1).sum())}/30")
    # cohort ranking by per-seed mean contribution (entry cohorts, 995口径)
    cohort_means=[]
    for en in sorted(set(r['ent'] for r in allrows)):
        ks=[r for r in allrows if r['ent']==en]
        cohort_means.append((p.days[en],sum(r['contrib'] for r in ks)/30,len(set(r['sd'] for r in ks))))
    cohort_means_sorted=sorted(cohort_means,key=lambda t:-t[1])
    print("COHORTRANK1005 "+" ".join(f"{d}:{v:.4f}(seeds{n})" for d,v,n in cohort_means_sorted)
          +f" gap_0805_minus_0826={cohort_means_sorted[0][1]-cohort_means_sorted[1][1]:.4f} ratio_0805_over_0826={cohort_means_sorted[0][1]/cohort_means_sorted[1][1]:.4f} sum_other_cohort_means={sum(v for d,v,n in cohort_means if d!='2026-08-26'):.4f}")
    # distinct picked trades ranking by contrib med, 08-05 two vs rest
    pick_med=sorted(((np.median([r['contrib'] for r in ks]),p.days[en],p.syms[i],len(ks)) for (en,x,i),ks in groups.items()),reverse=True)
    print("PICKRANK1005 "+" ".join(f"{d}/{s}:{v:.4f}(picked{n})" for v,d,s,n in pick_med))

    # ---- vs 08-05 cohort (1000) ----
    en05b=p.di["2026-08-05"]; rows05b=[r for r in allrows if r['ent']==en05b]
    q05=float(np.mean([r['contrib'] for r in rows05b])); assert abs(q05-0.1817)<5e-5, q05
    c26=np.array([[r for r in seed_rows[sd] if r['ent']==en05][0]['contrib'] for sd in range(30)])
    c05b=np.array([[r for r in seed_rows[sd] if r['ent']==en05b][0]['contrib'] for sd in range(30)])
    print(f"VS0805_1005 q0826_mean={qmean:.4f} q0826_med={np.median(c26):.4f} q0805_mean={q05:.4f} q0805_med={np.median(c05b):.4f} gap_mean={q05-qmean:.4f} ratio_0805_over_0826={q05/qmean:.4f} ratio_0826_over_0805={qmean/q05:.4f} sum_two_means={qmean+q05:.4f} sum_two_over_aug_gain_mean={(qmean+q05)/np.mean(w4_aug_seeds-1):.4f} per_seed_sum_med={np.median(c26+c05b):.4f} per_seed_sum_mean={np.mean(c26+c05b):.4f} seeds_c26_gt_c05={int((c26>c05b).sum())}/30 rest6_ex_both_med={np.median(w4_aug_seeds-1-c26-c05b):.4f} rest6_ex_both_mean={np.mean(w4_aug_seeds-1-c26-c05b):.4f} ex_both_factor_arith_med={np.median(1+(w4_aug_seeds-1-c26-c05b)):.4f} ex_both_seeds_gt1={int(((1+(w4_aug_seeds-1-c26-c05b))>1).sum())}/30 combo_approx_0826_mean={qmean/3:.4f} combo_approx_0805_mean={q05/3:.4f}")
    for (en,x,i),ks in sorted([kv for kv in groups.items() if kv[0][0] in (en05,en05b)]):
        r0=ks[0]
        print(f"VSROW1005 entry={p.days[en]} sym={p.syms[i]} picked={len(ks)}/30 prevclose={p.Cf[en-1,i]:.4f} open_px={r0['px']:.4f} open_ratio={r0['px']/p.Cf[en-1,i]:.4f} rp60_prev={p.rp60[en-1,i]:.4f} f={r0['f']:.4f} full_gross={r0['gross']:.4f} full_net05={r0['net']:.4f} contrib_med={np.median([r['contrib'] for r in ks]):.4f} contrib_mean={np.mean([r['contrib'] for r in ks]):.4f} queue_mean_part={sum(r['contrib'] for r in ks)/30:.4f}")
    print("TRIALS1005 trials=1; descriptive Aug2026 W4-leg 2026-08-26 second-cohort decomposition (picked seeds/prevclose/open ratio) vs 2026-08-05 cohort and rest of Aug only, 0 new parameters, 0 search, no filter/rule; engine 981/959/964 inherited 945/949/955, queue口径 995/1000, left definition 977/981, panel 942 ext; hist ~15000 param sets selection bias unchanged")
    print("NOTE1005 08-26 queue mean +0.0638 is per-seed mean over 30 seeds (all 30 picked the single same-day signal, see FOCUS/DECOMP1005; no seed choice that day); prevclose=Cf[entry-1] (2026-08-25 limit-up close), open_ratio=open/prevclose in [0.96,0.97] by W4 rule; contrib=(capb/leg_eq_0731)*f*(gross-0.005) for this entered+exited-in-Aug trade, so cross-seed spread is only capb/leg_eq weight; VS0805 contrasts are descriptive bookkeeping vs 08-05 queue mean +0.1817 (18 sh600105 + 12 sz001267, 1000), not a filter; ex-08-26 arithmetic (1+rest7) assumes zero return and no replacement trade, not tradable; W4 Aug factor 1.0621 is 30-seed median; overlap 8 includes 1 carried-in Jul trade and 1 f=0 zero-contrib Aug trade in median口径; carried-out Aug MTM excludes exit cost/Sep move, carried-in base is 07-31 MTM; full_net05 do not sum across trades to get Aug factor; combo 1/3 contrib approx (drift/rebalance ignored); medians not additive; pooled seed-trades not independent; 2026-12-09..11 isST placeholder unverified (942, does not affect Aug, affects full-window P2); dividend adjustment unverified; slippage/auction fill beyond fixed cost unverified; delisted final-crash completeness unverified. Paper only, no orders.")
    print("DONE1005")

if __name__=="__main__":
    main()
