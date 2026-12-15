"""4354 Q1剔高换手Q5版与62冷门池月度收益相关性及同月持仓重叠审计。
固定口径只判定不调参, trial_count=1, formal_pass=0恒定(组合因子非单票、in-sample)。
Q1版: 完全复用4349/4344/4329构造(月末形成, 资格=主板&有成交&非ST&Cf>=3&
PIT市值有限>0, Q1=最小市值int(0.2*elig), Q1内按形成日turn降序剔最高
int(0.2*len(Q1)), 次月持有每日等权再平衡; 成本=单边费率x月度单边换手月末扣,
沿4329 metrics归属)。月收益=月内日毛收益连乘x(1-cost*tm[mo]), 连乘=净终值assert。
62冷门爆发日变体: 完全复用4222冻结引擎+4235日NAV扩法(主板/上市>=120日/价>=3/
PIT isST剔/近60日无|单日收益|>25%, 候选=20日涨幅分位>0.6 & 20日均成交额分位
<=0.2 & 相对60日高回撤分位<=0.2; T信号T+1收盘买, 8槽持10日, 封跌停/停牌顺延,
爆发日候选>20不进槽, 成本往返扣于卖出)。日NAV=30种子(0-29)每日NAV跨种子中位
(4235口径), 月收益=月内日收益连乘。锚点assert: Q1净3.1386/周t+2.2117/换手
24.6754(4329), 62终值中位2.7307(4222)。窗口2021-01-04..2026-11-30, 71个月。
三档成本: Q1单边0.25%/0.5%/1%(x换手) 与 62往返0.25%/0.5%/1%(每笔卖出扣)
同名义档配对报月相关(两成本口径不同, 如实标注); 主档0.5%。
两段: 2021-2023(36月)/2024-2026(35月)。对照组: Q1未剔版(同引擎同成本, 隔离
剔高换手效应)与等权PIT(4235口径, 毛收益未扣成本, 标注)月相关; 重叠对照=
Q1未剔/被剔高换手子集同月重叠 + 主板随机期望。
按周t值: 沿4329周一键净NAV周收益(302周)算两序列周t与周相关。
同月持仓重叠: Q1版持有月kept集(~457只) vs 62每种子该月任一日实际持仓distinct集
(8槽轮换), 逐种子-月算重叠数/占62distinct/占Q1/Jaccard后跨种子-月汇总;
附日均持仓重叠与62候选池(非爆发日入场候选distinct)重叠。含退市面板(3446只,
持仓消失不计入均值/62按P连乘, 退市末段归零未建模沿前作未核实)。T+1: Q1月末
形成次月持有, 62 T信号T+1收盘买。需pyarrow, 用.venv-realtime的python。"""
import datetime, hashlib, warnings, sys, os
sys.path.insert(0,os.path.expanduser('~/.local/lib/python3.12/site-packages'))  # pyarrow, 同4222; 系统python3 numpy1.26复现62锚点(venv numpy2.5的argsort并列处理使候选多1只, 实测)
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
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
idx=[t for t,x in enumerate(days) if '2021-01-04'<=x<='2026-11-30']
s,e=idx[0],idx[-1]
months=sorted({days[t][:7] for t in idx})
def monday(x):
 dt=datetime.date.fromisoformat(x); return (dt-datetime.timedelta(days=dt.weekday())).isoformat()
week_key=[monday(x) for x in days]
print(f'WINDOW days={len(idx)} {days[s]}..{days[e]} months={len(months)} {months[0]}..{months[-1]}')

# ---------- Q1剔高换手Q5版 + Q1未剔对照 (4349/4329 verbatim构造) ----------
form={mo:max(t for t in range(T) if days[t][:7]<mo) for mo in months}
hold={mo:[t for t in idx if days[t][:7]==mo] for mo in months}
elig_by={};q1_by={};kept_by={};drop_by={}
for mo in months:
 ft=form[mo]
 elig=main&np.isfinite(C[ft])&(V[ft]>0)&(~isST[ft])&(Cf[ft]>=3)&np.isfinite(mcap[ft])&(mcap[ft]>0)
 ii=np.where(elig)[0]; order=ii[np.argsort(mcap[ft,ii])]
 q1=order[:int(0.2*len(order))]
 tv=turn[ft,q1]; ok=np.isfinite(tv)&(tv>0)
 k=int(0.2*len(q1))
 ranked=q1[ok][np.argsort(tv[ok],kind='stable')]
 drop=set(ranked[-k:].tolist()) if k>0 else set()
 elig_by[mo]=ii; q1_by[mo]=q1; drop_by[mo]=np.array(sorted(drop))
 kept_by[mo]=np.array([j for j in q1 if j not in drop])
