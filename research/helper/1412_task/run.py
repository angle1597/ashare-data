#!/usr/bin/env python3
"""1412 daily 09:32 signal record + ex-post reconciliation, paper only.
Real local record: ~/workspace/goals/goal-4/hidden_files/daily-pick-log.md
(read and counted here; entries 2026-12-11 forced pick + 2026-12-12
non-trading day). No fill/exit record exists in that file -> fill unverified,
panel open/close shown only as hypothetical reconstruction, never as fill.
Historical reconstruction (explicitly NOT live records): W4 signal days
(helper981 frozen: prior-day LU, none at en-2, rp60<=0.5, open in
[0.96,0.97]x prev close = knowable at 09:32 auction/open, sell next close)
full ledger 255 events with ex-post next-close/5d/10d from entry open;
panic trigger days (LD>=50 prior day, entry t+1 close hold10, deterministic
picks) summary + last trades. Cold leg excluded: entry at close, not a
09:32 signal. Panel helper942 ext 2021-01-04..2026-12-11
(12-09..11 isST placeholder unverified). 0 new params, offline."""
import os, sys, math, warnings, re
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.expanduser("~/workspace/helper981"))
import numpy as np, pandas as pd
from run import Panel, mdd, stats, weekly_log, w4_events, run_w4, run_panic
p = Panel(os.path.expanduser("~/workspace/helper942/cache_full5_v3_ext.npz"),
          os.path.expanduser("~/workspace/helper942/bs_aligned_v3_ext.npz"))
a,b = p.di["2021-01-04"], p.di["2026-12-11"]
dates=p.days[a:b+1]; ret_yrs=np.array([int(x[:4]) for x in dates[1:]])
by=w4_events(p,a,b)
ew=np.concatenate([[1.0],np.cumprod(1+p.mret[a+1:b+1])]); ew_w=weekly_log(ew,dates); ewr=ew[1:]/ew[:-1]-1
print(f"ITEM1412 WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1}")
print(f"EW term_gross={ew[-1]:.4f} mdd={mdd(ew):.4f} seg21-23={np.prod(1+ewr[ret_yrs<=2023]):.4f} "
      f"seg24-26={np.prod(1+ewr[ret_yrs>=2024]):.4f} "
      + " ".join(f"yr{y}={np.prod(1+ewr[ret_yrs==y]):.4f}" for y in range(2021,2027)))
def tstat(v):
    v=np.asarray(v,float); v=v[np.isfinite(v)]
    return float(v.mean()/(v.std(ddof=1)/math.sqrt(len(v)))) if len(v)>1 and v.std(ddof=1)>0 else float('nan')

# ---- real record audit ----
log_path=os.path.expanduser("~/workspace/goals/goal-4/hidden_files/daily-pick-log.md")
txt=open(log_path,encoding="utf-8").read()
heads=re.findall(r"^## (.+)$",txt,flags=re.M)
print(f"REAL1412 file={log_path} entries={len(heads)} headings={heads} "
      f"has_fill_record={bool(re.search(r'成交价|实际买入|已买入.*元',txt))} "
      f"has_exit_record={bool(re.search(r'已卖出|实际卖出|离场价',txt))}")
i=[j for j,s in enumerate(p.syms) if s[-6:]=='002197'][0]
for d in ("2026-11-24","2026-12-08","2026-12-09","2026-12-10","2026-12-11"):
    t=p.di[d]
    print(f"REAL1412 panel {d} sym={p.syms[i]} open={p.O[t,i]:.2f} high={p.H[t,i]:.2f} low={p.L[t,i]:.2f} "
          f"close={p.C[t,i]:.2f} isST={bool(p.ISST[t,i])}")
