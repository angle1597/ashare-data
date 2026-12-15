#!/usr/bin/env python3
"""4413 K2主板等权基准逐年重算2021-2026(统一对照基准, formal_pass=0)。
口径全复用4309(源4223): 面板cache_full5_v2+bs_aligned_v2(主板3446列含退市/消失列,
不按现存名单删史); 窗口2021-01-04..2026-11-30(2026为至11-30部分年);
每日等权再平衡, valid=C有限且|R|<=0.25(|R|>0.25记0, Cf前向填充粗复权);
ALL不滤ST/价; FILT=当日非ST且Cf>=3(含前视, 锚点毛1.5202/净0.5%1.4123);
PIT=资格取t-1日(有成交&非ST&Cf>=3, 规范锚, 毛1.3400/净0.5%1.2452)。
成本=单边0.5% x 月度单边换手月末扣(首日建仓/末日清仓未扣, 4309口径);
净NAV=毛NAV x 累计成本因子。逐年因子=该年年末NAV/上年末NAV(2021年/1),
逐年连乘=全窗终值; 年内最大回撤=该年内NAV序列(含年初起点=上年末NAV)
相对年内此前峰值的最大跌幅(峰值每年重置, 与全窗回撤不同)。
含退市: 消失当日valid=False退出均值(权重隐含再分配), 退市清算/归零未计,
官方退市日未核实, 终值偏高。T+1/涨跌停/停牌: 每日收盘等权再平衡为基准记账,
非可执行交易; 封板/停牌不可成交与冲击未建模, 未核实。trial_count=1,
只重算描述量, 不扫参/不设门/不跑五线分半。"""
import warnings, hashlib, collections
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
YEARS=['2021','2022','2023','2024','2025','2026']
print(f'PANEL T={T} N={N} {days[0]}..{days[-1]} window=2021-01-04..2026-11-30(2026 partial to 11-30) trial_count=1 cost_oneway=0.50%')
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
Rc=np.where(np.abs(R)>0.25,0.0,R); valid=np.isfinite(C)&(np.abs(R)<=0.25)
idx=[t for t,x in enumerate(days) if '2021-01-04'<=x<='2026-11-30']
s,e=idx[0],idx[-1]
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
last=np.array([T-1-int(np.argmax(traded[::-1,j])) if traded[:,j].any() else -1 for j in range(N)])
by_year=collections.Counter(days[t][:4] for t in last if s<=t<e)
print(f'UNIVERSE cols={N} last_trade_in_window_before_end={int(((last>=s)&(last<e)).sum())} disappear_by_last_trade_year '+' '.join(f'{y}={by_year.get(y,0)}' for y in YEARS)+' (末次成交代理, 长停牌/真退市不可分, 非官方退市数)')

def ew(mask_fn):  # 4309引擎逐字口径
 rets=[]; ns=[]; tm={}; pw=None; pt=None
 for t in idx:
  m=valid[t]&mask_fn(t); ns.append(int(m.sum())); r=float(np.mean(Rc[t,m])); rets.append(r)
  if pw is not None:
   tgt=np.where(m,1.0/m.sum(),0.0); tm[days[pt][:7]]=tm.get(days[pt][:7],0)+0.5*float(np.abs(pw-tgt).sum())
  w=np.zeros(N); w[m]=(1.0/m.sum())*(1+Rc[t,m])/(1+r); pw=w; pt=t
 return np.array(rets),np.array(ns),tm

masks={'ALL':lambda t:np.ones(N,bool),'FILT':lambda t:(~isST[t])&(Cf[t]>=3),
 'PIT':lambda t:np.isfinite(C[t-1])&(V[t-1]>0)&(~isST[t-1])&(Cf[t-1]>=3)}
