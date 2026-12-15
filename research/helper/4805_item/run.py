#!/usr/bin/env python3
"""4805 monthly seasonality, descriptive only. EW daily return, PIT non-ST."""
import numpy as np, pandas as pd, math
SRC="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
CUTOFF="2026-12-08"  # isST missing from 2026-12-09, fail-closed
df=pd.read_csv(SRC,usecols=["date","code","close","prev_close","isST"],dtype={"code":str})
print(f"raw_rows={len(df)} date_min={df.date.min()} date_max={df.date.max()} codes={df.code.nunique()}")
funnel=[("raw",len(df))]
df=df[df.date<=CUTOFF]; funnel.append((f"date<={CUTOFF} fail-closed isST gap",len(df)))
print(f"after_cutoff rows={len(df)} date_max={df.date.max()}")
print("isST value counts (after cutoff):"); print(df.isST.value_counts(dropna=False).to_string())
df=df[df.isST==0]; funnel.append(("PIT isST==0",len(df)))
df=df[(df.close>0)&(df.prev_close>0)]; funnel.append(("close>0 & prev_close>0",len(df)))
df["ret"]=df.close/df.prev_close-1
# sanity: clip? No clipping; report extremes. Limit-up/down ~10% mainboard, new listings may exceed.
print(f"ret describe: min={df.ret.min():.6f} p0.1%={df.ret.quantile(0.001):.6f} median={df.ret.median():.6f} p99.9%={df.ret.quantile(0.999):.6f} max={df.ret.max():.6f}")
print(f"ret abs>0.11 rows={(df.ret.abs()>0.11).sum()} ({(df.ret.abs()>0.11).mean()*100:.4f}%)  # e.g. new-listing/no-limit days, kept, noted")
for k,v in funnel: print(f"funnel {k}: {v}")

daily=df.groupby("date").agg(ew_ret=("ret","mean"),median_ret=("ret","median"),n=("ret","size"),win=("ret",lambda s:(s>0).mean())).reset_index()
daily["date"]=pd.to_datetime(daily.date)
daily=daily.sort_values("date")
print(f"\nDAILY EW: trading_days={len(daily)} {daily.date.min().date()}..{daily.date.max().date()} n_stocks/day mean={daily.n.mean():.1f} min={daily.n.min()} max={daily.n.max()}")
def stats(r,label):
    r=np.asarray(r,float); cum=np.prod(1+r)-1
    t=r.mean()/(r.std(ddof=1)/math.sqrt(len(r))) if len(r)>1 and r.std(ddof=1)>0 else float('nan')
    print(f"{label}: n={len(r)} cum={cum:.6f} ({cum*100:.2f}%) mean={r.mean():.6f} median={np.median(r):.6f} win={(r>0).mean():.4f} sd={r.std(ddof=1):.6f} t_daily={t:.3f}")
    return cum
stats(daily.ew_ret,"FULL EW daily (control)")
# weekly
daily["yw"]=daily.date.dt.strftime("%G-%V")
wk=daily.groupby("yw").agg(ret=("ew_ret",lambda s:np.prod(1+s)-1),days=("ew_ret","size"),start=("date","min")).reset_index()
stats(wk.ret,"FULL EW weekly-compounded")
for c in [0.0025,0.005,0.01]:
    # monthly-rebalance approx: one cost charge per calendar-month instance
    nm=daily.date.dt.to_period("M").nunique()
    cum=np.prod(1+daily.ew_ret)*(1-c)**nm-1
    print(f"FULL net monthly-rebalance-approx cost={c*100:.2f}% x {nm} months: cum={cum:.6f} ({cum*100:.2f}%)  # daily-EW implicit rebalancing cost NOT counted, understates friction")

daily["ym"]=daily.date.dt.to_period("M"); daily["month"]=daily.date.dt.month; daily["year"]=daily.date.dt.year
mon=daily.groupby("ym").agg(ret=("ew_ret",lambda s:np.prod(1+s)-1),days=("ew_ret","size"),
    daily_win=("ew_ret",lambda s:(s>0).mean()),mean_daily=("ew_ret","mean"),stock_win=("win","mean")).reset_index()
mon["month"]=mon.ym.dt.month
print("\n== MONTH INSTANCES (each calendar month, compounded daily EW) ==")
for _,r in mon.iterrows():
    print(f"{r.ym} days={int(r.days)} ret={r.ret:.6f} ({r.ret*100:.2f}%) daily_win={r.daily_win:.4f} mean_daily={r.mean_daily:.6f} avg_stock_win={r.stock_win:.4f} net0.5%={(1+r.ret)*0.995-1:.6f}")

