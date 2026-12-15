#!/usr/bin/env python3
"""4809: -8%/-12%/no stop-loss overlay on monthly equal-weight main-board basket.
Entry: last trading day of prior month, close (continuous holding, no gap). Eligible: isST==0 (known), close>=3,
volume>0, not one-word limit-up. Exit: month-end close, or if close/entry-1 <=
threshold on a day after entry (T+1), sell next trading day open; one-word
limit-down / missing open defers to next tradable open within the month
(unresolved at month-end marked at last close and counted).
Cost = round-trip total, net factor (1-cost). No parameter tuning.
"""
import numpy as np, pandas as pd, os
DATA=os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
COSTS=[0.0025,0.005,0.01]; RULES=[("stop8",0.08),("stop12",0.12),("none",None)]

df=pd.read_csv(DATA,usecols=["date","code","open","high","low","close","prev_close","isST","volume"],
               dtype={"code":str})
df["code"]=df["code"].str.zfill(6); df["date"]=pd.to_datetime(df["date"])
print(f"rows={len(df)} dates={df.date.min().date()}..{df.date.max().date()} codes={df.code.nunique()}")
print(f"isST_missing={df.isST.isna().sum()} close_missing={df.close.isna().sum()}")

def piv(col): return df.pivot(index="date",columns="code",values=col).sort_index()
C,O,H,L,PC,ST,V=[piv(c) for c in ["close","open","high","low","prev_close","isST","volume"]]
dates=C.index; codes=C.columns
one_up=(O==H)&(H==L)&(L==C)&(C>=PC*1.095)
one_dn=(O==H)&(H==L)&(L==C)&(C<=PC*0.905)
months=sorted(set((d.year,d.month) for d in dates))
# complete months only: exclude first partial (2023-12, data starts 12-12) and last (2026-12, data ends 12-11)
months=[m for m in months if (2024,1)<=m<=(2026,11)]
print(f"months={len(months)} {months[0]}..{months[-1]} (excl partial 2023-12,2026-12)")

# per rule/cost: monthly net returns, daily NAV (0.5% for DD/weekly; all costs for DD), trade returns 0.5%
res={r:{"monthly":{c:[] for c in COSTS},"daily":{c:[] for c in COSTS},"daily_dates":[],
        "trades":[],"stopped":0,"deferred":0,"unresolved":0,"positions":0} for r,_ in RULES}
funnel=[]; nostop_month_stock=[]  # for random control
half={r:{0:[],1:[]} for r,_ in RULES}  # monthly gross basket by code last digit parity, 0.5% later
for (y,m) in months:
    md=[d for d in dates if d.year==y and d.month==m]
    e=dates[dates<md[0]][-1]; last=md[-1]; md=[e]+md
    elig=(ST.loc[e]==0)&(C.loc[e]>=3)&(V.loc[e]>0)&(~one_up.loc[e].fillna(False))&C.loc[e].notna()
    sel=codes[elig.values]
    funnel.append((f"{y}-{m:02d}",int((ST.loc[e]==0).sum()),len(sel)))
    cm=C.loc[md,sel].values; om=O.loc[md,sel].values; dn=one_dn.loc[md,sel].values
    entry=cm[0].copy(); D,N=cm.shape
    # month-end exit: last available close
    last_close=np.array([cm[~np.isnan(cm[:,j]),j][-1] for j in range(N)])
    ratio=cm/entry
    print(f"month {y}-{m:02d} entry={e.date()} eligible={N} missing_monthend_close={int(np.isnan(cm[-1]).sum())}")
    for rname,thr in RULES:
        exit_px=last_close.copy(); exit_day=np.full(N,D-1)
        if thr is not None:
            trig=(ratio[1:-1]<=(1-thr))  # trigger days 1..D-2 (sell next day within month)
            has=trig.any(axis=0); first=np.argmax(trig,axis=0)+1
            for j in np.where(has)[0]:
                res[rname]["stopped"]+=1
                sd=first[j]+1; sold=False
                while sd<D:
                    if not np.isnan(om[sd,j]) and not dn[sd,j]:
                        exit_px[j]=om[sd,j]; exit_day[j]=sd; sold=True
                        if sd>first[j]+1: res[rname]["deferred"]+=1
                        break
                    sd+=1
                if not sold:
                    res[rname]["unresolved"]+=1  # marked at last close
                    if D-1>first[j]+1: res[rname]["deferred"]+=1
        gross=exit_px/entry
        res[rname]["positions"]+=N
        res[rname]["trades"].extend((gross*0.995-1).tolist())
        if rname=="none": nostop_month_stock.append(gross.copy())
        parity=np.array([int(c[-1])%2 for c in sel])
        for p in (0,1): half[rname][p].append(gross[parity==p].mean()*0.995-1)
        # daily NAV factors (gross marks; exited=cash at exit ratio)
        nav=np.where(np.isnan(ratio),np.nan,ratio)
        # forward-fill marks for suspensions
        nav=pd.DataFrame(nav).ffill().values
        for j in range(N):
            if exit_day[j]<D-1 or (thr is not None and exit_day[j]==D-1 and exit_px[j]!=last_close[j]):
                nav[exit_day[j]:,j]=gross[j]
        daily_gross=np.nanmean(nav,axis=1)
        for c in COSTS:
            res[rname]["monthly"][c].append(gross.mean()*(1-c)-1)
            res[rname]["daily"][c].extend((daily_gross[1:]*(1-c)).tolist())
        res[rname]["daily_dates"].extend(md[1:])