print(f"FUNNEL_Q1 formations={len(months)} elig_mean={np.mean([len(elig_by[m]) for m in months]):.1f} q1_n_mean={np.mean([len(q1_by[m]) for m in months]):.1f} drop_n_mean={np.mean([len(drop_by[m]) for m in months]):.1f} kept_n_mean={np.mean([len(kept_by[m]) for m in months]):.1f} kept_n_min={min(len(kept_by[m]) for m in months)} kept_n_max={max(len(kept_by[m]) for m in months)}")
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
 return dict(dn=float(np.mean(ns)),rets=np.array(rets),tm=tm,turn=float(sum(tm.values())))
def monthly_net(eng,cost):
 out=[]
 for mo in months:
  pos=[i for i,t in enumerate(idx) if days[t][:7]==mo]
  out.append(float(np.prod(1+eng['rets'][pos])*(1-cost*eng['tm'].get(mo,0.0)))-1)
 return np.array(out)
def daily_net(eng,cost):
 r=eng['rets'].copy()
 last={}
 for i,t in enumerate(idx): last[days[t][:7]]=i
 for mo,i in last.items(): r[i]=(1+r[i])*(1-cost*eng['tm'].get(mo,0.0))-1
 return r
eng_q1=engine(kept_by); eng_raw=engine(q1_by)
print(f"ENGINE Q1TRIM daily_n_mean={eng_q1['dn']:.1f} turnover={eng_q1['turn']:.4f} gross_term={np.prod(1+eng_q1['rets']):.4f}")
print(f"ENGINE Q1RAW daily_n_mean={eng_raw['dn']:.1f} turnover={eng_raw['turn']:.4f} gross_term={np.prod(1+eng_raw['rets']):.4f}")
# 等权PIT对照 (4235口径, 毛)
ew_r=np.array([float(np.mean(Rc[t,valid[t]&np.isfinite(C[t-1])&(V[t-1]>0)&(~isST[t-1])&(Cf[t-1]>=3)])) for t in idx])
def monthly_from_daily(r):
 return np.array([float(np.prod(1+r[[i for i,t in enumerate(idx) if days[t][:7]==mo]]))-1 for mo in months])
ew_m=monthly_from_daily(ew_r)
print(f"ENGINE EW_PIT gross_term={np.prod(1+ew_r):.4f} target4235=1.3400 diff={np.prod(1+ew_r)-1.3400:+.4f}")

