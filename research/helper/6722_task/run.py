import pandas as pd, os
P=os.environ.get("ASHARE_DAILY", os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"))
df=pd.read_csv(P,dtype={"code":str},parse_dates=["date"]); df["code"]=df["code"].str.zfill(6)

# 机制: W4观察须在12-21开盘前列出12-18首板候选漏斗,开盘低开3-4%才触发;纸面观察,不下单
dates=sorted(df.date.dt.strftime("%Y-%m-%d").unique()); last3=dates[-3:]
d=df[df.date.isin(last3)].copy(); d["pct"]=d.close/d.prev_close-1
piv=d.pivot_table(index="code",columns=d.date.dt.strftime("%Y-%m-%d"),values="pct")
cand=piv[(piv[last3[-1]]>=0.098)&(piv[last3[-2]]<0.098)&(piv[last3[-3]]<0.098)]
st=df[df.isST.notna()].sort_values("date").groupby("code").isST.last()
close18=df[df.date==last3[-1]].set_index("code").close
def pos60(code,end):
 c=df[(df.code==code)&(df.date<=end)].sort_values("date").close.values[-60:]
 return (c[-1]-c.min())/(c.max()-c.min()) if len(c)>=60 and c.max()>c.min() else None
rows=[]
for code in cand.index:
 rows.append((code,float(close18[code]),float(st.get(code,float("nan"))),pos60(code,last3[-2]),pos60(code,last3[-1])))
print(f"funnel 12-18涨幅>=9.8%={int((piv[last3[-1]]>=0.098).sum())} 前2日无>=9.8%后={len(rows)} st_last=1={sum(1 for r in rows if r[2]==1)} close<3={sum(1 for r in rows if r[1]<3)}")
for label,idx in [("pos60@12-17",3),("pos60@12-18",4)]:
 ok=[r for r in rows if r[2]!=1 and r[1]>=3 and r[idx] is not None and r[idx]<=0.5]
 print(label,f"非ST_last/价>=3/pos<=0.5={len(ok)}",[r[0] for r in sorted(ok,key=lambda x:x[idx])])
print("注: isST非12-18 point-in-time、封板未核实,W4已降级观察/纸面,12-21仅记录低开3-4%触发与否,不下单不报买入")
print("formal_pass=0")
