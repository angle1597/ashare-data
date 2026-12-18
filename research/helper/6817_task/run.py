import pandas as pd
P="~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df=pd.read_csv(P,usecols=["date","code","close","prev_close"])
dates=sorted(df.date.unique()); last20=dates[dates.index("2026-12-18")-19:dates.index("2026-12-18")+1]
piv=df[df.date.isin(last20)].pivot_table(index="code",columns="date",values="close",aggfunc="last")
ma20=piv.mean(axis=1)
d=df[df.date=="2026-12-18"].copy(); d["ret"]=d.close/d.prev_close-1; d["dev"]=d.close/d.code.map(ma20)-1
pool=d[d.ret<=-0.098]; rest=d[d.ret>-0.098]
print(f"funnel day={len(d)} ret_le_-9.8pct={len(pool)} ma20_valid={pool.dev.notna().sum()} window={last20[0]}~{last20[-1]}")
print(f"pool_above_ma20={(pool.dev>0).sum()} share={(pool.dev>0).mean():.4f} dev_median={pool.dev.median():.4f} dev_p10={pool.dev.quantile(.1):.4f} dev_p90={pool.dev.quantile(.9):.4f}")
print(f"rest_above_ma20_share={(rest.dev>0).mean():.4f} rest_dev_median={rest.dev.median():.4f}")
print("note descriptive_only seal_unverified isST_missing formal_pass=0")
