import pandas as pd, numpy as np, os
p="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df=pd.read_csv(p,usecols=["date","code","close","volume","amount"],dtype={"code":str})
df["vwap"]=df.amount/df.volume; df["r"]=df.vwap/df.close
valid=df[df.amount.notna()&(df.volume>0)&(df.close>0)]
scaled=valid[valid.r>=1.2].groupby("code").agg(scaled_rows=("r","size"),r_med=("r","median"),r_max=("r","max"),first=("date","min"),last=("date","max")).reset_index()
full=scaled[scaled.scaled_rows>=20].sort_values("scaled_rows",ascending=False)
mis=valid[(valid.close<3)&(valid.vwap>=3)]; codes448=set(mis.code)
full["in_448"]=full.code.isin(codes448)
out=os.path.join(os.path.dirname(os.path.abspath(__file__)),"codes310.csv"); full.to_csv(out,index=False)
print(f"[funnel] rows={len(df)} valid_r={len(valid)} mis_rows={len(mis)} codes448={len(codes448)}")
print(f"[310] codes>=20rows_r>=1.2={len(full)} scaled_rows_sum={int(full.scaled_rows.sum())} in448={int(full.in_448.sum())} only310={int((~full.in_448).sum())} 448_not310={len(codes448-set(full.code))}")
print(f"[310] scaled_rows median={full.scaled_rows.median():.1f} max={full.scaled_rows.max()} r_med median={full.r_med.median():.4f} codes r_med>=2={int((full.r_med>=2).sum())} >=5={int((full.r_med>=5).sum())}")
print("[top20]"); print(full.head(20).to_string(index=False))
print(f"[csv] {out} rows={len(full)}")
print("[verdict] list only, close/conclusions unchanged. formal_pass=0")
