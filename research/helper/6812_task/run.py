import pandas as pd
P="~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df=pd.read_csv(P,usecols=["date","code","close","prev_close","volume"])
d=df[df.date=="2026-12-18"].copy(); d["ret"]=d.close/d.prev_close-1
piv=df.pivot_table(index="code",columns="date",values="volume",aggfunc="last")
prior=["2026-12-14","2026-12-15","2026-12-16","2026-12-17"]
d["vol_ratio"]=d.code.map(piv["2026-12-18"]/piv[prior].median(axis=1))
pool=d[d.ret<=-0.098]; rest=d[d.ret>-0.098]
print(f"funnel day={len(d)} ret_le_-9.8pct={len(pool)} rest={len(rest)} ratio_valid={pool.vol_ratio.notna().sum()}")
print(f"pool_ratio_median={pool.vol_ratio.median():.4f} p10={pool.vol_ratio.quantile(.1):.4f} p90={pool.vol_ratio.quantile(.9):.4f} ge_2={(pool.vol_ratio>=2).sum()} le_0.5={(pool.vol_ratio<=0.5).sum()}")
print(f"rest_ratio_median={rest.vol_ratio.median():.4f} rest_ge_2_share={(rest.vol_ratio>=2).mean():.4f} pool_ge_2_share={(pool.vol_ratio>=2).mean():.4f}")
print("note descriptive_only seal_unverified amount_missing isST_missing formal_pass=0")
