from engine import F,IDX,SIGMA,nDN
import numpy as np,pandas as pd
ma20=pd.Series(IDX).rolling(20).mean().values;ma60=pd.Series(IDX).rolling(60).mean().values
adr=F['adr20_v'];net=F['net_v'];volp=F['volp_v'];amtp=F['amtp_v'];ylu=F['ylu_v'];r20=F['ret20_v']
nz=lambda x:np.nan_to_num(x,nan=0.5)
COND={
 '全时持股':np.ones(len(IDX),bool),
 '均线:非(<MA20且>MA60)':~((IDX<ma20)&(IDX>ma60)),
 '均线:>MA20':IDX>ma20,
 '均线:>MA60':IDX>ma60,
 '均线:<MA60或>MA20':(IDX<ma60)|(IDX>ma20),
 '涨跌比>1':adr>1,
 '涨跌比非0.8~1':~((adr>=0.8)&(adr<1)),
 '涨停-跌停非0~30':~((net>=0)&(net<30)),
 '涨停-跌停>=30或<0':(net>=30)|(net<0),
 '波动分位非50~80%':~((nz(volp)>0.5)&(nz(volp)<=0.8)),
 '波动分位>50%':nz(volp)>0.5,
 '波动分位<80%':nz(volp)<=0.8,
 '成交额分位>50%':nz(amtp)>0.5,
 '成交额分位>20%':nz(amtp)>0.2,
 '昨涨停今>0':np.nan_to_num(ylu)>0,
 '指数20日涨幅>0':r20>0,
}
def mk(name,wfav=1.0,wun=0.0):
    c=COND[name];return lambda t:wfav if c[t] else wun
def voltarget(tgt):
    return lambda t:float(min(1.0,tgt/SIGMA[t])) if np.isfinite(SIGMA[t]) else 1.0
COND['涨停-跌停非0~30且波动非50~80%']=COND['涨停-跌停非0~30']&COND['波动分位非50~80%']
COND['涨停-跌停非0~30或波动非50~80%']=COND['涨停-跌停非0~30']|COND['波动分位非50~80%']
