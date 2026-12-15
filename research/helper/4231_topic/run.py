#!/usr/bin/env python3
"""4231 换手率分位与次日/5日收益关系: 按年稳定性检验(formal_pass=0, 因子审计)。
信号日t收盘后已知turn[t](daily_bs baostock turn, 单位%), PIT资格(t日): 主板&有成交(C有限&V>0)
 &非ST(isST[t])&Cf>=3&turn有限>0; 当日截面按turn升序分五分位Q1(低换手)..Q5(高换手)。
入场=T+1可执行口径: t+1收盘买入(lag1, 同冷门), 次日收益=入场后1日(t+1->t+2收盘),
 5日收益=入场后5日(t+1->t+6收盘); 不报信号日收盘买入的不可执行口径。
收益Rc=Cf前向填充粗复权、|R|>0.25记0(4223口径); 个股fwd有效须入场/出场日C有限、
 入场日V>0、持有窗内无|R|>0.25, 否则剔除并计漏斗。篮子=形成日等权均值(日频重叠形成)。
成本: 净=毛-0.5%往返(单腿多头口径; Q5-Q1价差为毛, 多空双腿须再扣1.0%, 见报告)。
单调性: 逐年Spearman(Q序号, Q篮子年均)+相邻差符号; IC=日截面Spearman(turn, fwd)。
周t: 日价差/日IC按形成日ISO周内均值聚合后跨周单样本t(4228周t口径), 全期与逐年。
窗口: 形成日2021-01-04..且t+6<=2026-11-30(2026为部分年)。试验计数=14
 (预固定2期限x(5分位+Q5-Q1价差+IC); 逐年为稳定性拆分, 不扫分位/阈值/期限, 不跑五线/奇偶分半)。
数据源仅本地 cache_full5_v2.npz + bs_aligned_v2.npz + daily_bs.parquet(turn列)。"""
import warnings, hashlib, datetime
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
W='/home/hatch/workspace/18w-work'
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()[:16]
print('SHA cache_full5_v2',sha(f'{W}/data/cache_full5_v2.npz'),'bs_aligned_v2',sha(f'{W}/bs_aligned_v2.npz'),'daily_bs',sha(f'{W}/data/daily_bs.parquet'))
d=np.load(f'{W}/data/cache_full5_v2.npz'); O,C,H,L,V=(d[k].astype(float) for k in 'OCHLV')
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
# ---- turn matrix aligned to panel ----
bs=pd.read_parquet(f'{W}/data/daily_bs.parquet',columns=['date','code','turn'])
bs['sym']=bs['code'].str.replace('.','',regex=False)
didx={x:i for i,x in enumerate(days)}; sidx={s:i for i,s in enumerate(syms)}
bs=bs[bs['date'].isin(didx)&bs['sym'].isin(sidx)]
turn=np.full((T,N),np.nan)
turn[bs['date'].map(didx).values,bs['sym'].map(sidx).values]=bs['turn'].values.astype(float)
print(f'PANEL T={T} N={N} mainboard={int(main.sum())} {days[0]}..{days[-1]} turn_rows_aligned={len(bs)} turn_finite_cells={int(np.isfinite(turn).sum())} trial_count=14')
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
Rc=np.where(np.abs(R)>0.25,0.0,R)
# ---- forward returns from entry t+1 close ----
def fwd(h):
 F=np.full((T,N),np.nan); ok=np.zeros((T,N),bool)
 for t in range(T-1-h):
  e=t+1; x=t+1+h
  good=np.isfinite(C[e])&(V[e]>0)&np.isfinite(C[x])&np.all(np.abs(R[e+1:x+1])<=0.25,axis=0)
  F[t]=np.prod(1+Rc[e+1:x+1],axis=0)-1; ok[t]=good
 return F,ok
F={1:fwd(1),5:fwd(5)}
form=[t for t in range(T-6) if '2021-01-04'<=days[t] and days[t+6]<='2026-11-30']
YEARS=['2021','2022','2023','2024','2025','2026']
print(f'FORM formation_days={len(form)} {days[form[0]]}..{days[form[-1]]} entry=next_close exit1=+2 exit5=+6 last_exit={days[form[-1]+6]}')
# ---- daily quintile baskets + IC ----
def ranks(x):
 o=np.argsort(np.argsort(x)); return o.astype(float)
basket={h:np.full((len(form),5),np.nan) for h in (1,5)}
ic={h:np.full(len(form),np.nan) for h in (1,5)}
qn=np.zeros((len(form),5)); cuts=np.full((len(form),4),np.nan); elig_n=[]; excl={1:0,5:0}; tot={1:0,5:0}
for i,t in enumerate(form):
 elig=main&np.isfinite(C[t])&(V[t]>0)&(~isST[t])&(Cf[t]>=3)&np.isfinite(turn[t])&(turn[t]>0)
 ii=np.where(elig)[0]; elig_n.append(len(ii))
 order=ii[np.argsort(turn[t,ii],kind='stable')]
 groups=np.array_split(order,5)
 cuts[i]=[turn[t,g].max() for g in groups[:4]]
 for q,g in enumerate(groups):
  qn[i,q]=len(g)
  for h in (1,5):
   Fh,okh=F[h]; gg=g[okh[t,g]]; tot[h]+=len(g); excl[h]+=len(g)-len(gg)
   basket[h][i,q]=np.mean(Fh[t,gg]) if len(gg) else np.nan
 for h in (1,5):
  Fh,okh=F[h]; jj=ii[okh[t,ii]]
  ic[h][i]=np.corrcoef(ranks(turn[t,jj]),ranks(Fh[t,jj]))[0,1]
