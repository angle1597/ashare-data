#!/usr/bin/env python3
"""4230 低价股(3-5元)与非低价股收益差异,含退市风险,扣成本。
口径沿4223 K2/PIT: 本地面板 cache_full5_v2+bs_aligned_v2, 窗口2021-01-04..2026-11-30;
资格取t-1日(point-in-time): t-1有成交(V>0&C有限)&非ST; 低价=Cf[t-1] in [3,5],
非低价=Cf[t-1]>5 (<3元两篮均不入, 单报漏斗); t日等权再平衡, valid=C有限且|R|<=0.25
(|R|>0.25记0, Cf前向填充粗复权, 同4223); 买t-1收盘卖t收盘为T+1可执行口径的近似
(真实收盘成交/涨跌停封板未建模, 未核实)。成本=月度单边换手x0.5%月末扣(4223口径),
逐年净因子=逐年毛因子x该年各月(1-0.005*换手)连乘。
退市风险沿4225事后定义(官方退市日未核实): 疑似退市/长缺席=全面板末60交易日无成交行,
长停=相邻成交行序号差>=20, everST=观测期曾isST=1; 按曾入篮代码与入篮股日两种分母报占比,
事后诊断非可交易过滤。另报代码末位奇偶分半终值(稳健性诊断, 非五线判定)。
试验计数=1(描述性对照, 不扫价位阈值), formal_pass=0。"""
import warnings, hashlib
warnings.filterwarnings("ignore")
import numpy as np
W='/home/hatch/workspace/18w-work'
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()[:16]
print('SHA cache_full5_v2',sha(f'{W}/data/cache_full5_v2.npz'),'bs_aligned_v2',sha(f'{W}/bs_aligned_v2.npz'))
d=np.load(f'{W}/data/cache_full5_v2.npz'); O,C,H,L,V=(d[k].astype(float) for k in 'OCHLV')
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
print(f'PANEL T={T} N={N} {days[0]}..{days[-1]} window=2021-01-04..2026-11-30 trial_count=1')
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
Rc=np.where(np.abs(R)>0.25,0.0,R); valid=np.isfinite(C)&(np.abs(R)<=0.25)
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
idx=[t for t,x in enumerate(days) if '2021-01-04'<=x<='2026-11-30']
YEARS=['2021','2022','2023','2024','2025','2026']
# PIT eligibility at t-1
elig_prev=np.zeros((T,N),bool); elig_prev[1:]=traded[:-1]&(~isST[:-1])
price_prev=np.full((T,N),np.nan); price_prev[1:]=Cf[:-1]
LOW=elig_prev&(price_prev>=3)&(price_prev<=5)
HIGH=elig_prev&(price_prev>5)
SUB3=elig_prev&(price_prev<3)
# funnel (stock-days over window, before valid_t filter and after)
for nm,M in [('LOW_3to5',LOW),('NONLOW_gt5',HIGH),('SUB3_excluded',SUB3)]:
 sd=int(M[idx].sum()); sdv=int((M[idx]&valid[idx]).sum())
 print(f'FUNNEL {nm} stock_days_pit={sd} stock_days_valid_t={sdv} daily_n_valid={sdv/len(idx):.1f} unique_codes={int(M[idx].any(0).sum())}')
