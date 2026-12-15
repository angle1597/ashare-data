"""4335 Q1剔高换手Q5版滑点敏感: 4329口径单边额外冲击两档判定。
构造/数据/窗口/引擎完全沿4329(其沿4326): 月度形成, 资格=主板&有成交&非ST&Cf>=3&
PIT市值有限>0, Q1=最小市值int(0.2*elig)只, Q1内按形成日turn降序剔最高
int(0.2*len(Q1))只, 次月持有、组内每日等权再平衡, 窗口2021-01-04..2026-11-30,
Rc=Cf前填粗复权|R|>0.25记0, valid=C有限&|R|<=0.25。
冲击如何计入换手(本项唯一变量, 事前写死、只判定不调参): 基准档=4329单边费率0.5%;
额外冲击档在同一月度单边换手tm[mo]上再加单边0.15%/0.3%, 即总单边费率0.65%/0.80%,
与基准成本同一时点月末一并扣: 月末因子=(1-(0.005+extra)*tm[mo])。
tm[mo]=该月内逐日0.5*sum|昨日收盘权重-今日目标等权|之和(月度单边换手, 含每日
等权再平衡与月度换仓漂移, 4329引擎原样); 首日建仓/末日清仓成本未扣(沿4329)。
冲击按换手线性计: 每单位换手同价, 不随单票成交额/市值/波动/参与率变化,
不含涨跌停未成交与非线性冲击——线性假设未核实, 本项只测该假设下的敏感度。
对照量: 各档净终值与周t(净NAV周收益, ISO周一键、周内最后交易日之比, 302周,
t=mean/(std/sqrt(n))), 附相对基准的终值比/周t差、两段、净回撤。
scope=FULL为主判定, ODD/EVEN(代码末位奇/偶, 4329分半宇宙)同口径附带对照,
不换分半、不扫冲击档位救活、不改剔除比例/换手窗/阈值。trial_count=1(两档冲击
为预固定敏感档, 非参数搜索)。组合因子(日均约457只月度轮换)非单票、
in-sample(4326/4329已看全样本), 本项为敏感度诊断, formal_pass=0恒定,
不报单票过线、不改主线。锚点须复现4329三scope基准净终值/周t/换手。
需pyarrow, 用.venv-realtime的python。"""
import datetime, hashlib, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
W='/home/hatch/workspace/18w-work'
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()[:16]
print('SHA cache_full5_v2',sha(f'{W}/data/cache_full5_v2.npz'),'bs_aligned_v2',sha(f'{W}/bs_aligned_v2.npz'),'fin_bs',sha(f'{W}/data/fin_bs.csv.gz'),'daily_bs',sha(f'{W}/data/daily_bs.parquet'))
d=np.load(f'{W}/data/cache_full5_v2.npz'); O,C,H,L,V=(d[k].astype(float) for k in 'OCHLV')
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool); close_bs=b['close_bs'].astype(float)
assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
bs=pd.read_parquet(f'{W}/data/daily_bs.parquet',columns=['date','code','turn'])
bs['sym']=bs['code'].str.replace('.','',regex=False)
didx={x:i for i,x in enumerate(days)}; sidx={s:i for i,s in enumerate(syms)}
bs=bs[bs['date'].isin(didx)&bs['sym'].isin(sidx)]
turn=np.full((T,N),np.nan)
turn[bs['date'].map(didx).values,bs['sym'].map(sidx).values]=bs['turn'].values.astype(float)
print(f'PANEL T={T} N={N} mainboard={int(main.sum())} {days[0]}..{days[-1]} window=2021-01-04..2026-11-30 trial_count=1 turn_rows_aligned={len(bs)}')
fin=pd.read_csv(f'{W}/data/fin_bs.csv.gz',usecols=['code','pubDate','totalShare'],dtype={'code':str})
fin['code']=fin['code'].str.replace('.','',regex=False)
fin=fin[fin['totalShare']>0].sort_values(['code','pubDate'])
day_ord=np.array([pd.Timestamp(x).toordinal() for x in days])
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
def monday(x):
 dt=datetime.date.fromisoformat(x); return (dt-datetime.timedelta(days=dt.weekday())).isoformat()
