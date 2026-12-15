import gzip, os, statistics
DATA=os.environ.get("ASHARE_DAILY","/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
def load_trades():
    import pandas as pd
    if not os.path.exists(DATA):
        print("HOLD data_missing="+DATA+" formal_pass=0"); raise SystemExit(0)
    df=pd.read_csv(DATA, usecols=["date","code","open","close","amount","prev_close","isST"], dtype={"code":str})
    df=df.sort_values(["code","date"])
    g=df.groupby("code")
    df["lu"]=(df["close"]>=df["prev_close"]*1.098).astype(int)
    df["lu1"]=g["lu"].shift(1); df["lu2"]=g["lu"].shift(2); df["lu3"]=g["lu"].shift(3)
    df["gap"]=df["open"]/df["prev_close"]-1
    df["cmin60"]=g["close"].transform(lambda s: s.shift(1).rolling(60).min())
    df["cmax60"]=g["close"].transform(lambda s: s.shift(1).rolling(60).max())
    df["cprev"]=g["close"].shift(1)
    df["rp60"]=(df["cprev"]-df["cmin60"])/(df["cmax60"]-df["cmin60"])
    for h in (1,2,3): df[f"exit{h}"]=g["close"].shift(-h)
    print(f"universe_codes={df.code.nunique()} dates={df.date.min()}..{df.date.max()} rows={len(df)}")
    print("note=local_subset_only_not_2021_full sealed_limitup_unverified rp60_approx")
    return df
def sel(df, lo=-0.04, hi=-0.03, rp=0.5):
    m=(df.lu1==1)&(df.lu2==0)&(df.lu3==0)&(df.gap>=lo)&(df.gap<=hi)&(df.rp60<=rp)&(df.open>=3)&(df.isST.astype(str).isin(["0","0.0"]))
    return df[m]
def stats(t, hold=1, cost=0.005, slip=0.0):
    r=(t[f"exit{hold}"]/t["open"]-1-cost-slip).dropna()
    if len(r)==0: return "n=0"
    return f"n={len(r)} mean_net={r.mean():.4%} median_net={r.median():.4%} win={(r>0).mean():.3f}"

df=load_trades(); t=sel(df)
amt=t["amount"].dropna().sort_values()
print(f"n={len(amt)} amount_q10={amt.quantile(0.10):.0f} q25={amt.quantile(0.25):.0f} median={amt.median():.0f} q75={amt.quantile(0.75):.0f}")
for part in (0.01,0.02,0.05):
    print(f"participation={part:.0%} capacity_at_q10={amt.quantile(0.10)*part:.0f} capacity_at_median={amt.median()*part:.0f} CNY_per_trade_upper_bound")
print("note=full_day_amount_not_open_auction open_capacity_unverified upper_bound_only trial_cells_this_run=3 formal_pass=0")
