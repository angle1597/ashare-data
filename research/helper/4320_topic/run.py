#!/usr/bin/env python3
"""4320 成交额下分位剔除一格: Q1内剔形成日前20日平均成交额最低10%后对照(4301引擎/4302 amt口径)。
机制: 若Q1溢价集中于最不活跃(成交额最低)一截, 剔除后净终值/周t应明显衰减; 若大体保留,
溢价不在低成交额尾部独占(与4279/4301剔极小市值尾部互补: 本格按流动性而非市值剔)。
预注册一格(写死、不调参、不扫比例, trial_count=1): 每月形成时在4241/4301 Q1内按
amt20升序剔除最低 int(0.10*len(Q1)) 只(向下取整)。amt20同4302: 形成日前20个交易日
[ft-20,ft-1](不含形成日) bs_aligned_v2.amt(元, 真实成交额非近似)有限>0观测均值;
amt20缺失(20日全无有限>0观测)按最低排序先剔并单独计数(无可观测成交额=流动性最低)。
对照=原Q1同引擎同成本。口径完全同4301: 本地18w-work面板, PIT真实市值(fin_bs totalShare
按pubDate<=形成日取最近一期 x close_bs未复权), 每月末形成Q1=int(0.2*elig)只最小市值,
资格=主板&有成交&非ST&Cf>=3&市值有限>0, 次月持有、组内每日等权再平衡,
窗口2021-01-04..2026-11-30, Rc=Cf前填粗复权|R|>0.25记0, valid=C有限&|R|<=0.25,
成本=单边费率x月度单边换手月末扣(日等权再平衡+成员更替, 4241/4301引擎; 首日建仓/末日清仓未扣),
周t=ISO周一键、周内最后交易日净NAV之比, t=mean/(std(ddof=1)/sqrt(n))。
主表成本0.5%单边; 三档成本0.25%/0.5%/1%(同4301, 同毛NAV/同月度换手仅改费率);
两段净终值(0.5%成本, 同4301: 2021-2023段=净NAV(2023末交易日)/1,
2024-2026段=净NAV(末日)/净NAV(2023末交易日), 两段乘积=全窗净终值, 2023年12月成本计入前段)。
锚点须复现4301: 原Q1净2.4461周t+1.8096。组合因子非单票候选, 不报过线、
不做奇偶分半救活、formal_pass=0; 只判定不调参。"""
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
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool); close_bs=b['close_bs'].astype(float); amt=b['amt'].astype(float)
assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
COSTS=[0.0025,0.005,0.01]
print(f'PANEL T={T} N={N} mainboard={int(main.sum())} {days[0]}..{days[-1]} window=2021-01-04..2026-11-30 trial_count=1 trim=Q1内amt20最低10%_int_floor main_cost_oneway=0.5% cost_grid=0.25%/0.5%/1% segments=2021-2023/2024-2026 amt_source=bs_aligned_v2.amt(yuan,real_not_approx)')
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
# amt20同4302: [ft-20,ft-1]有限>0观测均值(累加和加速)
amt_ok=np.isfinite(amt)&(amt>0)
amt_f=np.where(amt_ok,amt,0.0)
cs=np.vstack([np.zeros((1,N)),np.cumsum(amt_f,axis=0)])
cc=np.vstack([np.zeros((1,N)),np.cumsum(amt_ok.astype(float),axis=0)])
def amt20(ft):
 s=cs[ft]-cs[ft-20]; c=cc[ft]-cc[ft-20]  # rows ft-20..ft-1
 return np.where(c>0,s/np.maximum(c,1),np.nan), c