print(f'FUNNEL elig_pit_stock_days={int(elig_prev[idx].sum())} low_share_of_elig%={LOW[idx].sum()/elig_prev[idx].sum()*100:.4f} sub3_share%={SUB3[idx].sum()/elig_prev[idx].sum()*100:.4f}')
def ew(M):
 rets=[]; ns=[]; tm={}; pw=None; pt=None
 for t in idx:
  m=valid[t]&M[t]; ns.append(int(m.sum())); r=float(np.mean(Rc[t,m])); rets.append(r)
  if pw is not None:
   tgt=np.where(m,1.0/m.sum(),0.0); tm[days[pt][:7]]=tm.get(days[pt][:7],0)+0.5*float(np.abs(pw-tgt).sum())
  w=np.zeros(N); w[m]=(1.0/m.sum())*(1+Rc[t,m])/(1+r); pw=w; pt=t
 rets=np.array(rets); nav=np.cumprod(1+rets)
 dd=float((np.concatenate([[1],nav])/np.maximum.accumulate(np.concatenate([[1],nav]))-1).min())
 yearly={}; yearly_net={}; costfac_y={}
 for y in YEARS:
  yearly[y]=float(np.prod(1+rets[[i for i,t in enumerate(idx) if days[t][:4]==y]]))
  cf=1.0
  for mo,to in tm.items():
   if mo[:4]==y: cf*=(1-0.005*to)
  costfac_y[y]=cf; yearly_net[y]=yearly[y]*cf
 f=float(np.prod(list(costfac_y.values())))
 return dict(dn=float(np.mean(ns)),gross=float(nav[-1]),net=float(nav[-1]*f),dd=dd,
  yearly=yearly,yearly_net=yearly_net,turn=float(sum(tm.values())),
  dmean=float(rets.mean()*100),dvol=float(rets.std(ddof=1)*np.sqrt(252)*100),
  win=float((rets>0).mean()*100),worst=float(rets.min()*100),best=float(rets.max()*100),rets=rets)
RES={}
for nm,M in [('LOW',LOW),('NONLOW',HIGH),('SUB3',SUB3)]:
 k=ew(M); RES[nm]=k
 print(f"EW {nm} daily_n={k['dn']:.1f} gross={k['gross']:.4f} net_cost0.5={k['net']:.4f} maxDD_gross={k['dd']:.4f} turnover={k['turn']:.4f} daily_mean%={k['dmean']:+.4f} ann_vol%={k['dvol']:.4f} win%={k['win']:.4f} worst_day%={k['worst']:+.4f} best_day%={k['best']:+.4f}")
 print(f"EW_YEARLY_GROSS {nm} "+" ".join(f"{y}={k['yearly'][y]:.4f}" for y in YEARS)+f" prod={np.prod(list(k['yearly'].values())):.4f}")
 print(f"EW_YEARLY_NET {nm} "+" ".join(f"{y}={k['yearly_net'][y]:.4f}" for y in YEARS)+f" prod={np.prod(list(k['yearly_net'].values())):.4f}")
# low minus nonlow yearly / full
print("DIFF yearly_gross_low_minus_nonlow "+" ".join(f"{y}={RES['LOW']['yearly'][y]-RES['NONLOW']['yearly'][y]:+.4f}" for y in YEARS))
print("DIFF yearly_net_low_minus_nonlow "+" ".join(f"{y}={RES['LOW']['yearly_net'][y]-RES['NONLOW']['yearly_net'][y]:+.4f}" for y in YEARS))
print(f"DIFF full gross_low/nonlow={RES['LOW']['gross']/RES['NONLOW']['gross']:.4f} net_low/nonlow={RES['LOW']['net']/RES['NONLOW']['net']:.4f} maxDD_diff={RES['LOW']['dd']-RES['NONLOW']['dd']:+.4f} turnover_diff={RES['LOW']['turn']-RES['NONLOW']['turn']:+.4f}")
diff=RES['LOW']['rets']-RES['NONLOW']['rets']
print(f"DIFF daily_low_minus_nonlow mean%={diff.mean()*100:+.4f} t_naive={diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))):+.4f} win%={(diff>0).mean()*100:.4f} (t未做自相关/重叠调整, 仅描述)")
# code last-digit odd/even split-half terminal (diagnostic only)
lastdig=np.array([int(s[-1]) if s[-1].isdigit() else -1 for s in syms])
for nm,M in [('LOW',LOW),('NONLOW',HIGH)]:
 for par,pm in [('odd',lastdig%2==1),('even',lastdig%2==0)]:
  k=ew(M&pm[None,:])
  print(f"SPLITHALF {nm}_{par} daily_n={k['dn']:.1f} gross={k['gross']:.4f} net_cost0.5={k['net']:.4f} maxDD_gross={k['dd']:.4f}")
