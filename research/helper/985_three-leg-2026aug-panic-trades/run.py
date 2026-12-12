#!/usr/bin/env python3
"""985 three-leg 2026-08 panic-leg per-trade decomposition; descriptive only, trials=1.
Engine imported verbatim from ~/workspace/helper981/run.py (945/949/955 frozen legs via
959/964/981, zero new parameters): cold_A 8 slots hold10 lag1 close; W4 open [0.96,0.97]
next-close; panic LD>=50, 3 slots hold10 t+1 close. Sleeve 1/3 monthly rebalance prior
close, drift, net tau*c (949). Panel 942 ext to 2026-12-11 (12-09..11 isST placeholder
False, amount/turnover NaN, unverified). Main cost 0.5%.
985 adds only bookkeeping: a slot-tracking replica of run_panic (asserted eq-identical
and trade-identical to imported run_panic), Aug-2026 overlapping panic trades split by
code/slot/entry/exit/full-trade net/Aug MTM contribution, panic-trigger attempts in Aug,
slot occupancy, and cold/W4 same-month overlap counts for contrast (981 TRADE口径).
Assert panic Aug-2026 monthly factor 1.1612 (4dp, 981). Offline, local npz only."""
import os, sys, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location("h981", os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_cold, run_w4, run_panic, w4_events = h.Panel, h.run_cold, h.run_w4, h.run_panic, h.w4_events
combine, summarize, weekly_log, mdd, stats, panic_picks = h.combine, h.summarize, h.weekly_log, h.mdd, h.stats, h.panic_picks
COSTS = [0.0025, 0.005, 0.01]
def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()

def run_panic_slot(p,a,b,cost):
    """Verbatim replica of 981 run_panic (rand=False) + slot id and attempt log."""
    K=3; cap=np.full(K,1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K; entcap=[0.0]*K
    eq=np.zeros(b-a+1); trades=[]; attempts=[]
    for t in range(a,b+1):
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j] and ((p.valid[t,i] and p.R[t,i]>-0.095) or t==b):
                r=p.Cf[t,i]/p.Cf[ent[j],i]-1; cap[j]*=(1+r-cost)
                trades.append(dict(slot=j,ent=ent[j],exit=t,i=int(i),gross=float(r),entcap=float(entcap[j]))); hold[j]=-1
        if t<b and t-1>=0 and p.nDN[t-1]>=50:
            free=[j for j in range(K) if hold[j]<0]
            pool=[i for i in panic_picks(p,t-1) if np.isfinite(p.C[t,i]) and p.R[t,i]<0.095
                  and i not in {x for x in hold if x>=0}]
            pick=pool[:len(free)]
            attempts.append(dict(t=t,trigger=t-1,nDN=int(p.nDN[t-1]),free=list(free),
                                 held=[int(x) for x in hold],pick=[int(i) for i in pick]))
            for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+10; entcap[j]=cap[j]
        v=cap.copy()
        for j in range(K):
            if hold[j]>=0: v[j]=cap[j]*p.Cf[t,hold[j]]/p.Cf[ent[j],hold[j]]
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
    print("CONV985 descriptive Aug2026 panic-leg per-trade split only, trials=1, 0 new params; engine imported from helper981/run.py (945/949/955 frozen via 959/964/981); panic 3 slots hold10, trigger LD>=50 on t-1, entry t close, exit t+10 close (limit-down defer); Aug MTM contrib=(end_value-base_value)/panic leg equity at prior close (2026-07-31), base=prior-close MTM if carried in else entry slot cap, end=net-of-cost exit value if exited in Aug else 2026-08-31 MTM (no exit cost yet); full-trade net=gross-cost; cold/W4 counts=981 overlap口径 median 30 seeds")
    ew=np.concatenate([[1.0],np.cumprod(1+p.mret[a+1:b+1])]); ew_w=weekly_log(ew,dates)
    print(f"EW985 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)}")
    mo="2026-08"; idx=[t for t,x in enumerate(ret_months) if x==mo]
    m_start=a+idx[0]+1; m_end=a+idx[-1]+1; prior=m_start-1
    print(f"AUG985 ndays={len(idx)} {p.days[m_start]}..{p.days[m_end]} prior_close={p.days[prior]}")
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
            print(f"LEG985 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={stats([mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={len(legs_tr[leg][0])} aug_factor_med={np.median(aug):.4f} aug_p10={np.percentile(aug,10):.4f} aug_p90={np.percentile(aug,90):.4f}")
        eqs_net=[]; turns_all=[]
        for sd in range(30):
            lr=np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,
                         legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,
                         legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
            eq,turns,_=combine(lr,dates,"eq",cost); eqs_net.append(eq); turns_all+=turns
        eqs_net=np.array(eqs_net); store[cost]=(legs,eqs_net,legs_tr)
        aug=np.prod(1+(eqs_net[:,1:]/eqs_net[:,:-1]-1)[:,idx],axis=1)
        print(f"COMBO985 eq3net cost={cost:.3%} term_med={np.median(eqs_net[:,-1]):.4f} mdd_med={stats([mdd(e) for e in eqs_net])[0]:.4f} turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30} aug_factor_med={np.median(aug):.4f} aug_p10={np.percentile(aug,10):.4f} aug_p90={np.percentile(aug,90):.4f}")
        if cost==0.005:
            summarize("eq3net cost=0.500%",eqs_net,dates,ret_yrs,ew_w)
            for leg in ("cold","w4","panic"): summarize(f"{leg} cost=0.500%",legs[leg],dates,ret_yrs,ew_w)
    cost=0.005; legs,eqs_net,legs_tr=store[cost]
    def aug_factor(eq): return float(np.prod(1+(eq[1:]/eq[:-1]-1)[idx]))
    panic_aug=aug_factor(legs["panic"][0])
    cold_aug=float(np.median([aug_factor(e) for e in legs["cold"]]))
    w4_aug=float(np.median([aug_factor(e) for e in legs["w4"]]))
    combo_aug=float(np.median([aug_factor(e) for e in eqs_net]))
    ew_aug=aug_factor(ew)
    assert abs(panic_aug-1.1612)<5e-5, panic_aug
    assert abs(combo_aug-1.0894)<5e-5 and abs(cold_aug-1.0591)<5e-5 and abs(w4_aug-1.0621)<5e-5
    print(f"ASSERT985 aug2026 panic_factor={panic_aug:.4f} expected981=1.1612 combo_med={combo_aug:.4f} cold_med={cold_aug:.4f} w4_med={w4_aug:.4f} ew={ew_aug:.4f} panic_exact_combo_contrib={(panic_aug-1)/3:.4f}")
    # slot replica identity
    eq_s,tr_s,attempts=run_panic_slot(p,a,b,cost)
    eq0,tr0,_=run_panic(p,a,b,cost,0)
    assert np.max(np.abs(eq_s-eq0))<1e-12 and len(tr_s)==len(tr0)
    for d,t0 in zip(sorted(tr_s,key=lambda d:(d['ent'],d['exit'],d['i'])),sorted(tr0,key=lambda t:(t[0],t[1],t[2]))):
        assert (d['ent'],d['exit'],d['i'])==(t0[0],t0[1],t0[2]) and abs(d['gross']-t0[3])<1e-12 and abs(d['entcap']-t0[4])<1e-12
    print(f"ASSERT985 slot_replica eq_maxdiff={np.max(np.abs(eq_s-eq0)):.2e} ntrades={len(tr_s)} identical_to_run_panic=1")
    leg_eq0=float(legs["panic"][0,idx[0]]); leg_eq1=float(legs["panic"][0,idx[-1]+1])
    assert abs(leg_eq1/leg_eq0-panic_aug)<1e-12
    print(f"PANICEQ985 prior_close_eq={leg_eq0:.4f} aug31_eq={leg_eq1:.4f} factor={leg_eq1/leg_eq0:.4f} gain={leg_eq1/leg_eq0-1:.4f}")
    ov=[d for d in tr_s if d['ent']<=m_end and d['exit']>=m_start]
    ov.sort(key=lambda d:(d['ent'],d['slot']))
    rows=[]
    for d in ov:
        i,en,x=d['i'],d['ent'],d['exit']
        base=d['entcap']*p.Cf[prior,i]/p.Cf[en,i] if en<m_start else d['entcap']
        endv=d['entcap']*(1+d['gross']-cost) if x<=m_end else d['entcap']*p.Cf[m_end,i]/p.Cf[en,i]
        contrib=(endv-base)/leg_eq0
        kind=("carried_in+exited_aug" if en<m_start and x<=m_end else
              "carried_in+carried_out" if en<m_start else
              "entered_aug+exited_aug" if x<=m_end else "entered_aug+carried_out")
        rows.append(dict(**d,base=float(base),endv=float(endv),contrib=float(contrib),kind=kind,
                         aug_seg=float(endv/base-1),net=float(d['gross']-cost)))
    assert abs(sum(r['contrib'] for r in rows)-(panic_aug-1))<1e-9
    print(f"PANIC985 overlap={len(rows)} entered_aug={sum(m_start<=r['ent']<=m_end for r in rows)} exited_aug={sum(m_start<=r['exit']<=m_end for r in rows)} carried_in={sum(r['ent']<m_start for r in rows)} carried_out={sum(r['exit']>m_end for r in rows)} pos_contrib={sum(r['contrib']>0 for r in rows)} neg_contrib={sum(r['contrib']<0 for r in rows)} sum_contrib={sum(r['contrib'] for r in rows):.4f} sum_pos={sum(r['contrib'] for r in rows if r['contrib']>0):.4f} sum_neg={sum(r['contrib'] for r in rows if r['contrib']<0):.4f}")
    for r in rows:
        print(f"PTR985 slot={r['slot']} sym={p.syms[r['i']]} kind={r['kind']} trigger={p.days[r['ent']-1]} nDN_trigger={int(p.nDN[r['ent']-1])} entry={p.days[r['ent']]} entry_px={p.Cf[r['ent'],r['i']]:.4f} exit={p.days[r['exit']]} exit_px={p.Cf[r['exit'],r['i']]:.4f} hold_td={r['exit']-r['ent']} entcap_legunits={r['entcap']:.4f} base_value={r['base']:.4f} base_wt_prior_eq={r['base']/leg_eq0:.4f} end_value={r['endv']:.4f} full_gross={r['gross']:.4f} full_net05={r['net']:.4f} aug_seg_net_or_mtm={r['aug_seg']:.4f} aug_mtm_contrib_leg={r['contrib']:.4f} aug_combo_contrib_approx_1over3={r['contrib']/3:.4f} share_of_aug_gain={r['contrib']/(panic_aug-1):.4f}")
    srt=sorted(rows,key=lambda r:-r['contrib'])
    print("PANICRANK985 " + " ".join(f"{k+1}:{p.syms[r['i']]}slot{r['slot']}={r['contrib']:.4f}/share{r['contrib']/(panic_aug-1):.4f}" for k,r in enumerate(srt))
          + f" top1_share={srt[0]['contrib']/(panic_aug-1):.4f} top2_share={sum(r['contrib'] for r in srt[:2])/(panic_aug-1):.4f} top3_share={sum(r['contrib'] for r in srt[:3])/(panic_aug-1):.4f}")
    for kind in sorted(set(r['kind'] for r in rows)):
        ks=[r for r in rows if r['kind']==kind]
        print(f"PANICKIND985 {kind} n={len(ks)} contrib_sum={sum(r['contrib'] for r in ks):.4f} share_of_gain={sum(r['contrib'] for r in ks)/(panic_aug-1):.4f}")
    for slot in range(3):
        ks=[r for r in rows if r['slot']==slot]
        print(f"PANICSLOT985 slot={slot} n_overlap={len(ks)} contrib_sum={sum(r['contrib'] for r in ks):.4f} share_of_gain={sum(r['contrib'] for r in ks)/(panic_aug-1):.4f} syms={','.join(p.syms[r['i']] for r in ks)}")
    # attempts whose entry day in Aug, plus triggers in Aug (entry may be Sep)
    for at in attempts:
        if p.di['2026-07-29']<=at['t']<=m_end or m_start<=at['trigger']<=m_end:
            print(f"ATTEMPT985 entry_day={p.days[at['t']]} trigger={p.days[at['trigger']]} nDN={at['nDN']} free_slots={at['free']} held_before={[p.syms[x] if x>=0 else '-' for x in at['held']]} picks={[p.syms[i] for i in at['pick']]}")
    aug_triggers=[t for t in range(m_start,m_end+1) if p.nDN[t]>=50]
    jul_triggers=[t for t in range(p.di['2026-07-01'],m_start) if p.nDN[t]>=50]
    print(f"TRIGGER985 jul2026_panic_days={[p.days[t]+':'+str(int(p.nDN[t])) for t in jul_triggers]} aug2026_panic_days={[p.days[t]+':'+str(int(p.nDN[t])) for t in aug_triggers]}")
    # slot occupancy at Aug closes (ent<=t<exit) and idle slot-days
    occ=[sum(1 for d in tr_s if d['ent']<=t<d['exit']) for t in range(m_start,m_end+1)]
    print(f"OCC985 aug_close_held_slots_min={min(occ)} max={max(occ)} mean={np.mean(occ):.4f} full3_days={sum(o==3 for o in occ)}/{len(occ)} idle_slot_days={sum(3-o for o in occ)}/{3*len(occ)} daily={occ}")
    # cold/W4 same-month contrast (981口径)
    def trade_value(leg,tr,t,at_exit=False):
        en,x,i,r=tr[0],tr[1],tr[2],tr[3]
        if leg=="cold": return tr[4]*(1+r-cost) if at_exit else tr[4]*p.P[t,i]/p.P[en,i]
        capb,f,px=tr[4],tr[5],tr[6]
        return capb*(1+f*(r-cost)) if at_exit else capb*(1+f*(p.Cf[t,i]/px-1))
    for leg in ("cold","w4"):
        rows2=[]
        for sd in range(30):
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
        print(f"TRADE985 {mo} {leg} nseeds=30 overlap_med={med('nov'):.1f} overlap_p10={pc('nov',10):.1f} overlap_p90={pc('nov',90):.1f} entered_med={med('nent'):.1f} exited_med={med('nexit'):.1f} pos_med={med('npos'):.1f} neg_med={med('nneg'):.1f} sum_pos_legcontrib_med={med('sumpos'):.4f} sum_neg_legcontrib_med={med('sumneg'):.4f} best_legcontrib_med={med('best'):.4f} worst_legcontrib_med={med('worst'):.4f}")
    print(f"TRADE985 {mo} panic nseeds=1 overlap={len(rows)} entered={sum(m_start<=r['ent']<=m_end for r in rows)} exited={sum(m_start<=r['exit']<=m_end for r in rows)} pos={sum(r['contrib']>0 for r in rows)} neg={sum(r['contrib']<0 for r in rows)} sum_pos={sum(r['contrib'] for r in rows if r['contrib']>0):.4f} sum_neg={sum(r['contrib'] for r in rows if r['contrib']<0):.4f} best={max(r['contrib'] for r in rows):.4f} worst={min(r['contrib'] for r in rows):.4f}")
    print("TRIALS985 trials=1; descriptive Aug2026 panic-leg per-trade decomposition only, 0 new parameters, 0 search, no filter/rule; engine 981/959/964 inherited 945/949/955, panel 942 ext; hist ~15000 param sets selection bias unchanged")
    print("NOTE985 Aug MTM contrib for carried-out trades excludes exit cost (not yet incurred at 08-31) and Sep price move; full_net05 uses eventual exit gross-cost, do not sum full_net across overlapping trades to get Aug factor (different entcap/base weights and cross-month segments); combo 1/3 contrib is approx (sleeve drift/rebalance cost ignored, exact panic combo contrib 981 +0.0537); medians across cold/W4 seeds not additive; 2026-12-09..11 isST placeholder unverified (942, does not affect Aug trades, affects full-window P2 cells); dividend adjustment unverified; slippage beyond fixed cost unverified; delisted final-crash completeness unverified. Paper only, no orders.")
    print("DONE985")

if __name__=="__main__":
    main()
