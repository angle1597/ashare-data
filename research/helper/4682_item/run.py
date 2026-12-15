import os, math
import pandas as pd
DATA=os.environ.get("ASHARE_DAILY","/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
df=pd.read_csv(DATA,usecols=["date","code","open","close","prev_close","isST"],dtype={"code":str},parse_dates=["date"])
df=df.sort_values(["code","date"]).reset_index(drop=True)
cal=sorted(df.date.unique()); calidx={d:i for i,d in enumerate(cal)}
df["tidx"]=df.date.map(calidx)
g=df.groupby("code")
df["lu"]=(df.close>=df.prev_close*1.098).astype(int)
for k in (1,2,3): df[f"lu{k}"]=g["lu"].shift(k)
df["gap"]=df.open/df.prev_close-1
df["cmin60"]=g["close"].transform(lambda s:s.shift(1).rolling(60).min())
df["cmax60"]=g["close"].transform(lambda s:s.shift(1).rolling(60).max())
df["cprev"]=g["close"].shift(1)
df["rp60"]=(df.cprev-df.cmin60)/(df.cmax60-df.cmin60)
# forward rows by position within code; validity checked via tidx exact offset (suspension/missing row -> drop)
for k in (1,2,3):
    df[f"open_f{k}"]=g["open"].shift(-k); df[f"close_f{k}"]=g["close"].shift(-k)
    df[f"pc_f{k}"]=g["prev_close"].shift(-k); df[f"tidx_f{k}"]=g["tidx"].shift(-k)
    df[f"date_f{k}"]=g["date"].shift(-k)
print(f"universe_codes={df.code.nunique()} dates={df.date.min().date()}..{df.date.max().date()} rows={len(df)} isST_NaN_rows={int(df.isST.isna().sum())}")
print("note=local_subset_only sealed_approx_open>=prev_close*1.098_unverified suspension_missing_row_dropped_by_exact_tidx_offset")
sel=df[(df.lu1==1)&(df.lu2==0)&(df.lu3==0)&(df.gap>=-0.04)&(df.gap<=-0.03)&(df.rp60<=0.5)&(df.open>=3)&(df.isST.astype(str).isin(["0","0.0"]))].copy()
print(f"signal_pool_n={len(sel)}")

def stats(r, entry_dates):
    r=pd.Series(r).dropna()
    if len(r)==0: return "n=0"
    wk=pd.DataFrame({"r":r.values,"d":pd.to_datetime(entry_dates)}).groupby(pd.Grouper(key="d",freq="W-MON"))["r"].mean().dropna()
    t=wk.mean()/(wk.std(ddof=1)/math.sqrt(len(wk))) if len(wk)>1 and wk.std(ddof=1)>0 else float("nan")
    return f"n={len(r)} weeks={len(wk)} mean_net={r.mean():.4%} median_net={r.median():.4%} win={(r>0).mean():.3f} weekly_t={t:.3f}"

# baseline: entry open day0, exit close day+1
ok=(sel.tidx_f1==sel.tidx+1)
print("baseline_delay0 "+stats((sel.loc[ok,"close_f1"]/sel.loc[ok,"open"]-1-0.005), sel.loc[ok,"date"])+f" dropped_missing_exit={int((~ok).sum())}")
for delay in (1,2):
    # shifted holding: entry open day+delay, exit close day+delay+1
    e_ok=(sel[f"tidx_f{delay}"]==sel.tidx+delay)
    x_ok=(sel[f"tidx_f{delay+1}"]==sel.tidx+delay+1)
    sealed=e_ok&(sel[f"open_f{delay}"]>=sel[f"pc_f{delay}"]*1.098)
    m=e_ok&x_ok&~sealed
    print(f"delay{delay}_shifted_exit entry_sealed_excluded={int(sealed.sum())} dropped_missing_entry_or_exit={int((~(e_ok&x_ok)).sum())} "
          +stats((sel.loc[m,f"close_f{delay+1}"]/sel.loc[m,f"open_f{delay}"]-1-0.005), sel.loc[m,f"date_f{delay}"]))
    # fixed exit day+1 close (holding shortened)
    if delay==1:
        m2=e_ok&x_ok.shift(0,fill_value=False) if False else (e_ok&(sel.tidx_f1==sel.tidx+1)&~sealed)
        print(f"delay1_fixed_exit_SAME_DAY_NOT_Tplus1_EXECUTABLE_diagnostic_only entry_sealed_excluded={int(sealed.sum())} "
              +stats((sel.loc[m2,"close_f1"]/sel.loc[m2,"open_f1"]-1-0.005), sel.loc[m2,"date_f1"]))
    else:
        print("delay2_fixed_exit n=0 entry_day+2_after_exit_day+1_impossible")
print("trial_cells_this_run=5 formal_pass=0 observation_only_W4_previously_failed_split_half")