elig_by={}; q1_by={}; trim_by={}; drop_n={}
miss_total=0; miss_dropped=0; pick_total=0; obs_pool=[]; cut_max_wan=[]; keep_min_wan=[]
drop_amt_pool=[]; keep_amt_pool=[]
for mo in months:
 ft=form_day[mo]
 elig=main&np.isfinite(C[ft])&(V[ft]>0)&(~isST[ft])&(Cf[ft]>=3)&np.isfinite(mcap[ft])&(mcap[ft]>0)
 ii=np.where(elig)[0]; order=ii[np.argsort(mcap[ft,ii])]; n1=int(0.2*len(order))
 q1=order[:n1]
 elig_by[mo]=ii; q1_by[mo]=q1
 a20,obs=amt20(ft); a=a20[q1]; o=obs[q1]
 ok=np.isfinite(a)&(a>0)
 pick_total+=len(q1); miss_total+=int((~ok).sum()); obs_pool.append(o[ok])
 k=int(0.10*len(q1))  # 向下取整, 剔Q1内amt20最低k只; 缺失记-1排最前先剔
 rank=np.argsort(np.where(ok,a,-1.0),kind='stable')
 drop_pos,keep_pos=rank[:k],rank[k:]
 miss_dropped+=int((~ok[drop_pos]).sum())
 trim_by[mo]=q1[keep_pos]; drop_n[mo]=k
 da=a[drop_pos]; da=da[np.isfinite(da)&(da>0)]; ka=a[keep_pos]; ka=ka[np.isfinite(ka)&(ka>0)]
 drop_amt_pool.append(da); keep_amt_pool.append(ka)
 if len(da): cut_max_wan.append(da.max()/1e4)
 if len(ka): keep_min_wan.append(ka.min()/1e4)
obs_pool=np.concatenate(obs_pool); drop_amt_pool=np.concatenate(drop_amt_pool); keep_amt_pool=np.concatenate(keep_amt_pool)
print(f'AMT20 pooled_obs={pick_total-miss_total}/{pick_total} missing={miss_total} missing_share={miss_total/pick_total*100:.4f}% missing_dropped_first={miss_dropped} obs_days_mean={obs_pool.mean():.2f} obs_days_min={obs_pool.min():.0f} share_obs_lt20={np.mean(obs_pool<20)*100:.4f}%')
print(f'CUT amt20_wan dropped_median={np.median(drop_amt_pool)/1e4:.1f} dropped_p90={np.percentile(drop_amt_pool,90)/1e4:.1f} kept_median={np.median(keep_amt_pool)/1e4:.1f} kept_p10={np.percentile(keep_amt_pool,10)/1e4:.1f} monthly_cut_max_median={np.median(cut_max_wan):.1f} monthly_cut_max_min={np.min(cut_max_wan):.1f} monthly_cut_max_max={np.max(cut_max_wan):.1f} monthly_keep_min_median={np.median(keep_min_wan):.1f}')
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
             turn_m_mean=float(turn_m.mean()),daily_n=float(np.mean(ns)))
seg1_end=max(i for i,t in enumerate(idx) if days[t]<='2023-12-31')
print(f'SEGMENTS seg1={days[idx[0]]}..{days[idx[seg1_end]]} seg2={days[idx[seg1_end+1]]}..{days[idx[-1]]} seg1_hold_days={seg1_end+1} seg2_hold_days={len(idx)-seg1_end-1} def=seg1_netNAV_end/1,seg2_netNAV_final/netNAV_seg1end,product=full_net')
def metrics(eng,cost):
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
             wmean=float(wr.mean()),wstd=float(wr.std(ddof=1)),
             seg1=float(nnav[seg1_end]),seg2=float(nnav[-1]/nnav[seg1_end]))
