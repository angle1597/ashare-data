
import pandas as pd
from pathlib import Path
p=Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df=pd.read_csv(p,dtype={'code':str}).sort_values(['code','date'])
df['ret']=df.close/df.prev_close-1; g=df.groupby('code')
df['H60']=g['high'].transform(lambda s:s.rolling(60).max()); df['L60']=g['low'].transform(lambda s:s.rolling(60).min())
df['rp60']=(df.close-df.L60)/(df.H60-df.L60); df['lu']=df.ret>=0.095
for c in ['lu','rp60','isST']: df['prev_'+c]=g[c].shift(1)
df['prev2_lu']=g['lu'].shift(2); df['open_ratio']=df.open/df.prev_close
e=df[(df.date>='2026-01-01')&(df.date<='2026-12-08')]
cand=e[(e.prev_lu==True)&(e.prev2_lu!=True)&(e.prev_close>=3)&(e.prev_rp60<=0.5)&(e.prev_isST==False)]
band=cand[(cand.open_ratio>=0.96)&(cand.open_ratio<=0.97)]
days=e.date.nunique()
print("entry_window 2026-01-01..2026-12-08 trading_days",days,"cand",len(cand),"band_counted",len(band))
print("band_per_day",round(len(band)/days,3),"days_to_50_at_this_rate",round(50/(len(band)/days),1) if len(band) else "unverified")
print("band_by_month",band.groupby(band.date.str[:7]).size().to_dict())
print("verdict: W4 isST齐全期2026年带内可计笔数见上,凑满50判别所需交易日按此速率估算只报计数不调参")
print("formal_pass=0")
