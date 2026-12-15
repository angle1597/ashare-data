import os, numpy as np, pandas as pd
ANN="/home/hatch/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified/ann_classified_2026.csv"
DAILY=os.environ.get("ASHARE_DAILY","/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
cls=pd.read_csv(ANN,dtype={"code":str})
cls["code"]=cls["code"].str.zfill(6); cls["signal_date"]=cls["signal_date"].astype(str).str[:10]
print("classified2026 rows",len(cls),"signal range",cls.signal_date.min(),cls.signal_date.max())
print("categories",cls.category.value_counts().to_dict())
sub=cls[cls.category.isin(["ctrl_change","earn_up"]) & cls.signal_date.between("2026-06-01","2026-11-30")].copy()
print("R2 raw 2026-06~11",len(sub),sub.category.value_counts().to_dict())
sub=sub.drop_duplicates(["code","category","signal_date"])
print("dedup code+category+signal_date",len(sub),sub.category.value_counts().to_dict())
d=pd.read_csv(DAILY,dtype={"code":str},usecols=["date","code","open","close","prev_close","isST"])
d["code"]=d["code"].str.zfill(6); d["date"]=d["date"].astype(str).str[:10]
print("daily rows",len(d),"codes",d.code.nunique(),"range",d.date.min(),d.date.max(),"isST NaN",int(d.isST.isna().sum()))
cal=sorted(d.date.unique()); cal_idx={x:i for i,x in enumerate(cal)}
by={}
for code,g in d.sort_values("date").groupby("code"):
    by[code]={r.date:(r.open,r.close,r.prev_close,r.isST) for r in g.itertuples(index=False)}
    # forward-fill close lookup list
    by[code+"_dates"]=sorted(by[code].keys())
import bisect
def close_ff(code,date):
    dates=by.get(code+"_dates",[])
    i=bisect.bisect_right(dates,date)-1
    if i<0: return np.nan
    return by[code][dates[i]][1]
rows=[]; funnel={}
for r in sub.itertuples(index=False):
    code,cat,sd=r.code,r.category,r.signal_date
    def drop(k): funnel[k]=funnel.get(k,0)+1
    if sd not in cal_idx: drop("signal_not_trading_day"); continue
    en=cal_idx[sd]
    rec=by.get(code,{}).get(sd)
    if rec is None: drop("no_entry_row"); continue
    o,c,pc,st=rec
    if pd.isna(st) or st!=0: drop("isST_failclosed_or_ST"); continue
    if pd.isna(pc) or pc<3: drop("prev_close<3_or_nan"); continue
    if pd.isna(o) or o<=0: drop("no_open"); continue
    gap=o/pc-1
    if not (-0.095<gap<0.095): drop("gap_outside_+-9.5pct_sealed"); continue
    if int(10000//(o*100))*100<=0: drop("lot0_1wan"); continue
    if en+10>=len(cal): drop("en+10_beyond_daily"); continue
    c10=close_ff(code,cal[en+10]); c5=close_ff(code,cal[en+5]) if en+5<len(cal) else np.nan
    if pd.isna(c10): drop("no_close10"); continue
    rows.append(dict(code=code,cat=cat,signal_date=sd,month=sd[:7],open=o,gap=gap,r10=c10/o-1,r5=c5/o-1 if not pd.isna(c5) else np.nan))
print("funnel_drops",funnel)
ev=pd.DataFrame(rows); print("qualified events",len(ev))
def stats(g,label):
    if len(g)==0: print(label,"n=0"); return
    print(f"{label} n={len(g)} r10_mean={g.r10.mean():.4%} r10_median={g.r10.median():.4%} r10_p10={g.r10.quantile(.1):.4%} r10_p90={g.r10.quantile(.9):.4%} hit10_50={int((g.r10>=0.5).sum())}/{len(g)}={(g.r10>=0.5).mean():.4%} win10={(g.r10>0).mean():.4%} r5_mean={g.r5.mean():.4%} r5_median={g.r5.median():.4%} net10_mean_cost0.5={(g.r10-0.005).mean():.4%} net10_median_cost0.5={(g.r10-0.005).median():.4%}")
stats(ev,"ALL_R2")
for cat,g in ev.groupby("cat"): stats(g,cat)
for m,g in ev.groupby("month"): stats(g,m)
print("top10 r10"); print(ev.nlargest(10,"r10").to_string(index=False) if len(ev) else "none")
print("bottom5 r10"); print(ev.nsmallest(5,"r10").to_string(index=False) if len(ev) else "none")
print("formal_pass=0 record_only_no_scan")
