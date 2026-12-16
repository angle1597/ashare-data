#!/usr/bin/env python3
import pandas as pd, numpy as np, hashlib, os
P="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
print("file",P,"size",os.path.getsize(P))
h=hashlib.sha256()
with open(P,'rb') as f:
    for c in iter(lambda:f.read(1<<20),b''): h.update(c)
print("sha256",h.hexdigest())
df=pd.read_csv(P,dtype={'code':str,'symbol':str,'source':str},parse_dates=['date'])
print("shape",df.shape)
print("columns",list(df.columns))
print("seal_like_columns",[c for c in df.columns if any(k in c.lower() for k in ['limit','seal','halt','suspend','zt','封','停'])])
print("date_min",df.date.min().date(),"date_max",df.date.max().date(),"n_dates",df.date.nunique(),"n_codes",df.code.nunique())
print("dtypes\n",df.dtypes.to_string())
print("nulls\n",df.isna().sum().to_string())
df['year']=df.date.dt.year
df['ret']=df.close/df.prev_close-1
df['ret_high']=df.high/df.prev_close-1
df['ret_low']=df.low/df.prev_close-1
# prefix
df['prefix2']=df.code.str[:2]
print("\n== prefix2 counts ==")
print(df.prefix2.value_counts(dropna=False).to_string())
print("prefix30_rows",int((df.prefix2=='30').sum()),"prefix68_rows",int((df.prefix2=='68').sum()),"prefix60_rows",int((df.prefix2=='60').sum()),"prefix00_rows",int((df.prefix2=='00').sum()),"other_rows",int((~df.prefix2.isin(['60','00','30','68'])).sum()))
print("other_prefix_values",df.loc[~df.prefix2.isin(['60','00','30','68']),'prefix2'].value_counts().to_dict())
print("code_len",df.code.str.len().value_counts().to_dict())
# per year basic
print("\n== per year rows/dates/codes/isST ==")
for y,g in df.groupby('year'):
    print(y,"rows",len(g),"dates",g.date.nunique(),"codes",g.code.nunique(),"isST1",int((g.isST==1).sum()),"isST_missing",int(g.isST.isna().sum()),"vol0",int((g.volume==0).sum()),"amt0",int((g.amount==0).sum()),"vol_missing",int(g.volume.isna().sum()),"amt_missing",int(g.amount.isna().sum()))
print("isST_values",df.isST.value_counts(dropna=False).to_dict())
print("volume<=0",int((df.volume<=0).sum()),"amount<=0",int((df.amount<=0).sum()),"both0",int(((df.volume==0)&(df.amount==0)).sum()))
print("prev_close_missing_or_le0",int((df.prev_close.isna()|(df.prev_close<=0)).sum()))
# limit proxies per year; eps for price equality: relative 1e-9 / absolute 0.001 (prices 2dp)
def stats(g,label):
    approx=g.ret>=0.098
    sealed_proxy=approx & ((g.close-g.high).abs()<=0.001)
    touched_not_close=approx & ((g.close-g.high).abs()>0.001)  # note if ret>=9.8 but close<high
    # intraday touched: high ret>=9.8 but close ret<9.8 (炸板 proxy broader)
    intraday_touch=(g.ret_high>=0.098)
    touch_not_approx=intraday_touch & ~approx
    one_word=(g.open==g.high)&(g.high==g.low)&(g.low==g.close)
    one_word_up=one_word & approx
    one_word_down=one_word & (g.ret<=-0.098)
    down_approx=g.ret<=-0.098
    down_sealed=down_approx & ((g.close-g.low).abs()<=0.001)
    print(f"{label} rows={len(g)} up_approx_9.8={int(approx.sum())} ({approx.mean()*100:.4f}%) sealed_proxy_close_eq_high={int(sealed_proxy.sum())} ({sealed_proxy.sum()/max(approx.sum(),1)*100:.2f}%_of_approx) approx_but_close_lt_high={int(touched_not_close.sum())} intraday_high_touch_9.8={int(intraday_touch.sum())} touch_but_close_lt_9.8={int(touch_not_approx.sum())} one_word_all={int(one_word.sum())} one_word_up={int(one_word_up.sum())} one_word_down={int(one_word_down.sum())} down_approx={int(down_approx.sum())} down_sealed_proxy={int(down_sealed.sum())}")