# ---------- 62冷门爆发日变体 (4222冻结 + 4235日NAV) ----------
ISST=isST.astype(float); bad=np.abs(R)>0.25
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
 cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full((T,N),np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full((T,N),np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig62=main&traded&(nhist>=120)&(Cf>=3)&(ISST<0.5)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
 P_=np.full_like(x,np.nan)
 for t in range(T):
  ii=np.where(elig62[t])[0]
  if len(ii)<300: continue
  o=np.argsort(np.argsort(x[t,ii])); P_[t,ii]=(o+0.5)/len(ii)
 return P_
mask62=elig62&(pct(r20)>0.6)&(pct(amt20)<=0.2)&(pct(off60)<=0.2)
P=np.cumprod(1+Rc,axis=0)
sig=list(range(s,e)); cn=np.array([int(mask62[t].sum()) for t in sig])
print(f"FUNNEL_62 sig_days={len(sig)} cand_per_day_median={np.median(cn):.1f} mean={cn.mean():.2f} zero_days={int((cn==0).sum())}/{len(cn)} cand_total={int(cn.sum())} burst_days_gt20={int((cn>20).sum())} elig_per_day_median={np.median([int(elig62[t].sum()) for t in sig]):.0f}")
strat_cands={}
for t in range(s,e):
 if int(mask62[t-1].sum())>20: continue
 ii=np.where(mask62[t-1]&traded[t]&elig62[t]&~luS[t])[0]
 if len(ii): strat_cands[t]=ii
print(f"ENTRY_62 entry_days={len(strat_cands)} cand_total={int(sum(len(v) for v in strat_cands.values()))} cand_per_entryday_median={np.median([len(v) for v in strat_cands.values()]):.1f}")
def run62(seed,cost,record=False):
 rng=np.random.default_rng(seed); K,Hd=8,10
 cap=np.full(K,1.0/K); holdv=np.full(K,-1); ent=np.zeros(K,int); exd=np.zeros(K,int)
 eq=np.zeros(e-s+1); ntr=0; held_by_day={}
 for t in range(s,e+1):
  for j in range(K):
   i=holdv[j]
   if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e):
    cap[j]*=(P[t,i]/P[ent[j],i]-cost); holdv[j]=-1; ntr+=1
  if t<e and t in strat_cands:
   free=[j for j in range(K) if holdv[j]<0]
   if free:
    held={h for h in holdv if h>=0}
    cl=[i for i in strat_cands[t] if i not in held]
    if cl:
     pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
     for j,i in zip(free,pick):
      holdv[j]=int(i); ent[j]=t; exd[j]=t+Hd
  v=cap.copy()
  for j in range(K):
   if holdv[j]>=0: v[j]=cap[j]*P[t,holdv[j]]/P[ent[j],holdv[j]]
  eq[t-s]=v.sum()
  if record: held_by_day[t]=frozenset(int(h) for h in holdv if h>=0)
 return eq,ntr,held_by_day
def nav62(cost,record=False):
 eqs=[];ntrs=[];helds=[]
 for sd in range(30):
  eq,ntr,hd=run62(sd,cost,record); eqs.append(eq); ntrs.append(ntr); helds.append(hd)
 eqs=np.array(eqs); nav=np.median(eqs,axis=0)
 r=np.empty(len(idx)); r[0]=nav[0]-1.0; r[1:]=nav[1:]/nav[:-1]-1
 return nav,r,float(np.median(eqs[:,-1])),float(np.median(ntrs)),helds
nav62_m,r62,term62,tr62,helds62=nav62(0.005,record=True)
print(f"COLD62 cost_rt=0.0050 seeds=30 terminal_median={term62:.4f} target4222=2.7307 diff={term62-2.7307:+.4f} trades_median={tr62:.0f} entry_days={len(strat_cands)} zero_days={int((r62==0).sum())}/{len(r62)}")
assert abs(term62-2.7307)<0.0001,'62 replica failed, stop'

# ---------- 月收益与相关 ----------
def ranks(x):
 o=np.argsort(np.argsort(x)).astype(float); return o
def pear(x,y): return float(np.corrcoef(x,y)[0,1])
def spear(x,y): return pear(ranks(x),ranks(y))
def tstat(x): return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x))))
seg1=np.array([mo<='2023-12' for mo in months]); seg2=~seg1
def corr_block(label,x,y):
 beta=float(np.cov(x,y,ddof=1)[0,1]/np.var(x,ddof=1))
 print(f"CORR {label} n_months={len(x)} pearson={pear(x,y):+.4f} spearman={spear(x,y):+.4f} beta_y_on_x={beta:+.4f} x_mean_pct={x.mean()*100:+.4f} x_sd_pct={x.std(ddof=1)*100:.4f} y_mean_pct={y.mean()*100:+.4f} y_sd_pct={y.std(ddof=1)*100:.4f} sign_agree={int((np.sign(x)==np.sign(y)).sum())}/{len(x)} sign_agree_share={(np.sign(x)==np.sign(y)).mean()*100:.2f}% both_down={int(((x<0)&(y<0)).sum())} both_up={int(((x>0)&(y>0)).sum())} x_term={np.prod(1+x):.4f} y_term={np.prod(1+y):.4f}")
q1_m={}; raw_m={}; c62_m={}
for cost in (0.0025,0.005,0.01):
 q1_m[cost]=monthly_net(eng_q1,cost); raw_m[cost]=monthly_net(eng_raw,cost)
 if cost==0.005: c62_m[cost]=monthly_from_daily(r62)
 else:
  _,r_c,term_c,tr_c,_=nav62(cost); c62_m[cost]=monthly_from_daily(r_c)
  print(f"COLD62_COST cost_rt={cost:.4f} terminal_median={term_c:.4f} trades_median={tr_c:.0f}")
 print(f"TERM cost={cost:.4f} Q1TRIM_net={np.prod(1+q1_m[cost]):.4f} Q1RAW_net={np.prod(1+raw_m[cost]):.4f} COLD62_medNAV={np.prod(1+c62_m[cost]):.4f} EW_gross={np.prod(1+ew_m):.4f}")