# --- delist / long-halt / everST risk (4225 ex-post definitions on full panel) ---
last_idx=np.where(traded.any(0),T-1-np.argmax(traded[::-1],axis=0),-1)
suspected=last_idx<=T-1-60
everST=isST.any(0)
maxgap=np.zeros(N,dtype=int)
for j in range(N):
 ii=np.where(traded[:,j])[0]
 if len(ii)>1: maxgap[j]=np.diff(ii).max()
longhalt=maxgap>=20
union=suspected|everST|longhalt
print(f"RISK_UNIVERSE codes={N} suspected={int(suspected.sum())}({suspected.mean()*100:.4f}%) everST={int(everST.sum())}({everST.mean()*100:.4f}%) longhalt20={int(longhalt.sum())}({longhalt.mean()*100:.4f}%) union={int(union.sum())}({union.mean()*100:.4f}%) panel_end={days[-1]}")
for nm,M in [('LOW',LOW),('NONLOW',HIGH),('SUB3',SUB3)]:
 codes=np.where(M[idx].any(0))[0]; sd=int((M[idx]&valid[idx]).sum())
 for gname,g in [('suspected',suspected),('everST',everST),('longhalt20',longhalt),('union',union)]:
  uc=int(g[codes].sum()); sdh=int((M[idx]&valid[idx]&g[None,:]).sum())
  print(f"RISK {nm} {gname} unique_codes={uc}/{len(codes)}({uc/len(codes)*100:.4f}%) stock_days={sdh}/{sd}({sdh/sd*100:.4f}%)")
# forward fate of basket membership: share of stock-days whose code is ST or <3 within next 250 trading days (ex-post, truncated at panel end)
# compute via cumulative future flags per code using reversed cumsum
def future_any(flag,h=250):
 # fut[t,j]=any flag[t+1:t+1+h]
 cs=np.cumsum(flag[::-1],axis=0)[::-1]  # cs[t]=sum flag[t:]
 fut=np.zeros_like(flag)
 for t in range(T):
  a=t+1; bb=min(T,t+1+h)
  if a<bb: fut[t]= (cs[a]-(cs[bb] if bb<T else 0))>0
 return fut
futST=future_any(isST); futSub3=future_any(traded&(Cf<3)); futSusp=np.broadcast_to(suspected,(T,N))
for nm,M in [('LOW',LOW),('NONLOW',HIGH)]:
 mm=M[idx]&valid[idx]; tot=int(mm.sum())
 for gname,F in [('ST_within250d',futST),('sub3_within250d',futSub3),('suspected_eventual',futSusp)]:
  h=int((mm&F[idx]).sum()); print(f"FATE {nm} {gname} stock_days={h}/{tot}({h/tot*100:.4f}%) (事后, 面板末端截断)")
print("TABLE year LOW_gross LOW_net NONLOW_gross NONLOW_net SUB3_gross_ref (2026至11-30部分年)")
for y in YEARS:
 print(f"ROW {y} {RES['LOW']['yearly'][y]:.4f} {RES['LOW']['yearly_net'][y]:.4f} {RES['NONLOW']['yearly'][y]:.4f} {RES['NONLOW']['yearly_net'][y]:.4f} {RES['SUB3']['yearly'][y]:.4f}")
print(f"ROW ALL {RES['LOW']['gross']:.4f} {RES['LOW']['net']:.4f} {RES['NONLOW']['gross']:.4f} {RES['NONLOW']['net']:.4f} {RES['SUB3']['gross']:.4f}")
print("NOTE 未核实: 官方退市日/退市最终损失(末收盘后整理期归零未计, 真实低价终值只会更低); 粗复权vs精确复权; 收盘成交与封板不可成交未建模; 0.5%月度换手成本为4223近似, 低价股真实滑点/最小价位冲击未核实; 低价与小市值/亏损/ST临界混杂未分离, 非因果")
print("formal_pass=0")
