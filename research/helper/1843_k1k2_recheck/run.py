#!/usr/bin/env python3
"""1843 K1/K2 exam recheck (latest data): rerun original K1/K2 scripts' definitions verbatim.

Originals: ~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/K1K2/
  k1_run.py / k2_run.py (also research/helper/K1_10d50_hit_rate, K2_benchmark).
This file merges both definitions unchanged, only adds 0.25% cost tier
(originals had 0.5/0.7/1.0%) for the P2 table. No new params, no search.
Paper only.
K1: Friday close t -> t+10 close, event Cf[t+10]/Cf[t]-1>=50%; buyable finite
 C[t],C[t+10], C[t]>=3, ~isST[t], R[t]<0.095; MAIN panel t>=250 & t+20<T.
K2: 2021-01-04..2026-11-30 daily equal-weight; FILT=main&valid&~isST[t]&Cf[t]>=3
 (NOTE Cf[t]>=3 is same-day filter = selection bias, see report; PIT variant
  reported 1.3380 in item 434/472, not recomputed here); ALL=main&valid only.
 Cost: monthly (1-rate*month_oneway_turnover) at month-end.
"""
import hashlib
import numpy as np, pandas as pd
from datetime import datetime, date

WORK='/home/hatch/workspace/18w-work'; DATA=WORK+'/data'
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1<<20),b''): h.update(b)
    return h.hexdigest()
assert sha(f'{DATA}/cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(f'{WORK}/bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
print('DATA SHA OK cache_full5_v2 d302e4b9 / bs_aligned_v2 9da1f181')
d=np.load(f'{DATA}/cache_full5_v2.npz',allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in 'OCHLV')
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
T,N=C.shape; print(f'v2 T={T} N={N} {days[0]}..{days[-1]}')
b=np.load(f'{WORK}/bs_aligned_v2.npz',allow_pickle=False); isST=b['isST']
assert b['days'].tolist()==days and b['syms'].tolist()==syms
main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms]); assert main.all()
Cf=C.copy()
for t in range(1,T):
    m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0

# ---------- K1 ----------
fri=[t for t,x in enumerate(days) if datetime.strptime(x,'%Y-%m-%d').weekday()==4]
def panel(t_min,horizon):
    entries=[t for t in fri if t>=t_min and t+horizon<T]; ent=np.array(entries); ex=ent+10
    ret10=Cf[ex,:]/Cf[ent,:]-1; ret10[~np.isfinite(ret10)]=np.nan
    buy=np.zeros((len(entries),N),bool)
    for w,(f,g) in enumerate(zip(entries,ex)):
        buy[w]=np.isfinite(C[f])&np.isfinite(C[g])&(C[f]>=3)&(~isST[f])&(R[f]<0.095)
    hit=buy&(ret10>=0.5); hit[~np.isfinite(ret10)]=False
    share=hit.sum(1)/np.maximum(buy.sum(1),1)
    yrs=np.array([int(days[t][:4]) for t in entries])
    return entries,buy,hit,ret10,share,yrs
for name,tm,hz in [('D1 old-panel t>=60,t+10',60,10),('D4 MAIN t>=250,t+20',250,20)]:
    e,buy,hit,ret10,share,yrs=panel(tm,hz); n,nh=int(buy.sum()),int(hit.sum())
    print(f"K1 {name}: W={len(e)} entries {days[e[0]]}..{days[e[-1]]} n={n} hit={nh} pooled={nh/n*100:.4f}% "
          f"weekly_mean={share.mean()*100:.4f}% weekly_median={np.median(share)*100:.4f}% weekly_t_vs_0={share.mean()/(share.std(ddof=1)/np.sqrt(len(share))):.2f} "
          f"weeks_ge1={int((hit.sum(1)>0).sum())}/{len(e)} unique={int((hit.sum(0)>0).sum())}")
    for lab,msk in [('2021-23',yrs<=2023),('2024-26',yrs>=2024)]:
        print(f"  seg {lab} n={int(buy[msk].sum())} hit={int(hit[msk].sum())} {hit[msk].sum()/buy[msk].sum()*100:.4f}%")
    print("  by_year "+" ".join(f"{y}:n={int(buy[yrs==y].sum())},hit={int(hit[yrs==y].sum())},{hit[yrs==y].sum()/buy[yrs==y].sum()*100:.4f}%" for y in sorted(set(yrs.tolist()))))
    for cost in (0.0025,0.005,0.01):
        h=buy&(ret10>=0.5+cost); h[~np.isfinite(ret10)]=False
        print(f"  hit_after_cost {cost:.4f}: hit={int(h.sum())} {h.sum()/n*100:.4f}%")
    if tm==250:
        assert (n,nh)==(687993,1519), (n,nh)
        # rolling OOS: no params to fit; report post-2023 yearly as OOS years
        print("  rolling_oos(no-param) 2024/2025/2026 hit% = "+" ".join(f"{hit[yrs==y].sum()/buy[yrs==y].sum()*100:.4f}%" for y in (2024,2025,2026)))
        o_next=O[np.array(e)+1,:]; sel=buy&np.isfinite(o_next)&(o_next>0)
        ro=np.where(sel,Cf[np.array(e)+10,:]/np.where(o_next>0,o_next,np.nan)-1,np.nan)
        ho=sel&(ro>=0.5); ho[~np.isfinite(ro)]=False
        print(f"  T+1-open sensitivity n={int(sel.sum())} hit={int(ho.sum())} {ho.sum()/sel.sum()*100:.4f}%")
        main_share=share
