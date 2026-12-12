#!/usr/bin/env python3
"""1111 composition of 2026 cold-only-negative and panic-only-negative days:
monthly distribution, other-two-leg zero/pos composition, combo daily return.
Descriptive only, vs 1106 W4-only-negative 26.0d / 1101 exact1 92.0d.
Definitions identical to 1106/1101: 2026 return days 228; sign strict
r<0 neg, r==0 zero, r>0 pos; exactly-one-negative; headline median across
30 seeds of per-seed stats; secondary pointwise median series; engine
helper981, panel helper942 ext to 2026-12-11 (12-09..11 isST placeholder
False, amount/turnover NaN, unverified); window 2021-01-04..2026-12-11;
P2 tiers 0.25/0.5/1%, 2026 analysis at 0.5% only.
New split only: cold-only-neg (cold<0,w4>=0,panic>=0) and panic-only-neg
(panic<0,cold>=0,w4>=0), each monthly / other-two 4-state / #zero 2/1/0 /
combo return, vs W4-only-neg.
trials=1, zero new parameters. Offline, paper only, no orders."""
import os, hashlib, warnings, importlib.util
from collections import Counter
warnings.filterwarnings('ignore')
import numpy as np
spec=importlib.util.spec_from_file_location("eng981",os.path.expanduser("~/workspace/helper981/run.py"))
eng=importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)
def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()
def med(v): return float(np.nanmedian(np.asarray(v,float)))
def pct(v,p): return float(np.nanpercentile(np.asarray(v,float),p))
LEGS=("cold","w4","panic")

def stats_lines(tag,name,m,CR,LR,parent_cnt,parent_csum):
    n=CR.shape[1]; cnt=m.sum(axis=1).astype(float)
    cmean=np.array([CR[s][m[s]].mean() if m[s].any() else np.nan for s in range(30)])
    cmed=np.array([np.median(CR[s][m[s]]) if m[s].any() else np.nan for s in range(30)])
    csum=np.array([CR[s][m[s]].sum() for s in range(30)])
    cworst=np.array([CR[s][m[s]].min() if m[s].any() else np.nan for s in range(30)])
    cbest=np.array([CR[s][m[s]].max() if m[s].any() else np.nan for s in range(30)])
    cneg=np.array([(CR[s][m[s]]<0).mean() if m[s].any() else np.nan for s in range(30)])
    print(f"{tag} {name} count_med={med(cnt):.1f} count_p10={pct(cnt,10):.1f} count_p90={pct(cnt,90):.1f} count_min={cnt.min():.0f} count_max={cnt.max():.0f} share_all228_med={med(cnt/n):.4f} share_of_parent_med={med(cnt/np.maximum(parent_cnt,1)):.4f} share_of_parent_p10={pct(cnt/np.maximum(parent_cnt,1),10):.4f} share_of_parent_p90={pct(cnt/np.maximum(parent_cnt,1),90):.4f}")
    print(f"{tag}RET {name} combo_mean_med={med(cmean):.4f} combo_mean_p10={pct(cmean,10):.4f} combo_mean_p90={pct(cmean,90):.4f} combo_median_med={med(cmed):.4f} combo_sum_med={med(csum):.4f} combo_sum_p10={pct(csum,10):.4f} combo_sum_p90={pct(csum,90):.4f} combo_worst_med={med(cworst):.4f} combo_best_med={med(cbest):.4f} combo_neg_share_med={med(cneg):.4f} share_of_parent_combo_sum_med={med(csum/parent_csum):.4f}")
    lm=" ".join(f"{LEGS[li]}_mean_med={med([LR[s,li][m[s]].mean() if m[s].any() else np.nan for s in range(30)]):.4f}" for li in range(3))
    print(f"{tag}LEG {name} {lm}")
    return cnt,csum

