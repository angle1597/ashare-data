import pandas as pd
P="~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df=pd.read_csv(P,usecols=["date","code","close"])
dates=sorted(df.date.unique()); i=dates.index("2026-12-18"); win=dates[i-4:i+1]
clo=df.pivot_table(index="code",columns="date",values="close",aggfunc="last")
ma5=clo[win].mean(axis=1); r18=clo["2026-12-18"]/clo["2026-12-17"]-1
s=pd.DataFrame({"close":clo["2026-12-18"],"ma5":ma5,"r18":r18}).dropna()
above=s[s.close>s.ma5]; below=s[s.close<s.ma5]
print(f"funnel common={len(s)} above_ma5={len(above)} below_ma5={len(below)} win={win}")
print(f"above_r18_median={above.r18.median():.4f} up_share={(above.r18>0).mean():.4f}")
print(f"below_r18_median={below.r18.median():.4f} up_share={(below.r18>0).mean():.4f}")
print("note descriptive_only isST_missing formal_pass=0")
