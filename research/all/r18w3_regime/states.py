# 任务1：市场状态 -> 下5/20日 主板等权 与 冷门反弹池 收益（t日收盘定状态，t+1收盘入场）
import numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
P=np.load('prep.npz',allow_pickle=True); g=lambda k:P[k]
days=g('days');LI=g('LI');IDX=g('IDX');mret=g('mret');T=len(days)
POOL=g('POOL');LU=g('LU')
def rp(x,w=250):  # 滚动分位（含当日，只用过去）
    o=np.full(len(x),np.nan)
    for t in range(60,len(x)):
        a=x[max(0,t-w+1):t+1];a=a[np.isfinite(a)];o[t]=(a<x[t]).mean()+0.5*(a==x[t]).mean()
    return o
def feats():
    F={}
    ma20=pd.Series(IDX).rolling(20).mean().values;ma60=pd.Series(IDX).rolling(60).mean().values
    F['ma']=np.where(IDX>ma20,'>MA20','<MA20').astype(object)+np.where(IDX>ma60,'&>MA60','&<MA60')
    adv=pd.Series(g('adv')).rolling(20).sum().values;dec=pd.Series(g('dec')).rolling(20).sum().values
    F['adr20_v']=adv/dec
    net=(g('nUP')-g('nDN')).astype(float);F['net_v']=net
    F['panic']=np.where(g('nDN')>=50,'跌停>=50','否')
    F['amtp_v']=rp(g('amt'))
    vol=pd.Series(mret).rolling(20).std().values;F['volp_v']=rp(vol)
    F['ylu_v']=g('yLU')
    F['ret20_v']=IDX/np.roll(IDX,20)-1
    return F
def bucket(F):
    B={}
    B['均线位置']=F['ma']
    B['20日涨跌家数比']=pd.cut(F['adr20_v'],[0,0.8,1.0,1.25,99],labels=['<0.8','0.8-1','1-1.25','>1.25']).astype(str)
    B['涨停-跌停家数']=pd.cut(F['net_v'],[-9999,-30,0,30,80,9999],labels=['<-30','-30~0','0~30','30~80','>80']).astype(str)
    B['跌停>=50恐慌']=F['panic']
    B['成交额分位(250日)']=pd.cut(F['amtp_v'],[-1,0.2,0.5,0.8,2],labels=['<20%','20-50%','50-80%','>80%']).astype(str)
    B['波动率分位(250日)']=pd.cut(F['volp_v'],[-1,0.2,0.5,0.8,2],labels=['<20%','20-50%','50-80%','>80%']).astype(str)
    B['昨日涨停今日表现']=pd.cut(F['ylu_v'],[-1,-0.02,0,0.02,0.04,1],labels=['<-2%','-2~0%','0~2%','2~4%','>4%']).astype(str)
    return B
def fwd(h):
    fi=np.full(T,np.nan);fp=np.full(T,np.nan)
    for t in range(T-1-h):
        e=t+1;fi[t]=IDX[e+h]/IDX[e]-1
        m=POOL[t]&~LU[e]
        if m.any(): fp[t]=np.mean(LI[e+h,m]/LI[e,m]-1)
    return fi,fp
if __name__=='__main__':
    F=feats();B=bucket(F)
    np.savez('feats.npz',**{k:v for k,v in F.items()})
    s=(days>='2021-01-01')&(days<='2026-11-30')
    yr=np.array([d[:4] for d in days])
    fi5,fp5=fwd(5);fi20,fp20=fwd(20)
    out=[]
    def row(name,lab,m):
        r=dict(状态=name,档=lab,天数=int(m.sum()),
          指数5均=np.nanmean(fi5[m]),指数5中=np.nanmedian(fi5[m]),指数20均=np.nanmean(fi20[m]),指数20中=np.nanmedian(fi20[m]),
          池5均=np.nanmean(fp5[m]),池5中=np.nanmedian(fp5[m]),池20均=np.nanmean(fp20[m]),池20中=np.nanmedian(fp20[m]))
        py=[];pi=[]
        for y in ['2021','2022','2023','2024','2025','2026']:
            mm=m&(yr==y)
            py.append(np.nanmean(fp5[mm]) if mm.sum()>=3 else np.nan);pi.append(np.nanmean(fi5[mm]) if mm.sum()>=3 else np.nan)
        r['池5分年']=' '.join('—' if np.isnan(x) else f'{x*100:+.1f}' for x in py)
        r['指数5分年']=' '.join('—' if np.isnan(x) else f'{x*100:+.1f}' for x in pi)
        r['池5正年']=int(np.nansum(np.array(py)>0));r['指数5正年']=int(np.nansum(np.array(pi)>0))
        out.append(r)
    row('全部','—',s)
    for k,v in B.items():
        for lab in sorted(set(v[s])):
            if lab=='nan': continue
            row(k,lab,s&(v==lab))
    df=pd.DataFrame(out)
    for c in df.columns:
        if c[-1] in '均中': df[c]=(df[c]*100).round(2)
    df.to_csv('states.csv',index=False)
    pd.set_option('display.width',250);pd.set_option('display.max_columns',30)
    print(df.to_string(index=False))