assert abs(np.prod(1+q1_m[0.005])-3.1386)<0.0001,'Q1 anchor failed, stop'
print(f"ANCHOR Q1TRIM net0.5={np.prod(1+q1_m[0.005]):.4f} vs4329=3.1386 diff={np.prod(1+q1_m[0.005])-3.1386:+.4f} turnover={eng_q1['turn']:.4f} vs4329=24.6754 diff={eng_q1['turn']-24.6754:+.4f}")
for cost in (0.0025,0.005,0.01):
 corr_block(f'MONTHLY_Q1TRIM_vs_COLD62_cost{cost:.4f}_FULL',q1_m[cost],c62_m[cost])
corr_block('MONTHLY_Q1TRIM_vs_COLD62_cost0.0050_SEG2021_2023',q1_m[0.005][seg1],c62_m[0.005][seg1])
corr_block('MONTHLY_Q1TRIM_vs_COLD62_cost0.0050_SEG2024_2026',q1_m[0.005][seg2],c62_m[0.005][seg2])
for yr in ('2021','2022','2023','2024','2025','2026'):
 m=np.array([mo[:4]==yr for mo in months])
 corr_block(f'MONTHLY_Q1TRIM_vs_COLD62_cost0.0050_Y{yr}',q1_m[0.005][m],c62_m[0.005][m])
# 对照组
corr_block('CONTROL_MONTHLY_Q1RAW_vs_COLD62_cost0.0050_FULL',raw_m[0.005],c62_m[0.005])
corr_block('CONTROL_MONTHLY_Q1RAW_vs_COLD62_cost0.0050_SEG2021_2023',raw_m[0.005][seg1],c62_m[0.005][seg1])
corr_block('CONTROL_MONTHLY_Q1RAW_vs_COLD62_cost0.0050_SEG2024_2026',raw_m[0.005][seg2],c62_m[0.005][seg2])
corr_block('CONTROL_MONTHLY_EWgross_vs_COLD62_FULL',ew_m,c62_m[0.005])
corr_block('CONTROL_MONTHLY_Q1TRIM_vs_Q1RAW_cost0.0050_FULL',q1_m[0.005],raw_m[0.005])
corr_block('CONTROL_MONTHLY_Q1TRIM_vs_EWgross_FULL',q1_m[0.005],ew_m)
# 两段终值
for lab,m in [('SEG2021_2023',seg1),('SEG2024_2026',seg2)]:
 print(f"SEGTERM {lab} n_months={int(m.sum())} Q1TRIM_net0.5={np.prod(1+q1_m[0.005][m]):.4f} Q1RAW_net0.5={np.prod(1+raw_m[0.005][m]):.4f} COLD62={np.prod(1+c62_m[0.005][m]):.4f} EW_gross={np.prod(1+ew_m[m]):.4f}")
# 逐月表
print('TABLE month Q1TRIM_mret_pct COLD62_mret_pct Q1RAW_mret_pct EW_mret_pct kept_n')
for i,mo in enumerate(months):
 print(f"ROW_MONTH {mo} {q1_m[0.005][i]*100:+.4f} {c62_m[0.005][i]*100:+.4f} {raw_m[0.005][i]*100:+.4f} {ew_m[i]*100:+.4f} {len(kept_by[mo])}")

# ---------- 按周t值 (4329周一键净NAV口径) ----------
def weekly_from_daily(r):
 nav=np.cumprod(1+r); wk={}
 for i,t in enumerate(idx): wk[week_key[t]]=nav[i]
 wv=np.array([wk[k] for k in sorted(wk)]); return wv[1:]/wv[:-1]-1