week_key=[monday(x) for x in days]
months=sorted({days[t][:7] for t in idx})
last_digit=np.array([int(s[-1]) for s in syms])
SCOPES={'FULL':np.ones(N,bool),'ODD':last_digit%2==1,'EVEN':last_digit%2==0}
print('SCOPE_N '+' '.join(f'{k}={int((v&main).sum())}' for k,v in SCOPES.items()))
def build(sm):
 form={mo:max(t for t in range(T) if days[t][:7]<mo) for mo in months}
 hold={mo:[t for t in idx if days[t][:7]==mo] for mo in months}
 elig_by={}; q1_by={}; kept_by={}; drop_n={}; miss_n={}
 for mo in months:
  ft=form[mo]
  elig=sm&main&np.isfinite(C[ft])&(V[ft]>0)&(~isST[ft])&(Cf[ft]>=3)&np.isfinite(mcap[ft])&(mcap[ft]>0)
  ii=np.where(elig)[0]; order=ii[np.argsort(mcap[ft,ii])]
  q1=order[:int(0.2*len(order))]
  tv=turn[ft,q1]; ok=np.isfinite(tv)&(tv>0)
  miss_n[mo]=int((~ok).sum())
  k=int(0.2*len(q1))
  ranked=q1[ok][np.argsort(tv[ok],kind='stable')]
  drop=set(ranked[-k:].tolist()) if k>0 else set()
  elig_by[mo]=ii; q1_by[mo]=q1
  kept_by[mo]=np.array([j for j in q1 if j not in drop])
  drop_n[mo]=len(drop)
 return form,hold,elig_by,q1_by,kept_by,drop_n,miss_n
def engine(hold,picks):
 M=np.zeros((T,N),bool)
 for mo in months: M[np.ix_(hold[mo],picks[mo])]=True
 rets=[];ns=[];tm={};pw=None;pt=None
 for t in idx:
  m=valid[t]&M[t]; ns.append(int(m.sum())); r=float(np.mean(Rc[t,m])); rets.append(r)
  if pw is not None:
   tgt=np.where(m,1.0/m.sum(),0.0)
   pk=days[pt][:7]; tm[pk]=tm.get(pk,0)+0.5*float(np.abs(pw-tgt).sum())
  w=np.zeros(N); w[m]=(1.0/m.sum())*(1+Rc[t,m])/(1+r); pw=w; pt=t
 gnav=np.cumprod(1+np.array(rets))
 return dict(dn=float(np.mean(ns)),gross=float(gnav[-1]),gnav=gnav,tm=tm,
             turn=float(sum(tm.values())))
seg1_end=max(i for i,t in enumerate(idx) if days[t]<='2023-12-31')
print(f'SEGMENTS seg1={days[idx[0]]}..{days[idx[seg1_end]]} seg2={days[idx[seg1_end+1]]}..{days[idx[-1]]} def=seg1_netNAV_end,seg2=final/seg1end,product=full_net')
def metrics(eng,cost):
 cf=np.ones(len(idx)); cum=1.0
 for i,t in enumerate(idx):
  mo=days[t][:7]; nxt=days[idx[i+1]][:7] if i+1<len(idx) else None
  if nxt!=mo and mo in eng['tm']: cum*=(1-cost*eng['tm'][mo])
  cf[i]=cum
 nnav=eng['gnav']*cf
 dd=float((np.concatenate([[1],nnav])/np.maximum.accumulate(np.concatenate([[1],nnav]))-1).min())
 wk={}
 for i,t in enumerate(idx): wk[week_key[t]]=nnav[i]
 wv=np.array([wk[k] for k in sorted(wk)]); wr=wv[1:]/wv[:-1]-1
 wt=float(wr.mean()/(wr.std(ddof=1)/np.sqrt(len(wr))))
 return dict(net=float(nnav[-1]),nnav=nnav,dd=dd,wr=wr,wt=wt,
             seg1=float(nnav[seg1_end]),seg2=float(nnav[-1]/nnav[seg1_end]))
