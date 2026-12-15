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
for slip in (0.001,0.003,0.005):
    print(f"one_sided_slip={slip:.3%} cost_base=0.500% "+stats(t,1,0.005,slip))
print("note_terminal_value_not_compounded_single_slot_occupancy_unverified per_trade_net_only")
print("trial_cells_this_run=3 slip_0.3pct_turns_mean_negative formal_pass=0")
