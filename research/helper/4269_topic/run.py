#!/usr/bin/env python3
"""4269 小市值Q1组合2026子段相对等权对照判定(4264子段 vs 4223等权K2同窗,只判定不调参不改规格)。
同窗同口径(事前写死): 子段=2026-01-05..2026-11-30共219交易日(4264完全同窗,数据末日2026-11-30
非完整自然年),净终值=净NAV(2026-11-30)/净NAV(2025-12-31),回撤以2025年末净NAV为1重基后年内
最大回撤(含起点1),周收益沿4264(ISO周一为键、周内最后交易日净NAV之比),2026周=周末交易日落在
2026年的周收益(含跨年首周47周),周t=mean/(std(ddof=1)/sqrt(n))。
Q1沿4264/4241: PIT真实市值(fin_bs totalShare按pubDate<=形成日最近一期 x close_bs),每月末形成
最小市值Q1=int(0.2*elig)只、次月持有组内每日等权;资格=主板&有成交&非ST&Cf>=3&市值有限>0。
等权沿4223 K2三口径全算不挑: ALL不滤ST/价;FILT=当日非ST&Cf>=3(含前视);PIT=资格取t-1
(有成交&非ST&Cf>=3,4104规范锚,本项相对判定以PIT为主、ALL/FILT为稳健对照)。
同成本口径(统一写明): 两边均为月度单边换手x0.5%月末扣,净NAV=毛NAV x 累计成本因子(4264法);
4223原成本版=毛终值x全期成本因子连乘,与本法全期终值恒等(锚点对账),但4223原回撤为毛NAV回撤,
本项回撤统一改净NAV口径并另报毛回撤对4223锚。Rc=Cf前填粗复权|R|>0.25记0,valid=C有限&|R|<=0.25。
附带: Q1-PIT同周配对周超额均值/t(同47周,只描述不设门)。
试验计数=1,不调参不扫阈值不改规格。组合因子非单票候选,不报过线,formal_pass=0。"""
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
print(f'PANEL T={T} N={N} mainboard={int(main.sum())} {days[0]}..{days[-1]} window=2021-01-04..2026-11-30 subseg=2026-01-05..2026-11-30 trial_count=1')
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
q1_by={}
for mo in months:
 ft=form_day[mo]
 elig=main&np.isfinite(C[ft])&(V[ft]>0)&(~isST[ft])&(Cf[ft]>=3)&np.isfinite(mcap[ft])&(mcap[ft]>0)
 ii=np.where(elig)[0]; order=ii[np.argsort(mcap[ft,ii])]
 q1_by[mo]=order[:int(0.2*len(order))]
MQ=np.zeros((T,N),bool)
for mo,pick in q1_by.items(): MQ[np.ix_(hold_days[mo],pick)]=True
# unified engine: daily EW gross rets over mask, monthly turnover x0.5% deducted at month-end (4264=4223 cost)
def engine(mask_fn):
 rets=[];ns=[];tm={};pw=None;pt=None
 for t in idx:
  m=valid[t]&mask_fn(t); ns.append(int(m.sum())); r=float(np.mean(Rc[t,m])); rets.append(r)
  if pw is not None:
   tgt=np.where(m,1.0/m.sum(),0.0); tm[days[pt][:7]]=tm.get(days[pt][:7],0)+0.5*float(np.abs(pw-tgt).sum())
  w=np.zeros(N); w[m]=(1.0/m.sum())*(1+Rc[t,m])/(1+r); pw=w; pt=t
 rets=np.array(rets); gnav=np.cumprod(1+rets)
 cf=np.ones(len(idx)); cum=1.0
 for i,t in enumerate(idx):
  mo=days[t][:7]; nxt=days[idx[i+1]][:7] if i+1<len(idx) else None
  if nxt!=mo and mo in tm: cum*=(1-0.005*tm[mo])
  cf[i]=cum
 return dict(rets=rets,ns=np.array(ns),gnav=gnav,nnav=gnav*cf,tm=tm)
def maxdd(nav):
 dd=nav/np.maximum.accumulate(nav)-1
 return float(dd.min()),int(dd.argmin())
def weekly(nnav):
 wk={}
 for i,t in enumerate(idx):
  ts=pd.Timestamp(days[t]); key=(ts-pd.Timedelta(days=int(ts.weekday()))).strftime('%Y-%m-%d')
  wk[key]=(days[t],nnav[i])
 ks=sorted(wk); ends=[wk[k][0] for k in ks[1:]]; vals=np.array([wk[k][1] for k in ks])
 return ends,vals[1:]/vals[:-1]-1
def wt(x): return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x))))
i25=max(i for i,t in enumerate(idx) if days[t][:4]=='2025')
i26=[i for i,t in enumerate(idx) if days[t][:4]=='2026']
base_date=days[idx[i25]]; sub_dates=[days[idx[i]] for i in i26]
mo26=[mo for mo in months if mo[:4]=='2026']
def summarize(name,k):
 ends,wr=weekly(k['nnav']); wr26=np.array([r for e,r in zip(ends,wr) if e[:4]=='2026'])
 reb=np.concatenate([[1.0],k['nnav'][i26]/k['nnav'][i25]])
 dd,j=maxdd(reb); peak=int(np.argmax(reb[:j+1])) if j>0 else 0
 lab=lambda jj: base_date if jj==0 else sub_dates[jj-1]
 gdd,_=maxdd(np.concatenate([[1],k['gnav']]))
 return dict(name=name,full_gross=float(k['gnav'][-1]),full_net=float(k['nnav'][-1]),
  full_dd_net=maxdd(np.concatenate([[1],k['nnav']]))[0],full_dd_gross=gdd,
  turn_full=float(sum(k['tm'].values())),turn26=float(sum(k['tm'].get(mo,0.0) for mo in mo26)),
  sub_gross=float(k['gnav'][i26[-1]]/k['gnav'][i25]),sub_net=float(reb[-1]),sub_dd=dd,
  dd_peak=lab(peak),dd_trough=lab(j),wr26=wr26,wt26=wt(wr26),
  daily_n26=float(k['ns'][i26].mean()))
