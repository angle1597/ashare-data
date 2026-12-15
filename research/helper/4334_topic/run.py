#!/usr/bin/env python3
"""4334 Q1剔高换手Q5版2026子段判定(4329口径,与原Q1同窗对照,只判定不调参)。
构造完全沿4329/4326: 月度形成(每月末前一交易日为形成日), 资格=主板&有成交&非ST&Cf>=3&
PIT市值有限>0(市值=fin_bs totalShare按pubDate<=形成日取最近一期 x close_bs未复权),
Q1=最小市值int(0.2*elig)只(原Q1对照组); 剔除版=在Q1内按形成日turn(daily_bs.parquet的turn列,
baostock,单位%,4231口径)降序剔除最高int(0.2*len(Q1))只, turn缺失/非有限/<=0者不参与排序、
保留并计数; 次月持有、组内每日等权再平衡, 全期窗口2021-01-04..2026-11-30,
Rc=Cf前填粗复权|R|>0.25记0, valid=C有限&|R|<=0.25, 成本=单边0.5%x月度单边换手月末扣
(首日建仓/末日清仓未扣, 4241/4326/4329口径)。
2026子段定义沿4264(事前写死): 2026年内交易日(至2026-11-30数据末日,非完整自然年);
净终值=净NAV(2026-11-30)/净NAV(2025年最后交易日); 回撤以2025年末净NAV为1重基后年内
最大回撤(含起点1); 周收益=ISO周一为键、周内最后交易日净NAV之比, 2026周收益=周末交易日
落在2026年的周收益(含跨年首周), 周t=mean/(std(ddof=1)/sqrt(n))。两组合同窗同法对照,
附配对周收益差(剔除版-原Q1)均值/t与月因子对照(仅描述,不调参)。
锚点须复现: 剔除版全期净3.1386/周t+2.2117/换手24.6754(4329); 原Q1全期净2.4461/周t+1.8096/
换手17.1900及2026子段净0.8863/回撤-0.2737/周t-0.3108(4241/4264)。
组合因子非单票、in-sample(4326/4329已看全样本), 本项只判定2026子段、不报过线,
formal_pass=0。trial_count=1。需pyarrow, 用.venv-realtime的python。"""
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
print(f'PANEL T={T} N={N} mainboard={int(main.sum())} {days[0]}..{days[-1]} window=2021-01-04..2026-11-30 subseg=2026-01-01..2026-11-30 trial_count=1 turn_rows_aligned={len(bs)}')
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
months=sorted({days[t][:7] for t in idx}); mo26=[mo for mo in months if mo[:4]=='2026']
form={mo:max(t for t in range(T) if days[t][:7]<mo) for mo in months}
hold={mo:[t for t in idx if days[t][:7]==mo] for mo in months}
elig_by={}; q1_by={}; kept_by={}; drop_n={}; miss_n={}
for mo in months:
 ft=form[mo]
 elig=main&np.isfinite(C[ft])&(V[ft]>0)&(~isST[ft])&(Cf[ft]>=3)&np.isfinite(mcap[ft])&(mcap[ft]>0)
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
def engine(picks):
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
 return dict(ns=np.array(ns),gross=float(gnav[-1]),gnav=gnav,tm=tm,turn=float(sum(tm.values())))
def nnav_of(eng,cost=0.005):
 cf=np.ones(len(idx)); cum=1.0
 for i,t in enumerate(idx):
  mo=days[t][:7]; nxt=days[idx[i+1]][:7] if i+1<len(idx) else None
  if nxt!=mo and mo in eng['tm']: cum*=(1-cost*eng['tm'][mo])
  cf[i]=cum
 return eng['gnav']*cf
def maxdd(nav):
 dd=nav/np.maximum.accumulate(nav)-1
 return float(dd.min()),int(dd.argmin())
def weekly(nnav):
 wk={}
 for i,t in enumerate(idx): wk[week_key[t]]=(days[t],nnav[i])
 ks=sorted(wk); ends=[wk[k][0] for k in ks[1:]]; vals=np.array([wk[k][1] for k in ks])
 return ends,vals[1:]/vals[:-1]-1
