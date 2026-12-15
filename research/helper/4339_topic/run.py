"""4339 Q1剔高换手Q5版容量与参与率检验: 4329口径按成交额1%/2%参与率估容量。
构造/数据/窗口/引擎完全沿4335(其沿4329/4326): 月度形成, 资格=主板&有成交&非ST&
Cf>=3&PIT市值有限>0, Q1=最小市值int(0.2*elig)只, Q1内按形成日turn降序剔最高
int(0.2*len(Q1))只, 次月持有、组内每日等权再平衡, 窗口2021-01-04..2026-11-30,
单边成本0.5%, Rc=Cf前填粗复权|R|>0.25记0。锚点须复现4329三scope基准
净终值/周t/换手(FULL净3.1386/周t+2.2117/换手24.6754), assert把关。
容量口径(事前写死、只判定不调参): 成交额取daily_bs.parquet的amount列(baostock,
单位元, 实测存在; 与volume*close量级一致), 单票成交额=形成日所在自然月内
全部交易日(均<=形成日, 形成时已知)amount>0的日均值——用形成月日均而非形成日
单日, 避免单日噪声, 且不偷看持有月成交额。kept持仓中该均值缺失/<=0者不进
参与率分母并单独计数。等权组合资金A时单票仓位=A/kept_n(kept_n为该形成月保留
只数), 参与率=(A/kept_n)/单票成交额——即整仓单票仓位在一天内建仓/清仓的
参与率(保守口径; 实际月度单边换手约0.35且可分日执行, 真实单日参与率更低,
分k日执行容量约放大k倍, 此换算未核实)。 pooled=全部71个形成月的kept
股票-形成观测合并; 求使参与率中位/p90/最大值=1%与2%的可容纳资金A
(A=目标参与率/quantile(1/(kept_n*amount)), 线性精确解), 并报预固定档
A=100万/1000万/1亿下参与率>1%/>2%的持仓占比(分母=amount有效观测)。
另附逐形成月容量(中位参与率=1%的A)的跨月分布与分年中位, 只作读数。
scope=FULL为主判定容量; ODD/EVEN仅复现锚点(半宇宙kept_n减半使同A单票仓位
翻倍, 容量机械减半, 不另报)。trial_count=1(1%/2%与三档A均为预固定档,
非参数搜索; 不扫参与率阈值/成交额窗/剔除比例救活)。
组合因子(日均约457只月度轮换)非单票、in-sample(4326/4329已看全样本),
本项为容量诊断, formal_pass=0恒定, 不报单票过线、不改主线。需pyarrow,
用.venv-realtime的python。"""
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
bs=pd.read_parquet(f'{W}/data/daily_bs.parquet',columns=['date','code','turn','amount'])
bs['sym']=bs['code'].str.replace('.','',regex=False)
didx={x:i for i,x in enumerate(days)}; sidx={s:i for i,s in enumerate(syms)}
bs=bs[bs['date'].isin(didx)&bs['sym'].isin(sidx)]
turn=np.full((T,N),np.nan); amount=np.full((T,N),np.nan)
turn[bs['date'].map(didx).values,bs['sym'].map(sidx).values]=bs['turn'].values.astype(float)
amount[bs['date'].map(didx).values,bs['sym'].map(sidx).values]=bs['amount'].values.astype(float)
amt_pos=np.where(np.isfinite(amount)&(amount>0),amount,np.nan)
print(f'PANEL T={T} N={N} mainboard={int(main.sum())} {days[0]}..{days[-1]} window=2021-01-04..2026-11-30 trial_count=1 turn_rows_aligned={len(bs)} amount_col=amount_yuan_baostock amount_positive_cells={int(np.isfinite(amt_pos).sum())}')
# 形成月日均成交额: 每自然月内 amount>0 日均值 (形成日在月末, 该月全部交易日<=形成日)
month_of=[x[:7] for x in days]
amt_month_avg={}
for mo in sorted(set(month_of)):
 rows=[t for t in range(T) if month_of[t]==mo]
 with warnings.catch_warnings():
  warnings.simplefilter('ignore',RuntimeWarning)
  amt_month_avg[mo]=np.nanmean(amt_pos[rows],axis=0)