series={'Q1':engine(lambda t:MQ[t]),
 'EW_ALL':engine(lambda t:np.ones(N,bool)),
 'EW_FILT':engine(lambda t:(~isST[t])&(Cf[t]>=3)),
 'EW_PIT':engine(lambda t:np.isfinite(C[t-1])&(V[t-1]>0)&(~isST[t-1])&(Cf[t-1]>=3))}
S={nm:summarize(nm,k) for nm,k in series.items()}
print(f'FUNNEL subseg={sub_dates[0]}..{sub_dates[-1]} trading_days={len(i26)} base_date={base_date} months2026={len(mo26)}')
for nm in S:
 s=S[nm]
 print(f"{nm} daily_n2026={s['daily_n26']:.1f} FULL gross={s['full_gross']:.4f} net05={s['full_net']:.4f} maxDD_net={s['full_dd_net']:.4f} maxDD_gross={s['full_dd_gross']:.4f} turnover={s['turn_full']:.4f}")
 print(f"{nm} SUB2026 gross_term={s['sub_gross']:.4f} net05_term={s['sub_net']:.4f} net_ret={s['sub_net']-1:+.4f} maxDD_net_rebased={s['sub_dd']:.4f} dd_peak={s['dd_peak']} dd_trough={s['dd_trough']} turnover2026={s['turn26']:.4f} weekly_t={s['wt26']:+.4f} n_weeks={len(s['wr26'])} weekly_mean={s['wr26'].mean():+.4f} weekly_std={s['wr26'].std(ddof=1):.4f} weekly_pos={int((s['wr26']>0).sum())}/{len(s['wr26'])}")
q=S['Q1']
print(f"ANCHOR4264 Q1 sub_net=0.8863 diff={q['sub_net']-0.8863:+.4f} sub_gross=0.8980 diff={q['sub_gross']-0.8980:+.4f} subDD=-0.2737 diff={q['sub_dd']-(-0.2737):+.4f} weekly_t=-0.3108 diff={q['wt26']-(-0.3108):+.4f} turnover2026=2.6214 diff={q['turn26']-2.6214:+.4f} full_net=2.4461 diff={q['full_net']-2.4461:+.4f}")
for nm,ag,ac,add,at,ay in [('EW_ALL',1.3631,1.2799,-0.3079,12.5794,0.8438),
 ('EW_FILT',1.5202,1.4123,-0.2963,14.7230,0.8582),('EW_PIT',1.3400,1.2452,-0.3055,14.6704,0.8441)]:
 s=S[nm]
 print(f"ANCHOR4223 {nm} gross={ag:.4f} diff={s['full_gross']-ag:+.4f} cost05={ac:.4f} diff={s['full_net']-ac:+.4f} maxDD_gross={add:.4f} diff={s['full_dd_gross']-add:+.4f} turnover={at:.4f} diff={s['turn_full']-at:+.4f} yearly2026_gross={ay:.4f} diff={s['sub_gross']-ay:+.4f}")
for nm in ['EW_PIT','EW_FILT','EW_ALL']:
 s=S[nm]; exc=q['wr26']-s['wr26']
 print(f"REL Q1_vs_{nm} net_ratio={q['sub_net']/s['sub_net']:.4f} net_diff_pp={(q['sub_net']-s['sub_net'])*100:+.4f} gross_ratio={q['sub_gross']/s['sub_gross']:.4f} dd_diff={q['sub_dd']-s['sub_dd']:+.4f} weekly_t_diff={q['wt26']-s['wt26']:+.4f} paired_weekly_excess_mean={exc.mean():+.4f} paired_weekly_excess_t={wt(exc):+.4f} n_weeks={len(exc)}")
print('TABLE scope2026 net_term gross_term maxDD_net weekly_t n_weeks turnover2026')
for nm in ['Q1','EW_PIT','EW_FILT','EW_ALL']:
 s=S[nm]; print(f"ROW {nm} {s['sub_net']:.4f} {s['sub_gross']:.4f} {s['sub_dd']:.4f} {s['wt26']:+.4f} {len(s['wr26'])} {s['turn26']:.4f}")
print('NOTE 同成本口径: 两边月度单边换手x0.5%月末扣,净NAV=毛NAV x累计成本因子; 4223原回撤为毛NAV口径,本项统一净NAV回撤(毛回撤另报对锚); 等权PIT为4104规范锚,FILT含前视,ALL不滤ST/价,三口径全报不挑')
print('NOTE 只判定不调参不改规格; 2026子段11个月/47周非完整自然年; Q1与等权均为数百至数千只组合因子非单票候选,不报过线')
print('NOTE 未核实: 官方退市日/退市末段归零损失(持仓消失不计入均值=隐含再分配,两边终值均偏高幅度未核实); totalShare季报陈旧; 粗复权vs精确复权; 涨跌停无法成交/小票冲击成本(仅0.5%换手,小票真实冲击大概率高于等权,相对差可能被高估)')
print('formal_pass=0')
