#!/usr/bin/env python3
"""4279 小市值Q1组合剔极小尾部预注册一格检验(4241口径, 固定不调参)。
机制: 若Q1溢价集中于最难成交的极小市值尾部, 剔除后应明显衰减; 若仍保留, 溢价不在极小尾部独占。
预注册一格(写死): 每月形成时在4241 Q1内按形成日市值升序剔除最小 int(0.05*len(Q1)) 只
(向下取整, Q1均值571.1只时约剔28只), 其余完全同4241/4274口径: PIT真实市值(fin_bs totalShare
按pubDate<=形成日取最近一期 x close_bs未复权), 每月末形成、Q1=int(0.2*elig)只最小市值,
资格=主板&有成交&非ST&Cf>=3&市值有限>0, 次月持有、组内每日等权再平衡, 窗口2021-01-04..2026-11-30,
Rc=Cf前填粗复权|R|>0.25记0, valid=C有限&|R|<=0.25, 成本=0.5%单边 x 月度单边换手月末扣
(日等权再平衡+成员更替, 4241引擎; 首日建仓/末日清仓未扣)。
对照=原Q1同引擎同成本。输出两组合毛/净终值、净回撤、周t(ISO周一键, 周内最后交易日净NAV之比,
t=mean/(std(ddof=1)/sqrt(n)))、换手、漏斗及差值。trial_count=1(仅此一格, 不扫剔除比例)。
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
print(f'PANEL T={T} N={N} mainboard={int(main.sum())} {days[0]}..{days[-1]} window=2021-01-04..2026-11-30 trial_count=1 preregistered_cell=drop_smallest_int(0.05*len(Q1))_within_Q1 cost_oneway=0.5%')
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
 q1=order[:n1]; k=int(0.05*len(q1))  # 预注册取整: 向下取整, 剔Q1内市值最小k只
 elig_by[mo]=ii; q1_by[mo]=q1; trim_by[mo]=q1[k:]; drop_n[mo]=k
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
 cf=np.ones(len(idx)); cum=1.0
 for i,t in enumerate(idx):
  mo=days[t][:7]; nxt=days[idx[i+1]][:7] if i+1<len(idx) else None
  if nxt!=mo and mo in tm: cum*=(1-COST*tm[mo])
  cf[i]=cum
 nnav=gnav*cf
 dd=float((np.concatenate([[1],nnav])/np.maximum.accumulate(np.concatenate([[1],nnav]))-1).min())
 wk={}
 for i,t in enumerate(idx):
  ts=pd.Timestamp(days[t]); key=(ts-pd.Timedelta(days=int(ts.weekday()))).strftime('%Y-%m-%d'); wk[key]=nnav[i]
 wv=np.array([wk[k] for k in sorted(wk)]); wr=wv[1:]/wv[:-1]-1
 wt=float(wr.mean()/(wr.std(ddof=1)/np.sqrt(len(wr))))
 turn_m=np.array([tm.get(mo,0.0) for mo in months])
 return dict(gross=float(gnav[-1]),net=float(nnav[-1]),dd=dd,wt=wt,nweeks=len(wr),
             wmean=float(wr.mean()),wstd=float(wr.std(ddof=1)),turn=float(turn_m.sum()),
             turn_m_mean=float(turn_m.mean()),daily_n=float(np.mean(ns)))
orig=run_engine(q1_by); trim=run_engine(trim_by)
elig_mean=float(np.mean([len(elig_by[mo]) for mo in months]))
q1_mean=float(np.mean([len(q1_by[mo]) for mo in months]))
trim_mean=float(np.mean([len(trim_by[mo]) for mo in months]))
drop_mean=float(np.mean(list(drop_n.values())))
print(f'FUNNEL universe_mainboard={int(main.sum())} elig_mean={elig_mean:.1f} elig_min={min(len(v) for v in elig_by.values())} elig_max={max(len(v) for v in elig_by.values())} q1_n_mean={q1_mean:.1f} drop_n_mean={drop_mean:.1f} drop_n_min={min(drop_n.values())} drop_n_max={max(drop_n.values())} trim_n_mean={trim_mean:.1f} formations={len(months)} hold_days={len(idx)} daily_n_mean_orig={orig["daily_n"]:.1f} daily_n_mean_trim={trim["daily_n"]:.1f}')
for tag,r in [('ORIG_Q1',orig),('TRIM_Q1_drop_smallest5pct',trim)]:
 print(f"{tag} gross_terminal={r['gross']:.4f} net_terminal_0.5pct={r['net']:.4f} maxDD_net={r['dd']:.4f} weekly_t={r['wt']:+.4f} n_weeks={r['nweeks']} weekly_mean={r['wmean']:+.6f} weekly_std={r['wstd']:.6f} turnover_total_oneway={r['turn']:.4f} turnover_monthly_mean={r['turn_m_mean']:.4f}")
print(f"DIFF trim_minus_orig gross={trim['gross']-orig['gross']:+.4f} net={trim['net']-orig['net']:+.4f} net_ratio={trim['net']/orig['net']:.4f} maxDD_net={trim['dd']-orig['dd']:+.4f} weekly_t={trim['wt']-orig['wt']:+.4f} turnover={trim['turn']-orig['turn']:+.4f}")
print(f"ANCHOR orig_gross={orig['gross']:.4f} vs4241=2.6658 diff={orig['gross']-2.6658:+.4f} orig_net={orig['net']:.4f} vs4241=2.4461 diff={orig['net']-2.4461:+.4f} orig_dd={orig['dd']:.4f} vs4241=-0.4080 diff={orig['dd']+0.4080:+.4f} orig_weekly_t={orig['wt']:+.4f} vs4241=+1.8096 diff={orig['wt']-1.8096:+.4f} orig_turnover={orig['turn']:.4f} vs4241=17.1900 diff={orig['turn']-17.1900:+.4f}")
print('TABLE portfolio gross net_0.5pct maxDD_net weekly_t turnover')
for tag,r in [('ORIG_Q1',orig),('TRIM_Q1',trim)]:
 print(f"ROW {tag} {r['gross']:.4f} {r['net']:.4f} {r['dd']:.4f} {r['wt']:+.4f} {r['turn']:.4f}")
print('NOTE 预注册一格写死: 每月Q1内按形成日市值升序剔最小 int(0.05*len(Q1)) 只(向下取整), 不扫剔除比例; 成本=0.5% x 月度单边换手月末扣(沿4241引擎); 首日建仓与末日清仓成本未扣(4241口径); trial_count=1')
print('NOTE 未核实: 官方退市日/退市末段归零损失(持仓消失不计入均值=隐含再分配, 两组合终值均偏高、极小尾部退市集中度差异未核实); totalShare季报陈旧与两期股本变动; 粗复权vs精确复权; 涨跌停无法成交/停牌无法调仓/小票真实冲击成本未核实, 线性0.5%成本不含冲击非线性')
print('NOTE 组合因子非单票候选, 不报过线、不做奇偶分半救活; 只判定不调参')
print('formal_pass=0')
