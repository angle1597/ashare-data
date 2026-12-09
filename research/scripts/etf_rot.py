import requests,json,numpy as np,pandas as pd,time
etfs={'510300':'沪深300','510500':'中证500','159915':'创业板','588000':'科创50','512100':'中证1000','510880':'红利','512880':'证券','512010':'医药','512690':'酒','515030':'新能源车','512480':'半导体','518880':'黄金','513100':'纳指','513500':'标普','159920':'恒生','511010':'国债','512800':'银行','512200':'地产'}
D={}
for c,n in etfs.items():
    s=('sh' if c[0] in '5' else 'sz')+c
    try:
        r=requests.get("https://money.finance.sina.com.cn/quotes_service/api/json_v2.php/CN_MarketData.getKLineData",params=dict(symbol=s,scale=240,ma='no',datalen=2000),timeout=20).json()
        d=pd.DataFrame(r);d['close']=d.close.astype(float);D[n]=d.set_index('day').close
    except Exception as e: print(c,e)
    time.sleep(.3)
P=pd.DataFrame(D).sort_index();P=P[P.index>='2019-01-01'];print(P.shape,P.index[0])
P=P.ffill()
ret=P.pct_change()
def bt(L,K,hold=5,cost=0.001,risk=None):
    names=[c for c in P.columns if c!='国债']
    mom=P[names].pct_change(L)
    dates=P.index;eq=[1];w=pd.Series(0,index=names);rs=[]
    for i in range(max(L,60),len(dates)-1):
        if (i-max(L,60))%hold==0:
            m=mom.iloc[i].dropna();top=m.nlargest(K);top=top[top>0]
            nw=pd.Series(0.,index=names);nw[top.index]=1/K
            cost_=abs(nw-w).sum()*cost;w=nw
        else: cost_=0
        r=(ret[names].iloc[i+1].fillna(0)*w).sum()-cost_
        rs.append(r)
    rs=pd.Series(rs,index=dates[max(L,60)+1:]);return rs
def st(rs):
    e=(1+rs).cumprod();y=len(rs)/245
    return f"年化{(e.iloc[-1]**(1/y)-1)*100:.1f}% 回撤{((e/e.cummax()-1).min())*100:.0f}% 夏普{rs.mean()/rs.std()*245**.5:.2f}"
for L in (20,60,120):
  for K in (1,2,3):
    rs=bt(L,K);print(L,K,st(rs),'|样本外2024+',st(rs[rs.index>='2024-01-01']),'|2025+',st(rs[rs.index>='2025-01-01']))
ew=ret.drop(columns='国债').mean(axis=1).iloc[60:];print('等权',st(ew),'|2024+',st(ew[ew.index>='2024-01-01']))
