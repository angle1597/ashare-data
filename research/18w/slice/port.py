# 组合回测：k个独立仓位槽（每槽1/k资金），t收盘出信号 → t+1收盘买（t+1涨停≥9.5%买不进则该槽当日空着、次日再挑），
# 持H个交易日后收盘卖，跌停(≤-9.5%)/停牌顺延；退市/长期停牌按最后收盘价清算（偏乐观）。
# 信号内选股：随机（多次模拟，起始日随机偏移=任意日入场）或确定性排序。两档往返成本同时记账。
import numpy as np, pandas as pd, json, sys, itertools
d=np.load('/workspace/work/ashare/cache/full5.npz',allow_pickle=True)
C=d['C'].astype(float);days=np.array([str(x)[:10] for x in d['days']]);T,N=C.shape
CF0=pd.DataFrame(C).ffill().values
R=np.full_like(C,np.nan);R[1:]=C[1:]/CF0[:-1]-1          # 相对上一有效收盘（含复牌跳空）
R0=np.where(np.abs(np.nan_to_num(R))>0.25,0.0,np.nan_to_num(R))   # |日收益|>25%视为复权错误，收益置0
P=np.cumprod(1+R0,axis=0);P[~np.isfinite(C)]=np.nan
C=P                                                   # 清洗后的价格序列（只用于记账，刻度无关）
CF=pd.DataFrame(C).ffill().values
LUb=np.nan_to_num(R)>=0.095; LDs=np.nan_to_num(R)<=-0.095
S0=np.where(days>='2021-01-04')[0][0];E0=np.where(days<='2026-11-30')[0][-1]
df=pd.read_pickle('panel_daily.pkl')
df['amtq']=df.groupby('t').amt20.rank(pct=True)
MAXR=pd.DataFrame(np.abs(np.nan_to_num(R))).rolling(120,min_periods=60).max().values
df['stp']=MAXR[df.t.values,df.i.values]<=0.052   # 疑似ST：120日内单日涨跌幅从未超过5.2%
def signals(m,key=None):
    s=df[m.values] if hasattr(m,'values') else df[m]
    out={}
    kk=s[key].values if key else np.zeros(len(s))
    for t,i,k in zip(s.t.values,s.i.values,kk): out.setdefault(int(t),[]).append((k,int(i)))
    return {t:[i for _,i in sorted(v)] for t,v in out.items()}
DEADV=1.0
def run(sig,k,H,start,end,seed,costs=(0.0,0.0025,0.005),rand=True):
    rng=np.random.default_rng(seed)
    nc=len(costs);val=np.full((k,nc),1.0/k);units=np.zeros((k,nc));held=[-1]*k;ent=[0]*k;pend=[None]*k
    curve=np.zeros((end-start+1,nc));ntr=0;nfail=0;ndead=0
    off=rng.integers(0,H) if rand else 0
    for t in range(start,end+1):
        # 1) 收盘：执行昨天的买入挂单
        for j in range(k):
            if pend[j] is not None and held[j]<0:
                i=pend[j];pend[j]=None
                if np.isfinite(C[t,i]) and not LUb[t,i]:
                    units[j]=val[j]*(1-np.array(costs)/2)/C[t,i];held[j]=i;ent[j]=t;ntr+=1
                else: nfail+=1
        # 2) 收盘：到期卖出（T+1已满足，H>=1）
        for j in range(k):
            i=held[j]
            if i>=0 and t-ent[j]>=H:
                dead=not np.isfinite(C[t:min(t+60,T),i]).any()
                if (np.isfinite(C[t,i]) and not LDs[t,i]) or dead:
                    px=CF[t,i]
                    if dead and not np.isfinite(C[t,i]): px=px*DEADV;ndead+=1
                    val[j]=units[j]*px*(1-np.array(costs)/2);held[j]=-1
        # 3) 收盘：空槽挑信号，挂次日收盘买单
        if t<end and t-start>=off:
            cand=sig.get(t,[])
            if cand:
                busy=set(held)|set(p for p in pend if p is not None)
                pool=[i for i in cand if i not in busy]
                if rand and pool: pool=list(rng.permutation(pool))
                for j in range(k):
                    if held[j]<0 and pend[j] is None and pool: pend[j]=pool.pop(0)
        for j in range(k):
            if held[j]>=0: curve[t-start]+=units[j]*CF[t,held[j]]
            else: curve[t-start]+=val[j]
    run.ndead=ndead
    return curve,ntr,nfail
def stats(curve,start):
    v=curve/curve[0] if curve[0]>0 else curve
    dd=np.min(v/np.maximum.accumulate(v)-1)
    yrs={}
    y=np.array([x[:4] for x in days[start:start+len(v)]]);prev=1.0
    for yy in sorted(set(y)):
        m=y==yy;yrs[yy]=v[m][-1]/prev-1;prev=v[m][-1]
    return v[-1],dd,yrs
SPLIT=np.where(days>='2024-01-02')[0][0]
def evaluate(sig,k,H,nsim=30,rand=True):
    res={}
    for nm,(a,b) in {'full':(S0,E0),'p1':(S0,SPLIT-1),'p2':(SPLIT,E0)}.items():
        fins=[];dds=[];yl=[];nd=[]
        for s in range(nsim if rand else 1):
            cv,ntr,nf=run(sig,k,H,a,b,seed=s,rand=rand);nd.append(run.ndead)
            for ci in range(3):
                f,dd,yrs=stats(cv[:,ci],a)
                fins.append((ci,f));dds.append((ci,dd));
                if nm=='full': yl.append((ci,yrs))
        r={}
        for ci,cn in enumerate(['c0','c25','c50']):
            F=np.array([f for c,f in fins if c==ci]);D=np.array([x for c,x in dds if c==ci])
            r[cn]=dict(med=float(np.median(F)),p10=float(np.percentile(F,10)),p90=float(np.percentile(F,90)),dd_med=float(np.median(D)))
            if nm=='full':
                Y=pd.DataFrame([y for c,y in yl if c==ci]);r[cn]['years_med']={k_:float(v) for k_,v in Y.median().items()}
        r['ntr']=ntr;r['ndead_mean']=float(np.mean(nd));res[nm]=r
    return res
