#!/usr/bin/env python3
"""4229 小市值因子在主板含退市口径下2021-2026逐年表现与回撤, 对照等权(formal_pass=0, 因子审计)。
市值=PIT真实市值(非代理): fin_bs.csv.gz totalShare按pubDate<=形成日取最近一期 x bs_aligned_v2 close_bs(未复权收盘)。
形成: 每月末最后一个交易日收盘后按市值升序分五组, Q1=最小20%(int(0.2*n)只), Q5=最大20%(对照), 次月首个交易日起持有至月末,
 组内每日等权再平衡(同4223等权机)。资格(形成日PIT): 主板宇宙3446只全保留(含退市/长停, 不按当前状态删史),
 当日有成交(C有限&V>0)&非ST(isST)&Cf>=3&市值有限>0; 无PIT股本记录者不合格并计入漏斗。
等权对照=4223 PIT口径(资格取t-1: 有成交&非ST&Cf>=3, 每日等权), 同面板同窗2021-01-04..2026-11-30(2026至11-30部分年)。
收益: Rc=Cf前向填充粗复权日收益, |R|>0.25记0, valid=C有限&|R|<=0.25(4223口径); 持仓停牌/消失当日无行则当日不计入均值
 (隐含再分配, 退市末段归零损失未计, 见未核实)。成本: 月度单边换手x0.5%月末扣(4223口径), 逐年净因子=毛因子x该年各月(1-0.005*换手)连乘。
回撤: 毛NAV最大回撤(全期)与逐年内最大回撤(年内NAV自年初1起)。试验计数=1(预固定五分位, 不扫分位/阈值, 不跑五线/奇偶分半)。"""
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
print(f'PANEL T={T} N={N} mainboard={int(main.sum())} {days[0]}..{days[-1]} window=2021-01-04..2026-11-30 trial_count=1')
# ---- PIT totalShare matrix (pubDate<=day, last record) + staleness ----
fin=pd.read_csv(f'{W}/data/fin_bs.csv.gz',usecols=['code','pubDate','totalShare'],dtype={'code':str})
fin['code']=fin['code'].str.replace('.','',regex=False)
fin=fin[fin['totalShare']>0].sort_values(['code','pubDate'])
sidx={s:i for i,s in enumerate(syms)}; day_ord=np.array([pd.Timestamp(x).toordinal() for x in days])
share=np.full((T,N),np.nan); share_age=np.full((T,N),np.nan)
for code,g in fin.groupby('code'):
 j=sidx.get(code)
 if j is None: continue
 pub=np.array([pd.Timestamp(x).toordinal() for x in g['pubDate']]); val=g['totalShare'].values.astype(float)
 k=np.searchsorted(pub,day_ord,side='right')-1
 ok=k>=0; share[ok,j]=val[k[ok]]; share_age[ok,j]=day_ord[ok]-pub[k[ok]]
print(f'FIN rows={len(fin)} codes={fin.code.nunique()} pubDate={fin.pubDate.min()}..{fin.pubDate.max()} syms_with_fin={int(np.isfinite(share).any(0).sum())}/{N} syms_no_fin={int((~np.isfinite(share).any(0)).sum())}')
mcap=close_bs*share  # yuan, PIT
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
Rc=np.where(np.abs(R)>0.25,0.0,R); valid=np.isfinite(C)&(np.abs(R)<=0.25)
idx=[t for t,x in enumerate(days) if '2021-01-04'<=x<='2026-11-30']
YEARS=['2021','2022','2023','2024','2025','2026']
# ---- monthly formation ----
months=sorted({days[t][:7] for t in idx})
form_day={}  # holding month -> formation t (last trading day of prior month)
for mo in months:
 prior=[t for t in range(T) if days[t][:7]<mo]
 form_day[mo]=prior[-1]