ports=[('ORIG_Q1',q1_by),('TRIM_Q1_drop_amt20_lowest10pct',trim_by)]
engs={tag:run_engine(pick) for tag,pick in ports}
main_m={tag:metrics(engs[tag],0.005) for tag,_ in ports}
elig_mean=float(np.mean([len(elig_by[mo]) for mo in months]))
q1_mean=float(np.mean([len(q1_by[mo]) for mo in months]))
print(f'FUNNEL universe_mainboard={int(main.sum())} elig_mean={elig_mean:.1f} elig_min={min(len(v) for v in elig_by.values())} elig_max={max(len(v) for v in elig_by.values())} q1_n_mean={q1_mean:.1f} formations={len(months)} hold_days={len(idx)} daily_n_mean_orig={engs["ORIG_Q1"]["daily_n"]:.1f}')
print(f'FUNNEL_trim drop_n_mean={np.mean(list(drop_n.values())):.1f} drop_n_min={min(drop_n.values())} drop_n_max={max(drop_n.values())} trim_n_mean={np.mean([len(v) for v in trim_by.values()]):.1f} daily_n_mean_trim={engs["TRIM_Q1_drop_amt20_lowest10pct"]["daily_n"]:.1f}')
for tag,_ in ports:
 e,m=engs[tag],main_m[tag]
 print(f"{tag} gross_terminal={e['gross']:.4f} net_terminal_0.5pct={m['net']:.4f} maxDD_net={m['dd']:.4f} weekly_t={m['wt']:+.4f} n_weeks={m['nweeks']} weekly_mean={m['wmean']:+.6f} weekly_std={m['wstd']:.6f} turnover_total_oneway={e['turn']:.4f} turnover_monthly_mean={e['turn_m_mean']:.4f}")
orig_e,orig_m=engs['ORIG_Q1'],main_m['ORIG_Q1']
e,m=engs['TRIM_Q1_drop_amt20_lowest10pct'],main_m['TRIM_Q1_drop_amt20_lowest10pct']
print(f"DIFF TRIM_Q1_drop_amt20_lowest10pct_minus_orig gross={e['gross']-orig_e['gross']:+.4f} net={m['net']-orig_m['net']:+.4f} net_ratio={m['net']/orig_m['net']:.4f} maxDD_net={m['dd']-orig_m['dd']:+.4f} weekly_t={m['wt']-orig_m['wt']:+.4f} turnover={e['turn']-orig_e['turn']:+.4f}")
print(f"ANCHOR orig_net={orig_m['net']:.4f} vs4301=2.4461 diff={orig_m['net']-2.4461:+.4f} orig_weekly_t={orig_m['wt']:+.4f} vs4301=+1.8096 diff={orig_m['wt']-1.8096:+.4f}")
print('TABLE_MAIN portfolio gross net_0.5pct maxDD_net weekly_t turnover')
for tag,_ in ports:
 e,m=engs[tag],main_m[tag]
 print(f"ROW {tag} {e['gross']:.4f} {m['net']:.4f} {m['dd']:.4f} {m['wt']:+.4f} {e['turn']:.4f}")
print('TABLE_COST portfolio net_0.25pct net_0.5pct net_1pct')
for tag,_ in ports:
 nets=[metrics(engs[tag],c)['net'] for c in COSTS]
 print(f"COSTROW {tag} {nets[0]:.4f} {nets[1]:.4f} {nets[2]:.4f}")
print('TABLE_SEGMENT portfolio seg1_2021-2023_net seg2_2024-2026_net product full_net_0.5pct product_minus_full')
for tag,_ in ports:
 m=main_m[tag]; prod=m['seg1']*m['seg2']
 print(f"SEGROW {tag} {m['seg1']:.4f} {m['seg2']:.4f} {prod:.4f} {m['net']:.4f} {prod-m['net']:+.4f}")
print('NOTE 预注册一格只判定不调参不扫比例: 剔Q1内amt20最低10%(int向下取整, amt20缺失按最低先剔并计数); 成本三档同毛NAV同月度换手仅改单边费率; 分段2023年12月成本计入前段; 首日建仓与末日清仓成本未扣(4241/4301口径); trial_count=1')
print('NOTE 未核实: 官方退市日/退市末段归零损失(持仓消失不计入均值=隐含再分配, 两组合终值均偏高、低成交额尾部退市集中度差异未核实); totalShare季报陈旧与两期股本变动; 粗复权vs精确复权; 涨跌停无法成交/停牌无法调仓/低成交额票真实冲击成本未核实, 线性成本(0.25%/0.5%/1%三档均然)不含冲击非线性; amt为全天成交额, 竞价/盘中短时段真实参与率更高、倍数未核实; amt20观测<20天票的代表性未核实')
print('NOTE 组合因子非单票候选, 不报过线、不做奇偶分半救活; 只判定不调参')
print('formal_pass=0')
