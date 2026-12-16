#!/usr/bin/env python3
"""5535 退市股与ST摘帽边界样本复核: 三线(62/548/632)事件/候选池边界计数.
信号构造逐字复用冻结脚本 18w-work/{62_ld_nextday_stabilize,548_qturn_lowcold,
632_bidincseq_lowcold}.py 的信号段; 只审计计数, 不重跑经济量, formal_pass=0.
口径: 面板 cache_full5_v2 (1500x3446) + bs_aligned_v2 isST (PIT).
退市代理: 9y面板 cache_full5_9y 中末次有限收盘 < 面板末日 (官方退市名单未核实;
5406口径203只与本代理252只不一致, 见report). 曾ST=入场前 isST 任一为真
(面板始2020-09-28, 此前ST史未核实). 持仓窗: 62 en..en+5, 548/632 en..en+4.
"""
import bisect, datetime as dt, glob
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

W='/home/hatch/workspace/18w-work'; DATA=W+'/data'
ANN='/home/hatch/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified'
d=np.load(f'{DATA}/cache_full5_v2.npz'); O,C=d['O'].astype(float),d['C'].astype(float)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
T,N=C.shape; assert (T,N)==(1500,3446)
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
day_idx={x:i for i,x in enumerate(days)}; code_idx={}
for i,s in enumerate(syms): code_idx.setdefault(s[-6:],i)
Cf=C.copy()
for t in range(1,T):
    m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
s=days.index('2021-01-04'); e=days.index('2026-11-30')
print(f'PANEL v2 {days[0]}..{days[-1]} T={T} N={N} isST_true={int(isST.sum())}')

# 退市代理 (9y)
z9=np.load(f'{DATA}/cache_full5_9y.npz'); C9=z9['C']
assert list(z9['syms'])==syms
fin9=np.isfinite(C9)
last9=np.where(fin9.any(0), C9.shape[0]-1-np.argmax(fin9[::-1],axis=0), -1)
delist_proxy=(last9>=0)&(last9<C9.shape[0]-1)
print(f'DELIST_PROXY 9y {z9["days"][0]}..{z9["days"][-1]} never_finite={int((last9<0).sum())} last_finite<末日 n={int(delist_proxy.sum())} (5406口径203, 官方名单未核实)')
everST_cum=np.maximum.accumulate(isST,axis=0)  # everST_cum[t]=isST[:t+1].any

def audit(name, pool, buyable, hold_span):
    """pool/buyable: list of (en,i); hold_span: ex-en"""
    def cnt(ev):
        ev=list(ev); uniq=len({i for _,i in ev})
        ever=sum(1 for en,i in ev if en>0 and everST_cum[en-1,i])
        recent60=sum(1 for en,i in ev if isST[max(0,en-60):en,i].any() and not isST[en,i])
        st_en=sum(1 for en,i in ev if isST[en,i])
        become=sum(1 for en,i in ev if not isST[en,i] and isST[en+1:en+hold_span+1,i].any())
        nofin_hold=sum(1 for en,i in ev if not np.isfinite(C[en+1:en+hold_span+1,i]).any())
        delist_ev=sum(1 for en,i in ev if delist_proxy[i])
        delist_uniq=len({i for _,i in ev if delist_proxy[i]})
        ever_uniq=len({i for en,i in ev if en>0 and everST_cum[en-1,i]})
        return dict(n=len(ev),uniq=uniq,st_en=st_en,everST_before=ever,everST_uniq=ever_uniq,
                    recent60_zhai=recent60,becomeST_hold=become,nofin_hold=nofin_hold,
                    delist_proxy_ev=delist_ev,delist_proxy_uniq=delist_uniq)
    p,bu=cnt(pool),cnt(buyable)
    print(f'{name} POOL {p}')
    print(f'{name} BUYABLE {bu}')
    return p,bu

