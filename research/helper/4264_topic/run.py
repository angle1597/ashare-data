#!/usr/bin/env python3
"""4264 小市值Q1组合2026子段表现检验(4241口径,只判定不调参不改规格)。
口径严格沿4241: PIT真实市值(fin_bs totalShare按pubDate<=形成日取最近一期 x close_bs未复权),
每月末形成、最小市值Q1=int(0.2*elig)只、次月持有、组内每日等权再平衡;
资格(形成日): 主板&有成交&非ST&Cf>=3&市值有限>0; 全期窗口2021-01-04..2026-11-30;
Rc=Cf前填粗复权|R|>0.25记0, valid=C有限&|R|<=0.25; 成本=月度单边换手x0.5%月末扣。
本项只切2026年内子段(2026-01-01..2026-11-30, 数据末日)算净终值/回撤/周t并与全期对照:
2026净终值=净NAV(2026-11-30)/净NAV(2025年最后交易日); 2026回撤=以2025年末净NAV为1重基后
年内最大回撤(含起点1); 周收益沿4241(ISO周一为键、周内最后交易日净NAV之比), 2026周收益=
周末交易日落在2026年的周收益(含跨年首周), 周t=mean/(std(ddof=1)/sqrt(n))。
试验计数=1,不调参不扫阈值不改规格。4241为日均约570只组合因子非单票候选,本项只判定子段
表现、不报单票过线,formal_pass=0。"""
import warnings, hashlib
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
W='/home/hatch/workspace/18w-work'
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()[:16]
print('SHA cache_full5_v2',sha(f'{W}/data/cache_full5_v2.npz'),'bs_aligned_v2',sha(f'{W}/bs_aligned_v2.npz'),'fin_bs',sha(f'{W}/data/fin_bs.csv.gz'))
d=np.load(f'{W}/data/cache_full5_v2.npz'); O,C,H,L,V=(d[k].astype(float) for k in 'OCHLV')
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool); close_bs=b['close_bs'].astype(float)
assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
print(f'PANEL T={T} N={N} mainboard={int(main.sum())} {days[0]}..{days[-1]} window=2021-01-04..2026-11-30 subseg=2026-01-01..2026-11-30 trial_count=1')
fin=pd.read_csv(f'{W}/data/fin_bs.csv.gz',usecols=['code','pubDate','totalShare'],dtype={'code':str})
fin['code']=fin['code'].str.replace('.','',regex=False)
fin=fin[fin['totalShare']>0].sort_values(['code','pubDate'])
sidx={s:i for i,s in enumerate(syms)}; day_ord=np.array([pd.Timestamp(x).toordinal() for x in days])
share=np.full((T,N),np.nan)
for code,g in fin.groupby('code'):
 j=sidx.get(code)
 if j is None: continue
 pub=np.array([pd.Timestamp(x).toordinal() for x in g['pubDate']]); val=g['totalShare'].values.astype(float)
 k=np.searchsorted(pub,day_ord,side='right')-1
 ok=k>=0; share[ok,j]=val[k[ok]]
print(f'FIN rows={len(fin)} codes={fin.code.nunique()} pubDate={fin.pubDate.min()}..{fin.pubDate.max()} syms_with_fin={int(np.isfinite(share).any(0).sum())}/{N}')
mcap=close_bs*share
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
Rc=np.where(np.abs(R)>0.25,0.0,R); valid=np.isfinite(C)&(np.abs(R)<=0.25)
idx=[t for t,x in enumerate(days) if '2021-01-04'<=x<='2026-11-30']
months=sorted({days[t][:7] for t in idx})
form_day={mo:max(t for t in range(T) if days[t][:7]<mo) for mo in months}
hold_days={mo:[t for t in idx if days[t][:7]==mo] for mo in months}
elig_by={}; q1_by={}
for mo in months:
 ft=form_day[mo]
 elig=main&np.isfinite(C[ft])&(V[ft]>0)&(~isST[ft])&(Cf[ft]>=3)&np.isfinite(mcap[ft])&(mcap[ft]>0)
 ii=np.where(elig)[0]; order=ii[np.argsort(mcap[ft,ii])]; n1=int(0.2*len(order))
 elig_by[mo]=ii; q1_by[mo]=order[:n1]
M=np.zeros((T,N),bool)
for mo,pick in q1_by.items(): M[np.ix_(hold_days[mo],pick)]=True
# 4241 ew engine: daily EW gross rets, monthly turnover x0.5% deducted at month-end
rets=[];ns=[];tm={};pw=None;pt=None
for t in idx:
 m=valid[t]&M[t]; ns.append(int(m.sum())); r=float(np.mean(Rc[t,m])); rets.append(r)
 if pw is not None:
  tgt=np.where(m,1.0/m.sum(),0.0); tm[days[pt][:7]]=tm.get(days[pt][:7],0)+0.5*float(np.abs(pw-tgt).sum())
 w=np.zeros(N); w[m]=(1.0/m.sum())*(1+Rc[t,m])/(1+r); pw=w; pt=t
rets=np.array(rets); ns=np.array(ns); gnav=np.cumprod(1+rets)
cf=np.ones(len(idx)); cum=1.0
for i,t in enumerate(idx):
 mo=days[t][:7]; nxt=days[idx[i+1]][:7] if i+1<len(idx) else None
 if nxt!=mo and mo in tm: cum*=(1-0.005*tm[mo])
 cf[i]=cum
