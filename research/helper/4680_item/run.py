import os, math
import pandas as pd, numpy as np
DATA=os.environ.get("ASHARE_DAILY","/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
df=pd.read_csv(DATA, usecols=["date","code","open","close","prev_close","isST"], dtype={"code":str})
df["date"]=pd.to_datetime(df["date"])
print(f"rows={len(df)} codes={df.code.nunique()} dates={df.date.min().date()}..{df.date.max().date()} trading_days={df.date.nunique()}")
print(f"isST_nan_rows={df.isST.isna().sum()} (fail-closed excluded)")
# --- equal-weight daily series ---
m=(df.isST==0)&(df.close>=3)&(df.prev_close>0)
print(f"ew_funnel: isST==0&close>=3&prev_close>0 rows={m.sum()} codes={df.loc[m,'code'].nunique()}")
ew=df[m].assign(ret=lambda x: x.close/x.prev_close-1).groupby("date")["ret"].agg(["mean","count"]).rename(columns={"mean":"ret","count":"n"})
ew=ew.sort_index()
ew["index"]=(1+ew.ret).cumprod()
ew["cum20"]=(1+ew.ret).rolling(20).apply(np.prod,raw=True)-1
ew["ma60"]=ew["index"].rolling(60).mean()
# signals known at close t, applied t+1
ew["cash1"]=(ew.cum20.shift(1)<0).astype(object)          # rule1: 20d cum<0 -> next day cash
ew.loc[ew.cum20.shift(1).isna(),"cash1"]=np.nan
ew["cash2"]=(ew["index"].shift(1)<ew.ma60.shift(1)).astype(object)  # rule2: index<MA60 -> next day cash
ew.loc[ew.ma60.shift(1).isna(),"cash2"]=np.nan
ev=ew.dropna(subset=["cash1","cash2"]).copy()  # both signals available; baseline same window
ev["cash1"]=ev.cash1.astype(bool); ev["cash2"]=ev.cash2.astype(bool)
print(f"eval_window={ev.index.min().date()}..{ev.index.max().date()} eval_days={len(ev)} ew_n_per_day_min={ev.n.min()} median={int(ev.n.median())} max={ev.n.max()}")

def maxdd(eq):
    eq=np.asarray(eq,float); peak=np.maximum.accumulate(eq); return float((eq/peak-1).min())
def weekly_t(dates, rets):
    s=pd.Series(rets,index=pd.DatetimeIndex(dates))
    wk=s.groupby([s.index.isocalendar().year.values, s.index.isocalendar().week.values]).apply(lambda x: np.prod(1+x)-1)
    wk=np.asarray(wk,float)
    t=wk.mean()/(wk.std(ddof=1)/math.sqrt(len(wk))) if len(wk)>1 and wk.std(ddof=1)>0 else float('nan')
    return len(wk), float(wk.mean()), float(t)
def report_daily(name, rets, cash_mask):
    eq=np.cumprod(1+np.asarray(rets,float))
    nw,wm,t=weekly_t(ev.index, rets)
    print(f"{name}: terminal={eq[-1]:.4f} maxdd={maxdd(eq):.4%} cash_days={int(np.sum(cash_mask))}/{len(ev)} cash_pct={np.mean(cash_mask):.2%} daily_mean={np.mean(rets):.4%} weeks={nw} weekly_mean={wm:.4%} weekly_t={t:.3f}")
    return eq[-1], maxdd(eq), t

print("== EW daily (no cost, cash earns 0) ==")
report_daily("ew_no_cash", ev.ret.values, np.zeros(len(ev),bool))
report_daily("ew_rule1_cum20<0", np.where(ev.cash1,0,ev.ret), ev.cash1.values)
report_daily("ew_rule2_index<ma60", np.where(ev.cash2,0,ev.ret), ev.cash2.values)

# --- W4 weekly basket (4668 definition) ---
d=df.sort_values(["code","date"]).copy(); g=d.groupby("code")
d["lu"]=(d.close>=d.prev_close*1.098).astype(int)
d["lu1"]=g.lu.shift(1); d["lu2"]=g.lu.shift(2); d["lu3"]=g.lu.shift(3)
d["gap"]=d.open/d.prev_close-1
d["cmin60"]=g.close.transform(lambda s: s.shift(1).rolling(60).min())
d["cmax60"]=g.close.transform(lambda s: s.shift(1).rolling(60).max())
d["cprev"]=g.close.shift(1)
d["rp60"]=(d.cprev-d.cmin60)/(d.cmax60-d.cmin60)
d["exit1"]=g.close.shift(-1)
sel=(d.lu1==1)&(d.lu2==0)&(d.lu3==0)&(d.gap>=-0.04)&(d.gap<=-0.03)&(d.rp60<=0.5)&(d.open>=3)&(d.isST==0)
tr=d[sel].dropna(subset=["exit1"]).copy()
tr=tr[tr.date.isin(ev.index)]  # same eval window
tr["net"]=tr.exit1/tr.open-1-0.005
tr=tr.merge(ev[["cash1","cash2"]], left_on="date", right_index=True, how="left")
print(f"== W4 weekly basket (cost 0.5%/trade, entry-day cash skips trade) trades_in_eval={len(tr)} ==")
def report_w4(name, sub):
    if len(sub)==0:
        print(f"{name}: n=0"); return
    wk=sub.groupby([sub.date.dt.isocalendar().year, sub.date.dt.isocalendar().week])["net"].mean()
    # compound over all eval weeks, no-trade week = 0
    allwk=pd.Series(0.0,index=pd.MultiIndex.from_frame(pd.DataFrame({'y':ev.index.isocalendar().year.values,'w':ev.index.isocalendar().week.values}).drop_duplicates()))
    allwk.update(wk); vals=allwk.values; eq=np.cumprod(1+vals)
    t=vals.mean()/(vals.std(ddof=1)/math.sqrt(len(vals))) if vals.std(ddof=1)>0 else float('nan')
    print(f"{name}: n_trades={len(sub)} trade_weeks={len(wk)}/{len(vals)} terminal={eq[-1]:.4f} maxdd_weekly={maxdd(eq):.4%} trade_mean_net={sub.net.mean():.4%} median_net={sub.net.median():.4%} weekly_mean={vals.mean():.4%} weekly_t={t:.3f}")
report_w4("w4_no_cash", tr)
report_w4("w4_rule1_cum20<0", tr[~tr.cash1])
report_w4("w4_rule2_index<ma60", tr[~tr.cash2])
print(f"w4_trades_skipped_rule1={int(tr.cash1.sum())} rule2={int(tr.cash2.sum())}")
# yearly EW terminals for table
for y,sub in ev.groupby(ev.index.year):
    print(f"year={y} days={len(sub)} ew_terminal={np.prod(1+sub.ret):.4f} rule1={np.prod(1+np.where(sub.cash1,0,sub.ret)):.4f} rule2={np.prod(1+np.where(sub.cash2,0,sub.ret)):.4f} cash1_pct={sub.cash1.mean():.2%} cash2_pct={sub.cash2.mean():.2%}")
print("trial=2 preregistered_rules_no_param_scan formal_pass=0")
print("note=local_subset_only sealed_limitup_unverified ew_no_cost w4_cost0.5pct")