wq=weekly_from_daily(daily_net(eng_q1,0.005)); w62=weekly_from_daily(r62)
wraw=weekly_from_daily(daily_net(eng_raw,0.005)); wew=weekly_from_daily(ew_r)
for lab,w in [('Q1TRIM',wq),('COLD62',w62),('Q1RAW',wraw),('EW_gross',wew)]:
 print(f"WEEKLY {lab} n_weeks={len(w)} mean_pct={w.mean()*100:+.4f} sd_pct={w.std(ddof=1)*100:.4f} weekly_t={tstat(w):+.4f} win_share={(w>0).mean()*100:.2f}% min_pct={w.min()*100:+.4f} max_pct={w.max()*100:+.4f}")
print(f"ANCHOR Q1TRIM weekly_t={tstat(wq):+.4f} vs4329=+2.2117 diff={tstat(wq)-2.2117:+.4f} n_weeks={len(wq)}")
assert abs(tstat(wq)-2.2117)<0.0001 and len(wq)==302,'weekly anchor failed, stop'
print(f"WEEKLY_CORR Q1TRIM_vs_COLD62 pearson={pear(wq,w62):+.4f} spearman={spear(wq,w62):+.4f} n_weeks={len(wq)}")
print(f"WEEKLY_CORR_CONTROL Q1RAW_vs_COLD62 pearson={pear(wraw,w62):+.4f} spearman={spear(wraw,w62):+.4f} note_vs4235_Q1small_gross_ISOweek=0.6264_diff_def_and_cost")
print(f"WEEKLY_CORR_CONTROL EWgross_vs_COLD62 pearson={pear(wew,w62):+.4f} spearman={spear(wew,w62):+.4f}")
print(f"MONTHLY_T Q1TRIM t={tstat(q1_m[0.005]):+.4f} COLD62 t={tstat(c62_m[0.005]):+.4f} n_months={len(months)}")

# ---------- 同月持仓重叠 ----------
main_n=int(main.sum())
kept_set={mo:set(kept_by[mo].tolist()) for mo in months}
raw_set={mo:set(q1_by[mo].tolist()) for mo in months}
drop_set={mo:set(drop_by[mo].tolist()) for mo in months}
cand_by_month={}
for t,ii in strat_cands.items():
 cand_by_month.setdefault(days[t][:7],set()).update(ii.tolist())
rows=[]  # seed,mo,qn,c62n,ov,ov_raw,ov_drop
day_rows=[]  # held_n, ov_n per seed-day
for sd,hd in enumerate(helds62):
 for mo in months:
  distinct=set()
  for t in hold[mo]:
   h=hd.get(t,frozenset()); distinct|=h
   day_rows.append((len(h),len(h&kept_set[mo])))
  rows.append((sd,mo,len(kept_set[mo]),len(distinct),len(distinct&kept_set[mo]),
               len(distinct&raw_set[mo]),len(distinct&drop_set[mo])))
def ov_block(label,sel):
 r=[x for x in rows if sel(x[1])]
 qn=np.array([x[2] for x in r],float); cn_=np.array([x[3] for x in r],float)
 ov=np.array([x[4] for x in r],float); ovr=np.array([x[5] for x in r],float); ovd=np.array([x[6] for x in r],float)
 exp_rand=qn/main_n*cn_
 print(f"OVERLAP {label} seed_months={len(r)} kept_n_mean={qn.mean():.1f} c62_distinct_mean={cn_.mean():.2f} c62_distinct_median={np.median(cn_):.1f} overlap_n_mean={ov.mean():.2f} overlap_n_median={np.median(ov):.1f} overlap_n_p10={np.quantile(ov,0.10):.1f} overlap_n_p90={np.quantile(ov,0.90):.1f} overlap_share_of_c62_mean={(ov[cn_>0]/cn_[cn_>0]).mean()*100:.2f}% seed_months_c62distinct_zero={int((cn_==0).sum())} overlap_share_of_c62_pooled={ov.sum()/cn_.sum()*100:.2f}% overlap_share_of_Q1_mean={(ov/qn).mean()*100:.2f}% jaccard_mean={(ov/(qn+cn_-ov)).mean()*100:.2f}% expected_random_mainboard_n_mean={exp_rand.mean():.2f} enrichment_vs_random={ov.mean()/exp_rand.mean():.4f} kept_share_of_mainboard={qn.mean()/main_n*100:.2f}%")
 print(f"OVERLAP_CONTROL {label} overlap_Q1RAW_n_mean={ovr.mean():.2f} overlap_Q1RAW_share_of_c62_pooled={ovr.sum()/cn_.sum()*100:.2f}% overlap_DROPPED_highTurn_n_mean={ovd.mean():.2f} overlap_DROPPED_share_of_c62_pooled={ovd.sum()/cn_.sum()*100:.2f}% check_raw_eq_kept_plus_dropped={bool(np.allclose(ovr,ov+ovd))}")