# ---- 62: filt池(1647,含ST/低价) -> raw信号1465 -> gridA buyable1463 ----
pool62=[]; raw62=[]
for t in range(max(s,310),e+1):
    if t+1>=T: continue
    fin=np.isfinite(C[t])&(C[t]>0)&np.isfinite(C[t-1])&(C[t-1]>0)
    ld=fin&(R[t-1]<=-0.095)&(R[t-2]>-0.095)
    stab=ld&(R[t]>=0.01)&(R[t]<=0.05)
    Cw=C[t-59:t+1]; cmin=np.nanmin(Cw,axis=0); cmax=np.nanmax(Cw,axis=0)
    pos=np.where(cmax>cmin,(C[t]-cmin)/np.where(cmax>cmin,cmax-cmin,np.nan),np.nan)
    filt=stab&np.isfinite(pos)&(pos<=0.30)
    for i in np.where(filt)[0]: pool62.append((t+1,int(i)))  # en=t+1
    sel=np.where(filt&(~isST[t])&(C[t]>=3))[0]
    for i in sel: raw62.append((t+1,int(i)))
print(f'62 FUNNEL filt={len(pool62)} raw={len(raw62)} filt_ST_at_sig={sum(1 for en,i in pool62 if isST[en-1,i])} filt_ST_at_en={sum(1 for en,i in pool62 if isST[en,i])} filt_price<3={sum(1 for en,i in pool62 if C[en-1,i]<3)}')
assert len(pool62)==1647 and len(raw62)==1465
# gridA buyable: finite open, not ST en, not sealed, exit ok (defer<=60)
sell=np.isfinite(C)&(R>-0.095)
nxt=np.full((T,N),T-1,dtype=np.int32); cur=np.full(N,T-1,dtype=np.int32)
for t in range(T-1,-1,-1):
    cur=np.where(sell[t],t,cur); nxt[t]=cur
def exit_ok(ex_tgt,i):
    ex=min(int(nxt[min(ex_tgt,T-1),i]),min(ex_tgt+60,T-1))
    return ex<T and np.isfinite(C[ex,i]) and R[ex,i]>-0.095
buy62=[(en,i) for en,i in raw62 if np.isfinite(O[en,i]) and not isST[en,i]
       and not (O[en,i]>=1.095*Cf[en-1,i] or O[en,i]<=0.905*Cf[en-1,i]) and exit_ok(en+5,i)]
print(f'62 buyable_gridA={len(buy62)} (log1463 incl lot0)')
audit('62',pool62,buy62,5)

# ---- 548 ----
fin=pd.read_csv(f'{DATA}/fin_bs.csv.gz',dtype={'code':str}).dropna(subset=['epsTTM','pubDate','statDate'])
fin['statDate']=pd.to_datetime(fin.statDate); fin['pubDate']=pd.to_datetime(fin.pubDate)
fin=fin.sort_values(['code','statDate','pubDate']).drop_duplicates(subset=['code','statDate'],keep='first')
fin['eps_prev']=fin.groupby('code').epsTTM.shift(1)
m=fin[(fin.statDate.dt.month.isin([3,6,9]))&(fin.epsTTM>0)&(fin.eps_prev<0)].sort_values('pubDate').drop_duplicates(subset=['code','statDate'],keep='first')
allr=m.assign(code=m.code.str[-6:],signal_date=m.pubDate.dt.strftime('%Y-%m-%d'))[['code','signal_date']].sort_values(['code','signal_date'])
keep=[]; last={}
for c,sd in zip(allr.code,allr.signal_date):
    dd=dt.date.fromisoformat(sd)
    if c not in last or (dd-last[c]).days>180: keep.append((c,sd)); last[c]=dd
inc=np.zeros((T,N),bool)
for code,sd in keep:
    bi=bisect.bisect_right(days,sd)
    if bi<T and code in code_idx: inc[bi,code_idx[code]]=True