print(f'FUNNEL elig_per_day mean={np.mean(elig_n):.1f} min={min(elig_n)} max={max(elig_n)} q_n_per_day='+' '.join(f'Q{q+1}={qn[:,q].mean():.1f}' for q in range(5)))
for h in (1,5):
 print(f'FUNNEL fwd{h} stockdays={tot[h]} excluded_invalid_fwd={excl[h]}({excl[h]/tot[h]*100:.4f}%)')
print('CUTS turn_pct_median_boundary '+' '.join(f'Q{q+1}max={np.median(cuts[:,q]):.4f}' for q in range(4))+' (turn单位%, 形成日截面分界的中位)')
fy=np.array([days[t][:4] for t in form])
def weekly_t(vals,sel):
 wk={}
 for i in np.where(sel&np.isfinite(vals))[0]:
  dt=datetime.date.fromisoformat(days[form[i]]); k=dt.isocalendar()[:2]
  wk.setdefault(k,[]).append(vals[i])
 w=np.array([np.mean(v) for v in wk.values()])
 if len(w)<3 or w.std(ddof=1)==0: return len(w),float('nan')
 return len(w),float(w.mean()/(w.std(ddof=1)/np.sqrt(len(w))))
def spear5(y):
 return float(np.corrcoef(np.arange(5.),ranks(np.array(y)))[0,1])
for h in (1,5):
 B=basket[h]*100; spread=B[:,4]-B[:,0]
 print(f'H{h} ALL Qmean%='+' '.join(f'Q{q+1}={np.nanmean(B[:,q]):+.4f}' for q in range(5))
  +f' Qnet05%='+' '.join(f'Q{q+1}={np.nanmean(B[:,q])-0.5:+.4f}' for q in range(5))
  +f' spreadQ5-Q1%={np.nanmean(spread):+.4f} spread_pos_days%={np.mean(spread>0)*100:.4f}'
  +f' mono_spearman={spear5(np.nanmean(B,axis=0)):+.4f} IC_mean={np.nanmean(ic[h]):+.4f} IC_pos_days%={np.mean(ic[h]>0)*100:.4f}')
 nw,wt=weekly_t(spread,np.ones(len(form),bool)); nwi,wti=weekly_t(ic[h],np.ones(len(form),bool))
 print(f'H{h} WEEKLY_T spread_t={wt:+.4f} n_weeks={nw} IC_t={wti:+.4f} n_weeks={nwi}')
 for y in YEARS:
  sel=fy==y; By=B[sel]; sy=spread[sel]
  qm=np.nanmean(By,axis=0); adj=np.diff(qm)
  nw,wt=weekly_t(spread,sel); nwi,wti=weekly_t(ic[h],sel)
  print(f'H{h} YEAR {y} ndays={int(sel.sum())} Qmean%='+' '.join(f'Q{q+1}={qm[q]:+.4f}' for q in range(5))
   +f' spread%={np.nanmean(sy):+.4f} mono={spear5(qm):+.4f} adj_signs=' + ''.join('+' if a>0 else '-' for a in adj)
   +f' IC={np.nanmean(ic[h][sel]):+.4f} spread_week_t={wt:+.4f}({nw}wk) IC_week_t={wti:+.4f}({nwi}wk)')
# stability summary counts
for h in (1,5):
 B=basket[h]*100; spread=B[:,4]-B[:,0]
 ys=[np.nanmean(spread[fy==y]) for y in YEARS]
 mono=[spear5(np.nanmean(B[fy==y],axis=0)) for y in YEARS]
 ics=[np.nanmean(ic[h][fy==y]) for y in YEARS]
 print(f'STABILITY H{h} spread_pos_years={sum(1 for s in ys if s>0)}/6 spread_years%='+' '.join(f'{s:+.4f}' for s in ys)
  +f' mono_years='+' '.join(f'{m:+.4f}' for m in mono)+f' IC_pos_years={sum(1 for s in ics if s>0)}/6 IC_years='+' '.join(f'{s:+.4f}' for s in ics))
print('NOTE 成本: Qnet05=毛-0.5%往返(单腿); 日频重叠形成若逐日全仓轮换成本远高于单次0.5%, 净值仅作单次形成口径; Q5-Q1多空双腿净价差=毛价差-1.0%。')
print('NOTE 未核实: 粗复权vs精确复权; turn为baostock口径(流通股本分母)与官方换手率差; 入场t+1收盘成交可行性(涨停封死/停牌)仅以C有限&V>0代理; 退市末段损失未计。')
print('formal_pass=0')