def main():
    ext=os.path.expanduser('~/workspace/helper942')
    p=eng.Panel(f"{ext}/cache_full5_v3_ext.npz",f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a=p.di["2021-01-04"]; b=p.di["2026-12-11"]; dates=p.days[a:b+1]; ret_dates=dates[1:]
    ret_yrs=np.array([int(x[:4]) for x in ret_dates]); by=eng.w4_events(p,a,b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1111 legs=945/949/955 frozen via 981; eq sleeve1/3 monthly rebalance prior close drift net tau*c (949); panel=942 ext to 2026-12-11 (12-09..11 isST placeholder False unverified); 2026 analysis 0.5% only; sign strict r<0 neg, r==0 zero, r>0 pos (1106/1101); cold-only-neg=cold<0,w4>=0,panic>=0; panic-only-neg=panic<0,cold>=0,w4>=0; other-two 4-state + #zero 2/1/0; monthly by return-day calendar month; headline=median across 30 seeds; secondary=pointwise median series; descriptive only, vs 1106 W4-only-neg")
    ew=np.concatenate([[1.0],np.cumprod(1+p.mret[a+1:b+1])]); ew_w=eng.weekly_log(ew,dates)
    print(f"EW1111 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)} yr2026_fac={np.prod(1+p.mret[a+1:b+1][ret_yrs==2026]):.4f}")
    store={}; expected={0.0025:3.3397,0.005:2.6656,0.01:1.6991}
    for cost in eng.COSTS:
        legs={}; ntr0={}
        for leg in LEGS:
            seeds=range(30) if leg in ("cold","w4") else [0]; eqs=[]
            for sd in seeds:
                if leg=="cold": eq,tr_=eng.run_cold(p,a,b,cost,sd)
                elif leg=="w4": eq,tr_=eng.run_w4(p,a,b,cost,sd,by)
                else: eq,tr_,_=eng.run_panic(p,a,b,cost,sd)
                eqs.append(eq)
                if sd==0: ntr0[leg]=len(tr_)
            legs[leg]=np.array(eqs); tm,t10,t90=eng.stats(legs[leg][:,-1])
            print(f"LEG1111 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={eng.stats([eng.mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={ntr0[leg]} nseeds={len(eqs)}")
        eqs_net=[]; turns_all=[]
        for sd in range(30):
            lr=np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
            eq,turns,_=eng.combine(lr,dates,"eq",cost); eqs_net.append(eq); turns_all+=turns
        eqs_net=np.array(eqs_net)
        leg_eq={"cold":legs["cold"],"w4":legs["w4"],"panic":np.repeat(legs["panic"],30,axis=0)}
        store[cost]=(legs,leg_eq,eqs_net); term_med=float(np.median(eqs_net[:,-1]))
        assert abs(term_med-expected[cost])<5e-5,(cost,term_med)
        dm,d10,d90=eng.stats([eng.mdd(e) for e in eqs_net])
        print(f"COMBO1111 eq3net cost={cost:.3%} term_med={term_med:.4f} p10={np.percentile(eqs_net[:,-1],10):.4f} p90={np.percentile(eqs_net[:,-1],90):.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30} expected_P2={expected[cost]:.4f}")
        eng.summarize(f"eq3net cost={cost:.3%}",eqs_net,dates,ret_yrs,ew_w)
        for leg in LEGS: eng.summarize(f"{leg} cost={cost:.3%}",legs[leg],dates,ret_yrs,ew_w)
    print("ASSERT1111 combo term_med 0.25/0.5/1% = 3.3397/2.6656/1.6991 matches 981/1106 P2 (4dp)")

    legs,leg_eq,eqs_net=store[0.005]
    idx26=np.where(ret_yrs==2026)[0]; d26=[ret_dates[i] for i in idx26]; n=len(idx26)
    LR=np.stack([leg_eq[leg][:,1:]/leg_eq[leg][:,:-1]-1 for leg in LEGS],axis=1)[:,:,idx26]
    CR=(eqs_net[:,1:]/eqs_net[:,:-1]-1)[:,idx26]
    assert LR.shape==(30,3,n) and CR.shape==(30,n) and n==228
    print(f"DAYS1111 2026 return_days={n} first={d26[0]} last={d26[-1]} months="+" ".join(f"{m}:{c}" for m,c in sorted(Counter(x[:7] for x in d26).items())))
    neg=LR<0; zero=LR==0; pos=LR>0; nneg=neg.sum(axis=1)
    cnt_k={k:(nneg==k).sum(axis=1).astype(float) for k in range(4)}
    for k,expv in [(0,91.0),(1,92.0),(2,43.0),(3,2.0)]:
        assert abs(np.median(cnt_k[k])-expv)<1e-9,(k,np.median(cnt_k[k]))
    exact1=nneg==1; e1_csum=np.array([CR[s][exact1[s]].sum() for s in range(30)])
    assert abs(med(e1_csum)-(-0.2754))<5e-5
    negsum_all=np.array([CR[s][CR[s]<0].sum() for s in range(30)])
    print(f"REF1111 exact1_count_med={med(cnt_k[1]):.1f} exact1_combo_sum_med={med(e1_csum):.4f} all_combo_negsum_med={med(negsum_all):.4f} (1106/1101 exact1 92.0/-0.2754, negsum -1.0210)")

    only={}
    for fi in range(3):
        others=[j for j in range(3) if j!=fi]
        only[fi]=neg[:,fi] & ~neg[:,others[0]] & ~neg[:,others[1]]
    # partition exact1
    assert np.array_equal(sum(only[fi].sum(axis=1) for fi in range(3)),exact1.sum(axis=1))
    assert np.allclose(sum(np.array([CR[s][only[fi][s]].sum() for s in range(30)]) for fi in range(3)),e1_csum)
    w_cnt=only[1].sum(axis=1).astype(float); w_csum=np.array([CR[s][only[1][s]].sum() for s in range(30)])
    assert abs(med(w_cnt)-26.0)<1e-9
    assert abs(med(w_csum)-(-0.1616))<5e-5
    assert abs(med([CR[s][only[1][s]].mean() for s in range(30)])-(-0.0062))<5e-5
    print(f"REF1111 neg_w4_count_med={med(w_cnt):.1f} neg_w4_combo_sum_med={med(w_csum):.4f} neg_w4_combo_mean_med={med([CR[s][only[1][s]].mean() for s in range(30)]):.4f} (1106 26.0/-0.1616/-0.0062) per_seed_exact1_partition_cold_w4_panic=True per_seed_exact1_combo_sum_partition=True")
    # W4 reference line via same stats
    stats_lines("W4REF1111","neg_w4",only[1],CR,LR,cnt_k[1],e1_csum)

    months=sorted(set(x[:7] for x in d26)); month_masks={mo:np.array([x[:7]==mo for x in d26]) for mo in months}
    med_lr=np.median(LR,axis=0); med_cr=np.median(CR,axis=0)
    mneg=med_lr<0; mzero=med_lr==0; mpos=med_lr>0

    for fi in (0,2):
        focal=LEGS[fi]; others=[j for j in range(3) if j!=fi]; o1,o2=others
        tag=focal.upper()+"ONLY1111"
        m_only=only[fi]
        cnt,csum=stats_lines(tag,f"neg_{focal}",m_only,CR,LR,cnt_k[1],e1_csum)
        print(f"SHARE1111 neg_{focal} share_of_exact1_med={med(cnt/np.maximum(cnt_k[1],1)):.4f} share_of_exact1_combo_sum_med={med(csum/e1_csum):.4f} share_of_all_combo_negsum_med={med(csum/negsum_all):.4f} combo_neg_share_med={med([(CR[s][m_only[s]]<0).mean() if m_only[s].any() else np.nan for s in range(30)]):.4f} vs_neg_w4_count_med_diff={med(cnt)-26.0:.1f} vs_neg_w4_combo_mean_med_diff={med([CR[s][m_only[s]].mean() if m_only[s].any() else np.nan for s in range(30)])-(-0.0062):.4f} vs_neg_w4_combo_sum_med_diff={med(csum)-(-0.1616):.4f}")
        # states
        def sname(a,b): return f"{LEGS[o1]}{'0' if a==0 else 'pos'}_{LEGS[o2]}{'0' if b==0 else 'pos'}"
        state_masks={}
        for a_ in (0,1):
            for b_ in (0,1):
                ma=zero[:,o1] if a_==0 else pos[:,o1]; mb=zero[:,o2] if b_==0 else pos[:,o2]
                state_masks[sname(a_,b_)]=m_only & ma & mb
        oz=zero[:,others].sum(axis=1)
        for z in (2,1,0):
            stats_lines("OTHER1111",f"neg_{focal}_other_zero{z}",m_only&(oz==z),CR,LR,cnt,csum)
        for nm,mm_ in state_masks.items():
            stats_lines("STATE1111",f"neg_{focal}_{nm}",mm_,CR,LR,cnt,csum)
        for j in others:
            cz=(m_only&zero[:,j]).sum(axis=1).astype(float); cp=(m_only&pos[:,j]).sum(axis=1).astype(float)
            mp=med([LR[s,j][m_only[s]&pos[s,j]].mean() if (m_only[s]&pos[s,j]).any() else np.nan for s in range(30)])
            print(f"OTHERLEG1111 neg_{focal} {LEGS[j]} zero_count_med={med(cz):.1f} pos_count_med={med(cp):.1f} mean_when_pos_med={mp:.4f} mean_when_zero=0.0000 share_zero_of_neg_{focal}_med={med(cz/np.maximum(cnt,1)):.4f} share_pos_of_neg_{focal}_med={med(cp/np.maximum(cnt,1)):.4f}")
        assert np.array_equal(sum(v.sum(axis=1) for v in state_masks.values()),m_only.sum(axis=1))
        assert np.array_equal(sum((m_only&(oz==z)).sum(axis=1) for z in (2,1,0)),m_only.sum(axis=1))
        assert np.allclose(sum(np.array([CR[s][v[s]].sum() for s in range(30)]) for v in state_masks.values()),csum)
        med_states=[med(v.sum(axis=1)) for v in state_masks.values()]
        print(f"PART1111 neg_{focal} per_seed_4state_partition=True per_seed_otherzero_partition=True per_seed_combo_sum_partition=True median_states={'/'.join(f'{x:.1f}' for x in med_states)} sum_of_medians={sum(med_states):.1f} median_neg_{focal}={med(cnt):.1f} (medians need not add) state_order={','.join(state_masks.keys())}")
        # monthly
        for mo in months:
            mj=month_masks[mo]; m=m_only&mj[None,:]; c=m.sum(axis=1).astype(float)
            cs=np.array([CR[s][m[s]].sum() for s in range(30)])
            cmean=[CR[s][m[s]].mean() if m[s].any() else np.nan for s in range(30)]
            cmed=[np.median(CR[s][m[s]]) if m[s].any() else np.nan for s in range(30)]
            cneg=[(CR[s][m[s]]<0).mean() if m[s].any() else np.nan for s in range(30)]
            e1m=(exact1&mj[None,:]).sum(axis=1).astype(float)
            legm=" ".join(f"{LEGS[li]}_mean_med={med([LR[s,li][m[s]].mean() if m[s].any() else np.nan for s in range(30)]):.4f}" for li in range(3))
            st=" ".join(f"{nm}_med={med((v&mj[None,:]).sum(axis=1)):.1f}" for nm,v in state_masks.items())
            ozc=" ".join(f"other_zero{z}_med={med((m&(oz==z)).sum(axis=1)):.1f}" for z in (2,1,0))
            print(f"MONTH1111 neg_{focal} {mo} days={int(mj.sum())} count_med={med(c):.1f} count_p10={pct(c,10):.1f} count_p90={pct(c,90):.1f} count_min={c.min():.0f} count_max={c.max():.0f} share_of_month_med={med(c/int(mj.sum())):.4f} share_of_all_neg_{focal}_med={med(c/np.maximum(cnt,1)):.4f} exact1_med={med(e1m):.1f} share_of_month_exact1_med={med(c/np.maximum(e1m,1)):.4f} combo_mean_med={med(cmean):.4f} combo_median_med={med(cmed):.4f} combo_sum_med={med(cs):.4f} combo_sum_p10={pct(cs,10):.4f} combo_sum_p90={pct(cs,90):.4f} share_of_neg_{focal}_combo_sum_med={med(cs/csum):.4f} combo_neg_share_med={med(cneg):.4f} {legm} {ozc} {st}")
        assert np.array_equal(sum((m_only&month_masks[mo][None,:]).sum(axis=1) for mo in months),m_only.sum(axis=1))
        assert np.allclose(sum(np.array([CR[s][(m_only&month_masks[mo][None,:])[s]].sum() for s in range(30)]) for mo in months),csum)
        mm_med=[med((m_only&month_masks[mo][None,:]).sum(axis=1)) for mo in months]
        print(f"PART1111 neg_{focal} monthly per_seed_partition=True per_seed_combo_sum_partition=True sum_of_monthly_medians={sum(mm_med):.1f} median_neg_{focal}={med(cnt):.1f} monthly_medians={'/'.join(f'{x:.1f}' for x in mm_med)}")
        for nm,mos in [("2026H1",months[:6]),("2026H2_to_1211",months[6:]),("2026Q1",months[0:3]),("2026Q2",months[3:6]),("2026Q3",months[6:9]),("2026Q4_to_1211",months[9:])]:
            mj=np.array([x[:7] in mos for x in d26]); m=m_only&mj[None,:]; c=m.sum(axis=1).astype(float)
            cs=np.array([CR[s][m[s]].sum() for s in range(30)])
            print(f"ROLL1111 neg_{focal} {nm} days={int(mj.sum())} count_med={med(c):.1f} share_of_all_neg_{focal}_med={med(c/np.maximum(cnt,1)):.4f} combo_mean_med={med([CR[s][m[s]].mean() if m[s].any() else np.nan for s in range(30)]):.4f} combo_sum_med={med(cs):.4f} share_of_neg_{focal}_combo_sum_med={med(cs/csum):.4f} "+" ".join(f"{s}_med={med((v&mj[None,:]).sum(axis=1)):.1f}" for s,v in state_masks.items()))
        # median series
        mm=mneg[fi]&~mneg[o1]&~mneg[o2]
        print(f"MEDSERIES1111 neg_{focal} days={int(mm.sum())} combo_mean={med_cr[mm].mean() if mm.any() else float('nan'):.4f} combo_median={np.median(med_cr[mm]) if mm.any() else float('nan'):.4f} combo_sum={med_cr[mm].sum():.4f} combo_worst={med_cr[mm].min() if mm.any() else float('nan'):.4f} combo_best={med_cr[mm].max() if mm.any() else float('nan'):.4f} combo_neg_days={int((med_cr[mm]<0).sum())}")
        for mo in months:
            mj=month_masks[mo]; sel=mm&mj
            st=" ".join(f"{nm}={int((sel&(mzero[o1] if f'{LEGS[o1]}0' in nm else mpos[o1])&(mzero[o2] if nm.endswith(f'{LEGS[o2]}0') else mpos[o2])).sum())}" for nm in state_masks)
            print(f"MEDMONTH1111 neg_{focal} {mo} days={int(mj.sum())} count_days={int(sel.sum())} combo_sum={med_cr[sel].sum():.4f} combo_mean={med_cr[sel].mean() if sel.any() else float('nan'):.4f} {st}")
        for rank,t in enumerate([t for t in range(n) if mm[t]],1):
            state=(f"{LEGS[o1]}0" if mzero[o1,t] else f"{LEGS[o1]}pos")+"_"+(f"{LEGS[o2]}0" if mzero[o2,t] else f"{LEGS[o2]}pos")
            print(f"MEDDAY1111 neg_{focal} rank_chron={rank} date={d26[t]} state={state} med_combo_ret={med_cr[t]:.4f} med_cold={med_lr[0,t]:.4f} med_w4={med_lr[1,t]:.4f} med_panic={med_lr[2,t]:.4f} seeds_neg_{focal}={int(m_only[:,t].sum())}/30 seeds_combo_neg={int((CR[:,t]<0).sum())}/30 ew_ret={p.mret[a+1+idx26[t]]:.4f}")
        idx=[t for t in range(n) if mm[t]]
        for rank,t in enumerate(sorted(idx,key=lambda x:med_cr[x])[:5],1):
            print(f"WORST1111 neg_{focal} rank={rank} date={d26[t]} med_combo_ret={med_cr[t]:.4f} med_cold={med_lr[0,t]:.4f} med_w4={med_lr[1,t]:.4f} med_panic={med_lr[2,t]:.4f} seeds_neg_{focal}={int(m_only[:,t].sum())}/30")
        for rank,t in enumerate(sorted(idx,key=lambda x:-med_cr[x])[:5],1):
            print(f"BEST1111 neg_{focal} rank={rank} date={d26[t]} med_combo_ret={med_cr[t]:.4f} med_cold={med_lr[0,t]:.4f} med_w4={med_lr[1,t]:.4f} med_panic={med_lr[2,t]:.4f} seeds_neg_{focal}={int(m_only[:,t].sum())}/30")
        for sd in range(30):
            print(f"SEED1111 neg_{focal} seed={sd} count={int(m_only[sd].sum())} "+" ".join(f"{nm}={int(v[sd].sum())}" for nm,v in state_masks.items())+" months="+"/".join(str(int((m_only&month_masks[mo][None,:])[sd].sum())) for mo in months)+f" combo_sum={csum[sd]:.4f}")
    # three-way comparison summary
    print("COMPARE1111 "+" ".join(f"neg_{LEGS[fi]}_count_med={med(only[fi].sum(axis=1)):.1f} neg_{LEGS[fi]}_combo_mean_med={med([CR[s][only[fi][s]].mean() if only[fi][s].any() else np.nan for s in range(30)]):.4f} neg_{LEGS[fi]}_combo_sum_med={med([CR[s][only[fi][s]].sum() for s in range(30)]):.4f}" for fi in range(3))+" exact1_count_med=92.0 exact1_combo_sum_med=-0.2754 (medians need not add)")
    print("ASSERT1111 exact1 92.0d / neg_w4 26.0d / combo tiers match 1106/1101; per-seed exact1 partition cold+w4+panic and combo-sum partition hold; per-focal month/state partitions hold")
    print("TRIALS1111 trials=1; descriptive monthly + other-two-leg composition of 2026 cold-only-negative and panic-only-negative days and combo daily return only, vs 1106 W4-only-negative, 0 new parameters, 0 search; legs/rebalance inherited 945/949/955 via 981, panel 942 ext, sign convention 1106/1101")
    print("NOTE1111 per-seed median headline (1106 convention; sign of median != median of signs, median-series secondary separate, do not mix); monthly/state medians are medians of per-seed counts, partition identities hold per seed not necessarily across medians; small monthly cells are noisy descriptions, not rates; combo return includes monthly rebalance tau*c and sleeve drift, so combo means are not 1/3-weighted leg means exactly; zero leg days are mostly empty-sleeve days, so other-two zero/pos composition mechanically reflects which legs are in market; only-negative combo can be positive when a positive other leg dominates (neg share reported); panic leg deterministic so panic sign is same across seeds, seed variation in panic-only days comes only from cold/w4 signs; 2026 incomplete to 2026-12-11, Dec 9d partial, 12-09..11 isST placeholder False/amount NaN unverified (942); pseudo-OOS (legs selected knowing 2021-2026, hist ~15000 param sets); delisted final-crash completeness unverified; dividend adjustment unverified; slippage beyond fixed cost unverified; W4 auction-band fill unverified; rebalance tau*c combined convention unverified; combo needs 3 sleeves simultaneously, conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1111")
if __name__=="__main__": main()
