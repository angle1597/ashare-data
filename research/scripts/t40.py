import pandas as pd,numpy as np
src=open('t29c.py').read().split("S=ap(S)")[0]
exec(src)
S=ap(S)
d=pd.read_parquet('cache/daily_bs.parquet',columns=['date','code','close','turn'])
d['c6']=d.code.str[3:]
piv_t=d.pivot_table(index='date',columns='c6',values='turn')
piv_c=d.pivot_table(index='date',columns='c6',values='close')
t20=piv_t.rolling(20,min_periods=12).mean()
f=pd.read_parquet('cache/fin_bs.parquet');f['c6']=f.code.str[3:]
f['epsTTM']=pd.to_numeric(f.epsTTM,errors='coerce');f['pubDate']=f.pubDate.astype(str);f=f.sort_values('pubDate')
def eps(code,date):
    g=f[(f.c6==code)&(f.pubDate<=date)]
    return g.epsTTM.iloc[-1] if len(g) else np.nan
rows=[]
for _,r in S.iterrows():
    dt=days[r.t0-1][:10]
    if dt not in t20.index or r.code not in t20.columns: continue
    col=t20.loc[dt];tv=col.get(r.code,np.nan)
    tp=(col.dropna()<tv).mean() if np.isfinite(tv) else np.nan
    rows.append(dict(**r.to_dict(),tp=tp,px=piv_c.loc[dt].get(r.code,np.nan),eps=eps(r.code,dt)))
X=pd.DataFrame(rows);print('S',len(S),'匹配',len(X))
def run(m,label):stat(X[m],label)
run(X.ap<9,'冷门池(全)')
run(X.ap<0.2,'冷门∩额后20%')
run((X.ap<0.2)&(X.tp<0.3),'额20%∩换手后30%')
run((X.ap<0.2)&(X.tp>=0.3),'额20%∩换手非后30%')
run((X.ap<0.2)&(X.px>=3),'额20%∩收盘≥3')
run((X.ap<0.2)&(X.px<3),'额20%∩收盘<3')
run((X.ap<0.2)&(X.eps>0),'额20%∩eps>0')
run((X.ap<0.2)&(X.eps<=0),'额20%∩eps<=0')
run((X.ap<0.2)&(X.px>=3)&(X.eps>0),'额20%∩≥3∩eps>0')
run((X.ap<0.2)&(X.px>=3)&(X.eps>0)&(X.tp<0.3),'额20%∩≥3∩eps>0∩换手后30%')
run((X.ap<0.3)&(X.px>=3)&(X.eps>0),'额30%∩≥3∩eps>0')
run((X.ap<9)&(X.px>=3)&(X.eps>0)&(X.tp<0.3),'冷门∩≥3∩eps>0∩换手后30%')
