#!/usr/bin/env python3
"""4252 小市值Q1组合纸面跟踪规格: 570只月度轮换操作可行性与纸面判据写死(只规格不下单)。
Q1口径完全沿4241: PIT真实市值(fin_bs totalShare按pubDate<=形成日取最近一期 x close_bs未复权),
每月末形成、最小市值Q1=int(0.2*elig)只、次月持有; 资格=主板&有成交&非ST&Cf>=3&市值有限>0;
窗口2021-01-04..2026-11-30; Rc=Cf前填粗复权|R|>0.25记0, valid=C有限&|R|<=0.25;
A账(理论复刻)=组内每日等权再平衡(分数股), 成本=单边换手x0.5%月末扣(4241引擎), 锚点净2.4461。
本项只做可行性实测+规格冻结, 不跑五线/分半, 不扫参数, formal_pass=0(规格类)。
实测项(事前写死): (1)Q1形成日价格(close_bs未复权)分布与每只1手(100股)所需本金;
(2)本金1万/10万/100万/1000万下等权目标按100股向下取整与贪心残差分配(残差逐手加给
   deficit/lot_cost最大且加手后绝对偏离减小者)的可覆盖只数/现金残留/权重偏离/有效只数;
(3)换手分解: 月度轮换(每月首持有日)vs日再平衡微调(其余日), 及进出名单数、日微调笔数与幅度;
(4)B账(可执行纸面近似)=月度调仓后权重漂移、不日再平衡, 分数股权重与四档本金贪心整手两版,
   同0.5%x单边换手成本(首月建仓不扣, 与A账引擎一致), 与A账终值对照;
(5)持有期成员日不可交易代理: invalid/零量/收盘近涨跌停(|Rc|>=9.8%);
(6)A账月净因子与滚动6/12月因子分布, 供纸面判据阈值冻结引用。
注: B账用Rc权重漂移近似持股, 分红/拆股/零股卖出/停牌涨跌停顺延的真实成交未核实;
整手取整用形成日close_bs, 执行日价格差未核实。"""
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
print(f'FIN rows={len(fin)} codes={fin.code.nunique()} pubDate={fin.pubDate.min()}..{fin.pubDate.max()}')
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
q1_by={}; elig_n=[]
for mo in months:
 ft=form_day[mo]
 elig=main&np.isfinite(C[ft])&(V[ft]>0)&(~isST[ft])&(Cf[ft]>=3)&np.isfinite(mcap[ft])&(mcap[ft]>0)
 ii=np.where(elig)[0]; order=ii[np.argsort(mcap[ft,ii])]; n1=int(0.2*len(order))
 elig_n.append(len(ii)); q1_by[mo]=order[:n1]
print(f'FUNNEL elig_mean={np.mean(elig_n):.1f} q1_n_mean={np.mean([len(q1_by[m]) for m in months]):.1f} formations={len(months)} last_form={days[form_day[months[-1]]]} last_q1_n={len(q1_by[months[-1]])}')

# ---- A账: 4241引擎 + 换手分解 ----
M=np.zeros((T,N),bool)
for mo in months: M[np.ix_(hold_days[mo],q1_by[mo])]=True
rets=[];ns=[];tm={};pw=None;pt=None
turn_form=0.0; turn_daily=0.0; daily_dw=[]; daily_trades=0
first_hold={hold_days[mo][0] for mo in months}
for t in idx:
 m=valid[t]&M[t]; ns.append(int(m.sum())); r=float(np.mean(Rc[t,m])); rets.append(r)
 if pw is not None:
  tgt=np.where(m,1.0/m.sum(),0.0); dw=np.abs(pw-tgt); one=0.5*float(dw.sum())
  tm[days[pt][:7]]=tm.get(days[pt][:7],0)+one
  if t in first_hold: turn_form+=one
  else:
   turn_daily+=one; daily_dw.append(dw[m]); daily_trades+=int(m.sum())
 w=np.zeros(N); w[m]=(1.0/m.sum())*(1+Rc[t,m])/(1+r); pw=w; pt=t
rets=np.array(rets); gnav=np.cumprod(1+rets)
cf=np.ones(len(idx)); cum=1.0
for i,t in enumerate(idx):
 mo=days[t][:7]; nxt=days[idx[i+1]][:7] if i+1<len(idx) else None
 if nxt!=mo and mo in tm: cum*=(1-0.005*tm[mo])
 cf[i]=cum
