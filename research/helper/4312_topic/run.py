#!/usr/bin/env python3
"""4312 随机选股对照组1000次: Q1同持仓数同窗终值分位(4301 Q1引擎)。
机制: 若Q1小市值溢价只是同资格池任意同只数组合的共同涨幅/分散效果, Q1净终值应落在
随机组合分布中部; 若在高分位, 超出部分才与市值排序(及其成员持续性/低换手)有关。
口径完全同4241/4279/4301: 本地18w-work面板, PIT真实市值(fin_bs totalShare按pubDate<=形成日
取最近一期 x close_bs未复权), 每月末形成, 资格=主板&有成交&非ST&Cf>=3&市值有限>0,
Q1=最小市值int(0.2*elig)只, 次月持有、组内每日等权再平衡, 窗口2021-01-04..2026-11-30,
Rc=Cf前填粗复权|R|>0.25记0, valid=C有限&|R|<=0.25, 成本=单边费率 x 月度单边换手月末扣
(换手含日等权再平衡与成员更替, 4241引擎逐日0.5*sum|昨日漂移权重-今日目标权重|并归属
昨日所在月; 首日建仓/末日清仓未扣), 周t=ISO周一键、周内最后交易日净NAV之比。
随机对照(唯一规格, trial_count=1, n_sim=1000): 固定种子4312 (np.random.default_rng(4312)),
每月形成时从当月同一资格池无放回随机抽与当月Q1相同只数, 次月每日等权, 换手/成本口径
与Q1引擎逐字相同(稠密矩阵向量化实现, float32成员矩阵, 其余float64累计)。
报: 0.5%成本随机净终值中位/p95/p99与Q1分位(分位=100*随机终值<Q1终值的占比, 另报>=Q1次数),
三档成本0.25%/0.5%/1%下同量, 两段(2021-2023/2024-2026, 0.5%成本)随机分布与Q1分位;
另报毛终值与换手分布以拆分选股与换手成本拖累。锚点须复现4301: Q1净2.4461周t+1.8096。
组合因子非单票候选, in-sample, 不报过线、不做奇偶分半救活、formal_pass=0。"""
import warnings, hashlib
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
W='/home/hatch/workspace/18w-work'
NSIM=1000; SEED=4312; COSTS=[0.0025,0.005,0.01]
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
print(f'PANEL T={T} N={N} mainboard={int(main.sum())} {days[0]}..{days[-1]} window=2021-01-04..2026-11-30 trial_count=1 n_sim={NSIM} seed={SEED} rng=default_rng draw=monthly_without_replacement_same_elig_pool_same_n_as_Q1 main_cost_oneway=0.5% cost_grid=0.25%/0.5%/1% segments=2021-2023/2024-2026')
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
def run_engine(pick_by):
 M=np.zeros((T,N),bool)
 for mo,pick in pick_by.items(): M[np.ix_(hold_days[mo],pick)]=True
 rets=[];ns=[];tm={};pw=None;pt=None
 for t in idx:
  m=valid[t]&M[t]; ns.append(int(m.sum())); r=float(np.mean(Rc[t,m])); rets.append(r)
  if pw is not None:
   tgt=np.where(m,1.0/m.sum(),0.0); tm[days[pt][:7]]=tm.get(days[pt][:7],0)+0.5*float(np.abs(pw-tgt).sum())
  w=np.zeros(N); w[m]=(1.0/m.sum())*(1+Rc[t,m])/(1+r); pw=w; pt=t
 rets=np.array(rets); gnav=np.cumprod(1+rets)
 turn_m=np.array([tm.get(mo,0.0) for mo in months])
 return dict(gnav=gnav,tm=tm,gross=float(gnav[-1]),turn=float(turn_m.sum()),
             turn_m=turn_m,daily_n=float(np.mean(ns)))
