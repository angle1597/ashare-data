import pandas as pd
P="~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df=pd.read_csv(P,usecols=["date","code","close"])
piv=df.pivot_table(index="code",columns="date",values="close",aggfunc="last")
g10=piv["2026-12-17"]/piv["2026-12-03"]-1; r18=piv["2026-12-18"]/piv["2026-12-17"]-1
s=pd.DataFrame({"g10":g10,"r18":r18}).dropna()
big=s[s.r18<=-0.05]; rest=s[s.r18>-0.05]
print(f"funnel common={len(s)} r18_le_-5pct={len(big)} rest={len(rest)}")
print(f"drop_prior_g10_median={big.g10.median():.4f} p25={big.g10.quantile(.25):.4f} p75={big.g10.quantile(.75):.4f} share_g10_ge_30pct={(big.g10>=0.30).mean():.4f} share_g10_le_-20pct={(big.g10<=-0.20).mean():.4f}")
print(f"rest_prior_g10_median={rest.g10.median():.4f} share_g10_ge_30pct={(rest.g10>=0.30).mean():.4f} share_g10_le_-20pct={(rest.g10<=-0.20).mean():.4f}")
print("note descriptive_only seal_unverified isST_missing formal_pass=0")
