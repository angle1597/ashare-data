import os, pandas as pd
# 机制: W4原定义rp60取涨停日(t-1)值,6722双时点须溯源定版防12-21事后挑口径;只查既有定义并按原式重算候选,纸面观察不下单
P=os.environ.get("ASHARE_DAILY", os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"))
df=pd.read_csv(P,dtype={"code":str},parse_dates=["date"]); df["code"]=df["code"].str.zfill(6)
dates=sorted(df.date.dt.strftime("%Y-%m-%d").unique()); d18,d17,d16=dates[-1],dates[-2],dates[-3]
print(f"dates last3={d16},{d17},{d18}")
d=df[df.date.dt.strftime("%Y-%m-%d").isin([d16,d17,d18])].copy(); d["pct"]=d.close/d.prev_close-1
piv=d.pivot_table(index="code",columns=d.date.dt.strftime("%Y-%m-%d"),values="pct")
st=df[df.isST.notna()].sort_values("date").groupby("code").isST.last()
close18=df[df.date==d18].set_index("code").close
def rp60(code,end,kind):
    g=df[(df.code==code)&(df.date<=end)].sort_values("date").tail(60)
    if len(g)<60: return None
    if kind=="orig": lo,hi=g.low.min(),g.high.max()   # 28/44轮: (C-L60)/(H60-L60),H60/L60含当日
    else: lo,hi=g.close.min(),g.close.max()           # 6722近似: 收盘极值
    return (g.close.iloc[-1]-lo)/(hi-lo) if hi>lo else None
# 原W4: LU[t-1](R>=0.095) & ~LU[t-2]; t=12-21,t-1=12-18,t-2=12-17
cand=piv[(piv[d18]>=0.095)&(piv[d17]<0.095)]
rows=[]
for code in cand.index:
    rows.append(dict(code=code,close=float(close18[code]),st_last=float(st.get(code,float("nan"))),
        rp_orig_1218=rp60(code,d18,"orig"),rp_close_1218=rp60(code,d18,"close"),rp_close_1217=rp60(code,d17,"close")))
print(f"funnel 原式 LU12-18(R>=0.095)&非LU12-17={len(rows)} (6722严式>=9.8%且前2日无=39)")
for label,key in [("原式rp60@12-18(H/L极值)","rp_orig_1218"),("6722收盘极值@12-18","rp_close_1218"),("6722收盘极值@12-17","rp_close_1217")]:
    ok=[r for r in rows if r["st_last"]!=1 and r["close"]>=3 and r[key] is not None and r[key]<=0.5]
    print(label,f"非ST_last/价>=3/<=0.5={len(ok)}",[r["code"] for r in sorted(ok,key=lambda x:x[key])])
diff=[r["code"] for r in rows if r["st_last"]!=1 and r["close"]>=3 and r["rp_close_1217"] is not None and r["rp_close_1217"]<=0.5
      and not (r["rp_orig_1218"] is not None and r["rp_orig_1218"]<=0.5)]
print("6722@12-17入选但原式不入选=",diff)
print("定义证据: 18w-work/44_w4_executability_prereg.md W4规则段 rp60含t-1当日; 44_w4_executability.py rp60[t-1]<=0.5; 28_borrowed_methods.py:446 rp60[t-1]<=0.5; 35_n_shape_prereg.md:14 rp60[T-1]取涨停日")
print("注: isST为最后已知非12-18 PIT(缺口25526行)未核实,封板未核实,W4降级观察/纸面,12-21仅记录开盘比[0.96,0.97]触发,不下单")
print("formal_pass=0")
