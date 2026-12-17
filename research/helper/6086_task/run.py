import pandas as pd, os, datetime, hashlib
base=os.path.expanduser("~/workspace/18w-work/data")
for name in ["fin_bs.csv.gz","fin_bs.parquet"]:
    p=os.path.join(base,name); st=os.stat(p)
    h=hashlib.sha256(open(p,'rb').read()).hexdigest()[:16]
    print(name,"bytes",st.st_size,"mtime",datetime.datetime.fromtimestamp(st.st_mtime).isoformat(),"sha256[:16]",h)
print("note: pyarrow/fastparquet unavailable in this env; parquet not directly read, csv.gz is measured source")
df=pd.read_csv(os.path.join(base,"fin_bs.csv.gz"),low_memory=False)
df['pubDate']=pd.to_datetime(df['pubDate']); df['statDate']=pd.to_datetime(df['statDate'])
print("rows",len(df),"cols",list(df.columns),"codes",df['code'].nunique())
print("pubDate min/max",df['pubDate'].min().date(),df['pubDate'].max().date())
print("statDate min/max",df['statDate'].min().date(),df['statDate'].max().date())
print("epsTTM nonnull",int(df['epsTTM'].notna().sum()))
g=df.groupby(df['statDate'].dt.strftime('%Y-%m-%d')).agg(rows=('code','size'),codes=('code','nunique'),pub_min=('pubDate','min'),pub_max=('pubDate','max'))
print("last 6 stat periods:\n",g.tail(6).to_string())
print("pubDate>=2026-11-01 rows",int((df['pubDate']>='2026-11-01').sum()))
print(df[df['pubDate']>='2026-10-01'].groupby(df['statDate'].dt.strftime('%Y-%m-%d')).size().to_string())
# 548 signal: same code sorted statDate, prev epsTTM<0 curr>0, stat month in 3,6,9, earliest pub per code+stat
d=df.sort_values(['code','statDate','pubDate']).drop_duplicates(['code','statDate'],keep='first').copy()
d['prev_eps']=d.groupby('code')['epsTTM'].shift(1)
sig=d[(d['prev_eps']<0)&(d['epsTTM']>0)&(d['statDate'].dt.month.isin([3,6,9]))].copy()
print("548 raw sign-flip signals (all years)",len(sig))
print(sig.groupby(sig['statDate'].dt.strftime('%Y-%m-%d')).size().tail(8).to_string())
print("sig pubDate max",sig['pubDate'].max().date(),"sig statDate max",sig['statDate'].max().date())
print("sig pubDate>2026-11-30 (post backtest window)",int((sig['pubDate']>'2026-11-30').sum()))
print("sig pubDate>2026-11-02",int((sig['pubDate']>'2026-11-02').sum()))
print("latest 5 signals:\n",sig.sort_values('pubDate').tail(5)[['code','pubDate','statDate','prev_eps','epsTTM']].to_string(index=False))
# disclosure lag for Q1 (stat Mar) historically, to date next window
q1=d[d['statDate'].dt.month==3].copy(); q1['lag']=(q1['pubDate']-q1['statDate']).dt.days
print("Q1 pub lag days: median",q1['lag'].median(),"p90",q1['lag'].quantile(.9),"max",q1['lag'].max())
print(q1.groupby(q1['statDate'].dt.year)['pubDate'].agg(['min','max','count']).tail(4).to_string())
print("today_ref 2026-12-17; days since max pubDate",(pd.Timestamp('2026-12-17')-df['pubDate'].max()).days)
print("formal_pass=0 HOLD")
