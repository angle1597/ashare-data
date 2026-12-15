#!/usr/bin/env python3
"""4274 小市值Q1组合成本敏感性检验(4241口径, 只判定不调参不改规格)。
机制: 小市值溢价若真实须扛住成本, 成本敏感性判定其可交易性。
口径完全沿4241/4229: PIT真实市值(fin_bs totalShare按pubDate<=形成日取最近一期 x close_bs未复权),
每月末形成、最小市值五分位Q1=int(0.2*elig)只、次月持有、组内每日等权再平衡;
资格(形成日): 主板&有成交&非ST&Cf>=3&市值有限>0; 窗口2021-01-04..2026-11-30;
Rc=Cf前填粗复权|R|>0.25记0, valid=C有限&|R|<=0.25。
唯一变化: 单边成本参数 c 取 0.5%/1.0%/1.5% 三档(另加0%毛值作对照并注明, 不计trial),
成本=c x 月度单边换手(日等权再平衡+成员更替的单边换手按月累计, 4241/4229引擎)月末扣,
净NAV=毛NAV x 累计成本因子 prod_m(1-c*turn_m)。
每档算净终值/净最大回撤/周t(周收益沿4241: ISO周一为键、周内最后交易日净NAV之比,
t=mean/(std(ddof=1)/sqrt(n)))。盈亏平衡单边成本: 解 net(c)=gross*prod_m(1-c*turn_m)=1,
net(c)在c>=0单调递减, 二分法 c in [0,0.20], 迭代至区间宽<1e-10, 并回代验证net(c*)=1。
组合因子非单票候选: 不报过线、不做奇偶分半、formal_pass=0。trial_count=3(成本档数)。"""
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
COSTS=[0.0,0.005,0.010,0.015]
print(f'PANEL T={T} N={N} mainboard={int(main.sum())} {days[0]}..{days[-1]} window=2021-01-04..2026-11-30 trial_count=3 cost_tiers=0.5%,1.0%,1.5% (0%=gross reference, not a trial)')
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
# 4241 engine, cost factored out: daily EW gross rets + monthly one-way turnover
rets=[];ns=[];tm={};pw=None;pt=None
for t in idx:
 m=valid[t]&M[t]; ns.append(int(m.sum())); r=float(np.mean(Rc[t,m])); rets.append(r)
 if pw is not None:
  tgt=np.where(m,1.0/m.sum(),0.0); tm[days[pt][:7]]=tm.get(days[pt][:7],0)+0.5*float(np.abs(pw-tgt).sum())
 w=np.zeros(N); w[m]=(1.0/m.sum())*(1+Rc[t,m])/(1+r); pw=w; pt=t
rets=np.array(rets); gnav=np.cumprod(1+rets); gross=float(gnav[-1])
turn_m=np.array([tm.get(mo,0.0) for mo in months]); turn_total=float(turn_m.sum())
elig_mean=float(np.mean([len(elig_by[mo]) for mo in months]))
q1_mean=float(np.mean([len(q1_by[mo]) for mo in months]))
print(f'FUNNEL universe_mainboard={int(main.sum())} elig_mean={elig_mean:.1f} elig_min={min(len(v) for v in elig_by.values())} elig_max={max(len(v) for v in elig_by.values())} q1_n_mean={q1_mean:.1f} formations={len(months)} hold_days={len(idx)} daily_n_mean={np.mean(ns):.1f}')
print(f'TURNOVER total_oneway={turn_total:.4f} monthly_mean={turn_m.mean():.4f} monthly_min={turn_m.min():.4f} monthly_max={turn_m.max():.4f} months_with_turnover={int((turn_m>0).sum())}/{len(months)}')
def nav_at(c):
 cf=np.ones(len(idx)); cum=1.0
 for i,t in enumerate(idx):
  mo=days[t][:7]; nxt=days[idx[i+1]][:7] if i+1<len(idx) else None
  if nxt!=mo and mo in tm: cum*=(1-c*tm[mo])
  cf[i]=cum
 return gnav*cf