print("\n== BY MONTH-OF-YEAR (n instances ~3, UNRELIABLE) ==")
print("month n_inst mean_ret median_ret inst_win pooled_days pooled_daily_mean pooled_daily_win weekly_n weekly_mean weekly_t net_mean_0.25% net_mean_0.5% net_mean_1%")
wk["month"]=wk.start.dt.month
for m in range(1,13):
    sub=mon[mon.month==m]; d=daily[daily.month==m]; w=wk[wk.month==m]
    wt=w.ret.mean()/(w.ret.std(ddof=1)/math.sqrt(len(w))) if len(w)>1 else float('nan')
    nets=[((1+sub.ret)*(1-c)-1).mean() for c in (0.0025,0.005,0.01)]
    print(f"{m:02d} n_inst={len(sub)} mean_ret={sub.ret.mean():.6f} median_ret={sub.ret.median():.6f} inst_win={(sub.ret>0).mean():.4f} "
          f"pooled_days={len(d)} pooled_daily_mean={d.ew_ret.mean():.6f} pooled_daily_win={(d.ew_ret>0).mean():.4f} "
          f"weekly_n={len(w)} weekly_mean={w.ret.mean():.6f} weekly_t={wt:.3f} net_mean={nets[0]:.6f}/{nets[1]:.6f}/{nets[2]:.6f} "
          f"instances={','.join(f'{x:.4f}' for x in sub.ret)}")

print("\n== SPRING FESTIVAL windows (known CNY dates: 2024-02-10, 2025-01-29, 2026-02-17; pre=last5 trading days before CNY, post=first5 after) ==")
for cny in ["2024-02-10","2025-01-29","2026-02-17"]:
    c=pd.Timestamp(cny); pre=daily[daily.date<c].tail(5); post=daily[daily.date>c].head(5)
    for lab,sub in [("pre5",pre),("post5",post)]:
        print(f"CNY {cny} {lab}: {sub.date.min().date()}..{sub.date.max().date()} days={len(sub)} cum={np.prod(1+sub.ew_ret)-1:.6f} mean_daily={sub.ew_ret.mean():.6f} daily_win={(sub.ew_ret>0).mean():.4f} daily={','.join(f'{x:.4f}' for x in sub.ew_ret)}")
for lab,sel in [("pre5 pooled",None),("post5 pooled",None)]:
    pass
pre_all=pd.concat([daily[daily.date<pd.Timestamp(c)].tail(5) for c in ["2024-02-10","2025-01-29","2026-02-17"]])
post_all=pd.concat([daily[daily.date>pd.Timestamp(c)].head(5) for c in ["2024-02-10","2025-01-29","2026-02-17"]])
stats(pre_all.ew_ret,"CNY pre5 pooled daily (3 events,15d)")
stats(post_all.ew_ret,"CNY post5 pooled daily (3 events,15d)")
print(f"CNY pre5 event cums mean={np.mean([np.prod(1+daily[daily.date<pd.Timestamp(c)].tail(5).ew_ret)-1 for c in ['2024-02-10','2025-01-29','2026-02-17']]):.6f} "
      f"post5 event cums mean={np.mean([np.prod(1+daily[daily.date>pd.Timestamp(c)].head(5).ew_ret)-1 for c in ['2024-02-10','2025-01-29','2026-02-17']]):.6f}")

print("\n== ANNUAL-REPORT SEASON Jan-Apr vs May-Dec ==")
for lab,mask in [("Jan-Apr",daily.month<=4),("May-Dec",daily.month>=5)]:
    stats(daily[mask].ew_ret,f"{lab} daily pooled")
    w=wk[wk.month<=4] if lab=="Jan-Apr" else wk[wk.month>=5]
    stats(w.ret,f"{lab} weekly (week assigned by its first trading day month)")
for y in sorted(daily.year.unique()):
    for lab,mask in [("Jan-Apr",(daily.year==y)&(daily.month<=4)),("May-Dec",(daily.year==y)&(daily.month>=5))]:
        if mask.sum(): stats(daily[mask].ew_ret,f"{y} {lab}")

print("\n== TWO SEGMENTS (time split at median trading day) ==")
mid=daily.date.iloc[len(daily)//2]
print(f"split_date={mid.date()}")
stats(daily[daily.date<mid].ew_ret,"segment1 daily"); stats(daily[daily.date>=mid].ew_ret,"segment2 daily")
for lab,mask in [("seg1 Jan-Apr",(daily.date<mid)&(daily.month<=4)),("seg1 May-Dec",(daily.date<mid)&(daily.month>=5)),
                 ("seg2 Jan-Apr",(daily.date>=mid)&(daily.month<=4)),("seg2 May-Dec",(daily.date>=mid)&(daily.month>=5))]:
    stats(daily[mask].ew_ret,lab)
# month-of-year in each segment (instances)
mon["seg"]=np.where(mon.ym.dt.to_timestamp()<mid,1,2)
print(mon.groupby(["month","seg"]).ret.agg(["count","mean"]).round(6).to_string())

print("\n== MULTIPLE COMPARISONS / TRIALS ==")
print("trial_count=1 descriptive topic; 12 month-of-year cells + CNY pre/post + Jan-Apr = 15 cells compared, no selection, no threshold scan")
print("sample_years~3; each month-of-year n_inst as above (~3, Dec/Jan edges partial); formal_pass=0 descriptive only")
