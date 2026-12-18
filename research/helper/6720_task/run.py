import pandas as pd, os
P=os.environ.get("ASHARE_DAILY", os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"))
df=pd.read_csv(P,dtype={"code":str},parse_dates=["date"]); df["code"]=df["code"].str.zfill(6)

# 机制: top20学习环须以落盘收盘价复核15:35新浪快照,防盘中价误记为收盘
SINA=[("000721",0.8395),("002467",0.8146),("002268",0.6304),("600376",0.6104),("603370",0.6000),("002045",0.5471),("603080",0.5248),("600719",0.5185),("603316",0.4933),("000888",0.4695),("603112",0.4429),("603307",0.4251),("600877",0.4245),("605179",0.3779),("603040",0.3718),("603400",0.3704),("000586",0.3691),("605208",0.3583),("603098",0.3466),("003013",0.3464)]
d18=df[df.date=="2026-12-18"].copy(); base=df[df.date=="2026-12-04"][["code","close"]].rename(columns={"close":"base"})
st=df[df.isST.notna()].sort_values("date").groupby("code").isST.last().rename("st_last")
t=d18[["code","close"]].join(base.set_index("code"),on="code").join(st,on="code"); t["gain10"]=t.close/t.base-1
print(f"funnel 12-18行={len(t)} 有12-04基期={int(t.base.notna().sum())} st_last=1={int((t.st_last==1).sum())} 非ST且有基期={int(((t.st_last!=1)&t.base.notna()).sum())}")
print("注: isST 12-09起缺口,st_last为最后已知值,非12-18 point-in-time,ST判定未核实")
tn=t[(t.st_last!=1)&t.base.notna()].sort_values("gain10",ascending=False).head(20)
for i,(_,r) in enumerate(tn.iterrows(),1): print(i,r.code,f"{r.gain10*100:+.2f}%",r.close)
print("overlap_top20_vs_sina15:35=",len(set(tn.code)&{c for c,_ in SINA}),"/20")
print("gain10_max_abs_diff_vs_sina_rounded=",round(max(abs(float(tn.set_index('code').loc[c,'gain10'])-g) for c,g in SINA),6))
print("formal_pass=0")