nnav=gnav*cf
turn_tot=float(sum(tm.values()))
print(f'PORT_A daily_n={np.mean(ns):.1f} gross={gnav[-1]:.4f} net05={nnav[-1]:.4f} turnover={turn_tot:.4f} anchor4241_net=2.4461 diff={nnav[-1]-2.4461:+.4f}')
ddw=np.concatenate(daily_dw)
print(f'TURNOVER total={turn_tot:.4f} formation_part={turn_form:.4f}({turn_form/turn_tot*100:.2f}%) daily_rebal_part={turn_daily:.4f}({turn_daily/turn_tot*100:.2f}%) months={len(months)} turn_per_month={turn_tot/len(months):.4f} turn_annualized={turn_tot/(len(months)/12):.4f} cost_drag_gross_to_net={(1-nnav[-1]/gnav[-1])*100:.4f}% cost_bp_per_month={0.005*turn_tot/len(months)*10000:.2f}')
print(f'DAILY_REBAL trades_member_days={daily_trades} per_day_mean={daily_trades/(len(idx)-len(months)):.1f} |dw|_median_bp={np.median(ddw)*10000:.4f} |dw|_p90_bp={np.percentile(ddw,90)*10000:.4f} note=字面日再平衡每日须微调全部成员')
# 名单进出
ent=[];ext=[];cont=[]
for a,bm in zip(months[:-1],months[1:]):
 sa,sb=set(q1_by[a].tolist()),set(q1_by[bm].tolist())
 ent.append(len(sb-sa)); ext.append(len(sa-sb)); cont.append(len(sa&sb))
print(f'ROTATION transitions={len(ent)} entrants_mean={np.mean(ent):.1f} exits_mean={np.mean(ext):.1f} continuing_mean={np.mean(cont):.1f} overlap_pct_mean={np.mean([c/len(q1_by[m]) for c,m in zip(cont,months[1:])])*100:.2f} names_to_trade_per_month_mean={np.mean(ent)+np.mean(ext):.1f}')

# ---- 价格分布与整手可行性 ----
prices=np.concatenate([close_bs[form_day[mo],q1_by[mo]] for mo in months])
prices=prices[np.isfinite(prices)&(prices>0)]
print(f'PRICE pooled_n={len(prices)} p10={np.percentile(prices,10):.4f} median={np.median(prices):.4f} p90={np.percentile(prices,90):.4f} max={prices.max():.4f} share_gt20yuan={np.mean(prices>20)*100:.2f}%')
mincap=np.array([float(np.sum(100*close_bs[form_day[mo],q1_by[mo]])) for mo in months])
print(f'MIN_CAPITAL_1LOT_EACH median={np.median(mincap):.0f} p10={np.percentile(mincap,10):.0f} p90={np.percentile(mincap,90):.0f} last={mincap[-1]:.0f}')
def alloc_lots(equity,p,greedy):
 n=len(p); tgt=equity/n; lot_cost=100*p
 lots=np.floor(tgt/lot_cost)
 if greedy:
  while True:
   deficit=tgt-lots*lot_cost; residual=equity-float(np.sum(lots*lot_cost))
   cand=np.where((deficit>0.5*lot_cost)&(lot_cost<=residual))[0]
   if len(cand)==0: break
   j=cand[np.argmax(deficit[cand]/lot_cost[cand])]; lots[j]+=1
 return lots
for cap in (10000,100000,1000000,10000000):
 for greedy in (False,True):
  cov=[];cash=[];l1=[];maxw=[];effn=[];mad_bp=[]
  for mo in months:
   p=close_bs[form_day[mo],q1_by[mo]]; n=len(p)
   lots=alloc_lots(cap,p,greedy); w=lots*100*p/cap
   cov.append(np.mean(lots>=1)); cash.append(1-w.sum()); l1.append(0.5*np.abs(w-1/n).sum())
   maxw.append(w.max()); mad_bp.append(np.abs(w-1/n).mean()*10000)
   wn=w/w.sum() if w.sum()>0 else w; effn.append(1.0/np.sum(wn**2) if w.sum()>0 else 0.0)
  tag='greedy' if greedy else 'floor'
  print(f'LOT_{tag} capital={cap} target_per_name={cap/np.mean([len(q1_by[m]) for m in months]):.2f} coverage_mean={np.mean(cov)*100:.2f}% covered_names_mean={np.mean(cov)*np.mean([len(q1_by[m]) for m in months]):.1f} cash_mean={np.mean(cash)*100:.2f}% weight_L1half_mean={np.mean(l1)*100:.2f}% mad_bp_mean={np.mean(mad_bp):.4f} max_weight_mean={np.mean(maxw)*100:.4f}% effN_mean={np.mean(effn):.1f}')

