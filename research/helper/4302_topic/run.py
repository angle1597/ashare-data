#!/usr/bin/env python3
"""4302 小市值Q1容量估算(按日成交额1%/2%参与率, 4241/4247/4279口径)。
容量定义(事前写死, 只判定不调参, 规格1组不扫参数):
- Q1构造完全沿4241/4279: PIT真实市值(fin_bs totalShare按pubDate<=形成日取最近一期 x close_bs),
  每月末形成(71次, 形成日=持有月前最后一个交易日), 资格=主板&当日有成交&非ST&Cf>=3&市值有限>0,
  Q1=最小市值int(0.2*elig)只, 次月持有、组内每日等权再平衡, 窗口2021-01-04..2026-11-30。
- 面板含真实成交额amt(bs_aligned_v2.amt, 元), 不用close_bs x volume近似。
- 每形成月、每只Q1票: amt20 = 形成日前20个交易日[ft-20, ft-1](不含形成日)amt的均值,
  仅对有限且>0的观测日取均值并计数观测天数; 20日全缺失的票记缺失、剔出该月容量计算并计数
  (此时min口径容量为上界, 标未核实)。
- 单票可买额_i = 参与率 x amt20_i, 参与率两档1%/2%(预固定读数)。
- 组合容量(等权、全仓一日建仓口径, 非4247的月度增量调仓单口径)三读数:
  min口径 = N x min_i(单票可买额_i)   [全部票都不超参与率才可行, 绑定约束]
  p10口径 = N x p10_i(单票可买额_i)   [放松口径: 该容量下约10%票超参与率]
  中位口径 = N x median_i(单票可买额_i) [放松口径: 该容量下约50%票超参与率]
  N=该形成月Q1只数。逐月算后报71个月的min/p10/中位/均值; 两段=前35个形成月/后36个形成月。
- 超限票占比: 本金1万/10万/100万/1000万 x 参与率1%/2%: 单票等权额=本金/N_mo,
  超限 iff 单票等权额 > 参与率 x amt20_i; 分母=全部形成月xQ1票中amt20可观测者;
  另报有超限票的月份占比与单月超限占比最大值。
- 锚点: 三档单边成本0.5%/1.0%/1.5%(沿4274)x月度单边换手月末扣的净终值(0.5%须复现2.4461)、
  毛终值、换手; 两段净终值=段末净NAV/段前净NAV(段界=第35个形成月末持有日)。
组合因子非单票候选: 不报过线、不做奇偶分半救活、formal_pass=0。"""
import warnings, hashlib
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
W='/home/hatch/workspace/18w-work'
RATES=[0.01,0.02]; CAPITALS=[1e4,1e5,1e6,1e7]; COSTS=[0.005,0.010,0.015]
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
print(f'PANEL T={T} N={N} mainboard={int(main.sum())} {days[0]}..{days[-1]} window=2021-01-04..2026-11-30 spec_count=1 rates=1%,2% capitals=1w,10w,100w,1000w cost_tiers=0.5%,1.0%,1.5% amt_source=bs_aligned_v2.amt(yuan,real_not_approx)')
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
 ii=np.where(elig)[0]; order=ii[np.argsort(mcap[ft,ii])]
 elig_by[mo]=ii; q1_by[mo]=order[:int(0.2*len(order))]
# amt20: 形成日前20个交易日[ft-20,ft-1]有限>0观测均值 (累加和加速)
amt_ok=np.isfinite(amt)&(amt>0)
amt_f=np.where(amt_ok,amt,0.0)
cs=np.vstack([np.zeros((1,N)),np.cumsum(amt_f,axis=0)])
cc=np.vstack([np.zeros((1,N)),np.cumsum(amt_ok.astype(float),axis=0)])
def amt20(ft):
 s=cs[ft]-cs[ft-20]; c=cc[ft]-cc[ft-20]  # rows ft-20..ft-1
 return np.where(c>0,s/np.maximum(c,1),np.nan), c
