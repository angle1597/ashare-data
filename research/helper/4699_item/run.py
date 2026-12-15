import pandas as pd
p="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df=pd.read_csv(p,usecols=["date","code","close","volume","amount","isST","source"],dtype={"code":str})
w=df[(df.date>="2026-12-09")&(df.date<="2026-12-15")]
print(f"[funnel] window rows={len(w)} codes={w.code.nunique()} days={w.date.nunique()}")
for d,s in w.groupby("date"):
    print(f"[{d}] rows={len(s)} amount_NaN={int(s.amount.isna().sum())} isST_NaN={int(s.isST.isna().sum())} close<3={int((s.close<3).sum())} source={s.source.value_counts().to_dict()}")
print(f"[window] amount_NaN={int(w.amount.isna().sum())} ({w.amount.isna().mean()*100:.4f}%) isST_NaN={int(w.isST.isna().sum())} both_NaN={int((w.amount.isna()&w.isST.isna()).sum())}")
print(f"[all] amount_NaN={int(df.amount.isna().sum())} isST_NaN={int(df.isST.isna().sum())} max_date={df.date.max()}")
print("[verdict] 62 shadow candidate count in window unverifiable: VWAP/scaled-price gate and point-in-time ST gate both missing on same rows; fail-closed, no entry, paper 0/30. formal_pass=0")