def wt(x): return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x))))
i25=max(i for i,t in enumerate(idx) if days[t][:4]=='2025')
i26=[i for i,t in enumerate(idx) if days[t][:4]=='2026']
base_date=days[idx[i25]]; sub_dates=[days[idx[i]] for i in i26]
def analyze(name,picks):
 eng=engine(picks); nnav=nnav_of(eng)
 fdd,_=maxdd(np.concatenate([[1.0],nnav]))
 ends,wr=weekly(nnav)
 rebased=np.concatenate([[1.0],nnav[i26]/nnav[i25]])
 sdd,sj=maxdd(rebased)
 peak_j=int(np.argmax(rebased[:sj+1])) if sj>0 else 0
 def dlabel(j): return base_date if j==0 else sub_dates[j-1]
 wr26=np.array([r for e,r in zip(ends,wr) if e[:4]=='2026'])
 mends={}
 for i,t in enumerate(idx): mends[days[t][:7]]=nnav[i]
 prev=mends['2025-12']; mf26=[]
 for mo in mo26:
  mf26.append(mends[mo]/prev); prev=mends[mo]
 return dict(eng=eng,nnav=nnav,fdd=fdd,wr=wr,wr26=wr26,
   sub_term=float(rebased[-1]),sub_gross=float(eng['gnav'][i26[-1]]/eng['gnav'][i25]),
   sdd=sdd,peak=dlabel(peak_j),trough=dlabel(sj),
   turn26=float(sum(eng['tm'].get(mo,0.0) for mo in mo26)),mf26=np.array(mf26))
res={'TRIM':analyze('TRIM',kept_by),'Q1':analyze('Q1',q1_by)}
for nm,picks in (('TRIM',kept_by),('Q1',q1_by)):
 r=res[nm]
 for lab,mos in (('FULL',months),('2026',mo26)):
  en=[len(elig_by[mo]) for mo in mos]; qn=[len(q1_by[mo]) for mo in mos]
  kn=[len(kept_by[mo]) for mo in mos]; dn=[drop_n[mo] for mo in mos]
  sel=i26 if lab=='2026' else list(range(len(idx)))
  print(f"FUNNEL {nm} {lab} formations={len(mos)} elig_mean={np.mean(en):.1f} elig_min={min(en)} elig_max={max(en)} q1_n_mean={np.mean(qn):.1f} drop_n_mean={np.mean(dn):.1f} kept_n_mean={np.mean(kn):.1f} kept_n_min={min(kn)} kept_n_max={max(kn)} turn_missing_in_Q1={int(sum(miss_n[mo] for mo in mos))} hold_days={len(sel)} daily_n_mean={r['eng']['ns'][sel].mean():.1f} daily_n_min={int(r['eng']['ns'][sel].min())} daily_n_max={int(r['eng']['ns'][sel].max())}")
for nm in ('TRIM','Q1'):
 r=res[nm]
 print(f"FULL {nm} gross={r['eng']['gross']:.4f} net05={r['nnav'][-1]:.4f} maxDD_net={r['fdd']:.4f} turnover={r['eng']['turn']:.4f} weekly_t={wt(r['wr']):+.4f} n_weeks={len(r['wr'])} weekly_mean={r['wr'].mean():+.6f} weekly_std={r['wr'].std(ddof=1):.6f}")
 print(f"SUB2026 {nm} gross_term={r['sub_gross']:.4f} net05_term={r['sub_term']:.4f} net_ret={r['sub_term']-1:+.4f} maxDD_net_rebased={r['sdd']:.4f} dd_peak={r['peak']} dd_trough={r['trough']} turnover2026={r['turn26']:.4f} weekly_t={wt(r['wr26']):+.4f} n_weeks={len(r['wr26'])} weekly_mean={r['wr26'].mean():+.6f} weekly_std={r['wr26'].std(ddof=1):.6f} weekly_pos={int((r['wr26']>0).sum())}/{len(r['wr26'])}")
 print(f"MONTHLY2026 {nm} "+' '.join(f'{mo}={f:.4f}' for mo,f in zip(mo26,r['mf26']))+f" prod={np.prod(r['mf26']):.4f} pos_months={int((r['mf26']>1).sum())}/{len(mo26)}")