Q1=np.zeros((T,N),bool); Q5=np.zeros((T,N),bool)
funnel=[]
for mo in months:
 ft=form_day[mo]
 base=main&np.isfinite(C[ft])&(V[ft]>0)&(~isST[ft])&(Cf[ft]>=3)
 elig=base&np.isfinite(mcap[ft])&(mcap[ft]>0)
 ii=np.where(elig)[0]; order=ii[np.argsort(mcap[ft,ii])]; n1=int(0.2*len(order))
 q1,q5=order[:n1],order[-n1:]
 hold=[t for t in idx if days[t][:7]==mo]
 Q1[np.ix_(hold,q1)]=True; Q5[np.ix_(hold,q5)]=True
 funnel.append(dict(mo=mo,ft=days[ft],base=int(base.sum()),elig=int(elig.sum()),q1=n1,
  cov=float(elig.sum()/base.sum()),q1max_yi=float(mcap[ft,q1].max()/1e8),med_yi=float(np.median(mcap[ft,ii])/1e8),
  age_med=float(np.median(share_age[ft,ii])),age_p90=float(np.percentile(share_age[ft,ii],90)),age_max=float(np.max(share_age[ft,ii]))))
print(f"FORM formations={len(funnel)} first={funnel[0]['ft']}->{months[0]} last={funnel[-1]['ft']}->{months[-1]}")
print(f"FUNNEL base_mean={np.mean([f['base'] for f in funnel]):.1f} elig_mean={np.mean([f['elig'] for f in funnel]):.1f} elig_min={min(f['elig'] for f in funnel)} elig_max={max(f['elig'] for f in funnel)} mcap_cov_mean={np.mean([f['cov'] for f in funnel]):.4f} q1_n_mean={np.mean([f['q1'] for f in funnel]):.1f}")
print(f"MCAP q1_max_yi_median={np.median([f['q1max_yi'] for f in funnel]):.2f} elig_median_yi_median={np.median([f['med_yi'] for f in funnel]):.2f} share_age_days med_of_med={np.median([f['age_med'] for f in funnel]):.0f} p90_of_p90={np.median([f['age_p90'] for f in funnel]):.0f} max={max(f['age_max'] for f in funnel):.0f}")
# delisted/long-absent retention audit (4225 def: no row in last 60 panel days; official delist date unverified)
finite=np.isfinite(C); last_idx=np.where(finite.any(0),T-1-np.argmax(finite[::-1],axis=0),-1)
suspected=last_idx<=T-1-60
q1_ever=Q1[idx].any(0)
print(f"UNIVERSE suspected_delisted_longabsent60={int(suspected.sum())}/{N}({suspected.mean()*100:.2f}%) q1_ever_codes={int(q1_ever.sum())} q1_ever_suspected={int((q1_ever&suspected).sum())}({(q1_ever&suspected).sum()/max(q1_ever.sum(),1)*100:.2f}%) q1_holding_stockdays={int(Q1[idx].sum())} q1_holding_norow_stockdays={int((Q1[idx]&~finite[idx]).sum())}({(Q1[idx]&~finite[idx]).sum()/Q1[idx].sum()*100:.2f}%)")
# ---- portfolio engine (4223 ew, generalized mask) ----
def run(mask_fn):
 rets=[]; ns=[]; tm={}; pw=None; pt=None
 for t in idx:
  m=valid[t]&mask_fn(t); ns.append(int(m.sum())); r=float(np.mean(Rc[t,m])); rets.append(r)
  if pw is not None:
   tgt=np.where(m,1.0/m.sum(),0.0); tm[days[pt][:7]]=tm.get(days[pt][:7],0)+0.5*float(np.abs(pw-tgt).sum())
  w=np.zeros(N); w[m]=(1.0/m.sum())*(1+Rc[t,m])/(1+r); pw=w; pt=t
 rets=np.array(rets); nav=np.cumprod(1+rets)
 dd=float((np.concatenate([[1],nav])/np.maximum.accumulate(np.concatenate([[1],nav]))-1).min())
 yearly={}; yearly_dd={}; yearly_net={}
 for y in YEARS:
  sel=[i for i,t in enumerate(idx) if days[t][:4]==y]; yr=rets[sel]
  yearly[y]=float(np.prod(1+yr)); ynav=np.cumprod(1+yr)
  yearly_dd[y]=float((np.concatenate([[1],ynav])/np.maximum.accumulate(np.concatenate([[1],ynav]))-1).min())
  cf=1.0
  for mo,to in tm.items():
   if mo[:4]==y: cf*=(1-0.005*to)
  yearly_net[y]=yearly[y]*cf
 f=1.0
 for mo,to in tm.items(): f*=(1-0.005*to)
 return dict(dn=float(np.mean(ns)),gross=float(nav[-1]),cost05=float(nav[-1]*f),dd=dd,yearly=yearly,
             yearly_dd=yearly_dd,yearly_net=yearly_net,turn=float(sum(tm.values())),prod_net_yearly=float(np.prod(list(yearly_net.values()))))