t=p.di["2026-12-11"]; op,cl=float(p.O[t,i]),float(p.C[t,i])
sh=int(10000//(op*100))*100
print(f"REAL1412 2026-12-11 forced sz002197 ref_close_2026-12-08=11.36 band=10.31-12.44 log_shares=800 log_amount=9088 "
      f"panel_open={op:.2f} in_band={10.31<=op<=12.44} hypothetical_open_fill_shares={sh} amount={sh*op:.2f} "
      f"panel_close={cl:.2f} open_to_close_gross={cl/op-1:.4f} net05={cl/op-1-0.005:.4f} "
      f"fill=UNVERIFIED exit=UNVERIFIED expost_1d_5d_10d=NOT_YET_AVAILABLE_panel_ends_2026-12-11")
print("REAL1412 2026-12-12 non-trading day, no signal (per log); no other real 09:32 entries in file")

# ---- reconstructed W4 ledger (not live records) ----
rows=[]
for en in sorted(by):
    for (ii,op_ratio,x) in by[en]:
        o=float(p.O[en,ii])
        def fwd(k):
            return float(p.Cf[en+k,ii]/o-1) if en+k<=b else float('nan')
        rows.append(dict(en=en,i=ii,x=x,op_ratio=float(op_ratio),open=o,
                         gross=float(p.Cf[x,ii]/o-1),r5=fwd(5),r10=fwd(10)))
net=np.array([r['gross']-0.005 for r in rows])
wk=pd.DataFrame([(p.days[r['en']],r['gross']-0.005) for r in rows],columns=["d","x"])
wk["week"]=pd.to_datetime(wk.d).dt.strftime("%G-W%V")
print(f"RECON1412 w4_ledger events={len(rows)} signal_days={len(by)} {p.days[rows[0]['en']]}..{p.days[rows[-1]['en']]} "
      f"net05_mean={net.mean():.4f} net05_median={np.median(net):.4f} winrate={(net>0).mean():.4f} "
      f"weekly_n={wk.week.nunique()} weekly_t={tstat(wk.groupby('week').x.mean().values):.2f} "
      f"r5_net05_mean={np.nanmean([r['r5']-0.005 for r in rows]):.4f} r5_n={sum(np.isfinite(r['r5']) for r in rows)} "
      f"r10_net05_mean={np.nanmean([r['r10']-0.005 for r in rows]):.4f} r10_n={sum(np.isfinite(r['r10']) for r in rows)}")
for y in range(2021,2027):
    rr=[r for r in rows if int(p.days[r['en']][:4])==y]; nn=np.array([r['gross']-0.005 for r in rr])
    print(f"RECON1412 w4_year {y} n={len(rr)} net05_mean={nn.mean():.4f} net05_median={np.median(nn):.4f} winrate={(nn>0).mean():.4f}")
for seg,lo,hi in (("21-23",2021,2023),("24-26",2024,2026)):
    nn=np.array([r['gross']-0.005 for r in rows if lo<=int(p.days[r['en']][:4])<=hi])
    print(f"RECON1412 w4_seg {seg} n={len(nn)} net05_mean={nn.mean():.4f} winrate={(nn>0).mean():.4f}")
for r in rows:
    print(f"LEDGER1412 signal_date={p.days[r['en']]} time=09:32_recon type=W4 sym={p.syms[r['i']]} "
          f"open={r['open']:.2f} open_ratio={r['op_ratio']:.4f} exit_date={p.days[r['x']]} "
          f"gross_nextclose={r['gross']:.4f} net05={r['gross']-0.005:.4f} "
          f"r5_net05={r['r5']-0.005:.4f} r10_net05={r['r10']-0.005:.4f} source=RECONSTRUCTION_NOT_LIVE")

# ---- basket stats W4 + panic (P2) ----
for leg in ("w4","panic"):
    for cost in (0.0025,0.005,0.01):
        seeds=range(30) if leg=="w4" else [0]; eqs=[]; trs=[]
        for sd in seeds:
            if leg=="w4": eq,tr=run_w4(p,a,b,cost,sd,by)
            else: eq,tr,_=run_panic(p,a,b,cost,sd)
            eqs.append(eq); trs.append(tr)
        eqs=np.array(eqs); rets=eqs[:,1:]/eqs[:,:-1]-1
        tm,t10,t90=stats(eqs[:,-1]); dm,_,_=stats([mdd(e) for e in eqs])
        ts=[];te=[]
        for k in range(len(eqs)):
            lw=weekly_log(eqs[k],dates); ts.append(tstat(lw.values))
            df=pd.concat([lw,ew_w],axis=1,join='inner').dropna(); te.append(tstat((df.iloc[:,0]-df.iloc[:,1]).values))
        print(f"LEG1412 {leg} cost={cost:.3%} nseeds={len(eqs)} ntr_med={np.median([len(t) for t in trs]):.0f} "
              f"term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} "
              f"seg21-23={np.median([np.prod(1+rets[k,ret_yrs<=2023]) for k in range(len(eqs))]):.4f} "
              f"seg24-26={np.median([np.prod(1+rets[k,ret_yrs>=2024]) for k in range(len(eqs))]):.4f} "
              + " ".join(f"yr{y}={np.median([np.prod(1+rets[k,ret_yrs==y]) for k in range(len(eqs))]):.4f}" for y in range(2021,2027))
              + f" weekly_t_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f}")
        if leg=="panic" and cost==0.005: panic_tr=trs[0]
trig=[t for t in range(a,b) if p.nDN[t]>=50]
print(f"RECON1412 panic trigger_days={len(trig)} {p.days[trig[0]]}..{p.days[trig[-1]]} deterministic_trades={len(panic_tr)} "
      f"trade_gross_mean={np.mean([t[3] for t in panic_tr]):.4f} net05_mean={np.mean([t[3]-0.005 for t in panic_tr]):.4f} "
      f"winrate_net05={np.mean([t[3]-0.005>0 for t in panic_tr]):.4f}")
for tr in panic_tr[-15:]:
    print(f"LEDGER1412 type=PANIC_recon entry={p.days[tr[0]]} exit={p.days[tr[1]]} sym={p.syms[tr[2]]} "
          f"gross={tr[3]:.4f} net05={tr[3]-0.005:.4f} source=RECONSTRUCTION_NOT_LIVE")
print("TRIALS1412 0 new parameters selected; frozen W4/panic definitions")
print("NOTE1412 real 09:32 record count is from daily-pick-log.md only; other channels (email/chat) not audited here = unverified; "
      "reconstructed ledger is backtest signal history, NOT live/paper fills; 2026-12-09..11 isST placeholder unverified; "
      "fill/slippage/auction-band execution unverified. Paper only, no orders.")
print("DONE1412")