seg1_end=max(i for i,t in enumerate(idx) if days[t]<='2023-12-31')
seg1_day=idx[seg1_end]; seg1_mo_idx=max(i for i,mo in enumerate(months) if mo<='2023-12')
print(f'SEGMENTS seg1={days[idx[0]]}..{days[seg1_day]} seg2={days[idx[seg1_end+1]]}..{days[idx[-1]]} seg1_hold_days={seg1_end+1} seg2_hold_days={len(idx)-seg1_end-1} def=seg1_netNAV_end/1,seg2_netNAV_final/netNAV_seg1end,product=full_net')
def q1_metrics(eng,cost):
 cf=np.ones(len(idx)); cum=1.0
 for i,t in enumerate(idx):
  mo=days[t][:7]; nxt=days[idx[i+1]][:7] if i+1<len(idx) else None
  if nxt!=mo and mo in eng['tm']: cum*=(1-cost*eng['tm'][mo])
  cf[i]=cum
 nnav=eng['gnav']*cf
 dd=float((np.concatenate([[1],nnav])/np.maximum.accumulate(np.concatenate([[1],nnav]))-1).min())
 wk={}
 for i,t in enumerate(idx):
  ts=pd.Timestamp(days[t]); key=(ts-pd.Timedelta(days=int(ts.weekday()))).strftime('%Y-%m-%d'); wk[key]=nnav[i]
 wv=np.array([wk[k] for k in sorted(wk)]); wr=wv[1:]/wv[:-1]-1
 wt=float(wr.mean()/(wr.std(ddof=1)/np.sqrt(len(wr))))
 return dict(net=float(nnav[-1]),dd=dd,wt=wt,nweeks=len(wr),
             seg1=float(nnav[seg1_end]),seg2=float(nnav[-1]/nnav[seg1_end]))
q1=run_engine(q1_by); qm={c:q1_metrics(q1,c) for c in COSTS}
elig_mean=float(np.mean([len(elig_by[mo]) for mo in months]))
q1_mean=float(np.mean([len(q1_by[mo]) for mo in months]))
print(f'FUNNEL universe_mainboard={int(main.sum())} elig_mean={elig_mean:.1f} elig_min={min(len(v) for v in elig_by.values())} elig_max={max(len(v) for v in elig_by.values())} q1_n_mean={q1_mean:.1f} formations={len(months)} hold_days={len(idx)} daily_n_mean_q1={q1["daily_n"]:.1f} draw_n_per_month=q1_n_same')
print(f"Q1 gross_terminal={q1['gross']:.4f} net_terminal_0.5pct={qm[0.005]['net']:.4f} maxDD_net={qm[0.005]['dd']:.4f} weekly_t={qm[0.005]['wt']:+.4f} n_weeks={qm[0.005]['nweeks']} turnover_total_oneway={q1['turn']:.4f}")
print(f"ANCHOR q1_net={qm[0.005]['net']:.4f} vs4301=2.4461 diff={qm[0.005]['net']-2.4461:+.4f} q1_weekly_t={qm[0.005]['wt']:+.4f} vs4301=+1.8096 diff={qm[0.005]['wt']-1.8096:+.4f}")
# ---- 随机对照1000次: 稠密矩阵向量化, 换手口径与run_engine逐字相同 ----
rng=np.random.default_rng(SEED)
gnav=np.ones(NSIM); gnav_seg1=None
tm_rand=np.zeros((NSIM,len(months)))  # 月度单边换手, 归属昨日所在月(同引擎)
pw=None; prev_mo_idx=None; daily_n_sum=0.0; ndays=0
rows=np.arange(NSIM)[:,None]
for mi,mo in enumerate(months):
 elig=elig_by[mo]; k=len(q1_by[mo])
 keys=rng.random((NSIM,len(elig)),dtype=np.float32)
 part=np.argpartition(keys,k-1,axis=1)[:,:k]
 picks=elig[part]  # NSIM x k, 无放回
 M=np.zeros((NSIM,N),dtype=np.float32); M[rows,picks]=1.0
 for t in hold_days[mo]:
  vt=valid[t]; rct=Rc[t].astype(np.float32)
  Mv=M*vt  # 当日有效成员
  counts=Mv.sum(axis=1)
  rets=(Mv@rct)/counts
  tgt=Mv/counts[:,None]
  if pw is not None:
   tm_rand[:,prev_mo_idx]+=0.5*np.abs(pw-tgt).sum(axis=1)
  pw=tgt*((1.0+rct)[None,:]/(1.0+rets.astype(np.float32))[:,None])
  gnav*=1.0+rets.astype(float)
  daily_n_sum+=float(counts.mean()); ndays+=1
  if t==seg1_day: gnav_seg1=gnav.copy()
  prev_mo_idx=mi