# 逐形成月容量
cap_series={r:{'min':[],'p10':[],'median':[]} for r in RATES}  # 元
amt20_pool=[]; obs_pool=[]; miss_total=0; pick_total=0
month_rows=[]  # (mo,N,amt20_obs_array)
for mo in months:
 ft=form_day[mo]; q1=q1_by[mo]; a20,obs=amt20(ft)
 a=a20[q1]; o=obs[q1]; ok=np.isfinite(a)&(a>0)
 pick_total+=len(q1); miss_total+=int((~ok).sum())
 amt20_pool.append(a[ok]); obs_pool.append(o[ok])
 month_rows.append((mo,len(q1),a[ok]))
 for r in RATES:
  single=r*a[ok]
  cap_series[r]['min'].append(len(q1)*float(single.min()))
  cap_series[r]['p10'].append(len(q1)*float(np.percentile(single,10)))
  cap_series[r]['median'].append(len(q1)*float(np.median(single)))
amt20_pool=np.concatenate(amt20_pool); obs_pool=np.concatenate(obs_pool)
elig_mean=float(np.mean([len(elig_by[mo]) for mo in months]))
q1_mean=float(np.mean([len(q1_by[mo]) for mo in months]))
print(f'FUNNEL universe_mainboard={int(main.sum())} elig_mean={elig_mean:.1f} elig_min={min(len(v) for v in elig_by.values())} elig_max={max(len(v) for v in elig_by.values())} q1_n_mean={q1_mean:.1f} q1_n_min={min(len(v) for v in q1_by.values())} q1_n_max={max(len(v) for v in q1_by.values())} formations={len(months)} hold_days={len(idx)}')
print(f'AMT20 pooled_obs={len(amt20_pool)}/{pick_total} missing={miss_total} missing_share={miss_total/pick_total*100:.4f}% obs_days_mean={obs_pool.mean():.2f} obs_days_min={obs_pool.min():.0f} share_obs_lt20={np.mean(obs_pool<20)*100:.4f}% amt20_wan_min={amt20_pool.min()/1e4:.2f} amt20_wan_p1={np.percentile(amt20_pool,1)/1e4:.1f} amt20_wan_p10={np.percentile(amt20_pool,10)/1e4:.1f} amt20_wan_median={np.median(amt20_pool)/1e4:.1f} amt20_wan_p90={np.percentile(amt20_pool,90)/1e4:.1f}')
def fmt_cap(x): return f'{x/1e4:.1f}wan({x/1e8:.4f}yi)'
for r in RATES:
 for kind in ('min','p10','median'):
  s=np.array(cap_series[r][kind])
  print(f'CAPACITY rate={r*100:.0f}% def={kind} months={len(s)} cap_min={fmt_cap(s.min())} cap_p10={fmt_cap(np.percentile(s,10))} cap_median={fmt_cap(np.median(s))} cap_mean={fmt_cap(s.mean())} cap_max={fmt_cap(s.max())}')
# 两段容量(段内逐月容量中位 + 段内最小月)
seg_months=[months[:35],months[35:]]
for si,sm in enumerate(seg_months,1):
 pos=[months.index(mo) for mo in sm]
 for r in RATES:
  parts=[]
  for kind in ('min','p10','median'):
   s=np.array(cap_series[r][kind])[pos]
   parts.append(f'{kind}_median={fmt_cap(np.median(s))} {kind}_minmonth={fmt_cap(s.min())}')
  print(f'SEGCAP seg={si} months={sm[0]}..{sm[-1]} n_months={len(sm)} rate={r*100:.0f}% '+' '.join(parts))