ov_block('FULL',lambda mo:True)
ov_block('SEG2021_2023',lambda mo:mo<='2023-12')
ov_block('SEG2024_2026',lambda mo:mo>='2024-01')
for yr in ('2021','2022','2023','2024','2025','2026'):
 ov_block(f'Y{yr}',lambda mo,yr=yr:mo[:4]==yr)
hn=np.array([x[0] for x in day_rows],float); on=np.array([x[1] for x in day_rows],float)
print(f"OVERLAP_DAILY seed_days={len(day_rows)} held_n_mean={hn.mean():.2f} held_n_median={np.median(hn):.1f} overlap_n_mean={on.mean():.2f} overlap_share_of_held_pooled={on.sum()/hn.sum()*100:.2f}% days_zero_overlap_share={(on==0).mean()*100:.2f}% days_held_zero_share={(hn==0).mean()*100:.2f}%")
# 62候选池重叠(机制附带)
cv=[]
for mo in months:
 c=cand_by_month.get(mo,set()); cv.append((mo,len(c),len(c&kept_set[mo]),len(c&raw_set[mo])))
cnc=np.array([x[1] for x in cv],float); ovc=np.array([x[2] for x in cv],float); ovcr=np.array([x[3] for x in cv],float)
print(f"OVERLAP_CANDPOOL months={len(cv)} cand_distinct_mean={cnc.mean():.2f} cand_distinct_median={np.median(cnc):.1f} overlap_Q1TRIM_n_mean={ovc.mean():.2f} overlap_share_of_cand_pooled={ovc.sum()/cnc.sum()*100:.2f}% overlap_Q1RAW_share_of_cand_pooled={ovcr.sum()/cnc.sum()*100:.2f}%")
print('TABLE_OVERLAP month kept_n c62_distinct_mean_across_seeds overlap_n_mean overlap_share_of_c62_pooled_pct cand_distinct overlap_cand_share_pct')
for mo in months:
 r=[x for x in rows if x[1]==mo]
 cn_=np.array([x[3] for x in r],float); ov=np.array([x[4] for x in r],float)
 c=cand_by_month.get(mo,set())
 print(f"ROW_OVERLAP {mo} {len(kept_set[mo])} {cn_.mean():.2f} {ov.mean():.2f} {ov.sum()/cn_.sum()*100:.2f} {len(c)} {(len(c&kept_set[mo])/len(c)*100 if c else 0):.2f}")
print('NOTE 62月收益口径: 30种子每日NAV跨种子中位(4235)再聚合月收益, 非任一种子可实现净值路径, 中位NAV平滑种子噪声; 62成本为每笔往返扣于卖出, Q1成本为单边费率x月换手月末扣, 同名义档不可直接等同, 相关对成本档不敏感与否以三档实测为准')
print('NOTE 重叠口径: 62 distinct=每种子该月任一日实际持仓并集(8槽10日轮换, distinct远大于8), 与Q1约457只月度集比; 日均重叠另报; 随机期望以主板全集为分母仅作量级对照, 62候选本身经冷门条件筛选非随机抽样')
print('NOTE 未核实: 退市末段归零/官方退市日、粗复权vs精确复权、isST缺失默认、turn与amount的baostock口径、涨跌停停牌真实成交与冲击、totalShare季报陈旧均沿4329/4222未核实; 相关与重叠为in-sample描述, 非因果、非真样本外; 累计试验背景未核实(本项trial_count=1)')
print('NOTE 定位: Q1版为约457只月度组合因子、62为8槽冷门组合, 均非单票十日+50%候选; 本项只判定共动与重叠, 不调参不报过线不改主线, 纸面only')
print('NOTE 环境: 系统python3(numpy1.26.4)+~/.local pyarrow复现4222/4235锚点; .venv-realtime(numpy2.5.5)下62候选8426 vs 8425多1只、终值中位2.6784 vs 2.7307, 系argsort并列处理差异(实测, 未核实具体并列点), 故固定系统python3复跑')
print('formal_pass=0')
