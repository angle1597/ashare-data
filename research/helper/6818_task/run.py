import pandas as pd
P="~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
codes=[603668,635,2696,566,600396,2617,955,2682,2320,2693,2119,605188,603163,603069,2163,572]
df=pd.read_csv(P,usecols=["date","code","close","prev_close"])
d=df[(df.date=="2026-12-18")&df.code.isin(codes)].copy(); d["ret"]=d.close/d.prev_close-1
ret=d.set_index("code")["ret"]
print(f"funnel w4_watch={len(codes)} matched={len(d)} 603825_in={603825 in codes}")
for c in codes: print(f"{c:06d} ret_1218={ret[c]:.4%}")
print(f"ret_median={ret.median():.4%} min={ret.min():.4%} max={ret.max():.4%} ge_9.8pct={(ret>=0.098).sum()}")
print("note paper_watch_only name_unverified formal_pass=0")
