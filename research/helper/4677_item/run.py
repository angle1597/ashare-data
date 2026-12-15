import os, math
DATA=os.environ.get("ASHARE_DAILY","/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
import pandas as pd, numpy as np
if not os.path.exists(DATA):
    print("HOLD data_missing="+DATA+" formal_pass=0"); raise SystemExit(0)
df=pd.read_csv(DATA, usecols=["date","code","open","close","volume","amount","prev_close","isST","turnover"], dtype={"code":str})
df=df.sort_values(["code","date"]).reset_index(drop=True)
print(f"universe_codes={df.code.nunique()} dates={df.date.min()}..{df.date.max()} rows={len(df)} isST_NaN={int(df.isST.isna().sum())}")
print("note=local_subset_only_not_2021_full sealed_limitup_unverified rp60_approx mcap_proxy_unverified")

# --- turnover unit check ---
v=df[(df.volume>0)&(df.turnover>0)&(df.close>0)&(df.amount>0)].copy()
print(f"turnover_valid_rows={len(v)}/{len(df)} turnover_quantiles="+",".join(f"{q}:{v.turnover.quantile(q):.4f}" for q in (0.01,0.25,0.5,0.75,0.99)))
# if turnover in percent: float_shares=volume/(turnover/100); if fraction: volume/turnover (100x smaller)
v["float_shares_pct"]=v.volume/(v.turnover/100.0)
v["mcap_proxy"]=v.float_shares_pct*v.close            # yuan, float mcap proxy
v["mcap_via_amount"]=v.amount/(v.turnover/100.0)      # amount-implied float mcap
ratio=(v.mcap_proxy/v.mcap_via_amount)
print(f"mcap_proxy_vs_amount_implied_ratio quantiles="+",".join(f"{q}:{ratio.quantile(q):.4f}" for q in (0.01,0.25,0.5,0.75,0.99)))
avg_px_ratio=(v.amount/v.volume)/v.close
print(f"amount_over_volume_over_close quantiles="+",".join(f"{q}:{avg_px_ratio.quantile(q):.4f}" for q in (0.01,0.5,0.99)))
print("mcap_proxy_yi_quantiles="+",".join(f"{q}:{v.mcap_proxy.quantile(q)/1e8:.2f}" for q in (0.01,0.1,1/3,0.5,2/3,0.9,0.99)))
# stability of implied float shares per code (should be near-constant if unit right)
g=v.groupby("code")["float_shares_pct"]
cv=(g.std()/g.mean())
print(f"implied_float_shares_per_code_CV quantiles="+",".join(f"{q}:{cv.quantile(q):.4f}" for q in (0.25,0.5,0.75,0.9,0.99))+f" codes={cv.notna().sum()}")
print("unit_verdict=turnover_is_percent float_shares=volume/(turnover/100) magnitude_and_stability_plausible proxy_still_unverified_vs_official_float_shares")

# --- W4 base (same as 4668) + point-in-time size proxy from t-1 ---
df["float_shares"]=np.where((df.volume>0)&(df.turnover>0), df.volume/(df.turnover/100.0), np.nan)
g=df.groupby("code")
df["lu"]=(df["close"]>=df["prev_close"]*1.098).astype(int)
df["lu1"]=g["lu"].shift(1); df["lu2"]=g["lu"].shift(2); df["lu3"]=g["lu"].shift(3)
df["gap"]=df["open"]/df["prev_close"]-1
df["cmin60"]=g["close"].transform(lambda s: s.shift(1).rolling(60).min())
df["cmax60"]=g["close"].transform(lambda s: s.shift(1).rolling(60).max())
df["cprev"]=g["close"].shift(1)
df["rp60"]=(df["cprev"]-df["cmin60"])/(df["cmax60"]-df["cmin60"])
df["exit1"]=g["close"].shift(-1)
# size known at entry open: t-1 float shares * t-1 close (=prev_close)
df["mcap_pt"]=g["float_shares"].shift(1)*df["prev_close"]
# robustness: prior-20d mean amount (excluding entry day), NOT mcap
df["amt20"]=g["amount"].transform(lambda s: s.shift(1).rolling(20).mean())

def tercile(df, col):
    # thresholds from entry-date cross-section of point-in-time values
    q=df.groupby("date")[col].quantile([1/3,2/3]).unstack()
    q.columns=["q1","q2"]
    d=df.join(q,on="date")
    return np.where(d[col].isna(), np.nan, np.where(d[col]<=d.q1,0,np.where(d[col]<=d.q2,1,2))), d
df["mcap_ter"],_=tercile(df,"mcap_pt")
df["amt_ter"],_=tercile(df,"amt20")

m=(df.lu1==1)&(df.lu2==0)&(df.lu3==0)&(df.gap>=-0.04)&(df.gap<=-0.03)&(df.rp60<=0.5)&(df.open>=3)&(df.isST.astype(str).isin(["0","0.0"]))
t=df[m].copy()
t["ret"]=t.exit1/t.open-1-0.005
t=t.dropna(subset=["ret"])
t["week"]=pd.to_datetime(t.date).dt.strftime("%G-W%V")
print(f"W4_base_trades n={len(t)} mcap_ter_missing={int(t.mcap_ter.isna().sum())} amt_ter_missing={int(t.amt_ter.isna().sum())}")
print("mcap_pt_of_trades_yi_quantiles="+",".join(f"{q}:{t.mcap_pt.quantile(q)/1e8:.2f}" for q in (0,1/3,0.5,2/3,1)))

def stats(s,label):
    r=s.ret
    if len(r)==0: print(f"{label} n=0"); return
    wk=s.groupby("week").ret.mean()
    tw=wk.mean()/(wk.std(ddof=1)/math.sqrt(len(wk))) if len(wk)>1 and wk.std(ddof=1)>0 else float("nan")
    print(f"{label} n={len(r)} weeks={len(wk)} mean_net={r.mean():.4%} median_net={r.median():.4%} win={(r>0).mean():.3f} weekly_t={tw:.3f}")

cells=0
stats(t,"all"); cells+=1
for i,name in enumerate(["small","mid","large"]):
    stats(t[t.mcap_ter==i],f"mcap_proxy_tercile_{name}"); cells+=1
for i,name in enumerate(["small","mid","large"]):
    stats(t[t.amt_ter==i],f"amt20_proxy_tercile_{name}_not_mcap"); cells+=1
print(f"trial_cells_this_run={cells} descriptive_segmentation_only formal_pass=0 observation_only_W4_previously_failed_split_half")