t,q=res['TRIM'],res['Q1']
print(f"ANCHOR TRIM vs4329 net05=3.1386 diff={t['nnav'][-1]-3.1386:+.4f} weekly_t=+2.2117 diff={wt(t['wr'])-2.2117:+.4f} turnover=24.6754 diff={t['eng']['turn']-24.6754:+.4f} gross=3.5511 diff={t['eng']['gross']-3.5511:+.4f} maxDD=-0.4023 diff={t['fdd']-(-0.4023):+.4f}")
print(f"ANCHOR Q1 vs4241/4264 net05=2.4461 diff={q['nnav'][-1]-2.4461:+.4f} weekly_t=+1.8096 diff={wt(q['wr'])-1.8096:+.4f} turnover=17.1900 diff={q['eng']['turn']-17.1900:+.4f} sub2026_net=0.8863 diff={q['sub_term']-0.8863:+.4f} sub2026_dd=-0.2737 diff={q['sdd']-(-0.2737):+.4f} sub2026_wt=-0.3108 diff={wt(q['wr26'])-(-0.3108):+.4f}")
assert abs(t['nnav'][-1]-3.1386)<0.0001 and abs(q['nnav'][-1]-2.4461)<0.0001 and abs(q['sub_term']-0.8863)<0.0001,"anchor failed, stop"
dwr=t['wr26']-q['wr26']; dmf=t['mf26']-q['mf26']
print(f"CONTRAST2026 TRIM-Q1 net_term_diff={t['sub_term']-q['sub_term']:+.4f} net_term_ratio={t['sub_term']/q['sub_term']:.4f} gross_term_diff={t['sub_gross']-q['sub_gross']:+.4f} dd_diff={t['sdd']-q['sdd']:+.4f} weekly_t_diff={wt(t['wr26'])-wt(q['wr26']):+.4f} turnover2026_diff={t['turn26']-q['turn26']:+.4f}")
print(f"PAIRED2026 weekly_diff_mean={dwr.mean():+.6f} weekly_diff_std={dwr.std(ddof=1):.6f} weekly_diff_t={wt(dwr):+.4f} n_weeks={len(dwr)} trim_better_weeks={int((dwr>0).sum())}/{len(dwr)} monthly_trim_better={int((dmf>0).sum())}/{len(mo26)}")
print(f"SEGMENT_NOTE base_date={base_date} subseg={sub_dates[0]}..{sub_dates[-1]} trading_days2026={len(i26)} formations2026={len(mo26)} def=netNAV_end2026/netNAV_{base_date},dd_rebased_incl_start1,weekly_end_in_2026_incl_crossyear_first_week")
print('TABLE scope net05_term2026 maxDD2026 weekly_t2026 n_weeks2026 net05_full weekly_t_full')
for nm in ('TRIM','Q1'):
 r=res[nm]
 print(f"ROW {nm} {r['sub_term']:.4f} {r['sdd']:.4f} {wt(r['wr26']):+.4f} {len(r['wr26'])} {r['nnav'][-1]:.4f} {wt(r['wr']):+.4f}")
print('NOTE 只判定不调参不改规格; 2026子段为年内11个月(至2026-11-30数据末日)非完整自然年, 与全期终值/回撤/周t不可直接同尺度比较(期限与周数不同), 两组合2026同窗可比; 组合因子非单票、in-sample(4326/4329已看全样本), 不报过线')
print('NOTE 未核实: 官方退市日/退市末段归零损失(持仓消失不计入均值=隐含再分配, 终值偏高幅度未核实); totalShare季报陈旧与两期股本变动; 粗复权vs精确复权; turn为baostock口径与官方换手率差; 涨跌停无法成交/停牌无法调仓/小票冲击成本未核实(仅0.5%x换手); 首日建仓/末日清仓未扣; 2026年12月不在窗口; 非真样本外')
print('formal_pass=0')