if __name__=='__main__':
    which=sys.argv[1]
    Bstar=lambda dd=-0.55,reb=0.08,amt=0.3:(df.off_hi120<=-0.25)&(df.dd120<=dd)&(df.reb20>=reb)&(df.amtq<=amt)
    Braw=(df.dd120<=-0.35)&(df.off_hi120<=-0.25)&(df.reb20>=0.08)&~((df.lu5>=2)|((df.lu10>=1)&(df.r20>=0.30)))&~(df.gap>=0.03)
    ALL=pd.Series(True,index=df.index)
    out={}
    if which=='main':
        cfgs={'Bstar':signals(Bstar()),'Braw':signals(Braw),'ALL':signals(ALL)}
        for nm,sig in cfgs.items():
            for k,H in itertools.product([1,3,5],[3,5,10]):
                out[f'{nm}|k{k}|H{H}']=evaluate(sig,k,H,nsim=20 if nm!='ALL' else 10);print(nm,k,H,{p:round(out[f'{nm}|k{k}|H{H}'][p]['c50']['med'],2) for p in ['full','p1','p2']},flush=True)
    elif which in ('mainB','mainBraw','mainALL'):
        nm={'mainB':'Bstar','mainBraw':'Braw','mainALL':'ALL'}[which];sig=signals({'Bstar':Bstar(),'Braw':Braw,'ALL':ALL}[nm])
        grid=itertools.product([1,3,5],[3,5,10]) if nm!='ALL' else [(3,5),(5,5),(3,10),(5,10),(1,10)]
        for k,H in grid:
            out[f'{nm}|k{k}|H{H}']=evaluate(sig,k,H,nsim=20 if nm!='ALL' else 8);print(nm,k,H,{p:round(out[f'{nm}|k{k}|H{H}'][p]['c50']['med'],2) for p in ['full','p1','p2']},flush=True)
    elif which=='risk':  # 剔除疑似ST；退市按0清算
        sig=signals(Bstar()&~df.stp)
        for k,H in [(1,10),(3,10),(5,10),(5,5)]:
            kk=f'Bstar_noST|k{k}|H{H}';out[kk]=evaluate(sig,k,H,nsim=20);print(kk,{p:round(out[kk][p]['c50']['med'],2) for p in ['full','p1','p2']},flush=True)
        globals()['DEADV']=0.0;sig=signals(Bstar())
        for k,H in [(1,10),(3,10),(5,10),(5,5)]:
            kk=f'Bstar_dead0|k{k}|H{H}';out[kk]=evaluate(sig,k,H,nsim=20);print(kk,{p:round(out[kk][p]['c50']['med'],2) for p in ['full','p1','p2']},out[kk]['full']['ndead_mean'],flush=True)
        print('ST proxy share in Bstar',float(df[Bstar()].stp.mean()))
    elif which=='ctrl':   # 对照：只取Bstar有信号的日子里的全体/低成交额股票；以及全期低成交额
        bd=set(df[Bstar()].t.unique())
        onday=df.t.isin(bd)
        for nm,m in [('sameday_all',onday),('sameday_lowamt',onday&(df.amtq<=0.3)),('lowamt_all',df.amtq<=0.3),('deepdd_noamt',(df.off_hi120<=-0.25)&(df.dd120<=-0.55)&(df.reb20>=0.08))]:
            sig=signals(m)
            for k,H in [(1,10),(3,10),(5,10)]:
                kk=f'{nm}|k{k}|H{H}';out[kk]=evaluate(sig,k,H,nsim=8);print(kk,{p:round(out[kk][p]['c50']['med'],2) for p in ['full','p1','p2']},flush=True)
    elif which=='nb':   # 参数±一档
        for dd,reb,amt in [(-0.45,0.08,0.3),(-0.65,0.08,0.3),(-0.55,0.05,0.3),(-0.55,0.12,0.3),(-0.55,0.08,0.2),(-0.55,0.08,0.4)]:
            sig=signals(Bstar(dd,reb,amt))
            for k,H in [(3,5),(5,5),(3,10),(5,10)]:
                key=f'dd{dd}|reb{reb}|amt{amt}|k{k}|H{H}';out[key]=evaluate(sig,k,H,nsim=15);print(key,{p:round(out[key][p]['c50']['med'],2) for p in ['full','p1','p2']},flush=True)
    elif which=='det':  # 确定性排序：成交额最低优先 / 跌幅最深优先
        for key_ in ['amtq','dd120']:
            sig=signals(Bstar(),key=key_)
            for k,H in itertools.product([1,3,5],[3,5,10]):
                kk=f'Bstar_sort_{key_}|k{k}|H{H}';out[kk]=evaluate(sig,k,H,rand=False);print(kk,{p:round(out[kk][p]['c50']['med'],2) for p in ['full','p1','p2']},flush=True)
    json.dump(out,open(f'port_{which}.json','w'),ensure_ascii=False,indent=1)