print(f'AMOUNT_DEF single_stock_amount=mean of amount>0 days within formation calendar month (all <=formation day, known at formation); unit=yuan')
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
def metrics(eng,cost):
 cf=np.ones(len(idx)); cum=1.0
 for i,t in enumerate(idx):
  mo=days[t][:7]; nxt=days[idx[i+1]][:7] if i+1<len(idx) else None
  if nxt!=mo and mo in eng['tm']: cum*=(1-cost*eng['tm'][mo])
  cf[i]=cum
 nnav=eng['gnav']*cf
 wk={}
 for i,t in enumerate(idx): wk[week_key[t]]=nnav[i]
 wv=np.array([wk[k] for k in sorted(wk)]); wr=wv[1:]/wv[:-1]-1
 wt=float(wr.mean()/(wr.std(ddof=1)/np.sqrt(len(wr))))
 return dict(net=float(nnav[-1]),wt=wt,n_weeks=len(wr))
ANCHOR={'FULL':(3.1386,2.2117,24.6754),'ODD':(2.9543,2.0998,24.5137),'EVEN':(3.2875,2.2988,24.8900)}
full=None
for sc,sm in SCOPES.items():
 form,hold,elig_by,q1_by,kept_by,drop_n,miss_n=build(sm)
 eng=engine(hold,kept_by); met=metrics(eng,0.005)
 elig_ns=[len(elig_by[mo]) for mo in months]; q1_ns=[len(q1_by[mo]) for mo in months]
 kept_ns=[len(kept_by[mo]) for mo in months]
 print(f"FUNNEL {sc} formations={len(months)} elig_mean={np.mean(elig_ns):.1f} elig_min={min(elig_ns)} elig_max={max(elig_ns)} q1_n_mean={np.mean(q1_ns):.1f} drop_n_mean={np.mean(list(drop_n.values())):.1f} kept_n_mean={np.mean(kept_ns):.1f} kept_n_min={min(kept_ns)} kept_n_max={max(kept_ns)} turn_missing_in_Q1_total={int(sum(miss_n.values()))} hold_days={len(idx)} daily_n_mean={eng['dn']:.1f}")
 a_net,a_wt,a_turn=ANCHOR[sc]
 print(f"ANCHOR {sc} baseline_net={met['net']:.4f} vs4329={a_net:.4f} diff={met['net']-a_net:+.4f} baseline_weekly_t={met['wt']:+.4f} vs4329={a_wt:+.4f} diff={met['wt']-a_wt:+.4f} turnover={eng['turn']:.4f} vs4329={a_turn:.4f} diff={eng['turn']-a_turn:+.4f} gross={eng['gross']:.4f}")
 assert abs(met['net']-a_net)<0.0001 and abs(met['wt']-a_wt)<0.0001 and abs(eng['turn']-a_turn)<0.0001,f"anchor failed {sc}, stop"
 if sc=='FULL': full=(form,kept_by,eng)
form,kept_by,eng=full
# ---- 容量: FULL pooled kept 股票-形成观测 ----
recs=[]  # (hold_month, kept_n, amount_month_avg)
per_month=[]
for mo in months:
 ft=form[mo]; fmo=days[ft][:7]; kept=kept_by[mo]; kn=len(kept)
 amt=amt_month_avg[fmo][kept]
 ok=np.isfinite(amt)&(amt>0)
 for a in amt[ok]: recs.append((mo,kn,float(a)))
 unit=1.0/(kn*amt[ok])  # participation per yuan of A
 cap_med_1=0.01/np.median(unit) if ok.sum() else np.nan
 per_month.append((mo,fmo,kn,int(ok.sum()),int((~ok).sum()),float(np.median(amt[ok])),cap_med_1))
