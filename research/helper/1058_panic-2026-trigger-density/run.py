#!/usr/bin/env python3
"""1058 panic 2026 trigger density vs 2021-25 + trigger-interval distribution;
descriptive only, trials=1, cause unverified (no causal claim).
Engine imported verbatim from ~/workspace/helper981/run.py (945/949/955 frozen legs,
zero new parameters); cold/W4/combo only for P2 fixed table (1050 format).
Definitions declared once: trigger day d = main-board limit-down count nDN[d]>=50
(nDN=main & R<=-9.5% & ~PIT-isST & valid, 981 Panel); engine entry t=d+1 close,
t in [2021-01-04, 2026-12-10] (t<b), 3 slots hold10 close exit (invalid/LD defer).
Trigger attributed to year of d; trades/win-rate attributed to year of entry t.
Density = trigger days per 100 window trading days of that year (2021 from
2021-01-04, 2026 to 2026-12-11, NOT full year; no annualisation beyond per-100).
Win = closed trade net r-0.005>0 (0.5% main tier; gross r>0 also printed);
open trades at window end excluded from win/mean/median, counted separately.
Interval = trading-day index difference between successive trigger days;
gap attributed to year of the later trigger (cross-year gap included there);
within-2026 gaps (both ends in 2026) printed separately; tail gap from last
trigger to window end is censored, printed separately, not in distribution.
Free-slot logging replicates run_panic loop and is asserted identical
(eq curve + closed trades) to engine run_panic at 0.5%.
Panel 942 ext to 2026-12-11 (12-09..11 isST placeholder False, amount/turnover
NaN, unverified -> nDN on those days unverified). Window 2021-01-04..2026-12-11.
Offline, local npz only. Paper only, no orders."""
import os, hashlib, warnings, importlib.util, time
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location("h981", os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_cold, run_w4, run_panic, w4_events = h.Panel, h.run_cold, h.run_w4, h.run_panic, h.w4_events
combine, summarize, weekly_log, mdd, stats = h.combine, h.summarize, h.weekly_log, h.mdd, h.stats
COSTS = [0.0025, 0.005, 0.01]
def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()

def run_panic_logged(p,a,b,cost=0.005):
    """run_panic replica + per-trigger free-slot/pick logging (asserted vs engine)."""
    K=3; cap=np.full(K,1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K; entcap=[0.0]*K
    eq=np.zeros(b-a+1); trades=[]; log=[]
    for t in range(a,b+1):
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j] and ((p.valid[t,i] and p.R[t,i]>-0.095) or t==b):
                r=p.Cf[t,i]/p.Cf[ent[j],i]-1; cap[j]*=(1+r-cost)
                trades.append((ent[j],t,i,float(r),float(entcap[j]))); hold[j]=-1
        if t<b and t-1>=0 and p.nDN[t-1]>=50:
            free=[j for j in range(K) if hold[j]<0]
            pool=[i for i in h.panic_picks(p,t-1) if np.isfinite(p.C[t,i]) and p.R[t,i]<0.095
                  and i not in {x for x in hold if x>=0}]
            pick=pool[:len(free)]
            log.append(dict(trig=t-1, entry=t, nDN=int(p.nDN[t-1]), free=len(free),
                            picks=[int(i) for i in pick]))
            for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+10; entcap[j]=cap[j]
        v=cap.copy()
        for j in range(K):
            if hold[j]>=0: v[j]=cap[j]*p.Cf[t,hold[j]]/p.Cf[ent[j],hold[j]]
        eq[t-a]=v.sum()
    open_tr=[(ent[j],exd[j],hold[j]) for j in range(K) if hold[j]>=0]
    return eq,trades,log,open_tr

def q(v):
    v=np.asarray(v,float)
    if len(v)==0: return "n=0"
    return (f"n={len(v)} mean={v.mean():.2f} med={np.median(v):.2f} p10={np.percentile(v,10):.2f} "
            f"p90={np.percentile(v,90):.2f} min={v.min():.0f} max={v.max():.0f}")

def main():
    t_start=time.time()
    ext=os.path.expanduser('~/workspace/helper942')
    p=Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a=p.di["2021-01-04"]; b=p.di["2026-12-11"]; dates=p.days[a:b+1]; ret_dates=dates[1:]
    ret_yrs=np.array([int(x[:4]) for x in ret_dates])
    by=w4_events(p,a,b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1058 panic frozen (981/945: nDN[t-1]>=50 trigger, 3 slots, t close entry, hold10 close exit invalid/LD defer, "
          "det pick=top free by qr(r20)+qr(vr) on U[t-1]); trigger year=year of d=t-1, trade/win year=year of entry t; "
          "density=triggers per100 window trading days (2026 to 2026-12-11 NOT full year, 2021 from 2021-01-04); "
          "win=closed net r-0.005>0 (gross r>0 also), open excluded; interval=trading-day index diff, gap year=later trigger, "
          "tail gap censored separate; cause unverified, descriptive only; panel 942 ext, 2026-12-09..11 isST placeholder unverified")
    ew=np.concatenate([[1.0],np.cumprod(1+p.mret[a+1:b+1])]); ew_w=weekly_log(ew,dates)
    print(f"EW1058 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)}")
    # ---- P2 fixed-table legs (1050 format) ----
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
            print(f"LEG1058 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={stats([mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={len(legs_tr[leg][0])} nseeds={len(eqs)}")
        eqs_net=[]; turns_all=[]
        for sd in range(30):
            lr=np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,
                         legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,
                         legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
            eq,turns,_=combine(lr,dates,"eq",cost); eqs_net.append(eq); turns_all+=turns
        eqs_net=np.array(eqs_net); store[cost]=(legs,eqs_net,legs_tr)
        print(f"COMBO1058 eq3net cost={cost:.3%} term_med={np.median(eqs_net[:,-1]):.4f} mdd_med={stats([mdd(e) for e in eqs_net])[0]:.4f} turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30}")
        if cost==0.005:
            summarize("eq3net cost=0.500%",eqs_net,dates,ret_yrs,ew_w)
            for leg in ("cold","w4","panic"): summarize(f"{leg} cost=0.500%",legs[leg],dates,ret_yrs,ew_w)
    panic05=store[0.005][0]["panic"]
    assert abs(float(panic05[0,-1])-2.2082)<5e-5, panic05[0,-1]
    # ---- panic trigger/trade density ----
    eq_l,tr_l,log,open_tr=run_panic_logged(p,a,b,0.005)
    eq_e,tr_e,panic_days=run_panic(p,a,b,0.005,0)
    assert np.max(np.abs(eq_l-eq_e))<1e-12 and tr_l==tr_e
    assert len(log)==len(panic_days)==79 and len(tr_e)==120, (len(log),len(tr_e))
    cal_trig=[t for t in range(a,b+1) if p.nDN[t]>=50]
    print(f"ASSERT1058 panic_0.5pct_term={panic05[0,-1]:.4f} expected1050=2.2082 engine_triggers={len(log)} calendar_triggers_in_window={len(cal_trig)} "
          f"same_set={cal_trig==[x['trig'] for x in log]} closed_trades={len(tr_e)} open_trades={len(open_tr)} "
          f"open_detail="+",".join(f"{p.syms[i]}@{p.days[en]}" for en,ex,i in open_tr)+
          f" entry_days={len({en for en,*_ in tr_e})} logged_replica_identical=1")
    print(f"PLACEHOLDER1058 nDN_2026-12-09..11="+",".join(str(int(p.nDN[p.di[d]])) for d in ("2026-12-09","2026-12-10","2026-12-11"))+
          " (isST placeholder False unverified, all <50 as printed)")
    years=list(range(2021,2027))
    tdays={y:sum(1 for d in dates if int(d[:4])==y) for y in years}
    def year_row(label, trig_idx, entry_lo, entry_hi):
        """trig_idx: trigger indices in scope; trades with entry index in [entry_lo,entry_hi]."""
        nd=sum(tdays[y] for y in years if entry_lo<=p.di[f"{y}-01-01"] if f"{y}-01-01" in p.di) if False else None
        tr=[t for t in tr_e if entry_lo<=t[0]<=entry_hi]
        op=[t for t in open_tr if entry_lo<=t[0]<=entry_hi]
        lg=[x for x in log if x['trig'] in set(trig_idx)]
        net=np.array([t[3]-0.005 for t in tr]); gross=np.array([t[3] for t in tr])
        return lg,tr,op,net,gross
    rows={}
    for y in years:
        trig=[x['trig'] for x in log if int(p.days[x['trig']][:4])==y]
        elo=p.di[min(d for d in dates if int(d[:4])==y)]; ehi=p.di[max(d for d in dates if int(d[:4])==y)]
        lg,tr,op,net,gross=year_row(str(y),trig,elo,ehi)
        rows[y]=(trig,lg,tr,op,net,gross)
        ndn=np.array([x['nDN'] for x in lg],float)
        print(f"YEAR1058 {y} trading_days={tdays[y]} triggers={len(trig)} per100td={100*len(trig)/tdays[y]:.2f} "
              f"trig_nDN_med={np.median(ndn) if len(ndn) else float('nan'):.1f} trig_nDN_max={int(ndn.max()) if len(ndn) else 0} "
              f"entry_days_with_picks={len({x['entry'] for x in lg if x['picks']})} triggers_zero_pick={sum(1 for x in lg if not x['picks'])} "
              f"picks_total={sum(len(x['picks']) for x in lg)} trades_entered_closed={len(tr)} open_at_end={len(op)} "
              f"win_net05={np.mean(net>0) if len(net) else float('nan'):.4f} wins_net={int(np.sum(net>0))}/{len(net)} "
              f"win_gross={np.mean(gross>0) if len(gross) else float('nan'):.4f} net_mean={net.mean() if len(net) else float('nan'):.4f} "
              f"net_med={np.median(net) if len(net) else float('nan'):.4f} net_min={net.min() if len(net) else float('nan'):.4f} net_max={net.max() if len(net) else float('nan'):.4f}")
    for label,ys in (("2021-25",list(range(2021,2026))),("2021-23",[2021,2022,2023]),("2024-25",[2024,2025]),("2026",[2026])):
        trig=[t for y in ys for t in rows[y][0]]; lg=[x for y in ys for x in rows[y][1]]
        tr=[t for y in ys for t in rows[y][2]]; op=[t for y in ys for t in rows[y][3]]
        net=np.array([t[3]-0.005 for t in tr]); gross=np.array([t[3] for t in tr])
        td=sum(tdays[y] for y in ys); ndn=np.array([x['nDN'] for x in lg],float)
        print(f"POOL1058 {label} trading_days={td} triggers={len(trig)} per100td={100*len(trig)/td:.2f} "
              f"triggers_per_year_mean={len(trig)/len(ys):.2f} trig_nDN_med={np.median(ndn):.1f} trig_nDN_mean={ndn.mean():.1f} trig_nDN_max={int(ndn.max())} "
              f"entry_days_with_picks={len({x['entry'] for x in lg if x['picks']})} triggers_zero_pick={sum(1 for x in lg if not x['picks'])} "
              f"picks_total={sum(len(x['picks']) for x in lg)} closed={len(tr)} open={len(op)} "
              f"win_net05={np.mean(net>0):.4f} wins_net={int(np.sum(net>0))}/{len(net)} win_gross={np.mean(gross>0):.4f} "
              f"net_mean={net.mean():.4f} net_med={np.median(net):.4f}")
    # ratios 2026 vs 2021-25 pooled / vs yearly median
    dens={y:100*len(rows[y][0])/tdays[y] for y in years}
    pool_dens=100*sum(len(rows[y][0]) for y in range(2021,2026))/sum(tdays[y] for y in range(2021,2026))
    print(f"RATIO1058 density2026_per100={dens[2026]:.2f} density2021-25pooled_per100={pool_dens:.2f} ratio={dens[2026]/pool_dens:.4f} "
          f"density2021-25_yearly_med={np.median([dens[y] for y in range(2021,2026)]):.2f} yearly_min={min(dens[y] for y in range(2021,2026)):.2f} "
          f"yearly_max={max(dens[y] for y in range(2021,2026)):.2f} rank2026_among6={1+sum(dens[y]>dens[2026] for y in range(2021,2026))}/6")
    # monthly 2026 + 2021-25 same-month pooled counts (descriptive seasonality check, no claim)
    for m in range(1,13):
        c26=sum(1 for x in log if p.days[x['trig']][:7]==f"2026-{m:02d}")
        cpool=sum(1 for x in log if int(p.days[x['trig']][:4])<=2025 and int(p.days[x['trig']][5:7])==m)
        td26=sum(1 for d in dates if d[:7]==f"2026-{m:02d}")
        print(f"MONTH1058 2026-{m:02d} trading_days={td26} triggers2026={c26} triggers2021-25_same_month_total={cpool} per_year_mean2021-25={cpool/5:.2f}")
    # free-slot / cluster structure
    for label,ys in (("2021-25",list(range(2021,2026))),("2026",[2026]),("all",years)):
        lg=[x for y in ys for x in rows[y][1]]
        from collections import Counter
        fc=Counter(x['free'] for x in lg); pc=Counter(len(x['picks']) for x in lg)
        consec=sum(1 for i in range(1,len(log)) if log[i]['trig']-log[i-1]['trig']==1
                   and int(p.days[log[i]['trig']][:4]) in ys)
        print(f"SLOT1058 {label} triggers={len(lg)} free0={fc.get(0,0)} free1={fc.get(1,0)} free2={fc.get(2,0)} free3={fc.get(3,0)} "
              f"picks0={pc.get(0,0)} picks1={pc.get(1,0)} picks2={pc.get(2,0)} picks3={pc.get(3,0)} "
              f"picks_per_trigger={np.mean([len(x['picks']) for x in lg]):.4f} consecutive_next_day_triggers={consec}")
    # intervals
    trig_all=[x['trig'] for x in log]
    gaps=[(trig_all[i]-trig_all[i-1], trig_all[i-1], trig_all[i]) for i in range(1,len(trig_all))]
    def gap_line(label,gs):
        v=np.array([g[0] for g in gs],float)
        bins=[("1",v==1),("2-5",(v>=2)&(v<=5)),("6-10",(v>=6)&(v<=10)),("11-20",(v>=11)&(v<=20)),
              ("21-40",(v>=21)&(v<=40)),("41-80",(v>=41)&(v<=80)),(">80",v>80)]
        print(f"GAP1058 {label} {q(v)} hist="+" ".join(f"{k}:{int(m.sum())}" for k,m in bins)+
              (f" share_le10={np.mean(v<=10):.4f} share_gt40={np.mean(v>40):.4f}" if len(v) else ""))
    gap_line("all_2021-26",gaps)
    gap_line("later_trigger_2021-25",[g for g in gaps if int(p.days[g[2]][:4])<=2025])
    gap_line("later_trigger_2026_incl_crossyear",[g for g in gaps if int(p.days[g[2]][:4])==2026])
    gap_line("within2026_both_ends",[g for g in gaps if int(p.days[g[1]][:4])==2026])
    for y in years:
        gap_line(f"later_trigger_{y}",[g for g in gaps if int(p.days[g[2]][:4])==y])
    # calendar-day gaps 2026 vs pooled (secondary)
    def cal_gaps(gs):
        return [(pd.Timestamp(p.days[g[2]])-pd.Timestamp(p.days[g[1]])).days for g in gs]
    print(f"CALGAP1058 later2021-25 {q(cal_gaps([g for g in gaps if int(p.days[g[2]][:4])<=2025]))} "
          f"later2026 {q(cal_gaps([g for g in gaps if int(p.days[g[2]][:4])==2026]))}")
    longest=sorted(gaps,reverse=True)[:5]
    print("LONGEST1058 "+" ".join(f"{p.days[g[1]]}->{p.days[g[2]]}:{g[0]}td" for g in longest)+
          f" tail_censored last_trigger={p.days[trig_all[-1]]} to_window_end={p.days[b]} gap_td={b-trig_all[-1]} (not in dist) "
          f"head first_trigger={p.days[trig_all[0]]} from_window_start={p.days[a]} gap_td={trig_all[0]-a} (not in dist)")
    # 2026 trigger list with picks and closed outcomes
    tr_by_entry={}
    for en,x,i,r,capb in tr_e: tr_by_entry.setdefault(en,[]).append((x,i,r))
    for x in log:
        if int(p.days[x['trig']][:4])!=2026: continue
        outs=tr_by_entry.get(x['entry'],[])
        print(f"TRIG2026_1058 trig={p.days[x['trig']]} nDN={x['nDN']} entry={p.days[x['entry']]} free={x['free']} picks={len(x['picks'])} "
              f"syms={','.join(p.syms[i] for i in x['picks']) if x['picks'] else '-'} "
              f"closed_nets05={','.join(f'{r-0.005:.4f}' for _,_,r in outs) if outs else '-'}")
    # exposure slot-days by entry year (closed: exit-entry; open capped at b)
    for label,ys in (("2021-25",list(range(2021,2026))),("2026",[2026])):
        sd=sum(x-en for y in ys for en,x,*_ in rows[y][2])+sum(b-en for y in ys for en,ex,i in rows[y][3])
        td=sum(tdays[y] for y in ys)
        print(f"EXPO1058 {label} slot_days_capped={sd} slotday_exposure={sd/(3*td):.4f} trading_days={td}")
    print(f"TOTAL1058 wall_sec={time.time()-t_start:.1f}")
    print("TRIALS1058 trials=1; descriptive trigger-density/interval only, 0 new parameters, 0 search, cause unverified; "
          "panic/cold/W4/combo inherited 981/945/949/955, panel 942 ext; hist ~15000 param sets selection bias unchanged")
    print("NOTE1058 2026 is NOT a full year (to 2026-12-11, late-Dec triggers missing, density per100td only partly corrects if triggers cluster); "
          "2021 from 2021-01-04; 2026-12-09..11 isST placeholder False unverified so nDN those days unverified (printed 12/7/12, far below 50 as printed); "
          "win/mean by entry year, small n per year, overlapping 10d holds and same-entry-day picks not independent; open 2026 trades excluded from win; "
          "trigger threshold 50/3slots/hold10 selected knowing 2021-2026 (pseudo-OOS); density difference cause unverified - no macro/sector claim made; "
          "dividend adjustment unverified; slippage beyond fixed cost unverified; delisted final-crash completeness unverified. Paper only, no orders.")
    print("DONE1058")

if __name__=="__main__":
    main()
