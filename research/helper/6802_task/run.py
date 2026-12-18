import pandas as pd
P="~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df=pd.read_csv(P,usecols=["date","code","close","volume"])
dates=sorted(df.date.unique()); i=dates.index("2026-12-18"); prev=dates[i-4:i]
vol=df.pivot_table(index="code",columns="date",values="volume",aggfunc="last")
clo=df.pivot_table(index="code",columns="date",values="close",aggfunc="last")
vr=vol["2026-12-18"]/vol[prev].median(axis=1); r18=clo["2026-12-18"]/clo["2026-12-17"]-1
s=pd.DataFrame({"vr":vr,"r18":r18}).dropna(); s=s[s.vr>0]
print(f"funnel common={len(s)} prev4={prev}")
for name,m in [("up_volup",(s.r18>0)&(s.vr>=1.5)),("up_voldown",(s.r18>0)&(s.vr<0.7)),("down_volup",(s.r18<0)&(s.vr>=1.5)),("down_voldown",(s.r18<0)&(s.vr<0.7))]:
    g=s[m]; print(f"{name} n={len(g)} share={len(g)/len(s):.4f} r18_median={g.r18.median() if len(g) else float('nan'):.4f}")
print(f"vr_median={s.vr.median():.4f}")
print("note descriptive_only amount_missing_shares_only isST_missing formal_pass=0")