kn_arr=np.array([r[1] for r in recs],float); amt_arr=np.array([r[2] for r in recs],float)
unit=1.0/(kn_arr*amt_arr)  # p_i(A)=A*unit_i
total_kept=sum(len(kept_by[mo]) for mo in months)
print(f"CAPACITY_POOL formations={len(months)} kept_stock_formations={total_kept} amount_valid={len(recs)} amount_missing_or_nonpos={total_kept-len(recs)} kept_n_mean={kn_arr.mean():.1f}")
print(f"AMOUNT_DIST yuan p10={np.quantile(amt_arr,0.10):.0f} p25={np.quantile(amt_arr,0.25):.0f} median={np.quantile(amt_arr,0.50):.0f} p75={np.quantile(amt_arr,0.75):.0f} p90={np.quantile(amt_arr,0.90):.0f} min={amt_arr.min():.0f} max={amt_arr.max():.0f} mean={amt_arr.mean():.0f}")
print(f"AMOUNT_DIST wan_yuan p10={np.quantile(amt_arr,0.10)/1e4:.1f} median={np.quantile(amt_arr,0.50)/1e4:.1f} p90={np.quantile(amt_arr,0.90)/1e4:.1f} min={amt_arr.min()/1e4:.1f}")
for q,label in [(0.50,'median'),(0.90,'p90'),(1.00,'max')]:
 uq=np.quantile(unit,q) if q<1 else unit.max()
 for target in (0.01,0.02):
  A=target/uq
  print(f"CAPACITY quantile={label} target_participation={target*100:.0f}% A_yuan={A:.0f} A_wan={A/1e4:.1f} A_yi={A/1e8:.4f} def=A=target/quantile(1/(kept_n*amount))")
for A,label in [(1e6,'100wan'),(1e7,'1000wan'),(1e8,'1yi')]:
 p=A*unit
 print(f"TIER A={label} A_yuan={A:.0f} per_stock_position_wan_mean={np.mean(A/kn_arr)/1e4:.2f} participation_median_pct={np.median(p)*100:.4f} participation_p90_pct={np.quantile(p,0.90)*100:.4f} participation_max_pct={p.max()*100:.4f} share_gt1pct={np.mean(p>0.01)*100:.2f}% n_gt1pct={int((p>0.01).sum())} share_gt2pct={np.mean(p>0.02)*100:.2f}% n_gt2pct={int((p>0.02).sum())} denom={len(p)}")
caps=np.array([r[6] for r in per_month])
print(f"PER_MONTH_CAP median_participation_eq1pct_A_yi across_months min={caps.min()/1e8:.4f} p25={np.quantile(caps,0.25)/1e8:.4f} median={np.median(caps)/1e8:.4f} p75={np.quantile(caps,0.75)/1e8:.4f} max={caps.max()/1e8:.4f} worst_month={per_month[int(np.argmin(caps))][0]} best_month={per_month[int(np.argmax(caps))][0]}")
for yr in sorted({r[0][:4] for r in per_month}):
 yc=np.array([r[6] for r in per_month if r[0][:4]==yr])
 print(f"YEAR_CAP hold_year={yr} months={len(yc)} median_month_cap_A_yi_at_median_part1pct={np.median(yc)/1e8:.4f} min_month={yc.min()/1e8:.4f}")
print('TABLE quantile target_pct A_wan A_yi')
for q,label in [(0.50,'median'),(0.90,'p90'),(1.00,'max')]:
 uq=np.quantile(unit,q) if q<1 else unit.max()
 for target in (0.01,0.02):
  A=target/uq; print(f"ROW_CAP {label} {target*100:.0f} {A/1e4:.1f} {A/1e8:.4f}")
print('TABLE A_label participation_median_pct participation_p90_pct participation_max_pct share_gt1pct share_gt2pct')
for A,label in [(1e6,'100wan'),(1e7,'1000wan'),(1e8,'1yi')]:
 p=A*unit
 print(f"ROW_TIER {label} {np.median(p)*100:.4f} {np.quantile(p,0.90)*100:.4f} {p.max()*100:.4f} {np.mean(p>0.01)*100:.2f} {np.mean(p>0.02)*100:.2f}")
print('NOTE 参与率口径: 单票整仓仓位(A/kept_n)/形成月日均成交额, 即整仓一天建仓/清仓的保守口径; 实际月度单边换手约0.35且可分日执行, 真实单日参与率更低, 分日放大倍数未核实; 参与率低不等于冲击低, 冲击函数未核实')
print('NOTE 未核实: amount为baostock口径与官方成交额差未核实; 形成月日均不代表持有月成交额(持有月量能变化未核实); 涨跌停/停牌未成交、非线性冲击、退市末段、totalShare陈旧、粗复权均沿4335未核实; 非真样本外')
print('NOTE 定位: 组合因子非单票(日均约457只月度轮换)、in-sample(4326/4329已看全样本), 本项仅容量诊断, 不报单票过线、不改主线、纸面only')
print('formal_pass=0')