# ---- B账: 月度漂移(分数股 / 整手取整) ----
def run_B(cap=None):
 eq=1.0; w=np.zeros(N); nav=[]; turn=0.0
 for k,mo in enumerate(months):
  ft=form_day[mo]; pick=q1_by[mo]; n=len(pick)
  if cap is None:
   nw=np.zeros(N); nw[pick]=1.0/n
  else:
   p=close_bs[ft,pick]; equity=cap*eq; lots=alloc_lots(equity,p,True)
   nw=np.zeros(N); nw[pick]=lots*100*p/equity
  if k>0:
   one=0.5*float(np.abs(nw-w).sum()); turn+=one; eq*= (1-0.005*one)
  w=nw
  for t in hold_days[mo]:
   r=float(np.sum(w*Rc[t])); eq*= (1+r); nav.append(eq)
   w=w*(1+Rc[t])/(1+r)
 nav=np.array(nav)
 dd=float((np.concatenate([[1],nav])/np.maximum.accumulate(np.concatenate([[1],nav]))-1).min())
 return eq,turn,dd
for label,cap in [('fractional',None),('lot_greedy_10000',10000),('lot_greedy_100000',100000),('lot_greedy_1000000',1000000),('lot_greedy_10000000',10000000)]:
 eq,turn,dd=run_B(cap)
 print(f'PORT_B {label} net05={eq:.4f} turnover={turn:.4f} maxDD={dd:.4f} vs_A_ratio={eq/nnav[-1]:.4f}')

# ---- 不可交易代理 ----
mem_days=0; inv=0; zerovol=0; limup=0; limdn=0
for mo in months:
 for t in hold_days[mo]:
  pick=q1_by[mo]; mem_days+=len(pick)
  inv+=int((~valid[t,pick]).sum()); zerovol+=int((~(V[t,pick]>0)).sum())
  limup+=int((Rc[t,pick]>=0.098).sum()); limdn+=int((Rc[t,pick]<=-0.098).sum())
print(f'TRADEABILITY member_days={mem_days} invalid={inv}({inv/mem_days*100:.4f}%) zerovol_or_nan={zerovol}({zerovol/mem_days*100:.4f}%) close_near_limitup={limup}({limup/mem_days*100:.4f}%) close_near_limitdown={limdn}({limdn/mem_days*100:.4f}%) note=收盘近涨跌停为代理, 盘中封板/可成交量未核实')

# ---- 月因子分布(纸面判据引用) ----
ends={}
for i,t in enumerate(idx): ends[days[t][:7]]=nnav[i]
vals=np.array([ends[mo] for mo in months]); mf=vals/np.concatenate([[1.0],vals[:-1]])
print(f'MONTHLY_A n={len(mf)} median={np.median(mf):.4f} p10={np.percentile(mf,10):.4f} p25={np.percentile(mf,25):.4f} min={mf.min():.4f} max={mf.max():.4f} pos_share={np.mean(mf>1)*100:.2f}%')
for k in (6,12):
 roll=np.array([np.prod(mf[i:i+k]) for i in range(len(mf)-k+1)])
 print(f'ROLL{k}M_A n={len(roll)} median={np.median(roll):.4f} p10={np.percentile(roll,10):.4f} p5={np.percentile(roll,5):.4f} min={roll.min():.4f} share_below1={np.mean(roll<1)*100:.2f}% note=重叠窗口')
print('NOTE 4241定位: 日均570.5只月度组合因子非单票候选, 净2.4461, 周t+1.8096(<2), 净回撤-0.4080; 4247容量: 1000万参与率p90 0.033961%冲击拖累0.1013%(alpha=0.10假设未核实)')
print('NOTE 未核实: 真实冲击/盘口深度/竞价份额; 停牌与涨跌停顺延的真实成交价; 零股卖出券商规则; 退市末段归零; totalShare陈旧; 粗复权差; 执行日与形成日价差')
print('formal_pass=0')