TIERS=[(0.0,'baseline'),(0.0015,'extra0.15pct'),(0.0030,'extra0.30pct')]
BASE_RATE=0.005
ANCHOR={'FULL':(3.1386,2.2117,24.6754),'ODD':(2.9543,2.0998,24.5137),'EVEN':(3.2875,2.2988,24.8900)}
results={}
for sc,sm in SCOPES.items():
 form,hold,elig_by,q1_by,kept_by,drop_n,miss_n=build(sm)
 eng=engine(hold,kept_by)
 elig_ns=[len(elig_by[mo]) for mo in months]; q1_ns=[len(q1_by[mo]) for mo in months]
 kept_ns=[len(kept_by[mo]) for mo in months]
 miss_total=int(sum(miss_n.values())); q1_total=int(sum(q1_ns))
 tm_vals=np.array([eng['tm'].get(mo,0.0) for mo in months])
 print(f"FUNNEL {sc} formations={len(months)} elig_mean={np.mean(elig_ns):.1f} elig_min={min(elig_ns)} elig_max={max(elig_ns)} q1_n_mean={np.mean(q1_ns):.1f} q1_n_min={min(q1_ns)} q1_n_max={max(q1_ns)} drop_n_mean={np.mean(list(drop_n.values())):.1f} kept_n_mean={np.mean(kept_ns):.1f} kept_n_min={min(kept_ns)} kept_n_max={max(kept_ns)} turn_missing_in_Q1_total={miss_total} q1_stock_formations={q1_total} hold_days={len(idx)} daily_n_mean={eng['dn']:.1f}")
 print(f"TURNOVER {sc} total_single_side={eng['turn']:.4f} monthly_tm_mean={tm_vals.mean():.4f} monthly_tm_min={tm_vals.min():.4f} monthly_tm_max={tm_vals.max():.4f} months={len(months)} gross={eng['gross']:.4f} def=tm[mo]=sum_daily_0.5*sum|w_prev_close-w_target|,cost_month_end_factor=(1-(0.005+extra)*tm[mo]),first_build_last_liquidation_not_charged")
 rows=[]
 for extra,label in TIERS:
  total=BASE_RATE+extra
  met=metrics(eng,total)
  rows.append((extra,label,total,met))
 base_net=rows[0][3]['net']; base_wt=rows[0][3]['wt']
 a_net,a_wt,a_turn=ANCHOR[sc]
 print(f"ANCHOR {sc} baseline_net={base_net:.4f} vs4329={a_net:.4f} diff={base_net-a_net:+.4f} baseline_weekly_t={base_wt:+.4f} vs4329={a_wt:+.4f} diff={base_wt-a_wt:+.4f} turnover={eng['turn']:.4f} vs4329={a_turn:.4f} diff={eng['turn']-a_turn:+.4f}")
 assert abs(base_net-a_net)<0.0001 and abs(base_wt-a_wt)<0.0001 and abs(eng['turn']-a_turn)<0.0001,f"anchor failed {sc}, stop"
 for extra,label,total,met in rows:
  print(f"TIER {sc} {label} extra_single_side={extra*100:.2f}% total_single_side={total*100:.2f}% net_terminal={met['net']:.4f} ratio_vs_baseline={met['net']/base_net:.4f} drag_vs_baseline_pct={(met['net']/base_net-1)*100:+.2f}% weekly_t={met['wt']:+.4f} delta_t_vs_baseline={met['wt']-base_wt:+.4f} n_weeks={len(met['wr'])} weekly_mean={met['wr'].mean():+.6f} weekly_std={met['wr'].std(ddof=1):.6f} seg21-23={met['seg1']:.4f} seg24-26={met['seg2']:.4f} maxDD_net={met['dd']:.4f} nominal_extra_cost_sum={extra*eng['turn']:.4f}")
 results[sc]=rows
print('TABLE scope tier extra_pct total_pct net_terminal ratio_vs_baseline weekly_t delta_t seg21-23 seg24-26 maxDD_net')
for sc in SCOPES:
 base_net=results[sc][0][3]['net']; base_wt=results[sc][0][3]['wt']
 for extra,label,total,met in results[sc]:
  print(f"ROW {sc} {label} {extra*100:.2f} {total*100:.2f} {met['net']:.4f} {met['net']/base_net:.4f} {met['wt']:+.4f} {met['wt']-base_wt:+.4f} {met['seg1']:.4f} {met['seg2']:.4f} {met['dd']:.4f}")
print('NOTE 冲击计入: 额外单边0.15%/0.3%与基准0.5%同乘月度单边换手tm[mo]、月末因子(1-(0.005+extra)*tm[mo])一并扣; tm含每日等权再平衡+月度换仓的0.5*L1权重变化, 首日建仓/末日清仓未扣(沿4329); 只判定不调参, 不扫档位/不改构造救活')
print('NOTE 未核实: 冲击线性假设未核实(每单位换手同价, 不随成交额/市值/波动/参与率变, 无非线性冲击与涨跌停/停牌未成交); 官方退市日/退市末段归零损失(持仓消失不计入均值=隐含再分配, 终值偏高幅度未核实); totalShare季报陈旧; 粗复权vs精确复权; turn为baostock口径与官方换手率差; 非真样本外')
print('NOTE 定位: 组合因子非单票(日均约457只月度轮换)、in-sample(4326/4329已看全样本), 本项仅滑点敏感诊断, 不报单票过线、不改主线、纸面only')
print('formal_pass=0')
