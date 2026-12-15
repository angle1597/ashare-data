#!/usr/bin/env python3
"""4284 小市值Q1剔极小尾部2026子段判定(4279口径, 只判定不调参不改规格)。
机制: 若2026子段失效由最难成交的极小尾部拖累, 剔除版2026应明显优于原Q1; 若同为负, 失效在Q1整体而非极小尾部。
口径完全沿4279/4264: PIT真实市值(fin_bs totalShare按pubDate<=形成日取最近一期 x close_bs未复权),
每月末形成、Q1=int(0.2*elig)只最小市值, 剔除版=Q1内按形成日市值升序剔最小int(0.05*len(Q1))只,
资格=主板&有成交&非ST&Cf>=3&市值有限>0, 次月持有、组内每日等权再平衡, 窗口2021-01-04..2026-11-30,
Rc=Cf前填粗复权|R|>0.25记0, valid=C有限&|R|<=0.25, 成本=0.5%单边 x 月度单边换手月末扣(4241/4279引擎)。
2026子段定义与4264一致: 子段2026-01-01..2026-11-30(实际交易日2026-01-05..2026-11-30, 219日),
净终值=净NAV(2026-11-30)/净NAV(2025-12-31), 回撤以2025年末净NAV为1重基后年内最大回撤(含起点1),
周收益沿4241(ISO周一为键、周内最后交易日净NAV之比), 2026周收益=周末交易日落在2026年(含跨年首周,47周),
周t=mean/(std(ddof=1)/sqrt(n))。剔除版 vs 原Q1同窗对照。trial_count=1固定一格不调参。
组合因子非单票候选: 不报过线、不做奇偶分半救活、formal_pass=0。"""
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
COST=0.005
print(f'PANEL T={T} N={N} mainboard={int(main.sum())} {days[0]}..{days[-1]} window=2021-01-04..2026-11-30 subseg=2026-01-01..2026-11-30 trial_count=1 preregistered_cell=drop_smallest_int(0.05*len(Q1))_within_Q1 cost_oneway=0.5%')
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
elig_by={}; q1_by={}; trim_by={}; drop_n={}
for mo in months:
 ft=form_day[mo]
 elig=main&np.isfinite(C[ft])&(V[ft]>0)&(~isST[ft])&(Cf[ft]>=3)&np.isfinite(mcap[ft])&(mcap[ft]>0)
 ii=np.where(elig)[0]; order=ii[np.argsort(mcap[ft,ii])]; n1=int(0.2*len(order))
 q1=order[:n1]; k=int(0.05*len(q1))
 elig_by[mo]=ii; q1_by[mo]=q1; trim_by[mo]=q1[k:]; drop_n[mo]=k
def maxdd(nav):
 dd=nav/np.maximum.accumulate(nav)-1
 return float(dd.min()), int(dd.argmin())