summ=pd.read_csv(f'{WORK}/10d_50pct_summary.csv')
on,oh=int(summ['n_buy'].sum()),int(summ['n_ge50'].sum())
print(f"K1 OLD15 saved-csv n={on} hit={oh} pooled={oh/on*100:.4f}% weekly_mean={summ['share_ge50'].mean()*100:.4f}% (0.217% headline)")
so=summ['share_ge50'].values.astype(float)
tw=(main_share.mean()-so.mean())/np.sqrt(main_share.var(ddof=1)/len(main_share)+so.var(ddof=1)/len(so))
print(f"K1 WELCH weekly-share MAIN vs OLD15 diff={(main_share.mean()-so.mean())*100:+.4f}pp t={tw:.2f}")
print("K1 anchor PASS 1519/687993=0.2208% vs known ~0.22%")

# ---------- K2 ----------
didx={x:i for i,x in enumerate(days)}; s,e=didx['2021-01-04'],didx['2026-11-30']
years=(date(2026,11,30)-date(2021,1,4)).days/365.25
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R); valid=np.isfinite(C)&~bad
yrs_all=np.array([int(x[:4]) for x in days])
def maxdd(eq): return float((eq/np.maximum(np.maximum.accumulate(eq),1e-12)-1).min())
def run_variant(name,sel_full):
    sel=sel_full[s:e+1]
    daily=np.array([np.mean(Rc[t,sel[t-s]]) if sel[t-s].any() else 0.0 for t in range(s,e+1)])
    eq=np.cumprod(1+daily); term=float(eq[-1])
    seg={lab:float(np.prod(1+daily[msk])) for lab,msk in [('2021-23',yrs_all[s:e+1]<=2023),('2024-26',yrs_all[s:e+1]>=2024)]}
    by={y:float(np.prod(1+daily[yrs_all[s:e+1]==y])) for y in range(2021,2027)}
    fri_i=[i for i in range(len(daily)) if datetime.strptime(days[s+i],'%Y-%m-%d').weekday()==4]
    wk=eq[fri_i][1:]/eq[fri_i][:-1]-1
    print(f"K2 {name}: stock_days={int(sel.sum())} n_elig_mean={sel.sum(1).mean():.0f} terminal_gross={term:.4f} ann={term**(1/years)-1:+.4%} maxDD={maxdd(eq):.4f} weekly_t={wk.mean()/(wk.std(ddof=1)/np.sqrt(len(wk))):.2f} n_weeks={len(wk)}")
    print(f"  seg 2021-23={seg['2021-23']:.4f} 2024-26={seg['2024-26']:.4f} by_year "+" ".join(f"{y}:{v:.4f}" for y,v in by.items()))
    # turnover + costs incl 0.25%
    turn=np.zeros(len(daily))
    for i in range(len(daily)-1):
        nt=sel[i].sum()
        if nt==0: continue
        wa=np.zeros(N); wa[sel[i]]=(1/nt)*(1+Rc[s+i,sel[i]])/(1+daily[i])
        tg=np.zeros(N); tg[sel[i+1]]=1/max(sel[i+1].sum(),1)
        turn[i]=0.5*np.abs(wa-tg).sum()
    months={}
    for i in range(len(daily)-1): months[days[s+i][:7]]=months.get(days[s+i][:7],0)+float(turn[i])
    print(f"  turnover total_oneway={turn.sum():.4f} months={len(months)} mean_monthly={np.mean(list(months.values())):.4f}")
    costs={}
    for rate in (0.0025,0.005,0.01):
        eqc=eq.copy()
        for i in range(len(daily)-1):
            if days[s+i+1][:7]!=days[s+i][:7]: eqc[i:]*=(1-rate*months[days[s+i][:7]])
        costs[rate]=float(eqc[-1]); print(f"  cost {rate:.4f}: terminal={eqc[-1]:.4f} maxDD={maxdd(eqc):.4f}")
    print(f"  rolling_oos(no-param) yearly 2024/2025/2026 = {by[2024]:.4f}/{by[2025]:.4f}/{by[2026]:.4f}")
    return daily,term,costs
