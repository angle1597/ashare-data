import pandas as pd
P="~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df=pd.read_csv(P,usecols=["date","code","high","low","close","prev_close"])
d=df[df.date=="2026-12-18"].copy(); d["ret"]=d.close/d.prev_close-1
d["pos"]=(d.close-d.low)/(d.high-d.low)
pool=d[d.ret>=0.098]; rest=d[d.ret<0.098]
print(f"funnel day={len(d)} ret_ge_9.8pct={len(pool)} rest={len(rest)}")
print(f"pool_close_eq_high={(pool.close==pool.high).sum()} share={(pool.close==pool.high).mean():.4f} pos_median={pool.pos.median():.4f} pos_p10={pool.pos.quantile(.1):.4f} pos_ge_0.9={(pool.pos>=0.9).sum()}")
print(f"rest_close_eq_high_share={(rest.close==rest.high).mean():.4f} rest_pos_median={rest.pos.median():.4f}")
print("note descriptive_only seal_unverified isST_missing formal_pass=0")