def weekly_rets(nnav):
 wk={}
 for i,t in enumerate(idx):
  ts=pd.Timestamp(days[t]); key=(ts-pd.Timedelta(days=int(ts.weekday()))).strftime('%Y-%m-%d'); wk[key]=nnav[i]
 wv=np.array([wk[k] for k in sorted(wk)]); return wv[1:]/wv[:-1]-1
rows={}
for c in COSTS:
 nnav=nav_at(c); net=float(nnav[-1])
 dd=float((np.concatenate([[1],nnav])/np.maximum.accumulate(np.concatenate([[1],nnav]))-1).min())
 wr=weekly_rets(nnav); wt=float(wr.mean()/(wr.std(ddof=1)/np.sqrt(len(wr))))
 rows[c]=dict(net=net,dd=dd,wt=wt,nweeks=len(wr),wmean=float(wr.mean()),wstd=float(wr.std(ddof=1)),drag=net/gross)
 tag='gross_ref' if c==0 else 'tier'
 print(f"COST c={c*100:.1f}% {tag} net_terminal={net:.4f} maxDD_net={dd:.4f} weekly_t={wt:+.4f} n_weeks={len(wr)} weekly_mean={wr.mean():+.6f} weekly_std={wr.std(ddof=1):.6f} cost_drag_factor={net/gross:.4f}")
print(f"ANCHOR gross={gross:.4f} vs4241=2.6658 diff={gross-2.6658:+.4f} net05={rows[0.005]['net']:.4f} vs4241=2.4461 diff={rows[0.005]['net']-2.4461:+.4f} dd05={rows[0.005]['dd']:.4f} vs4241=-0.4080 diff={rows[0.005]['dd']+0.4080:+.4f} weekly_t05={rows[0.005]['wt']:+.4f} vs4241=+1.8096 diff={rows[0.005]['wt']-1.8096:+.4f} turnover={turn_total:.4f} vs4241=17.1900")
# breakeven: net(c)=gross*prod(1-c*turn_m)=1, bisection (monotone decreasing in c)
def net_of(c): return gross*float(np.prod(1-c*turn_m))
lo,hi=0.0,0.20
assert net_of(lo)>1.0>net_of(hi), (net_of(lo),net_of(hi))
it=0
while hi-lo>1e-10:
 mid=0.5*(lo+hi); it+=1
 if net_of(mid)>1.0: lo=mid
 else: hi=mid
c_star=0.5*(lo+hi)
# cross-check terminal from full NAV path at c_star (month-end deduction timing)
nav_star=float(nav_at(c_star)[-1])
print(f'BREAKEVEN method=bisection net(c)=gross*prod_m(1-c*turn_m)=1 bracket=[0,0.20] iters={it} tol=1e-10 c_star={c_star:.6f} c_star_pct={c_star*100:.4f}% net_at_c_star={net_of(c_star):.6f} nav_path_check={nav_star:.6f}')
print(f"BREAKEVEN_RATIO c_star_vs_0.5pct={c_star/0.005:.2f}x c_star_vs_1.5pct={c_star/0.015:.2f}x net15_vs_1={rows[0.015]['net']:.4f}")
print('TABLE cost_pct net_terminal maxDD_net weekly_t cost_drag_factor')
for c in COSTS:
 r=rows[c]; print(f"ROW {c*100:.1f} {r['net']:.4f} {r['dd']:.4f} {r['wt']:+.4f} {r['drag']:.4f}")
print('NOTE 成本=c x 月度单边换手月末扣(换手含日等权再平衡与成员更替, 沿4241引擎); 首日建仓与末日清仓成本未扣(4241口径); 0%为毛值对照不计trial, trial_count=3')
print('NOTE 未核实: 官方退市日/退市末段归零损失(持仓消失不计入均值=隐含再分配, 终值与平衡点均偏高幅度未核实); totalShare季报陈旧与两期股本变动; 粗复权vs精确复权; 涨跌停无法成交/停牌无法调仓/小票真实冲击成本未核实, 线性成本模型不含冲击的非线性放大')
print('NOTE 组合因子非单票候选, 不报过线、不做奇偶分半救活; 只判定不调参不改规格')
print('formal_pass=0')