P={}
P['Q1_small']=run(lambda t:Q1[t])
P['Q5_large']=run(lambda t:Q5[t])
P['EW_PIT']=run(lambda t:np.isfinite(C[t-1])&(V[t-1]>0)&(~isST[t-1])&(Cf[t-1]>=3))
for nm,k in P.items():
 print(f"PORT {nm} daily_n={k['dn']:.1f} gross={k['gross']:.4f} cost0.5={k['cost05']:.4f} maxDD={k['dd']:.4f} turnover={k['turn']:.4f} prod_net_yearly={k['prod_net_yearly']:.4f}")
 print(f"YEARLY_GROSS {nm} "+" ".join(f"{y}={k['yearly'][y]:.4f}" for y in YEARS)+f" prod={np.prod(list(k['yearly'].values())):.4f}")
 print(f"YEARLY_NET05 {nm} "+" ".join(f"{y}={k['yearly_net'][y]:.4f}" for y in YEARS))
 print(f"YEARLY_DD {nm} "+" ".join(f"{y}={k['yearly_dd'][y]:.4f}" for y in YEARS))
print(f"ANCHOR EW_PIT gross={P['EW_PIT']['gross']:.4f} vs4223_PIT=1.3400 diff={P['EW_PIT']['gross']-1.3400:+.4f} cost0.5={P['EW_PIT']['cost05']:.4f} vs4223=1.2452 diff={P['EW_PIT']['cost05']-1.2452:+.4f} maxDD={P['EW_PIT']['dd']:.4f} vs4223=-0.3055")
print("TABLE year Q1_gross Q1_net05 Q1_dd EW_gross EW_net05 EW_dd Q5_gross Q1/EW_gross Q1/Q5_gross (2026至11-30部分年)")
for y in YEARS:
 q,e,l=P['Q1_small'],P['EW_PIT'],P['Q5_large']
 print(f"ROW {y} {q['yearly'][y]:.4f} {q['yearly_net'][y]:.4f} {q['yearly_dd'][y]:.4f} {e['yearly'][y]:.4f} {e['yearly_net'][y]:.4f} {e['yearly_dd'][y]:.4f} {l['yearly'][y]:.4f} {q['yearly'][y]/e['yearly'][y]:.4f} {q['yearly'][y]/l['yearly'][y]:.4f}")
q,e,l=P['Q1_small'],P['EW_PIT'],P['Q5_large']
print(f"ROW ALL gross Q1={q['gross']:.4f} EW={e['gross']:.4f} Q5={l['gross']:.4f} Q1/EW={q['gross']/e['gross']:.4f} Q1/Q5={q['gross']/l['gross']:.4f} net05 Q1={q['cost05']:.4f} EW={e['cost05']:.4f} Q5={l['cost05']:.4f} maxDD Q1={q['dd']:.4f} EW={e['dd']:.4f} Q5={l['dd']:.4f}")
print(f"EXCESS_YEARS Q1_gross>EW_gross {sum(1 for y in YEARS if q['yearly'][y]>e['yearly'][y])}/6 Q1_net>EW_net {sum(1 for y in YEARS if q['yearly_net'][y]>e['yearly_net'][y])}/6 Q1_gross>Q5_gross {sum(1 for y in YEARS if q['yearly'][y]>l['yearly'][y])}/6")
print("NOTE 市值为PIT真实市值(totalShare按pubDate x未复权收盘), 非成交额/价格代理; totalShare为季报披露值, 两期之间股本变动(增发/回购注销/拆股)未核实, 形成日股本陈旧度见MCAP行")
print("NOTE 未核实: 官方退市日/退市末段归零损失(持仓消失当日不计入均值=隐含再分配, 终值偏高幅度未核实); 粗复权Cf前填vs精确复权; isST缺失默认False的面板对齐细节; 涨跌停无法成交/滑点(仅0.5%换手成本)")
print("formal_pass=0")