year_of=[days[t][:4] for t in idx]
for nm,mf in masks.items():
 rets,ns,tm=ew(mf); gnav=np.cumprod(1+rets)
 cf=np.ones(len(idx)); cum=1.0
 for i,t in enumerate(idx):
  mo=days[t][:7]; nxt=days[idx[i+1]][:7] if i+1<len(idx) else None
  if nxt!=mo and mo in tm: cum*=(1-0.005*tm[mo])
  cf[i]=cum
 nnav=gnav*cf
 def full_dd(nav):
  x=np.concatenate([[1],nav]); return float((x/np.maximum.accumulate(x)-1).min())
 print(f"FULL {nm} days={len(idx)} daily_n={ns.mean():.1f} gross={gnav[-1]:.4f} gross_maxDD={full_dd(gnav):.4f} net0.5={nnav[-1]:.4f} net_maxDD={full_dd(nnav):.4f} turnover_oneway={sum(tm.values()):.4f}")
 prod_g=prod_n=1.0; prev_g=prev_n=1.0
 for y in YEARS:
  ii=[i for i in range(len(idx)) if year_of[i]==y]
  gf=float(gnav[ii[-1]]/prev_g); nf=float(nnav[ii[-1]]/prev_n)
  def intra(nav,prev):
   x=np.concatenate([[prev],nav[ii]]); dd=x/np.maximum.accumulate(x)-1
   k=int(np.argmin(dd)); trough=days[idx[ii[k-1]]] if k>0 else 'year_start'
   return float(dd.min()),trough
  gdd,gt=intra(gnav,prev_g); ndd,nt=intra(nnav,prev_n)
  yturn=sum(v for mo,v in tm.items() if mo[:4]==y)
  print(f"YEAR {nm} {y} days={len(ii)} {days[idx[ii[0]]]}..{days[idx[ii[-1]]]} daily_n={ns[ii].mean():.1f} gross_factor={gf:.4f} gross_ret={gf-1:+.4f} net0.5_factor={nf:.4f} net0.5_ret={nf-1:+.4f} intraDD_gross={gdd:.4f} trough_gross={gt} intraDD_net0.5={ndd:.4f} trough_net={nt} cum_gross={gnav[ii[-1]]:.4f} cum_net0.5={nnav[ii[-1]]:.4f} turnover_year={yturn:.4f} disappear_lasttrade={by_year.get(y,0)}")
  prod_g*=gf; prod_n*=nf; prev_g=float(gnav[ii[-1]]); prev_n=float(nnav[ii[-1]])
 print(f"YEAR_PROD {nm} prod_gross={prod_g:.4f} prod_net0.5={prod_n:.4f} (连乘应=全窗终值)")
 if nm=='FILT': assert round(float(gnav[-1]),4)==1.5202 and round(float(nnav[-1]),4)==1.4123
 if nm=='ALL': assert round(float(gnav[-1]),4)==1.3631 and round(float(nnav[-1]),4)==1.2799
 if nm=='PIT': assert round(float(gnav[-1]),4)==1.3400 and round(float(nnav[-1]),4)==1.2452
print('ANCHOR_CHECK ALL/FILT/PIT gross+net0.5 vs4309 diff=0.0000 (assert逐位通过: FILT毛1.5202净1.4123, ALL毛1.3631净1.2799, PIT毛1.3400净1.2452)')
print('NOTE 统一对照锚取PIT(规范, 无当日过滤前视); FILT含当日ST/价<3前视只作4309/4223锚点复现; ALL含ST/价<3 distressed尾部。引用逐年数须注明口径与2026为至11-30部分年')
print('NOTE 含退市只做到不删列: 消失当日退出均值=权重隐含再分配, 退市清算/归零未计, 官方退市日/清算价未核实, 各年/终值偏高幅度未核实; 消失数为末次成交代理非官方退市数')
print('NOTE T+1/涨跌停/停牌未建模: 每日收盘等权再平衡为基准记账非可执行策略, 封板/停牌不可成交、冲击、首日建仓/末日清仓成本均未核实; 粗复权(Cf前填)/|R|>0.25记0/isST缺失默认False沿4309未核实; 面板仅主板3446列非全A股')
print('formal_pass=0')