# 超限票占比
for cap in CAPITALS:
 for r in RATES:
  over=0; tot=0; months_any=0; month_share_max=0.0
  for mo,nq,a in month_rows:
   per=cap/nq; ov=per>r*a
   over+=int(ov.sum()); tot+=len(a)
   months_any+=int(ov.any()); month_share_max=max(month_share_max,float(ov.mean()))
  print(f'OVER capital={cap:.0f} rate={r*100:.0f}% over={over}/{tot} over_share={over/tot*100:.4f}% months_any_over={months_any}/{len(months)} month_over_share_max={month_share_max*100:.4f}%')
# 引擎锚点: 毛/三档成本净终值/两段(4279引擎, 成本档沿4274)
M=np.zeros((T,N),bool)
for mo,pick in q1_by.items(): M[np.ix_(hold_days[mo],pick)]=True
rets=[];ns=[];tm={};pw=None;pt=None
for t in idx:
 m=valid[t]&M[t]; ns.append(int(m.sum())); rr=float(np.mean(Rc[t,m])); rets.append(rr)
 if pw is not None:
  tgt=np.where(m,1.0/m.sum(),0.0); tm[days[pt][:7]]=tm.get(days[pt][:7],0)+0.5*float(np.abs(pw-tgt).sum())
 w=np.zeros(N); w[m]=(1.0/m.sum())*(1+Rc[t,m])/(1+rr); pw=w; pt=t
rets=np.array(rets); gnav=np.cumprod(1+rets)
turn_total=float(sum(tm.get(mo,0.0) for mo in months))
# 段界: 第35个形成月最后一个持有日在idx中的位置
seg_end_pos=idx.index(hold_days[months[34]][-1])
print(f'ENGINE daily_n_mean={np.mean(ns):.1f} gross_terminal={gnav[-1]:.4f} turnover_total_oneway={turn_total:.4f} seg1={months[0]}..{months[34]} seg2={months[35]}..{months[-1]} seg_boundary_day={days[idx[seg_end_pos]]}')
for c in COSTS:
 cf=np.ones(len(idx)); cum=1.0
 for i,t in enumerate(idx):
  mo=days[t][:7]; nxt=days[idx[i+1]][:7] if i+1<len(idx) else None
  if nxt!=mo and mo in tm: cum*=(1-c*tm[mo])
  cf[i]=cum
 nnav=gnav*cf
 dd=float((np.concatenate([[1],nnav])/np.maximum.accumulate(np.concatenate([[1],nnav]))-1).min())
 seg1=float(nnav[seg_end_pos]); seg2=float(nnav[-1]/nnav[seg_end_pos])
 print(f'COST c={c*100:.1f}% net_terminal={nnav[-1]:.4f} maxDD_net={dd:.4f} seg1_net={seg1:.4f} seg2_net={seg2:.4f}')
print(f'ANCHOR gross={gnav[-1]:.4f} vs4241=2.6658 diff={gnav[-1]-2.6658:+.4f} turnover={turn_total:.4f} vs4241=17.1900 diff={turn_total-17.1900:+.4f} (net05 vs2.4461见COST c=0.5%行)')
print('NOTE 容量=等权全仓一日建仓口径(单票额=本金/N), 非4247月度增量调仓单口径, 故严于4247; 分多日建仓容量近似按天数放大但价格路径变化未核实; p10/中位口径为放松读数(该容量下约10%/50%票超参与率), 只有min口径是全票不超的绑定容量')
print('NOTE amt20=形成日前20个交易日[ft-20,ft-1]amt有限>0观测均值(不含形成日); amt为全天成交额, 参与率若集中于竞价/盘中短时段真实值更高、倍数未核实; amt20缺失票剔出容量计算, min口径为上界; 涨跌停封板/停牌不可买、卖出侧容量、冲击滑点均未计, 未核实')
print('NOTE 未核实: 官方退市日/退市末段归零损失(持仓消失不计入均值=隐含再分配, 终值偏高); totalShare季报陈旧与两期股本变动; 粗复权vs精确复权; 线性成本不含冲击非线性')
print('NOTE 组合因子非单票候选, 不报过线、不做奇偶分半救活; 只判定不调参')
print('formal_pass=0')