def wt(x): return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x))))
def run_engine(pick_by):
 M=np.zeros((T,N),bool)
 for mo,pick in pick_by.items(): M[np.ix_(hold_days[mo],pick)]=True
 rets=[];ns=[];tm={};pw=None;pt=None
 for t in idx:
  m=valid[t]&M[t]; ns.append(int(m.sum())); r=float(np.mean(Rc[t,m])); rets.append(r)
  if pw is not None:
   tgt=np.where(m,1.0/m.sum(),0.0); tm[days[pt][:7]]=tm.get(days[pt][:7],0)+0.5*float(np.abs(pw-tgt).sum())
  w=np.zeros(N); w[m]=(1.0/m.sum())*(1+Rc[t,m])/(1+r); pw=w; pt=t
 rets=np.array(rets); ns=np.array(ns); gnav=np.cumprod(1+rets)
 cf=np.ones(len(idx)); cum=1.0
 for i,t in enumerate(idx):
  mo=days[t][:7]; nxt=days[idx[i+1]][:7] if i+1<len(idx) else None
  if nxt!=mo and mo in tm: cum*=(1-COST*tm[mo])
  cf[i]=cum
 nnav=gnav*cf
 dd,_=maxdd(np.concatenate([[1],nnav]))
 wk={}
 for i,t in enumerate(idx):
  ts=pd.Timestamp(days[t]); key=(ts-pd.Timedelta(days=int(ts.weekday()))).strftime('%Y-%m-%d'); wk[key]=(days[t],nnav[i])
 ks=sorted(wk); ends=[wk[k][0] for k in ks[1:]]; vals=np.array([wk[k][1] for k in ks]); wr=vals[1:]/vals[:-1]-1
 # 2026 subsegment, 4264 definition
 i25=max(i for i,t in enumerate(idx) if days[t][:4]=='2025')
 i26=[i for i,t in enumerate(idx) if days[t][:4]=='2026']
 base_date=days[idx[i25]]; sub_dates=[days[idx[i]] for i in i26]
 rebased=np.concatenate([[1.0],nnav[i26]/nnav[i25]])
 sub_dd,sub_j=maxdd(rebased)
 peak_j=int(np.argmax(rebased[:sub_j+1])) if sub_j>0 else 0
 def dlabel(j): return base_date if j==0 else sub_dates[j-1]
 wr26=np.array([r for e,r in zip(ends,wr) if e[:4]=='2026'])
 mo26=[mo for mo in months if mo[:4]=='2026']
 mends={}
 for i,t in enumerate(idx): mends[days[t][:7]]=nnav[i]
 prev=mends['2025-12']; mf26=[]
 for mo in mo26:
  mf26.append(mends[mo]/prev); prev=mends[mo]
 turn_m=np.array([tm.get(mo,0.0) for mo in months])
 return dict(gross=float(gnav[-1]),net=float(nnav[-1]),dd=dd,wt=wt(wr),nweeks=len(wr),
             wmean=float(wr.mean()),wstd=float(wr.std(ddof=1)),turn=float(turn_m.sum()),
             daily_n=float(ns.mean()),daily_n26=float(ns[i26].mean()),
             sub_gross=float(gnav[i26[-1]]/gnav[i25]),sub_net=float(rebased[-1]),sub_dd=sub_dd,
             dd_peak=dlabel(peak_j),dd_trough=dlabel(sub_j),sub_wt=wt(wr26),sub_nweeks=len(wr26),
             sub_wmean=float(wr26.mean()),sub_wstd=float(wr26.std(ddof=1)),
             sub_wpos=int((wr26>0).sum()),turn26=float(sum(tm.get(mo,0.0) for mo in mo26)),
             base_date=base_date,sub_start=sub_dates[0],sub_end=sub_dates[-1],sub_days=len(i26),mf26=mf26,mo26=mo26)
orig=run_engine(q1_by); trim=run_engine(trim_by)
mo26=[mo for mo in months if mo[:4]=='2026']
elig_mean=float(np.mean([len(elig_by[mo]) for mo in months])); q1_mean=float(np.mean([len(q1_by[mo]) for mo in months]))
trim_mean=float(np.mean([len(trim_by[mo]) for mo in months])); drop_mean=float(np.mean(list(drop_n.values())))
elig26=float(np.mean([len(elig_by[mo]) for mo in mo26])); q126=float(np.mean([len(q1_by[mo]) for mo in mo26]))
trim26=float(np.mean([len(trim_by[mo]) for mo in mo26])); drop26=float(np.mean([drop_n[mo] for mo in mo26]))
print(f'FUNNEL universe_mainboard={int(main.sum())} elig_mean={elig_mean:.1f} q1_n_mean={q1_mean:.1f} drop_n_mean={drop_mean:.1f} trim_n_mean={trim_mean:.1f} formations={len(months)} hold_days={len(idx)} daily_n_mean_orig={orig["daily_n"]:.1f} daily_n_mean_trim={trim["daily_n"]:.1f}')
print(f'FUNNEL2026 elig_mean={elig26:.1f} q1_n_mean={q126:.1f} drop_n_mean={drop26:.1f} trim_n_mean={trim26:.1f} formations={len(mo26)} daily_n_orig={orig["daily_n26"]:.1f} daily_n_trim={trim["daily_n26"]:.1f} trading_days={orig["sub_days"]} base_date={orig["base_date"]} subseg={orig["sub_start"]}..{orig["sub_end"]}')
for tag,r in [('ORIG_Q1',orig),('TRIM_Q1_drop_smallest5pct',trim)]:
 print(f"{tag} FULL gross_terminal={r['gross']:.4f} net_terminal_0.5pct={r['net']:.4f} maxDD_net={r['dd']:.4f} weekly_t={r['wt']:+.4f} n_weeks={r['nweeks']} turnover_total_oneway={r['turn']:.4f}")
 print(f"{tag} SUB2026 gross_term={r['sub_gross']:.4f} net05_term={r['sub_net']:.4f} net_ret={r['sub_net']-1:+.4f} maxDD_net_rebased={r['sub_dd']:.4f} dd_peak={r['dd_peak']} dd_trough={r['dd_trough']} turnover2026={r['turn26']:.4f} weekly_t={r['sub_wt']:+.4f} n_weeks={r['sub_nweeks']} weekly_mean={r['sub_wmean']:+.6f} weekly_std={r['sub_wstd']:.6f} weekly_pos={r['sub_wpos']}/{r['sub_nweeks']}")
 print('MONTHLY2026_'+tag+' '+' '.join(f'{mo}={f:.4f}' for mo,f in zip(r['mo26'],r['mf26']))+f" prod={np.prod(r['mf26']):.4f}")
