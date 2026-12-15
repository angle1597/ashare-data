import os
import pandas as pd
DATA=os.environ.get("ASHARE_DAILY","/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
if not os.path.exists(DATA):
    print("HOLD data_missing="+DATA+" formal_pass=0"); raise SystemExit(0)
df=pd.read_csv(DATA, usecols=["date","code","open","close","prev_close","isST"], dtype={"code":str}, parse_dates=["date"])
df=df.sort_values(["code","date"])
print(f"universe_codes={df.code.nunique()} dates={df.date.min().date()}..{df.date.max().date()} rows={len(df)} isST_NaN_rows={df.isST.isna().sum()}")
print("note=local_subset_only_not_2021_full no_CSI300_column proxy_mainboard_equal_weight_weekly_return_unverified_not_CSI300 sealed_limitup_unverified rp60_approx")

# Proxy weekly market return: daily EW mean(close/prev_close-1) over all mainboard rows that day
# (isST NaN rows included in proxy denominator? No: fail-closed -> only isST==0 rows)
d=df[df.isST.astype(str).isin(["0","0.0"])].copy()
d["ret"]=d["close"]/d["prev_close"]-1
daily=d.groupby("date")["ret"].mean().rename("ew_daily").reset_index()
iso=daily["date"].dt.isocalendar()
daily["week"]=iso["year"].astype(str)+"-W"+iso["week"].astype(str).str.zfill(2)
weekly=daily.groupby("week")["ew_daily"].apply(lambda s:(1+s).prod()-1).rename("ew_week").reset_index()
weekly["ew_prev_week"]=weekly["ew_week"].shift(1)
print(f"proxy_weeks={len(weekly)} ew_week_min={weekly.ew_week.min():.4%} ew_week_max={weekly.ew_week.max():.4%} weeks_down_gt3pct={(weekly.ew_week<-0.03).sum()}")

# W4 pool, same as 4668 default
g=df.groupby("code")
df["lu"]=(df["close"]>=df["prev_close"]*1.098).astype(int)
df["lu1"]=g["lu"].shift(1); df["lu2"]=g["lu"].shift(2); df["lu3"]=g["lu"].shift(3)
df["gap"]=df["open"]/df["prev_close"]-1
df["cmin60"]=g["close"].transform(lambda s: s.shift(1).rolling(60).min())
df["cmax60"]=g["close"].transform(lambda s: s.shift(1).rolling(60).max())
df["cprev"]=g["close"].shift(1)
df["rp60"]=(df["cprev"]-df["cmin60"])/(df["cmax60"]-df["cmin60"])
df["exit1"]=g["close"].shift(-1)
m=(df.lu1==1)&(df.lu2==0)&(df.lu3==0)&(df.gap>=-0.04)&(df.gap<=-0.03)&(df.rp60<=0.5)&(df.open>=3)&(df.isST.astype(str).isin(["0","0.0"]))
t=df[m].copy()
t["net"]=t["exit1"]/t["open"]-1-0.005
t=t.dropna(subset=["net"])
iso=t["date"].dt.isocalendar()
t["week"]=iso["year"].astype(str)+"-W"+iso["week"].astype(str).str.zfill(2)
t=t.merge(weekly, on="week", how="left")
print(f"W4_pool n={len(t)} weeks={t.week.nunique()} mean_net={t.net.mean():.4%} median_net={t.net.median():.4%} win={(t.net>0).mean():.3f}")

def bucket(x):
    if pd.isna(x): return "NA"
    if x<-0.03: return "down_gt3pct"
    if x<=0: return "minus3_to_0"
    return "positive"
for col,label in [("ew_week","same_week_conditional_contains_post_entry_info_NOT_tradable_filter"),
                  ("ew_prev_week","prev_week_ex_ante")]:
    t["b"]=t[col].apply(bucket)
    for b in ["down_gt3pct","minus3_to_0","positive","NA"]:
        s=t[t.b==b]
        if len(s)==0:
            print(f"{label} bucket={b} weeks=0 n=0"); continue
        print(f"{label} bucket={b} weeks={s.week.nunique()} n={len(s)} mean_net={s.net.mean():.4%} median_net={s.net.median():.4%} win={(s.net>0).mean():.3f} proxy_week_range={s[col].min():.4%}..{s[col].max():.4%}")
print("trial_cells_this_run=6 (2 timings x 3 buckets, descriptive splits of one pool, no parameter search) formal_pass=0 observation_only_W4_previously_failed_split_half")
