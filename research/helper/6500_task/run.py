import pandas as pd, hashlib
from pathlib import Path
p=Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
print("input",p)
print("input_sha256",hashlib.sha256(p.read_bytes()).hexdigest())
df=pd.read_csv(p,dtype={'code':str}).sort_values(['code','date'])
print("rows",len(df),"date_range",df.date.min(),df.date.max())
df['ret']=df.close/df.prev_close-1
g=df.groupby('code')
df['H60']=g['high'].transform(lambda s:s.rolling(60).max())
df['L60']=g['low'].transform(lambda s:s.rolling(60).min())
df['rp60']=(df.close-df.L60)/(df.H60-df.L60)
df['lu']=df.ret>=0.095
for c in ['lu','rp60','isST']:
    df['prev_'+c]=g[c].shift(1)
df['prev2_lu']=g['lu'].shift(2)
df['open_ratio']=df.open/df.prev_close
e=df[(df.date>='2026-12-14')&(df.date<='2026-12-17')]
tot_cand=tot_band=0
for d,sub in e.groupby('date'):
    cand=sub[(sub.prev_lu==True)&(sub.prev2_lu!=True)&(sub.prev_close>=3)&(sub.prev_rp60<=0.5)]
    band=cand[(cand.open_ratio>=0.96)&(cand.open_ratio<=0.97)]
    tot_cand+=len(cand); tot_band+=len(band)
    print(d,"rows",len(sub),"cand_priceonly",len(cand),"band_priceonly",len(band),
          "band_codes",list(band.code),
          "cand_signal_isST_missing",int(cand.prev_isST.isna().sum()))
print("entry_window 2026-12-14..2026-12-17 (12-18 daily not on disk at 09:07)")
print("total_cand_priceonly",tot_cand,"total_band_priceonly",tot_band)
print("verifiable_signals 0 (signal-day isST missing for all candidates, fail-closed; price-only band hit not counted)")
print("judge_threshold 50 remaining 50")
print("verdict: 92项判别进度0/50,价格口径带内1笔(2026-12-16 600403)因isST缺口不可计入,未满只报进度不调参不报净均值")
print("formal_pass=0")