sig=inc.copy(); sig[:s]=False; sig[e+1:]=False
pos60=np.full((T,N),np.nan)
for j0 in range(0,N,512):
    w=sliding_window_view(C[:,j0:j0+512],60,axis=0)
    mn=np.nanmin(w,axis=2); mx=np.nanmax(w,axis=2)
    pos60[59:,j0:j0+512]=np.where(mx>mn,(C[59:,j0:j0+512]-mn)/np.where(mx>mn,mx-mn,np.nan),np.nan)
lowcold=np.zeros((T,N),bool); lowcold[61:]=(pos60[60:-1]<=0.40)&(Cf[60:-1]/Cf[40:-21]-1<=0)
sig=sig&lowcold
pool548=[(int(t),int(i)) for t,i in zip(*np.where(sig))]
print(f'548 FUNNEL signal={len(pool548)} (log183)')
assert len(pool548)==183
buy548=[(en,i) for en,i in pool548 if np.isfinite(O[en,i]) and O[en,i]>0 and not isST[en,i]
        and Cf[en-1,i]>=3 and O[en,i]<1.095*Cf[en-1,i] and int(10000//(O[en,i]*100))*100>0 and exit_ok(en+4,i)]
print(f'548 buyable={len(buy548)} (log153) st_en_skip={sum(1 for en,i in pool548 if isST[en,i])}')
audit('548',pool548,buy548,4)

# ---- 632 ----
rows=[pd.read_csv(f,usecols=['code','signal_date','category','stage','title'],dtype={'code':str})
      for f in sorted(glob.glob(f'{ANN}/ann_classified_20??.csv'))]
allr=pd.concat(rows,ignore_index=True)
allr['code']=allr.code.astype(str).str.zfill(6); allr['signal_date']=allr.signal_date.astype(str).str[:10]
prior=allr[(allr.category=='contract')&(allr.title.str.contains('中标',na=False))&(~allr.title.str.contains('终止|取消|候选人|预中标|拟中标',na=False))]
pmap={}
for c,sd in zip(prior.code,prior.signal_date): pmap.setdefault(c,[]).append(dt.date.fromisoformat(sd))
trig=allr[(allr.category=='increase')&(allr.stage=='plan')&(~allr.title.str.contains('终止|取消',na=False))].sort_values(['code','signal_date']).drop_duplicates(['code','signal_date'])
seq=[(r.code,r.signal_date) for _,r in trig.iterrows()
     if any(31<=(dt.date.fromisoformat(r.signal_date)-d0).days<=365 for d0 in pmap.get(r.code,[]))]
keep=[]; last={}
for c,sd in seq:
    dd=dt.date.fromisoformat(sd)
    if c not in last or (dd-last[c]).days>180: keep.append((c,sd)); last[c]=dd
pos60=np.full((T,N),np.nan)
for j0 in range(0,N,512):
    w=sliding_window_view(Cf[:,j0:j0+512],60,axis=0)
    mn=np.nanmin(w,axis=2); mx=np.nanmax(w,axis=2)
    pos60[59:,j0:j0+512]=np.where(mx>mn,(Cf[59:,j0:j0+512]-mn)/np.where(mx>mn,mx-mn,np.nan),np.nan)
pool632=[]
for code,sd in keep:
    if sd not in day_idx or code not in code_idx: continue
    t,i=day_idx[sd],code_idx[code]
    if t<61 or not (np.isfinite(pos60[t-1,i]) and pos60[t-1,i]<=0.40 and Cf[t-1,i]/Cf[t-21,i]-1<=0): continue
    if s<=t<=e: pool632.append((t,i))
print(f'632 FUNNEL signal={len(pool632)} (log49)')
assert len(pool632)==49
buy632=[(en,i) for en,i in pool632 if np.isfinite(O[en,i]) and O[en,i]>0 and not isST[en,i]
        and Cf[en-1,i]>=3 and O[en,i]<1.095*Cf[en-1,i] and int(10000//(O[en,i]*100))*100>0 and exit_ok(en+4,i)]
print(f'632 buyable={len(buy632)} (log35) st_en_skip={sum(1 for en,i in pool632 if isST[en,i])}')
audit('632',pool632,buy632,4)
print('formal_pass=0 只审计')