nnav=gnav*cf
def maxdd(nav_with_start):
 dd=nav_with_start/np.maximum.accumulate(nav_with_start)-1
 return float(dd.min()), int(dd.argmin())
full_dd,_=maxdd(np.concatenate([[1],nnav]))
def weekly(nnav):
 wk={}
 for i,t in enumerate(idx):
  ts=pd.Timestamp(days[t]); key=(ts-pd.Timedelta(days=int(ts.weekday()))).strftime('%Y-%m-%d')
  wk[key]=(days[t],nnav[i])
 ks=sorted(wk); ends=[wk[k][0] for k in ks[1:]]; vals=np.array([wk[k][1] for k in ks])
 return ends, vals[1:]/vals[:-1]-1
ends,wr=weekly(nnav)
def wt(x): return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x))))
# 2026 subsegment
pos={days[t]:i for i,t in enumerate(idx)}
i25=max(i for i,t in enumerate(idx) if days[t][:4]=='2025')
i26=[i for i,t in enumerate(idx) if days[t][:4]=='2026']
base_date=days[idx[i25]]; sub_dates=[days[idx[i]] for i in i26]
rebased=np.concatenate([[1.0],nnav[i26]/nnav[i25]])
sub_dd,sub_dd_j=maxdd(rebased)
sub_term=float(rebased[-1]); sub_gross=float(gnav[i26[-1]]/gnav[i25])
peak_j=int(np.argmax(rebased[:sub_dd_j+1])) if sub_dd_j>0 else 0
def dlabel(j): return base_date if j==0 else sub_dates[j-1]
wr26=np.array([r for e,r in zip(ends,wr) if e[:4]=='2026'])
mo26=[mo for mo in months if mo[:4]=='2026']
elig26=float(np.mean([len(elig_by[mo]) for mo in mo26])); q126=float(np.mean([len(q1_by[mo]) for mo in mo26]))
eligF=float(np.mean([len(elig_by[mo]) for mo in months])); q1F=float(np.mean([len(q1_by[mo]) for mo in months]))
turnF=float(sum(tm.values())); turn26=float(sum(tm.get(mo,0.0) for mo in mo26))
# monthly net factors 2026
mends={}
for i,t in enumerate(idx): mends[days[t][:7]]=nnav[i]
prev=mends['2025-12']; mf26=[]
for mo in mo26:
 mf26.append(mends[mo]/prev); prev=mends[mo]
print(f'FUNNEL FULL elig_mean={eligF:.1f} q1_n_mean={q1F:.1f} formations={len(months)} daily_n={ns.mean():.1f} trading_days={len(idx)}')
print(f'FUNNEL 2026 elig_mean={elig26:.1f} q1_n_mean={q126:.1f} formations={len(mo26)} daily_n={ns[i26].mean():.1f} trading_days={len(i26)} base_date={base_date} subseg={sub_dates[0]}..{sub_dates[-1]}')
print(f'FULL gross={gnav[-1]:.4f} net05={nnav[-1]:.4f} maxDD_net={full_dd:.4f} turnover={turnF:.4f} weekly_t={wt(wr):+.4f} n_weeks={len(wr)} weekly_mean={wr.mean():+.4f} weekly_std={wr.std(ddof=1):.4f}')
print(f'ANCHOR vs4241 gross=2.6658 diff={gnav[-1]-2.6658:+.4f} net05=2.4461 diff={nnav[-1]-2.4461:+.4f} maxDD=-0.4080 diff={full_dd-(-0.4080):+.4f} turnover=17.1900 diff={turnF-17.1900:+.4f} weekly_t=+1.8096 diff={wt(wr)-1.8096:+.4f}')
print(f'SUB2026 gross_term={sub_gross:.4f} net05_term={sub_term:.4f} net_ret={sub_term-1:+.4f} maxDD_net_rebased={sub_dd:.4f} dd_peak={dlabel(peak_j)} dd_trough={dlabel(sub_dd_j)} turnover2026={turn26:.4f} weekly_t={wt(wr26):+.4f} n_weeks={len(wr26)} weekly_mean={wr26.mean():+.4f} weekly_std={wr26.std(ddof=1):.4f} weekly_pos={int((wr26>0).sum())}/{len(wr26)}')
print('MONTHLY2026 '+' '.join(f'{mo}={f:.4f}' for mo,f in zip(mo26,mf26))+f' prod={np.prod(mf26):.4f}')
print(f'TABLE scope net_term maxDD_net weekly_t n_weeks')
print(f'ROW FULL_2021-01-04..2026-11-30 {nnav[-1]:.4f} {full_dd:.4f} {wt(wr):+.4f} {len(wr)}')
print(f'ROW SUB_2026 {sub_term:.4f} {sub_dd:.4f} {wt(wr26):+.4f} {len(wr26)}')
print('NOTE 只判定不调参不改规格; 2026子段为年内11个月(至2026-11-30数据末日)非完整自然年, 与全期终值/回撤/周t不可直接同尺度比较(期限与周数不同); 4241为组合因子非单票候选, 本项不报单票过线')
print('NOTE 未核实: 官方退市日/退市末段归零损失(持仓消失不计入均值=隐含再分配, 终值偏高幅度未核实); totalShare季报陈旧与两期股本变动; 粗复权vs精确复权; 涨跌停无法成交/小票冲击成本(仅0.5%换手)')
print('formal_pass=0')
