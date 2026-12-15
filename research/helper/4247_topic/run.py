#!/usr/bin/env python3
"""4247 小市值Q1容量与冲击成本检验(4241口径Q1 + 最小市值前10子集)。
预注册(事前写死, 试验计数=1, 不扫参数):
- 组合: Q1完全沿4241(月末形成、最小市值int(0.2*elig)只、次月每日等权);
  TOP10=同elig池最小市值前10只, 同持有/等权/0.5%换手成本引擎。窗口2021-01-04..2026-11-30。
- 调仓单: 每月首个持有日为调仓日(形成日收盘定名单, 次日执行, T+1可执行口径);
  单笔金额=|目标权重-调仓前漂移权重| x 当时权益(本金 x 扣0.5%成本后净NAV, 冲击前);
  首月目标权重对现金(全买)。不含期末清仓冲击(另注)。
- 参与率 p = 单笔金额 / 调仓日全天成交额 amt(bs_aligned_v2.amt, 元)。
  amt缺失/非有限/<=0的单笔: 计入缺失计数与金额占比, 冲击按0计 => 扣冲击终值为上界, 标未核实不造数。
  注: data-3y主csv新浪段(2026-12-09起)amount留空, 本面板amt至2026-12-08且窗口止2026-11-30,
  窗口内缺失以实测计数为准。
- 冲击模型(仅一格, 不扫): 单笔额外滑点 s = alpha x p, alpha=0.10(沿4220的alpha量级;
  p=1%->10bp, p=5%->50bp), 为0.5%换手成本之外的额外冲击, 假设未核实。
  当月冲击拖累 = sum_i |dw_i| x s_i, 以因子(1-拖累)乘入净NAV(调仓月首日计)。
- 本金四档: 1万/10万/100万/1000万。formal_pass=0(容量检验非过线候选, 不跑五线)。"""
import warnings, hashlib
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
W='/home/hatch/workspace/18w-work'
ALPHA=0.10; CAPITALS=[1e4,1e5,1e6,1e7]
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()[:16]
print('SHA cache_full5_v2',sha(f'{W}/data/cache_full5_v2.npz'),'bs_aligned_v2',sha(f'{W}/bs_aligned_v2.npz'),'fin_bs',sha(f'{W}/data/fin_bs.csv.gz'))
d=np.load(f'{W}/data/cache_full5_v2.npz'); O,C,H,L,V=(d[k].astype(float) for k in 'OCHLV')
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool); close_bs=b['close_bs'].astype(float); amt=b['amt'].astype(float)
assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
print(f'PANEL T={T} N={N} {days[0]}..{days[-1]} window=2021-01-04..2026-11-30 trial_count=1 alpha={ALPHA}')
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
picks={'Q1':{},'TOP10':{}}
for mo in months:
 ft=form_day[mo]
 elig=main&np.isfinite(C[ft])&(V[ft]>0)&(~isST[ft])&(Cf[ft]>=3)&np.isfinite(mcap[ft])&(mcap[ft]>0)
 ii=np.where(elig)[0]; order=ii[np.argsort(mcap[ft,ii])]
 picks['Q1'][mo]=order[:int(0.2*len(order))]; picks['TOP10'][mo]=order[:10]