print(f"DIFF2026 trim_minus_orig gross={trim['sub_gross']-orig['sub_gross']:+.4f} net={trim['sub_net']-orig['sub_net']:+.4f} net_ratio={trim['sub_net']/orig['sub_net']:.4f} maxDD_net_rebased={trim['sub_dd']-orig['sub_dd']:+.4f} weekly_t={trim['sub_wt']-orig['sub_wt']:+.4f} turnover2026={trim['turn26']-orig['turn26']:+.4f}")
print(f"ANCHOR orig2026_vs4264 net={orig['sub_net']:.4f} vs4264=0.8863 diff={orig['sub_net']-0.8863:+.4f} maxDD={orig['sub_dd']:.4f} vs4264=-0.2737 diff={orig['sub_dd']+0.2737:+.4f} weekly_t={orig['sub_wt']:+.4f} vs4264=-0.3108 diff={orig['sub_wt']+0.3108:+.4f} gross={orig['sub_gross']:.4f} vs4264=0.8980 diff={orig['sub_gross']-0.8980:+.4f} turnover2026={orig['turn26']:.4f} vs4264=2.6214 diff={orig['turn26']-2.6214:+.4f}")
print(f"ANCHOR full_vs4279 orig_net={orig['net']:.4f} vs4279=2.4461 diff={orig['net']-2.4461:+.4f} trim_net={trim['net']:.4f} vs4279=2.3508 diff={trim['net']-2.3508:+.4f} trim_gross={trim['gross']:.4f} vs4279=2.5745 diff={trim['gross']-2.5745:+.4f} trim_dd={trim['dd']:.4f} vs4279=-0.4041 diff={trim['dd']+0.4041:+.4f} trim_weekly_t={trim['wt']:+.4f} vs4279=+1.7579 diff={trim['wt']-1.7579:+.4f} trim_turnover={trim['turn']:.4f} vs4279=18.1671 diff={trim['turn']-18.1671:+.4f}")
print('TABLE portfolio scope gross net_0.5pct maxDD_net weekly_t n_weeks turnover')
for tag,r in [('ORIG_Q1',orig),('TRIM_Q1',trim)]:
 print(f"ROW {tag} SUB2026 {r['sub_gross']:.4f} {r['sub_net']:.4f} {r['sub_dd']:.4f} {r['sub_wt']:+.4f} {r['sub_nweeks']} {r['turn26']:.4f}")
print('NOTE 4279口径固定一格: 每月Q1内剔最小int(0.05*len(Q1))只, 不扫比例; 2026子段定义同4264(NAV在2025-12-31重归一, 至2026-11-30非完整自然年); 成本=0.5% x 月度单边换手月末扣; 首日建仓与末日清仓成本未扣(4241口径); trial_count=1')
print('NOTE 未核实: 官方退市日/退市末段归零损失(持仓消失不计入均值=隐含再分配, 两组合终值均偏高、极小尾部退市集中度差异未核实); totalShare季报陈旧与两期股本变动; 粗复权vs精确复权; 涨跌停无法成交/停牌无法调仓/小票真实冲击成本未核实, 线性0.5%成本不含冲击非线性; 2026年12月不在窗口')
print('NOTE 组合因子非单票候选, 不报过线、不做奇偶分半救活; 只判定不调参不改规格')
print('formal_pass=0')