print("\n== limit-up proxies per year (ALL rows incl ST) ==")
for y,g in df.groupby('year'): stats(g,str(y))
stats(df,"ALL")
print("\n== limit-up proxies per year non-ST (isST=0) ==")
for y,g in df[df.isST==0].groupby('year'): stats(g,str(y))
stats(df[df.isST==0],"ALL_nonST")
print("\n== limit-up proxies per year ST (isST=1) ==")
for y,g in df[df.isST==1].groupby('year'): stats(g,str(y))
if (df.isST==1).any(): stats(df[df.isST==1],"ALL_ST")
# sensitivity thresholds non-ST
print("\n== threshold sensitivity non-ST ret>=thr ==")
g=df[df.isST==0]
for thr in [0.09,0.095,0.098,0.099,0.0995,0.10]:
    print(f"thr={thr:.4f} count={int((g.ret>=thr).sum())}")
print("ret max nonST",g.ret.max(),"ret min nonST",g.ret.min())
print("ret>0.11 nonST",int((g.ret>0.11).sum()),"ret<-0.11 nonST",int((g.ret<-0.11).sum()))
# ST distribution around 5% pre/post 2026-07-06
print("\n== ST ret distribution ==")
st=df[df.isST==1].copy()
for label,g in [("ST_pre_2026-07-06",st[st.date<'2026-07-06']),("ST_from_2026-07-06",st[st.date>='2026-07-06'])]:
    if len(g)==0: print(label,"rows=0"); continue
    print(label,"rows",len(g),"dates",g.date.nunique(),"codes",g.code.nunique(),"date_range",g.date.min().date(),g.date.max().date())
    for lo,hi in [(0.04,0.045),(0.045,0.048),(0.048,0.05),(0.05,0.052),(0.048,0.052),(0.052,0.06),(0.06,0.098),(0.098,9),(-0.052,-0.048),(-9,-0.098)]:
        c=int(((g.ret>=lo)&(g.ret<hi)).sum()); print(f"  ret[{lo},{hi})={c} ({c/len(g)*100:.4f}%)")
    print("  ret>=4.8%",int((g.ret>=0.048).sum()),"ret>=9.8%",int((g.ret>=0.098).sum()),"sealed5_proxy_ret>=4.8&close=high",int(((g.ret>=0.048)&((g.close-g.high).abs()<=0.001)).sum()),"one_word_up5",int(((g.open==g.high)&(g.high==g.low)&(g.low==g.close)&(g.ret>=0.048)).sum()))
    # miss rate if using 9.8 vs 4.8 proxy denominator
    denom=int((g.ret>=0.048).sum()); hit=int((g.ret>=0.098).sum())
    print(f"  miss_9.8_vs_4.8proxy denom={denom} hit={hit} miss={denom-hit} miss_rate={(denom-hit)/denom*100 if denom else float('nan'):.2f}%")
    print("  ret quantiles",g.ret.quantile([0,.01,.05,.5,.95,.99,1]).round(6).to_dict())
# ST per year 4.8
print("\n== ST per year 4.8 vs 9.8 ==")
for y,g in st.groupby('year'):
    d=int((g.ret>=0.048).sum()); hit=int((g.ret>=0.098).sum())
    print(y,"rows",len(g),"ret>=4.8",d,"ret>=9.8",hit,"miss",d-hit,f"miss_rate={(d-hit)/d*100 if d else float('nan'):.2f}%","ret[4.8,5.2)",int(((g.ret>=0.048)&(g.ret<0.052)).sum()))
# non-ST clustering near 10 for comparison
print("\n== non-ST ret near 10% ==")
g=df[df.isST==0]
for lo,hi in [(0.09,0.095),(0.095,0.098),(0.098,0.10),(0.10,0.102),(0.102,9)]:
    c=int(((g.ret>=lo)&(g.ret<hi)).sum()); print(f"ret[{lo},{hi})={c} ({c/len(g)*100:.4f}%)")
