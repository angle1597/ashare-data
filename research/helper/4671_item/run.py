import os, math
DATA=os.environ.get("ASHARE_DAILY","/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
COST=0.005
RP_GRID=[0.45,0.5,0.55]
GAP_GRID=[(-0.044,-0.027),(-0.04,-0.03),(-0.036,-0.033)]
FIXED=(0.5,(-0.04,-0.03))

def load():
    import pandas as pd
    if not os.path.exists(DATA):
        print("HOLD data_missing="+DATA+" formal_pass=0"); raise SystemExit(0)
    df=pd.read_csv(DATA, usecols=["date","code","open","close","prev_close","isST"], dtype={"code":str}, parse_dates=["date"])
    df=df.sort_values(["code","date"]).reset_index(drop=True)
    print(f"universe_codes={df.code.nunique()} dates={df.date.min().date()}..{df.date.max().date()} rows={len(df)} isST_NaN_rows={int(df.isST.isna().sum())} (fail-closed excluded)")
    print("note=local_subset_2023-12-12_onward_only_no_2021-2023_full_sample_not_full_sample sealed_limitup_unverified")
    g=df.groupby("code", sort=False)
    df["lu"]=(df["close"]>=df["prev_close"]*1.098).astype(int)
    df["lu1"]=g["lu"].shift(1); df["lu2"]=g["lu"].shift(2); df["lu3"]=g["lu"].shift(3)
    df["gap"]=df["open"]/df["prev_close"]-1
    cmin=g["close"].transform(lambda s: s.shift(1).rolling(60).min())
    cmax=g["close"].transform(lambda s: s.shift(1).rolling(60).max())
    df["rp60"]=(g["close"].shift(1)-cmin)/(cmax-cmin)
    df["exit_close"]=g["close"].shift(-1)
    df["exit_date"]=g["date"].shift(-1)
    df["ret_net"]=df["exit_close"]/df["open"]-1-COST
    return df

def sel(df, rp, band):
    lo,hi=band
    m=(df.lu1==1)&(df.lu2==0)&(df.lu3==0)&(df.gap>=lo)&(df.gap<=hi)&(df.rp60<=rp)&(df.open>=3)&(df.isST==0)
    return df[m].dropna(subset=["ret_net"])

def stats(t):
    r=t["ret_net"]
    if len(r)==0:
        return dict(n=0,mean=float("nan"),median=float("nan"),win=float("nan"),weeks=0,weekly_t=float("nan"))
    wk=r.groupby(t["date"].dt.strftime("%G-%V")).mean()  # ISO year-week, equal weight per week
    if len(wk)>=2 and wk.std(ddof=1)>0:
        wt=wk.mean()/(wk.std(ddof=1)/math.sqrt(len(wk)))
    else:
        wt=float("nan")
    return dict(n=len(r),mean=r.mean(),median=r.median(),win=(r>0).mean(),weeks=len(wk),weekly_t=wt)

def fmt(label,s):
    return (f"{label} n={s['n']} mean_net={s['mean']:.4%} median_net={s['median']:.4%} "
            f"win={s['win']:.3f} weeks={s['weeks']} weekly_equal_t={s['weekly_t']:.3f}")

df=load()
# Rolling approximation on local subset: original 117 = prior-3y train -> next year.
# Locally: train 2023-12+2024 -> test 2025 ; train 2024-2025 -> test 2026 (partial year).
folds=[("2023-12-12","2024-12-31",2025),("2024-01-01","2025-12-31",2026)]
trials=0
for tr_lo,tr_hi,test_year in folds:
    print(f"\nfold train={tr_lo}..{tr_hi} test_year={test_year} grid=3rp_x_3gap=9cells cost=0.5%")
    best=None
    for rp in RP_GRID:
        for band in GAP_GRID:
            t=sel(df,rp,band)
            tr=t[(t.date>=tr_lo)&(t.exit_date<=tr_hi)]  # exit known before test year starts
            s=stats(tr); trials+=1
            print(fmt(f"  train rp60<={rp} gap=[{band[0]},{band[1]}]",s))
            if s["n"]>0 and (best is None or s["mean"]>best[0]["mean"]):
                best=(s,rp,band)
    s,rp,band=best
    print(f"  selected rp60<={rp} gap=[{band[0]},{band[1]}] by_train_net_mean")
    t=sel(df,rp,band); te=t[t.date.dt.year==test_year]
    print(fmt(f"  OOS_{test_year}_selected",stats(te)))
    tf=sel(df,FIXED[0],FIXED[1]); tef=tf[tf.date.dt.year==test_year]
    print(fmt(f"  OOS_{test_year}_fixed_rp60<=0.5_gap=[-0.04,-0.03]",stats(tef)))
    # also fixed-param train reference for context
    trf=tf[(tf.date>=tr_lo)&(tf.exit_date<=tr_hi)]
    print(fmt(f"  train_fixed_ref",stats(trf)))

# Yearly fixed-param table for context (2024/2025/2026)
print("\nyearly_fixed_param_reference")
tf=sel(df,FIXED[0],FIXED[1])
for y in (2024,2025,2026):
    print(fmt(f"  fixed_{y}",stats(tf[tf.date.dt.year==y])))

print(f"\ntrial_cells_selection={trials} (9 grid x 2 folds) plus fixed-param comparisons; selection_on_train_mean_only")
print("formal_pass=0 observation_only_W4_previously_failed_split_half no_odd_even_split_half_run not_a_passing_candidate")
