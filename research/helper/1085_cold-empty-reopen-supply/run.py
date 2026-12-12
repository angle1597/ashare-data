#!/usr/bin/env python3
"""1085 cold empty-segment candidate supply (descriptive only, trials=1).
Frozen legs via helper981, panel helper942 ext. Empty day = cold leg holds
nothing that day, active interval [entry,exit) per 1066, per seed (30 seeds);
empty segment = maximal consecutive empty days in window. First gate-open
day after a segment = first t>segment_end with gate open (above[t-1], 1062
entry-day definition); candidate count cand[t]=|maskA[t-1]&traded[t]&~luS[t]|
(1062). Events deduplicated by that date across seeds (seed multiplicity and
median segment length reported), so candidate stats are over unique dates,
not 30x seed copies. Next-10 mean reported three ways: raw supply mean over
t+1..t+10, 10d incl. first day t..t+9, and gate-only (cand if gate open else
0) over t+1..t+10; full 10 days required else excluded and counted.
Sensitivity: same stats after maximal gate-closed segments (entry-eligible
days a+1..b-1). Baseline: all gate-open days (1062). Zero new params,
no search, no pass claim. Paper only, no orders."""
import os, hashlib, warnings, importlib.util, sys
warnings.filterwarnings('ignore')
import numpy as np
ITEM=1085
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
    # ---- 1085 candidate supply after cold empty segments ----
    cand=np.zeros(p.T); gate=np.zeros(p.T,bool)
    for t in range(a+1,b+1):
        gate[t]=bool(p.above[t-1])
        cand[t]=int((p.maskA[t-1]&p.traded[t]&~p.luS[t]).sum())
    gate_days=[t for t in range(a+1,b) if gate[t]]
    gc=np.array([cand[t] for t in gate_days])
    print(f"BASE1085 gate_days={len(gate_days)} cand_med={np.median(gc):.1f} cand_mean={gc.mean():.2f} cand_p10={np.percentile(gc,10):.1f} cand_p90={np.percentile(gc,90):.1f} zero_days={int((gc==0).sum())} zero_share={np.mean(gc==0):.4f}")
    assert len(gate_days)==820 and int((gc==0).sum())==76  # 1062: 718+102 gate, 71+5 zero
    def ev_stats(tag,events):
        # events: list of dicts t, seglen, mult
        cf=np.array([cand[e['t']] for e in events],float)
        sl=np.array([e['seglen'] for e in events],float)
        def nxt(e,lo,hi,gateonly=False):
            t=e['t']
            if t+hi>b: return np.nan
            vals=[(cand[t+k] if gate[t+k] else 0.0) if gateonly else cand[t+k] for k in range(lo,hi+1)]
            return float(np.mean(vals))
        n10=np.array([nxt(e,1,10) for e in events]); i10=np.array([nxt(e,0,9) for e in events])
        g10=np.array([nxt(e,1,10,True) for e in events])
        gd=np.array([sum(1 for k in range(1,11) if e['t']+k<=b and gate[e['t']+k]) if e['t']+10<=b else np.nan for e in events],float)
        def ms(x):
            x=x[np.isfinite(x)]
            return f"n={len(x)} med={np.median(x):.2f} mean={x.mean():.2f}" if len(x) else "n=0"
        def spear(x,y):
            m=np.isfinite(x)&np.isfinite(y)
            if m.sum()<5: return float('nan')
            rx=np.argsort(np.argsort(x[m])); ry=np.argsort(np.argsort(y[m]))
            return float(np.corrcoef(rx,ry)[0,1])
        print(f"{tag} events={len(events)} seglen_med={np.median(sl):.1f} seglen_mean={sl.mean():.2f} seglen_p90={np.percentile(sl,90):.1f} seglen_max={sl.max():.0f} "
              f"cand_first_med={np.median(cf):.1f} cand_first_mean={cf.mean():.2f} cand_first_p10={np.percentile(cf,10):.1f} cand_first_p90={np.percentile(cf,90):.1f} cand_first_zero={int((cf==0).sum())} cand_first_zero_share={np.mean(cf==0):.4f} "
              f"next10raw[{ms(n10)}] incl10raw[{ms(i10)}] next10gateonly[{ms(g10)}] gate_days_next10_med={np.nanmedian(gd):.1f} "
              f"spear_seglen_candfirst={spear(sl,cf):.4f} spear_seglen_next10={spear(sl,n10):.4f}")
        for y in range(2021,2027):
            ev=[e for e in events if int(p.days[e['t']][:4])==y]
            if not ev: print(f"{tag} yr{y} events=0"); continue
            c=np.array([cand[e['t']] for e in ev],float); n=np.array([nxt(e,1,10) for e in ev])
            print(f"{tag} yr{y} events={len(ev)} seglen_med={np.median([e['seglen'] for e in ev]):.1f} cand_first_med={np.median(c):.1f} cand_first_mean={c.mean():.2f} next10raw_med={np.nanmedian(n):.2f} next10raw_mean={np.nanmean(n):.2f} n_full10={int(np.isfinite(n).sum())}")
        return cf,n10
    # primary: actual cold empty segments per seed, dedup by first gate day
    from collections import defaultdict
    by_t=defaultdict(list); seg_counts=[]; empty_days=[]; censored_end=0; touches_start=0
    for sd in range(30):
        act=np.zeros(b-a+1,bool)
        for x in trs['cold'][sd]:
            lo=max(x[0],a)-a; hi=min(x[1],b)-a
            if hi>lo: act[lo:hi]=True
        empty_days.append(int((~act).sum())); cnt=0; t0=0
        while t0<len(act):
            if act[t0]: t0+=1; continue
            t1=t0
            while t1+1<len(act) and not act[t1+1]: t1+=1
            cnt+=1
            if t1==len(act)-1: censored_end+=1
            else:
                t=a+t1+1
                assert gate[t] and cand[t]>=1 and t<b, (sd,p.days[t],gate[t],cand[t])
                by_t[t].append((t1-t0+1,t0==0))
                if t0==0: touches_start+=1
            t0=t1+1
        seg_counts.append(cnt)
    events=[{'t':t,'seglen':float(np.median([v[0] for v in vs])),'mult':len(vs)} for t,vs in sorted(by_t.items())]
    print(f"EMPTY1085 seeds=30 seg_per_seed_med={np.median(seg_counts):.1f} seg_per_seed_min={min(seg_counts)} seg_per_seed_max={max(seg_counts)} empty_days_per_seed_med={np.median(empty_days):.1f} empty_share_med={np.median(empty_days)/(b-a+1):.4f} censored_end_seedsegs={censored_end} touches_start_seedsegs={touches_start} unique_first_gate_days={len(events)} mult_med={np.median([e['mult'] for e in events]):.1f} mult_min={min(e['mult'] for e in events)} first={p.days[events[0]['t']]} last={p.days[events[-1]['t']]}")
    ev_stats("SUPPLY1085",events)
    # sensitivity: maximal gate-closed segments over entry-eligible days
    gev=[]; t0=a+1
    while t0<b:
        if gate[t0]: t0+=1; continue
        t1=t0
        while t1+1<b and not gate[t1+1]: t1+=1
        if t1+1<b:
            assert gate[t1+1]
            gev.append({'t':t1+1,'seglen':float(t1-t0+1),'mult':1})
        t0=t1+1
    overlap=len({e['t'] for e in events}&{e['t'] for e in gev})
    print(f"GATECLOSED1085 segments_with_next_gate_day={len(gev)} overlap_with_empty_first_days={overlap}")
    ev_stats("GATESUPPLY1085",gev)
    print(f"TRIALS{ITEM} trials=1 descriptive cut, 0 new params, frozen legs 981/945/949/955, panel 942 ext, pseudo-OOS selection bias unchanged, not a pass claim")
    print(f"NOTE{ITEM} 2026 to 2026-12-11 incomplete; 12-09..11 isST placeholder/amount missing unverified; dividend/slippage/delisted-crash unverified. Paper only, no orders.")
    print(f"DONE{ITEM}")
if __name__=='__main__': main()