# Suspension / gaps: market trading days sorted; per code consecutive records index gap
print("\n== suspension gap audit ==")
dates=sorted(df.date.unique()); didx={d:i for i,d in enumerate(dates)}
df=df.sort_values(['code','date']).copy()
df['didx']=df.date.map(didx)
df['prev_didx']=df.groupby('code')['didx'].shift(1)
df['prev_date']=df.groupby('code')['date'].shift(1)
df['gap']=df.didx-df.prev_didx  # 1 = next trading day
gaps=df[df.gap>1].copy()  # missing at least 1 market day between records; attributed to resume year
gaps['missing_days']=gaps.gap-1
print("market_trading_days",len(dates),"first",pd.Timestamp(dates[0]).date(),"last",pd.Timestamp(dates[-1]).date())
print("gap_segments_gt1",len(gaps),"total_missing_code_days",int(gaps.missing_days.sum()),"codes_with_gap",gaps.code.nunique())
print("gap_missing_days_dist",gaps.missing_days.describe().round(3).to_dict())
for thr in [1,2,5,10,20,60]:
    print(f"segments_missing>={thr}",int((gaps.missing_days>=thr).sum()))
print("per resume-year:")
for y,g in gaps.groupby(gaps.date.dt.year):
    print(y,"segments",len(g),"missing_code_days",int(g.missing_days.sum()),"codes",g.code.nunique(),"max_missing",int(g.missing_days.max()))
print("per prev-year (gap start year):")
for y,g in gaps.groupby(gaps.prev_date.dt.year):
    print(y,"segments",len(g),"missing_code_days",int(g.missing_days.sum()))
print("top20 longest gaps:")
print(gaps.nlargest(20,'missing_days')[['code','prev_date','date','missing_days']].to_string(index=False))
# codes disappearing / appearing (not necessarily halt: delist/new listing / universe entry)
first=df.groupby('code').date.min(); last=df.groupby('code').date.max()
print("codes_first_after_start",int((first>df.date.min()).sum()),"codes_last_before_end",int((last<df.date.max()).sum()))
print("codes_present_last_date",int((last==df.date.max()).sum()),"codes_present_first_date",int((first==df.date.min()).sum()))
# daily row count range (halt proxy at market level, confounded by listings)
daily=df.groupby('date').size()
print("daily_rows min",int(daily.min()),daily.idxmin().date(),"max",int(daily.max()),daily.idxmax().date(),"median",float(daily.median()))
print("daily_rows by year min/median/max:")
for y,g in daily.groupby(daily.index.year): print(y,int(g.min()),float(g.median()),int(g.max()),"ndates",len(g))
# OHLC sanity affecting proxies
print("\n== OHLC sanity ==")
print("high<max(open,close)-0.001",int((df.high<df[['open','close']].max(axis=1)-0.001).sum()))
print("low>min(open,close)+0.001",int((df.low>df[['open','close']].min(axis=1)+0.001).sum()))
print("open/high/low/close <=0 or nan",int((df[['open','high','low','close']]<=0).any(axis=1).sum()),int(df[['open','high','low','close']].isna().any(axis=1).sum()))
print("dup code-date",int(df.duplicated(['code','date']).sum()))
print("source counts",df.source.value_counts(dropna=False).to_dict())
print("source by year:")
print(pd.crosstab(df.year,df.source).to_string())
# isST missing by date tail (known gap)
miss=df[df.isST.isna()]
print("isST_missing_rows",len(miss))
if len(miss): print("isST_missing_date_range",miss.date.min().date(),miss.date.max().date(),"ndates",miss.date.nunique())
amtmiss=df[df.amount.isna()]
print("amount_missing_rows",len(amtmiss))
if len(amtmiss): print("amount_missing_date_range",amtmiss.date.min().date(),amtmiss.date.max().date(),"ndates",amtmiss.date.nunique())
print("DONE exit=0")
