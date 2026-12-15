"""4344 Q1剔高换手Q5版容量尾部审计(续4339): 1亿档参与率>1%持仓的成交额/市值分位与逐年占比。
构造/数据/窗口/引擎/amount口径完全复用4339(其沿4335/4329/4326): 月度形成,
资格=主板&有成交&非ST&Cf>=3&PIT市值有限>0, Q1=最小市值int(0.2*elig)只,
Q1内按形成日turn降序剔最高int(0.2*len(Q1))只, 次月持有、组内每日等权再平衡,
窗口2021-01-04..2026-11-30, 单边成本0.5%, Rc=Cf前填粗复权|R|>0.25记0。
单票成交额=形成月内amount>0日均值(形成时已知); 市值=形成日PIT市值
(close_bs*totalShare, totalShare按pubDate<=形成日最近一期, 与Q1排序同一字段)。
参与率(A=1亿)=(1e8/kept_n)/单票成交额, 整仓一天建仓/清仓保守口径(沿4339)。
本项只判定不调参: >1%子集 vs <=1%组的成交额/市值分位、在全kept池中的
分位位置(pooled秩分位=该观测在32469个kept观测中<=其值的占比)、逐形成年
>1%占比。注意>1%按定义即成交额低于1e10/kept_n(kept_n 415..476时阈值约
2101万..2410万), 成交额偏低是定义使然, 审计价值在尾部深度/市值伴随特征/
逐年集中度, 不据此剔票调参。锚定4339: kept 32469、1亿档>1% 8160=25.13%、
FULL净3.1386, assert把关。trial_count=1(1亿/1%均为4339预固定档)。
组合因子非单票、in-sample, formal_pass=0恒定, 不报过线。需pyarrow,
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
# ---- 4344 容量尾部: FULL pooled kept, A=1亿, 参与率>1% vs <=1% ----
A=1e8
recs=[]  # (hold_month, form_date, form_year, kept_n, amount_month_avg, mcap_form)
for mo in months:
 ft=form[mo]; fmo=days[ft][:7]; kept=kept_by[mo]; kn=len(kept)
 amt=amt_month_avg[fmo][kept]; mc=mcap[ft,kept]
 ok=np.isfinite(amt)&(amt>0)
 assert ok.all(), f"amount missing in {mo}: {(~ok).sum()}"
 assert np.isfinite(mc).all() and (mc>0).all(), f"mcap invalid in {mo}"
 for a,m in zip(amt,mc):
  recs.append((mo,days[ft],days[ft][:4],kn,float(a),float(m)))
total_kept=sum(len(kept_by[mo]) for mo in months)
kn_arr=np.array([r[3] for r in recs],float); amt_arr=np.array([r[4] for r in recs],float)
mc_arr=np.array([r[5] for r in recs],float); fyr=np.array([r[2] for r in recs])
part=(A/kn_arr)/amt_arr
gt=part>0.01; le=~gt
print(f"POOL formations={len(months)} kept_stock_formations={total_kept} amount_valid={len(recs)} mcap_valid={int(np.isfinite(mc_arr).sum())} kept_n_min={int(kn_arr.min())} kept_n_max={int(kn_arr.max())} kept_n_mean={kn_arr.mean():.1f}")
print(f"ANCHOR4344 kept={total_kept} vs4339=32469 gt1pct_n={int(gt.sum())} vs4339=8160 gt1pct_share={gt.mean()*100:.2f}% vs4339=25.13% le1pct_n={int(le.sum())} le1pct_share={le.mean()*100:.2f}%")
assert total_kept==32469 and int(gt.sum())==8160 and abs(gt.mean()*100-25.13)<0.005, "anchor4344 failed, stop"
print(f"THRESHOLD amount_threshold_yuan=1e10/kept_n range_wan={1e10/kn_arr.max()/1e4:.1f}..{1e10/kn_arr.min()/1e4:.1f} (gt1pct iff amount<threshold, by construction)")
def dist(label,x,unit=1e4,uname='wan',dec=1):
 qs=[0,0.10,0.25,0.50,0.75,0.90,1.0]
 vals=[x.min()]+[np.quantile(x,q) for q in qs[1:-1]]+[x.max()]
 print(f"DIST {label} n={len(x)} "+" ".join(f"{k}={v/unit:.{dec}f}" for k,v in zip(['min','p10','p25','median','p75','p90','max'],vals))+f" mean={x.mean()/unit:.{dec}f} unit={uname}")
 return vals
# pooled rank percentile: share of all kept obs <= value
def rank_pct(x_all,x):
 srt=np.sort(x_all); return np.searchsorted(srt,x,side='right')/len(srt)*100
for name,mask in [('ALL',np.ones(len(recs),bool)),('GT1PCT',gt),('LE1PCT',le)]:
 dist(f"{name}_amount",amt_arr[mask])
 dist(f"{name}_mcap",mc_arr[mask],unit=1e8,uname='yi')
 dist(f"{name}_participation_pct",part[mask]*100,unit=1.0,uname='pct',dec=4)
 for fld,arr in [('amount',amt_arr),('mcap',mc_arr)]:
  rp=rank_pct(arr,arr[mask])
  print(f"RANKPCT {name}_{fld}_in_allkept median={np.median(rp):.1f} p10={np.quantile(rp,0.10):.1f} p25={np.quantile(rp,0.25):.1f} p75={np.quantile(rp,0.75):.1f} p90={np.quantile(rp,0.90):.1f} min={rp.min():.2f} max={rp.max():.1f} share_below_p25={np.mean(rp<=25)*100:.2f}% share_below_median={np.mean(rp<=50)*100:.2f}% share_above_p75={np.mean(rp>75)*100:.2f}%")
# ratios gt vs le medians
print(f"RATIO gt_over_le amount_median={np.median(amt_arr[gt])/np.median(amt_arr[le]):.4f} amount_mean={amt_arr[gt].mean()/amt_arr[le].mean():.4f} mcap_median={np.median(mc_arr[gt])/np.median(mc_arr[le]):.4f} mcap_mean={mc_arr[gt].mean()/mc_arr[le].mean():.4f} participation_median={np.median(part[gt])/np.median(part[le]):.4f}")
# amount/mcap (turnover-like, daily) accompanying
amr=amt_arr/mc_arr
for name,mask in [('ALL',np.ones(len(recs),bool)),('GT1PCT',gt),('LE1PCT',le)]:
 dist(f"{name}_amount_over_mcap_pct",amr[mask]*100,unit=1.0,uname='pct_per_day',dec=4)
print(f"RATIO gt_over_le amount_over_mcap_median={np.median(amr[gt])/np.median(amr[le]):.4f}")
# yearly by formation year
print("TABLE form_year kept_n gt_n gt_share_pct gt_share_of_all_gt_pct amount_median_gt_wan amount_median_le_wan mcap_median_gt_yi mcap_median_le_yi part_median_gt_pct")
for yr in sorted(set(fyr)):
 m=fyr==yr; g=m&gt; l=m&le
 print(f"ROW_YEAR {yr} {int(m.sum())} {int(g.sum())} {g.sum()/m.sum()*100:.2f} {g.sum()/gt.sum()*100:.2f} {np.median(amt_arr[g])/1e4:.1f} {np.median(amt_arr[l])/1e4:.1f} {np.median(mc_arr[g])/1e8:.2f} {np.median(mc_arr[l])/1e8:.2f} {np.median(part[g])*100:.4f}")
# formation months count per year (edge years partial: first form 2020-12 for 2021-01 hold)
for yr in sorted(set(fyr)):
 fmos=sorted({r[1][:7] for r in recs if r[2]==yr})
 print(f"FORM_MONTHS form_year={yr} n_form_months={len(fmos)} first={fmos[0]} last={fmos[-1]}")
# deepest tail within gt: >2% subset (4339 anchor 1887=5.81%) as read-only depth
gt2=part>0.02
print(f"TAIL gt2pct_n={int(gt2.sum())} vs4339=1887 share_all={gt2.mean()*100:.2f}% share_of_gt1={gt2.sum()/gt.sum()*100:.2f}% amount_median_wan={np.median(amt_arr[gt2])/1e4:.1f} mcap_median_yi={np.median(mc_arr[gt2])/1e8:.2f} part_median_pct={np.median(part[gt2])*100:.4f} part_max_pct={part.max()*100:.4f}")
assert int(gt2.sum())==1887, "gt2 anchor failed"
print('NOTE >1%按定义即形成月日均成交额<1e10/kept_n(约2101万..2410万), 成交额分位偏低为定义使然; 市值分位/逐年占比为伴随特征读数, 不据此剔票/调参')
print('NOTE 参与率口径沿4339: 单票整仓仓位(1亿/kept_n)/形成月日均成交额, 整仓一天保守口径; 实际换手约0.35且可分日执行, 真实单日参与率更低, 放大倍数未核实; 参与率低不等于冲击低, 冲击函数未核实')
print('NOTE 未核实: amount为baostock口径与官方差未核实; 形成月日均不代表持有月成交额; 市值为PIT totalShare(季报陈旧未核实)*close_bs; 涨跌停/停牌未成交、非线性冲击、退市末段、粗复权沿4339未核实; 非真样本外')
print('NOTE 定位: 组合因子非单票(日均约457只月度轮换)、in-sample(4326/4329/4339已看全样本), 本项仅容量尾部审计, 不报过线、不改主线、纸面only')
print('formal_pass=0')
