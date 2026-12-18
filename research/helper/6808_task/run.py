import pandas as pd
P="~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
codes=[603668,635,2696,566,600396,2617,955,2682,2320,2693,2119,605188,603163,603069,2163,572]
df=pd.read_csv(P,usecols=["date","code","volume"])
df=df[df.code.isin(codes)]
piv=df.pivot_table(index="code",columns="date",values="volume",aggfunc="last")
prior=["2026-12-14","2026-12-15","2026-12-16","2026-12-17"]
ratio=piv["2026-12-18"]/piv[prior].median(axis=1)
print(f"funnel w4_watch={len(codes)} matched={ratio.notna().sum()} 603825_in={603825 in codes}")
for c in codes: print(f"{c:06d} vol_ratio_vs_prior4_median={ratio[c]:.4f}")
print(f"ratio_median={ratio.median():.4f} min={ratio.min():.4f} max={ratio.max():.4f} ge_2={(ratio>=2).sum()} le_0.5={(ratio<=0.5).sum()}")
print("note paper_watch_only name_unverified amount_missing formal_pass=0")