assert gnav_seg1 is not None and ndays==len(idx)
turn_rand=tm_rand.sum(axis=1)
def dist(arr,q1val):
 return dict(median=float(np.median(arr)),p5=float(np.percentile(arr,5)),
             p95=float(np.percentile(arr,95)),p99=float(np.percentile(arr,99)),
             mn=float(arr.min()),mx=float(arr.max()),
             pct=float(100.0*np.mean(arr<q1val)),ge=int(np.sum(arr>=q1val)))
print(f'RAND daily_n_mean={daily_n_sum/ndays:.1f} hold_days={ndays}')
g=dist(gnav,q1['gross'])
print(f"RAND_GROSS median={g['median']:.4f} p5={g['p5']:.4f} p95={g['p95']:.4f} p99={g['p99']:.4f} min={g['mn']:.4f} max={g['mx']:.4f} q1_gross={q1['gross']:.4f} q1_percentile={g['pct']:.2f} n_ge_q1={g['ge']}/{NSIM}")
td=dist(turn_rand,q1['turn'])
print(f"RAND_TURNOVER median={td['median']:.4f} p5={td['p5']:.4f} p95={td['p95']:.4f} p99={td['p99']:.4f} q1_turnover={q1['turn']:.4f} q1_percentile={td['pct']:.2f} n_ge_q1={td['ge']}/{NSIM} monthly_median={td['median']/len(months):.4f} q1_monthly={q1['turn']/len(months):.4f}")
print('TABLE_COST cost_oneway rand_net_median rand_net_p5 rand_net_p95 rand_net_p99 rand_net_min rand_net_max q1_net q1_percentile n_ge_q1')
net_by_cost={}
for c in COSTS:
 net=gnav*np.prod(1.0-c*tm_rand,axis=1); net_by_cost[c]=net
 s=dist(net,qm[c]['net'])
 print(f"COSTROW {c*100:.2f}pct {s['median']:.4f} {s['p5']:.4f} {s['p95']:.4f} {s['p99']:.4f} {s['mn']:.4f} {s['mx']:.4f} {qm[c]['net']:.4f} {s['pct']:.2f} {s['ge']}/{NSIM}")
# 两段(0.5%成本): seg1净NAV含2023年12月成本(同4301), seg2=全窗净/seg1
c=0.005
seg1_rand=gnav_seg1*np.prod(1.0-c*tm_rand[:,:seg1_mo_idx+1],axis=1)
seg2_rand=net_by_cost[c]/seg1_rand
print('TABLE_SEGMENT segment rand_net_median rand_net_p5 rand_net_p95 rand_net_p99 q1_net q1_percentile n_ge_q1')
for name,arr,qv in [('seg1_2021-2023',seg1_rand,qm[c]['seg1']),('seg2_2024-2026',seg2_rand,qm[c]['seg2'])]:
 s=dist(arr,qv)
 print(f"SEGROW {name} {s['median']:.4f} {s['p5']:.4f} {s['p95']:.4f} {s['p99']:.4f} {qv:.4f} {s['pct']:.2f} {s['ge']}/{NSIM}")
prod=float(np.median(seg1_rand)*np.median(seg2_rand))
print(f"SEG_CHECK q1_seg_product={qm[c]['seg1']*qm[c]['seg2']:.4f} q1_full_net={qm[c]['net']:.4f} rand_median_product_note=median_seg1_x_median_seg2={prod:.4f}_ne_median_full(分位不可乘)")
print('NOTE 分位定义=100*随机终值<Q1终值占比, p95/p99=np.percentile线性插值; 随机每月全量重抽成员持续性远低于Q1, 换手与成本拖累含在净分位内, 毛分位单列以拆分; 首日建仓与末日清仓成本未扣(4241口径, 随机组合同样未扣首月建仓)')
print('NOTE 未核实: 官方退市日/退市末段归零损失(持仓消失不计入均值=隐含再分配, Q1与随机终值均偏高、退市暴露差未核实); totalShare季报陈旧与两期股本变动; 粗复权vs精确复权; 涨跌停无法成交/停牌无法调仓/真实冲击成本未核实, 线性成本不含冲击非线性; 随机分布仅对本种子/本规格成立, 换种子分位尾部计数会变(未核实幅度)')
print('NOTE 组合因子非单票候选, in-sample, 不报过线、不做奇偶分半救活; 只判定不调参')
print('formal_pass=0')