def term(rs): return float(np.prod(1+np.array(rs)))
def mdd(nav):
    nav=np.array(nav); peak=np.maximum.accumulate(nav); return float((nav/peak-1).min())
def tstat(rs):
    rs=np.array(rs); return float(rs.mean()/(rs.std(ddof=1)/np.sqrt(len(rs)))) if len(rs)>1 and rs.std(ddof=1)>0 else float('nan')
def chained_daily(rname,cost):
    # daily factors are within-month (start=1-cost); chain by month terminal
    out=[]; cap=1.0; idx=0
    # reconstruct month lengths from daily_dates
    dd=res[rname]["daily_dates"]; fac=res[rname]["daily"][cost]
    i=0
    for (y,m) in months:
        k=sum(1 for d in dd if d.year==y and d.month==m)
        seg=np.array(fac[i:i+k]); out.extend((cap*seg/(1-cost)).tolist())  # entry-day mark = cap
        cap*= (1+res[rname]["monthly"][cost][months.index((y,m))]); i+=k
    return np.array(out),pd.DatetimeIndex(dd)

print("\nfunnel(month, isST0_count, eligible):")
for f in funnel: print(f)
print(f"eligible/month mean={np.mean([f[2] for f in funnel]):.1f} min={min(f[2] for f in funnel)} max={max(f[2] for f in funnel)}")

segA=[i for i,m in enumerate(months) if m<=(2025,6)]; segB=[i for i,m in enumerate(months) if m>(2025,6)]
years={y:[i for i,m in enumerate(months) if m[0]==y] for y in (2024,2025,2026)}
summary={}
for rname,_ in RULES:
    R=res[rname]; tr=np.array(R["trades"])
    nav5,dd=chained_daily(rname,0.005)
    wk=pd.Series(nav5,index=dd).resample("W-FRI").last().dropna()
    wk_ret=wk.pct_change().dropna().values
    s={"positions":R["positions"],"stopped":R["stopped"],"deferred":R["deferred"],"unresolved":R["unresolved"],
       "trade_med":float(np.median(tr)),"trade_p10":float(np.percentile(tr,10)),"trade_p90":float(np.percentile(tr,90)),
       "monthly_t":tstat(R["monthly"][0.005]),"weekly_t":tstat(wk_ret),"n_weeks":len(wk_ret),
       "term":{c:term(R["monthly"][c]) for c in COSTS},
       "mdd":{c:mdd(chained_daily(rname,c)[0]) for c in COSTS},
       "segA":term([R["monthly"][0.005][i] for i in segA]),"segB":term([R["monthly"][0.005][i] for i in segB]),
       "year":{y:term([R["monthly"][0.005][i] for i in idx]) for y,idx in years.items()},
       "half0":term(half[rname][0]),"half1":term(half[rname][1]),
       "month_med":float(np.median(R["monthly"][0.005])),
       "month_p10":float(np.percentile(R["monthly"][0.005],10)),
       "month_p90":float(np.percentile(R["monthly"][0.005],90))}
    summary[rname]=s
    print(f"\n[{rname}] positions={s['positions']} stopped={s['stopped']} ({s['stopped']/s['positions']:.2%}) "
          f"deferred_sell={s['deferred']} unresolved_monthend={s['unresolved']}")
    for c in COSTS: print(f" cost={c:.2%} terminal={s['term'][c]:.4f} maxDD={s['mdd'][c]:.4f}")
    print(f" trade_net0.5% median={s['trade_med']:.4f} p10={s['trade_p10']:.4f} p90={s['trade_p90']:.4f}")
    print(f" monthly_net0.5% median={s['month_med']:.4f} p10={s['month_p10']:.4f} p90={s['month_p90']:.4f} t_month={s['monthly_t']:.3f} t_week={s['weekly_t']:.3f} n_weeks={s['n_weeks']}")
    print(f" segA(2024-01..2025-06)={s['segA']:.4f} segB(2025-07..2026-11)={s['segB']:.4f}")
    print(" yearly0.5% "+" ".join(f"{y}={s['year'][y]:.4f}" for y in years)+" (2026=Jan-Nov)")
    print(f" split-half terminal0.5% even={s['half0']:.4f} odd={s['half1']:.4f}")

for rname in ("stop8","stop12"):
    diff=np.array(res[rname]["monthly"][0.005])-np.array(res["none"]["monthly"][0.005])
    print(f"\npaired monthly diff {rname}-none: mean={diff.mean():.5f} t={tstat(diff):.3f} months_better={(diff>0).sum()}/{len(diff)}")
    summary[rname]["diff_mean"]=float(diff.mean()); summary[rname]["diff_t"]=tstat(diff); summary[rname]["diff_better"]=int((diff>0).sum())

# random control: 100-stock subsets monthly, no stop, 0.5%, 500 seeds
rng=np.random.default_rng(4809); rt=[]
for _ in range(500):
    rt.append(np.prod([rng.choice(g,size=100,replace=False).mean()*0.995 for g in nostop_month_stock]))
rt=np.array(rt)
print(f"\nrandom100 control (no stop,0.5%,500 seeds) terminal median={np.median(rt):.4f} p10={np.percentile(rt,10):.4f} p90={np.percentile(rt,90):.4f}")
print("formal_pass=0 (risk overlay comparison, thresholds fixed by task, no tuning; not a picker candidate)")
