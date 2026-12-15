"""4349 Q1剔高换手Q5版近两年容量复核(4344口径): 2025-2026形成期1亿/1000万档
参与率分布与逐月尾部, 只判定不调参。构造/数据/窗口/引擎/amount口径完全复用
4344(其沿4339/4335/4329/4326): 月度形成, 资格=主板&有成交&非ST&Cf>=3&
PIT市值有限>0, Q1=最小市值int(0.2*elig)只, Q1内按形成日turn降序剔最高
int(0.2*len(Q1))只, 次月持有、组内每日等权再平衡, 窗口2021-01-04..2026-11-30,
单边成本0.5%。单票成交额=形成月内amount>0日均值(形成时已知); 市值=形成日
PIT市值。参与率(A)=(A/kept_n)/单票成交额, 整仓一天建仓/清仓保守口径(沿4339)。
近两年口径=形成月2025-01..2026-10共22次形成(形成日在持有月前一月末: 对应
持有2025-02..2026-11; 不含2024-12形成/2025-01持有, 与4344逐形成年2025年
12次+2026年1-10月10次一致)。逐月kept_n、1亿档参与率中位/p90/max、>1%/>2%
占比, 1000万档同理(参与率恒为1亿档/10, 仍逐观测实算并assert), 两档pooled
分布。锚点assert复用4344: 全样本kept32469、1亿>1%8160、>2%1887, 三scope
净终值/周t/换手; 近两年pooled kept=5589+4657=10246、1亿>1%=150+86=236
(4344逐年表)亦assert。trial_count=1(1亿/1000万/1%/2%均为4339/4344预固定档)。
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
# ---- 4349 近两年容量复核: 形成月2025-01..2026-10, A=1亿/1000万 ----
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
fmo_arr=np.array([r[1][:7] for r in recs]); hold_arr=np.array([r[0] for r in recs])
part1=(1e8/kn_arr)/amt_arr          # 1亿档, 逐观测实算
part10=(1e7/kn_arr)/amt_arr         # 1000万档, 逐观测实算(恒=part1/10)
assert np.max(np.abs(part10-part1/10))<1e-15
gt1=part1>0.01; gt2=part1>0.02
print(f"POOL formations={len(months)} kept_stock_formations={total_kept} amount_valid={len(recs)} mcap_valid={int(np.isfinite(mc_arr).sum())} kept_n_min={int(kn_arr.min())} kept_n_max={int(kn_arr.max())} kept_n_mean={kn_arr.mean():.1f}")
print(f"ANCHOR4344 kept={total_kept} vs4339=32469 gt1pct_1yi_n={int(gt1.sum())} vs4339=8160 gt1pct_share={gt1.mean()*100:.2f}% vs4339=25.13% gt2pct_1yi_n={int(gt2.sum())} vs4339=1887 gt2pct_share={gt2.mean()*100:.2f}% vs4339=5.81%")
assert total_kept==32469 and int(gt1.sum())==8160 and int(gt2.sum())==1887, "anchor4344 failed, stop"
# 近两年: 形成月 2025-01..2026-10
recent=(fmo_arr>='2025-01')&(fmo_arr<='2026-10')
fmos=sorted(set(fmo_arr[recent]))
print(f"RECENT_DEF formation_months={fmos[0]}..{fmos[-1]} n_form_months={len(fmos)} hold_months={sorted(set(hold_arr[recent]))[0]}..{sorted(set(hold_arr[recent]))[-1]} note=formation_at_prior_month_end_excl_2024-12form_2025-01hold")
assert len(fmos)==22 and fmos[0]=='2025-01' and fmos[-1]=='2026-10'
rk=kn_arr[recent]; ra=amt_arr[recent]; rp1=part1[recent]; rp10=part10[recent]
print(f"RECENT_POOL kept_obs={int(recent.sum())} vs4344_yearly_sum=10246 gt1pct_1yi_n={int((rp1>0.01).sum())} vs4344=236 gt1pct_1yi_share={(rp1>0.01).mean()*100:.2f}% gt2pct_1yi_n={int((rp1>0.02).sum())} gt2pct_1yi_share={(rp1>0.02).mean()*100:.2f}% kept_n_per_month_min={int(min((fmo_arr[recent]==m).sum() for m in fmos))} kept_n_per_month_max={int(max((fmo_arr[recent]==m).sum() for m in fmos))}")
assert int(recent.sum())==10246 and int((rp1>0.01).sum())==236, "recent anchor vs4344 failed, stop"
def stats(x):
 return dict(n=len(x),min=float(x.min()),p10=float(np.quantile(x,0.10)),p25=float(np.quantile(x,0.25)),
  median=float(np.median(x)),p75=float(np.quantile(x,0.75)),p90=float(np.quantile(x,0.90)),
  p95=float(np.quantile(x,0.95)),max=float(x.max()),mean=float(x.mean()),
  gt1_n=int((x>0.01).sum()),gt1=float((x>0.01).mean()*100),
  gt2_n=int((x>0.02).sum()),gt2=float((x>0.02).mean()*100))
def prow(label,x):
 s=stats(x)
 print(f"POOLED {label} n={s['n']} min_pct={s['min']*100:.4f} p10_pct={s['p10']*100:.4f} p25_pct={s['p25']*100:.4f} median_pct={s['median']*100:.4f} p75_pct={s['p75']*100:.4f} p90_pct={s['p90']*100:.4f} p95_pct={s['p95']*100:.4f} max_pct={s['max']*100:.4f} mean_pct={s['mean']*100:.4f} gt1_n={s['gt1_n']} gt1_share_pct={s['gt1']:.2f} gt2_n={s['gt2_n']} gt2_share_pct={s['gt2']:.2f}")
 return s
print(f"RECENT_AMOUNT amount_median_wan={np.median(ra)/1e4:.1f} amount_p10_wan={np.quantile(ra,0.10)/1e4:.1f} amount_p90_wan={np.quantile(ra,0.90)/1e4:.1f} amount_min_wan={ra.min()/1e4:.1f} amount_max_wan={ra.max()/1e4:.1f} mcap_median_yi={np.median(mc_arr[recent])/1e8:.2f}")
prow('RECENT_1YI',rp1); prow('RECENT_1000WAN',rp10)
for yr in ['2025','2026']:
 m=recent&(fyr==yr)
 print(f"SUBPOOL form_year={yr} n_form_months={len(sorted(set(fmo_arr[m])))} kept_obs={int(m.sum())}")
 prow(f'RECENT_{yr}_1YI',part1[m]); prow(f'RECENT_{yr}_1000WAN',part10[m])
print("TABLE form_month hold_month kept_n amount_median_wan part1yi_median_pct part1yi_p90_pct part1yi_max_pct gt1_1yi_n gt1_1yi_share_pct gt2_1yi_n gt2_1yi_share_pct part1000wan_median_pct part1000wan_p90_pct part1000wan_max_pct gt1_1000wan_n gt1_1000wan_share_pct gt2_1000wan_n gt2_1000wan_share_pct")
rows=[]
for fm in fmos:
 m=fmo_arr==fm; hold_mo=sorted(set(hold_arr[m]))[0]
 s1=stats(part1[m]); s10=stats(part10[m]); rows.append((fm,s1,s10))
 print(f"ROW_MONTH {fm} {hold_mo} {int(m.sum())} {np.median(amt_arr[m])/1e4:.1f} {s1['median']*100:.4f} {s1['p90']*100:.4f} {s1['max']*100:.4f} {s1['gt1_n']} {s1['gt1']:.2f} {s1['gt2_n']} {s1['gt2']:.2f} {s10['median']*100:.4f} {s10['p90']*100:.4f} {s10['max']*100:.4f} {s10['gt1_n']} {s10['gt1']:.2f} {s10['gt2_n']} {s10['gt2']:.2f}")
# 逐月尾部极值(只读数, 不调参)
for key,label in [('gt1','gt1_share_1yi'),('gt2','gt2_share_1yi'),('max','max_part_1yi'),('p90','p90_part_1yi'),('median','median_part_1yi')]:
 fm,s1,_=max(rows,key=lambda r:r[1][key]); fm2,s12,_=min(rows,key=lambda r:r[1][key])
 scale=1 if key in('gt1','gt2') else 100
 print(f"MONTH_EXTREME {label} worst_month={fm} worst={s1[key]*scale:.4f} best_month={fm2} best={s12[key]*scale:.4f} unit={'share_pct' if key in('gt1','gt2') else 'pct'}")
print(f"MONTH_COUNTS months_gt1_1yi_zero={sum(1 for _,s,_ in rows if s['gt1_n']==0)}/22 months_gt2_1yi_zero={sum(1 for _,s,_ in rows if s['gt2_n']==0)}/22 months_gt1_1000wan_zero={sum(1 for _,_,s in rows if s['gt1_n']==0)}/22 months_p90_1yi_below1pct={sum(1 for _,s,_ in rows if s['p90']<0.01)}/22")
print('NOTE 1000万档参与率恒为1亿档/10(同一kept_n/同一成交额分母), 本脚本仍逐观测实算并assert最大差<1e-15; 其>1%等价1亿档>10%、>2%等价>20%')
print('NOTE 参与率口径沿4339/4344: 单票整仓仓位(A/kept_n)/形成月日均成交额, 整仓一天保守口径; 实际换手约0.35且可分日执行, 真实单日参与率更低, 放大倍数未核实; 参与率低不等于冲击低, 冲击函数未核实')
print('NOTE 未核实: amount为baostock口径与官方差未核实; 形成月日均不代表持有月成交额, 近两年低尾部能否延续(未来量能萎缩可逆转)未核实; 市值为PIT totalShare(季报陈旧未核实)*close_bs; 涨跌停/停牌未成交、非线性冲击、退市末段、粗复权沿4344未核实; 非真样本外')
print('NOTE 定位: 组合因子非单票(日均约457只月度轮换)、in-sample(4326/4329/4339/4344已看全样本), 本项仅近两年容量复核, 不报过线、不改主线、纸面only')
print('formal_pass=0')
