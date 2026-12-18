
import pandas as pd, numpy as np
P="~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
def load():
    df=pd.read_csv(P,usecols=["date","code","close","prev_close","isST"])
    piv=df.pivot_table(index="code",columns="date",values="close",aggfunc="last")
    return df,piv

df,piv=load()
g10=piv["2026-12-17"]/piv["2026-12-03"]-1
r18=piv["2026-12-18"]/piv["2026-12-17"]-1
s=pd.DataFrame({"g10":g10,"r18":r18}).dropna()
print(f"funnel universe_codes={piv.shape[0]} common_g10_r18={len(s)}")
top=s.nlargest(20,"g10")
print(f"top20_g10_min={top.g10.min():.4f} median={top.g10.median():.4f} max={top.g10.max():.4f}")
print(f"top20_r18_median={top.r18.median():.4f} mean={top.r18.mean():.4f} up={(top.r18>0).sum()}/20 down={(top.r18<0).sum()}/20")
print(f"all_r18_median={s.r18.median():.4f}")
print("note descriptive_only isST_missing_no_filter formal_pass=0")
