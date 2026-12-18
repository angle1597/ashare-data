import pandas as pd
P="~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
codes=[603668,635,2696,566,600396,2617,955,2682,2320,2693,2119,605188,603163,603069,2163,572]
df=pd.read_csv(P,usecols=["date","code","high","low","close"])
d=df[(df.date=="2026-12-18")&df.code.isin(codes)].copy()
d["pos"]=(d.close-d.low)/(d.high-d.low)
pos=d.set_index("code")["pos"]
print(f"funnel w4_watch={len(codes)} matched={len(d)} 603825_in={603825 in codes}")
for c in codes: print(f"{c:06d} close_pos={pos[c]:.4f}")
print(f"pos_median={pos.median():.4f} min={pos.min():.4f} max={pos.max():.4f} ge_0.9={(pos>=0.9).sum()} le_0.1={(pos<=0.1).sum()}")
print("note paper_watch_only name_unverified formal_pass=0")
