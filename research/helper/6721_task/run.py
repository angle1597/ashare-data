import pandas as pd, os
P=os.environ.get("ASHARE_DAILY", os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"))
df=pd.read_csv(P,dtype={"code":str},parse_dates=["date"]); df["code"]=df["code"].str.zfill(6)

# 机制: 12-18宽度决定12-21是普涨后还是退潮日,排除线/纸面空仓须有当日分母
for day in ["2026-12-17","2026-12-18"]:
 d=df[df.date==day].copy(); d["pct"]=d.close/d.prev_close-1
 print(day,f"n={len(d)} up={int((d.pct>0).sum())} down={int((d.pct<0).sum())} flat={int((d.pct==0).sum())} median={d.pct.median()*100:.3f}% mean={d.pct.mean()*100:.3f}% ge9.8={int((d.pct>=0.098).sum())} le-9.8={int((d.pct<=-0.098).sum())} amount空={int(d.amount.isna().sum())} isST空={int(d.isST.isna().sum())}")
print("注: >=9.8%仅涨幅口径,封板/ST涨跌幅未核实(isST缺口),不作封板计数")
print("formal_pass=0")