base=main[None,:]&valid
d_filt,term_filt,cost_filt=run_variant('FILT nonST&Cf>=3 MAIN',base&~isST&(Cf>=3))
d_all,term_all,cost_all=run_variant('ALL main&valid only (1.44x source def)',base)
diff=d_filt-d_all
print(f"K2 PAIRED FILT-ALL daily mean={diff.mean()*100:+.4f}%/day t={diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))):.2f} terminal_ratio={term_filt/term_all:.4f}")
assert abs(term_filt-1.5202)<5e-5 and abs(cost_filt[0.005]-1.4140)<5e-5, (term_filt,cost_filt)
print(f"K2 anchor PASS gross={term_filt:.4f} cost0.5%={cost_filt[0.005]:.4f} in known 1.41-1.44 (cost version); ALL gross={term_all:.4f}")
print("trials=1 rerun, 0 new params, 0 search; paper only")

# ---------- Latest extension to 2026-12-11 ----------
# v2 cache ends 2026-12-08; append 2026-12-09..11 closes/opens from
# data-3y csv.gz (sina_kline rows; isST blank there -> carry 2026-12-08
# isST forward, flagged unverified). Same definitions otherwise.
ext=pd.read_csv('/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz',
                usecols=['date','symbol','open','close','isST','source'])
ext=ext[ext['date']>'2026-12-08']
print(f"EXT rows={len(ext)} dates={sorted(ext['date'].unique())} sources={sorted(ext['source'].unique())} isST_na={int(ext['isST'].isna().sum())} (carry-forward 2026-12-08 isST, unverified)")
new_days=sorted(ext['date'].unique())
for dt in new_days:
    sub=ext[ext['date']==dt].set_index('symbol')
    crow=np.array([sub['close'].get(x,np.nan) for x in syms],float)
    orow=np.array([sub['open'].get(x,np.nan) for x in syms],float)
    print(f"EXT {dt} matched_close={int(np.isfinite(crow).sum())}/{N}")
    C=np.vstack([C,crow]); O=np.vstack([O,orow]); isST=np.vstack([isST,isST[-1:]]); days=days+[dt]
T,N=C.shape; print(f"EXT panel T={T} N={N} {days[0]}..{days[-1]}")
Cf=C.copy()
for t in range(1,T):
    m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
fri=[t for t,x in enumerate(days) if datetime.strptime(x,'%Y-%m-%d').weekday()==4]
for name,tm,hz in [('D4 MAIN t>=250,t+20 (orig panel rule)',250,20),('D4b t>=250,t+10 (event-complete only)',250,10)]:
    e_,buy,hit,ret10,share,yrs=panel(tm,hz); n,nh=int(buy.sum()),int(hit.sum())
    print(f"K1-LATEST {name}: W={len(e_)} entries {days[e_[0]]}..{days[e_[-1]]} n={n} hit={nh} pooled={nh/n*100:.4f}% weekly_mean={share.mean()*100:.4f}% weekly_t_vs_0={share.mean()/(share.std(ddof=1)/np.sqrt(len(share))):.2f}")
    for lab,msk in [('2021-23',yrs<=2023),('2024-26',yrs>=2024)]:
        print(f"  seg {lab} n={int(buy[msk].sum())} hit={int(hit[msk].sum())} {hit[msk].sum()/buy[msk].sum()*100:.4f}%")
    print("  by_year "+" ".join(f"{y}:n={int(buy[yrs==y].sum())},hit={int(hit[yrs==y].sum())},{hit[yrs==y].sum()/buy[yrs==y].sum()*100:.4f}%" for y in sorted(set(yrs.tolist()))))
    for cost in (0.0025,0.005,0.01):
        h=buy&(ret10>=0.5+cost); h[~np.isfinite(ret10)]=False
        print(f"  hit_after_cost {cost:.4f}: hit={int(h.sum())} {h.sum()/n*100:.4f}%")
didx={x:i for i,x in enumerate(days)}; s,e=didx['2021-01-04'],didx['2026-12-11']
years=(date(2026,12,11)-date(2021,1,4)).days/365.25
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R); valid=np.isfinite(C)&~bad
yrs_all=np.array([int(x[:4]) for x in days])
base=main[None,:]&valid
d_filt2,term_filt2,cost_filt2=run_variant('FILT nonST&Cf>=3 MAIN to 2026-12-11',base&~isST&(Cf>=3))
d_all2,term_all2,cost_all2=run_variant('ALL main&valid only to 2026-12-11',base)
print(f"DEVIATION K1 orig 0.2208% -> latest(t+20 rule) see K1-LATEST above; K2 orig gross=1.5202 cost0.5%=1.4140 -> latest gross={term_filt2:.4f} cost0.5%={cost_filt2[0.005]:.4f}")
print("DONE 1843")
