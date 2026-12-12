#!/usr/bin/env python3
"""1062-1066 descriptive cuts; ITEM selects output. Frozen legs via helper981, panel helper942 ext.
Zero new params, trials=1 per item. Paper only."""
import os, hashlib, warnings, importlib.util, sys
warnings.filterwarnings('ignore')
import numpy as np
ITEM=int(os.environ.get('ITEM','1063'))
spec=importlib.util.spec_from_file_location("h981",os.path.expanduser('~/workspace/helper981/run.py'))
h=importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel,run_cold,run_w4,run_panic,w4_events=h.Panel,h.run_cold,h.run_w4,h.run_panic,h.w4_events
combine,combine_attr,summarize,weekly_log,mdd,stats=h.combine,h.combine_attr,h.summarize,h.weekly_log,h.mdd,h.stats
def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()
def main():
    ext=os.path.expanduser('~/workspace/helper942')
    p=Panel(f"{ext}/cache_full5_v3_ext.npz",f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a=p.di["2021-01-04"]; b=p.di["2026-12-11"]; dates=p.days[a:b+1]; ret_dates=dates[1:]
    ret_yrs=np.array([int(x[:4]) for x in ret_dates]); yrs=np.array([int(x[:4]) for x in dates])
    by=w4_events(p,a,b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days={int((p.nDN[a:b]>=50).sum())}")
    ew=np.concatenate([[1.0],np.cumprod(1+p.mret[a+1:b+1])]); ew_w=weekly_log(ew,dates)
    print(f"EW term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)}")
    store={}
    for cost in [0.0025,0.005,0.01]:
        legs={}; trs={}
        for leg in ("cold","w4","panic"):
            seeds=range(30) if leg in ("cold","w4") else [0]; eqs=[]; tt=[]
            for sd in seeds:
                if leg=="cold": eq,tr=run_cold(p,a,b,cost,sd)
                elif leg=="w4": eq,tr=run_w4(p,a,b,cost,sd,by)
                else: eq,tr,_=run_panic(p,a,b,cost,sd)
                eqs.append(eq); tt.append(tr)
            legs[leg]=np.array(eqs); trs[leg]=tt
            tm,t10,t90=stats(legs[leg][:,-1])
            print(f"LEG{ITEM} {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={stats([mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={len(tt[0])}")
        eqs_net=[]
        for sd in range(30):
            lr=np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
            eq,turns,_=combine(lr,dates,"eq",cost); eqs_net.append(eq)
        eqs_net=np.array(eqs_net); store[cost]=(legs,eqs_net,trs)
        print(f"COMBO{ITEM} eq3net cost={cost:.3%} term_med={np.median(eqs_net[:,-1]):.4f} mdd_med={stats([mdd(e) for e in eqs_net])[0]:.4f}")
        if cost==0.005:
            summarize("eq3net cost=0.500%",eqs_net,dates,ret_yrs,ew_w)
            for leg in ("cold","w4","panic"): summarize(f"{leg} cost=0.500%",legs[leg],dates,ret_yrs,ew_w)
    legs,combo,trs=store[0.005]
    assert abs(float(np.median(legs['cold'][:,-1]))-1.9978)<5e-5
    assert abs(float(np.median(combo[:,-1]))-2.6656)<5e-5
    print(f"ASSERT{ITEM} cold_term_med={np.median(legs['cold'][:,-1]):.4f} combo_term_med={np.median(combo[:,-1]):.4f} match1057")
    if ITEM==1062:
        # gate day t (entry day), candidates maskA[t-1]&traded[t]&~luS[t]; elig likewise
        for y in list(range(2021,2027))+['2021-25']:
            ts=[t for t in range(a+1,b) if p.above[t-1] and (int(p.days[t][:4])==y if isinstance(y,int) else int(p.days[t][:4])<=2025)]
            mc=np.array([int((p.maskA[t-1]&p.traded[t]&~p.luS[t]).sum()) for t in ts],float)
            ec=np.array([int((p.elig[t-1]&p.traded[t]&~p.luS[t]).sum()) for t in ts],float)
            allts=[t for t in range(a+1,b) if (int(p.days[t][:4])==y if isinstance(y,int) else int(p.days[t][:4])<=2025)]
            ent=[tr for sd in range(30) for tr in trs['cold'][sd] if (int(p.days[tr[0]][:4])==y if isinstance(y,int) else int(p.days[tr[0]][:4])<=2025)]
            print(f"POOL1062 yr{y} days={len(allts)} gate_days={len(ts)} gate_share={len(ts)/max(len(allts),1):.4f} maskA_cand_med={np.median(mc):.1f} p10={np.percentile(mc,10):.1f} p90={np.percentile(mc,90):.1f} mean={mc.mean():.2f} zero_days={int((mc==0).sum())} zero_share={np.mean(mc==0):.4f} elig_med={np.median(ec):.1f} cand_over_elig_med={np.median(mc/np.maximum(ec,1)):.4f} entries_per_seed={len(ent)/30:.2f} entries_per_gate_day={len(ent)/30/max(len(ts),1):.4f} entries_over_canddays={len(ent)/30/max(mc.sum(),1):.4f}")
    elif ITEM==1063:
        tr=trs['panic'][0]
        for name,lo,hi in [('50-99',50,99),('>=100',100,10**9),('50-74',50,74),('75-99',75,99),('100-149',100,149),('>=150',150,10**9)]:
            sel=[x for x in tr if lo<=p.nDN[x[0]-1]<=hi]
            net=np.array([x[3]-0.005 for x in sel])
            trig=[t for t in range(a,b) if lo<=p.nDN[t]<=hi]
            print(f"PANIC1063 band={name} trigger_days={len(trig)} trades={len(sel)} trades_per_trigger={len(sel)/max(len(trig),1):.4f} win_net={np.mean(net>0) if len(net) else float('nan'):.4f} mean_net={net.mean() if len(net) else float('nan'):.4f} med_net={np.median(net) if len(net) else float('nan'):.4f} sum_net={net.sum():.4f}")
        for y in range(2021,2027):
            for name,lo,hi in [('50-99',50,99),('>=100',100,10**9)]:
                sel=[x for x in tr if int(p.days[x[0]][:4])==y and lo<=p.nDN[x[0]-1]<=hi]
                net=np.array([x[3]-0.005 for x in sel])
                print(f"PANIC1063 yr{y} band={name} trades={len(sel)} win_net={np.mean(net>0) if len(net) else float('nan'):.4f} mean_net={net.mean() if len(net) else float('nan'):.4f}")
    elif ITEM==1064:
        for m in range(1,13):
            sig26=sum(len(v) for t,v in by.items() if p.days[t][:4]=='2026' and int(p.days[t][5:7])==m)
            sd26=sum(1 for t in by if p.days[t][:4]=='2026' and int(p.days[t][5:7])==m)
            sig_hist=[sum(len(v) for t,v in by.items() if int(p.days[t][:4])==y and int(p.days[t][5:7])==m) for y in range(2021,2026)]
            tr26=[x for sd in range(30) for x in trs['w4'][sd] if p.days[x[0]][:4]=='2026' and int(p.days[x[0]][5:7])==m]
            tr_hist=[x for sd in range(30) for x in trs['w4'][sd] if int(p.days[x[0]][:4])<=2025 and int(p.days[x[0]][5:7])==m]
            def wm(tt):
                net=np.array([x[3]-0.005 for x in tt]); return (np.mean(net>0),net.mean()) if len(net) else (float('nan'),float('nan'))
            w26,mean26=wm(tr26); wh,meanh=wm(tr_hist)
            print(f"W4MON1064 month={m:02d} sig2026={sig26} sigdays2026={sd26} sig2021-25_per_yr={sig_hist} sig_hist_mean={np.mean(sig_hist):.2f} trades_per_seed2026={len(tr26)/30:.2f} win2026={w26:.4f} mean_net2026={mean26:.4f} trades_per_seed_hist_month_total={len(tr_hist)/30:.2f} win_hist={wh:.4f} mean_net_hist={meanh:.4f}")
    elif ITEM==1065:
        # monthly factors 2026, attribution per seed
        attrs=[]
        for sd in range(30):
            lr=np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
            eq,turns,contrib,cost_term=combine_attr(lr,dates,0.005); attrs.append((eq,contrib,cost_term))
        for m in range(1,13):
            key=f"2026-{m:02d}"; idx=[i for i,d in enumerate(ret_dates) if d[:7]==key]
            if not idx: print(f"COMBOMON1065 {key} no_ret_days"); continue
            def fac(eqs): return np.median(np.prod(1+(eqs[:,1:]/eqs[:,:-1]-1)[:,idx],axis=1))
            cf=fac(combo); ewf=float(np.prod(1+(ew[1:]/ew[:-1]-1)[idx]))
            contrib_med=[]
            for leg_i in range(3):
                vals=[]
                for eq,contrib,cost_term in attrs:
                    v0=eq[idx[0]]  # eq index = ret idx (eq[0]=start, ret i -> eq i+1; month start val eq[idx0])
                    vals.append(contrib[leg_i,idx].sum()/v0)
                contrib_med.append(float(np.median(vals)))
            cost_med=float(np.median([ct[idx].sum()/eq[idx[0]] for eq,_,ct in attrs]))
            print(f"COMBOMON1065 {key} ret_days={len(idx)} combo_factor_med={cf:.4f} cold={fac(legs['cold']):.4f} w4={fac(legs['w4']):.4f} panic={fac(legs['panic']):.4f} ew={ewf:.4f} contrib_cold={contrib_med[0]:.4f} contrib_w4={contrib_med[1]:.4f} contrib_panic={contrib_med[2]:.4f} contrib_cost={cost_med:.4f} contrib_sum_plus1={1+sum(contrib_med)+cost_med:.4f}")
    elif ITEM==1066:
        # active = holding interval [entry, exit) in window day indices; per seed pairing cold/w4 + panic
        def active(trlist):
            act=np.zeros(b-a+1,bool)
            for x in trlist:
                lo=max(x[0],a)-a; hi=min(x[1],b)-a
                if hi>lo: act[lo:hi]=True
            return act
        panic_act=active(trs['panic'][0])
        for y in range(2021,2027):
            m=yrs==y; shares={'cold':[],'w4':[],'panic':float(panic_act[m].mean()),'combo_empty':[],'any':[]}
            for sd in range(30):
                ca=active(trs['cold'][sd]); wa=active(trs['w4'][sd])
                shares['cold'].append(ca[m].mean()); shares['w4'].append(wa[m].mean())
                anyact=ca|wa|panic_act; shares['any'].append(anyact[m].mean()); shares['combo_empty'].append((~anyact)[m].mean())
            print(f"ACTIVE1066 yr{y} days={int(m.sum())} cold_active_med={np.median(shares['cold']):.4f} w4_active_med={np.median(shares['w4']):.4f} panic_active={shares['panic']:.4f} any_active_med={np.median(shares['any']):.4f} combo_empty_med={np.median(shares['combo_empty']):.4f} combo_empty_p10={np.percentile(shares['combo_empty'],10):.4f} p90={np.percentile(shares['combo_empty'],90):.4f}")
        m=np.ones(len(dates),bool)
        ce=[float((~(active(trs['cold'][sd])|active(trs['w4'][sd])|panic_act)).mean()) for sd in range(30)]
        print(f"ACTIVE1066 all days={len(dates)} combo_empty_med={np.median(ce):.4f}")
    print(f"TRIALS{ITEM} trials=1 descriptive cut, 0 new params, frozen legs 981/945/949/955, panel 942 ext, pseudo-OOS selection bias unchanged, not a pass claim")
    print(f"NOTE{ITEM} 2026 to 2026-12-11 incomplete; 12-09..11 isST placeholder/amount missing unverified; dividend/slippage/delisted-crash unverified. Paper only, no orders.")
    print(f"DONE{ITEM}")
if __name__=='__main__': main()
