import os, math
DATA=os.environ.get("ASHARE_DAILY","/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")

def stats(t, label):
    # net return: buy entry open, sell next trading day close, -0.5% cost
    d=t.dropna(subset=["ret"]).copy()
    if len(d)==0:
        print(f"{label} n=0 weeks=0 mean_net=NA median_net=NA win=NA weekly_t=NA")
        return None
    d["week"]=d["date_dt"].dt.strftime("%G-W%V")
    wk=d.groupby("week")["ret"].mean()
    if len(wk)>1 and wk.std(ddof=1)>0:
        wt=wk.mean()/(wk.std(ddof=1)/math.sqrt(len(wk)))
    else:
        wt=float("nan")
    print(f"{label} n={len(d)} weeks={len(wk)} mean_net={d.ret.mean():.4%} median_net={d.ret.median():.4%} "
          f"win={(d.ret>0).mean():.3f} weekly_mean={wk.mean():.4%} weekly_t={wt:.3f}")
    return dict(n=len(d),mean=d.ret.mean(),median=d.ret.median(),win=(d.ret>0).mean(),wt=wt,weeks=len(wk))

def main():
    import pandas as pd
    if not os.path.exists(DATA):
        print("HOLD data_missing="+DATA+" formal_pass=0"); return
    df=pd.read_csv(DATA, usecols=["date","code","open","high","low","close","prev_close","isST"],
                   dtype={"code":str})
    df["date_dt"]=pd.to_datetime(df["date"])
    df=df.sort_values(["code","date_dt"])
    g=df.groupby("code")
    df["lu"]=(df["close"]>=df["prev_close"]*1.098).astype(int)
    df["lu1"]=g["lu"].shift(1); df["lu2"]=g["lu"].shift(2); df["lu3"]=g["lu"].shift(3)
    df["gap"]=df["open"]/df["prev_close"]-1
    df["cmin60"]=g["close"].transform(lambda s: s.shift(1).rolling(60).min())
    df["cmax60"]=g["close"].transform(lambda s: s.shift(1).rolling(60).max())
    df["cprev"]=g["close"].shift(1)
    df["rp60"]=(df["cprev"]-df["cmin60"])/(df["cmax60"]-df["cmin60"])
    df["exit1"]=g["close"].shift(-1)
    df["ret"]=df["exit1"]/df["open"]-1-0.005
    # Sealed/unbuyable PROXY (truth unverified: no tick/queue/seal-time data):
    # opened at/above limit threshold and never traded below it intraday (low also >= threshold).
    df["sealed_proxy"]=((df["open"]>=df["prev_close"]*1.098)&(df["low"]>=df["prev_close"]*1.098))
    print(f"universe_codes={df.code.nunique()} dates={df.date.min()}..{df.date.max()} rows={len(df)}")
    print("note=local_subset_only sealed_proxy=open_and_low>=prev_close*1.098 sealed_truth_unverified isST_NaN_fail_closed cost=0.5% entry_open_exit_next_close")

    base_common=(df.lu1==1)&(df.lu2==0)&(df.lu3==0)&(df.rp60<=0.5)&(df.open>=3)&(df.isST.astype(str).isin(["0","0.0"]))
    print(f"funnel prev_limitup_lu1={(df.lu1==1).sum()} lu1_and_no_lu_prev2_3={((df.lu1==1)&(df.lu2==0)&(df.lu3==0)).sum()} "
          f"common_rp60_price_ST={base_common.sum()}")

    pools={}
    # Pool A: W4 baseline (4668). Gap -4%..-3% => sealed_proxy impossible by construction; verify empirically.
    pools["A_W4_gap_-0.04_-0.03"]=df[base_common&(df.gap>=-0.04)&(df.gap<=-0.03)]
    # Pool B: chase pool, same other filters as W4, only gap changed to >-0.01 (includes sealed opens).
    pools["B_chase_gap_gt_-0.01_same_other_filters"]=df[base_common&(df.gap>-0.01)]
    # Sensitivity Pool C: broad chase, only prev limit-up + gap>-0.01 + price/ST (no lu2/lu3, no rp60).
    broad=(df.lu1==1)&(df.gap>-0.01)&(df.open>=3)&(df.isST.astype(str).isin(["0","0.0"]))
    pools["C_chase_broad_sensitivity"]=df[broad]

    cells=0
    for name,t in pools.items():
        sealed=t[t.sealed_proxy]; kept=t[~t.sealed_proxy]
        print(f"pool={name} raw_n={len(t)} sealed_proxy_n={len(sealed)} sealed_share={(len(sealed)/len(t) if len(t) else float('nan')):.3%}")
        a=stats(t,f"{name} BEFORE_incl_sealed"); cells+=1
        b=stats(kept,f"{name} AFTER_excl_sealed"); cells+=1
        s=stats(sealed,f"{name} SEALED_ONLY_removed"); cells+=1
        if a and b:
            print(f"{name} DELTA_after_minus_before dn={b['n']-a['n']} dmean={b['mean']-a['mean']:+.4%} "
                  f"dmedian={b['median']-a['median']:+.4%} dwin={b['win']-a['win']:+.3f} dweekly_t={b['wt']-a['wt']:+.3f}")
    print(f"trial_cells_this_run={cells} formal_pass=0 observation_only_sealed_proxy_unverified_not_a_passing_candidate")

if __name__=="__main__":
    main()
