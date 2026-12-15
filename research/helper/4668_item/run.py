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

df=load_trades()
cells=0
for hold in (1,2,3):
    print(f"hold_offset={hold} "+stats(sel(df),hold)); cells+=1
print("note_same_day_exit_excluded_Tplus1_not_executable")
for lo,hi in [(-0.044,-0.027),(-0.04,-0.03),(-0.036,-0.033)]:
    print(f"gap_band={lo}..{hi} "+stats(sel(df,lo,hi),1)); cells+=1
for rp in (0.45,0.5,0.55):
    print(f"rp60_max={rp} "+stats(sel(df,rp=rp),1)); cells+=1
print(f"trial_cells_this_run={cells} base_mean_positive_but_median_negative_and_rp_neighbours_negative formal_pass=0 observation_only_W4_previously_failed_split_half")