def simulate(pick_by):
 """4241引擎 + 记录每月调仓单(dw, 调仓日, 调仓前净NAV)。"""
 M=np.zeros((T,N),bool)
 for mo,pick in pick_by.items(): M[np.ix_(hold_days[mo],pick)]=True
 rets=[];ns=[];tm={};pw=None;pt=None; trades=[]  # (month, exec_day, dw_vec, nav_before_month_factor_placeholder)
 # 先跑引擎得每日净NAV(0.5%月末扣), 同时记录权重漂移
 daily_w={}; 
 for t in idx:
  m=valid[t]&M[t]; ns.append(int(m.sum())); r=float(np.mean(Rc[t,m])); rets.append(r)
  if pw is not None:
   tgt=np.where(m,1.0/m.sum(),0.0); tm[days[pt][:7]]=tm.get(days[pt][:7],0)+0.5*float(np.abs(pw-tgt).sum())
  w=np.zeros(N); w[m]=(1.0/m.sum())*(1+Rc[t,m])/(1+r); pw=w; pt=t; daily_w[t]=w
 rets=np.array(rets); gnav=np.cumprod(1+rets)
 cf=np.ones(len(idx)); cum=1.0
 for i,t in enumerate(idx):
  mo=days[t][:7]; nxt=days[idx[i+1]][:7] if i+1<len(idx) else None
  if nxt!=mo and mo in tm: cum*=(1-0.005*tm[mo])
  cf[i]=cum
 nnav=gnav*cf
 # 调仓单: 每月首个持有日, 目标=当月名单等权(以首日valid为准同引擎), 调仓前权重=上月末漂移权重(首月为0)
 pos={t:i for i,t in enumerate(idx)}
 for k,mo in enumerate(months):
  t0=hold_days[mo][0]; m=valid[t0]&M[t0]
  tgt=np.where(m,1.0/m.sum(),0.0)
  prev=np.zeros(N) if k==0 else daily_w[hold_days[months[k-1]][-1]]
  nav_before=1.0 if k==0 else float(nnav[pos[hold_days[months[k-1]][-1]]])
  dw=tgt-prev
  trades.append((mo,t0,dw,nav_before))
 return dict(dn=float(np.mean(ns)),gross=float(gnav[-1]),net=float(nnav[-1]),
             turn=float(sum(tm.values())),trades=trades,
             dd=float((np.concatenate([[1],nnav])/np.maximum.accumulate(np.concatenate([[1],nnav]))-1).min()))
for name in ('Q1','TOP10'):
 k=simulate(picks[name])
 print(f"PORT {name} daily_n={k['dn']:.1f} gross={k['gross']:.4f} net05={k['net']:.4f} maxDD_net={k['dd']:.4f} turnover={k['turn']:.4f} formations={len(months)} pick_n_mean={np.mean([len(picks[name][mo]) for mo in months]):.1f}")
 # 汇总全部单笔: |dw|*nav_before (单位:本金倍数), amt
 dwabs=[]; amts=[]; miss_n=0; miss_notional=0.0; tot_notional=0.0; n_trades=0
 per_month=[]  # (sum |dw|^2*nav/amt over observed) 供冲击拖累: drag=alpha*capital*that
 for mo,t0,dw,navb in k['trades']:
  ii=np.where(np.abs(dw)>1e-12)[0]; n_trades+=len(ii)
  a=amt[t0,ii]; ok=np.isfinite(a)&(a>0)
  notional=np.abs(dw[ii])*navb  # x capital
  tot_notional+=float(notional.sum()); miss_n+=int((~ok).sum()); miss_notional+=float(notional[~ok].sum())
  dwabs.append(notional[ok]); amts.append(a[ok])
  per_month.append(float(np.sum((np.abs(dw[ii][ok])**2)*navb/a[ok])))  # drag=alpha*capital*this
 dwabs=np.concatenate(dwabs); amts=np.concatenate(amts); per_month=np.array(per_month)
 print(f"TRADES {name} n_single={n_trades} amt_observed={len(amts)} amt_missing={miss_n} missing_notional_share={miss_notional/tot_notional:.6f} total_notional_x_capital={tot_notional:.4f} amt_median_wan={np.median(amts)/1e4:.1f} amt_p10_wan={np.percentile(amts,10)/1e4:.1f}")
 for cap in CAPITALS:
  p=cap*dwabs/amts
  drag_month=ALPHA*cap*per_month
  term_impact=k['net']*float(np.prod(1-drag_month))
  print(f"CAP {name} capital={cap:.0f} part_median_pct={np.median(p)*100:.6f} part_p90_pct={np.percentile(p,90)*100:.6f} part_max_pct={p.max()*100:.4f} share_gt5pct={np.mean(p>0.05)*100:.4f}% n_gt5={int((p>0.05).sum())}/{len(p)} impact_drag_total_pct={(1-np.prod(1-drag_month))*100:.4f} term_net05={k['net']:.4f} term_after_impact={term_impact:.4f}")
print('ANCHOR Q1 net05 vs4241=2.4461 (see PORT Q1 line)')
print('NOTE 冲击alpha=0.10单格预注册假设未核实; amt缺失单笔冲击按0计, 扣冲击终值为上界; 全天amt口径(非竞价/盘口), 参与率乐观; 不含期末清仓冲击; 0.5%换手成本已先扣, 冲击为额外')
print('formal_pass=0')
