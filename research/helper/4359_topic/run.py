"""4359 Q1剔高换手Q5版与62冷门池剔市场beta后残差月相关审计(续4354)。
固定口径只判定不调参, trial_count=1, formal_pass=0恒定(组合因子非单票、in-sample)。
引擎完全复用4354: Q1剔高换手Q5版(4349/4344/4329口径, 月末形成次月持有每日等权,
成本=单边费率x月换手月末扣) 与 62冷门爆发日变体(4222冻结引擎/4235日NAV口径,
30种子每日NAV跨种子中位, 成本往返扣于卖出); 等权PIT为4235口径毛收益(未扣成本,
标注gross)。窗口2021-01-04..2026-11-30, 71个月。锚点assert: 4354原始月相关
(0.5%档)Pearson+0.7329/Spearman+0.7168, Q1净3.1386, 62终值中位2.7307。
本项扩展: Q1版与62月收益分别对等权PIT(毛)月收益做OLS(含截距)取残差, 算残差
Pearson/Spearman相关(=控制等权PIT的偏相关, Pearson口径), 全样本71月+两段
2021-2023(36月)/2024-2026(35月)+三档成本0.25%/0.5%/1%(Q1单边x换手与62往返
同名义配对, 口径不同如实标注, 主档0.5%); 每范围在该范围内重新估计OLS(主口径),
另报全样本OLS残差分段相关作对照; 报告各自beta/alpha/R2/残差sd与残差相关vs原始
相关对照。含退市面板(3446只)。T+1: Q1月末形成次月持有, 62 T信号T+1收盘买。
环境固定系统python3(numpy1.26.4)+~/.local pyarrow(见4354报告版本敏感说明)。"""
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


# ---------- 4359 剔市场beta残差相关 (OLS含截距, x=等权PIT毛收益) ----------
raw_full=pear(q1_m[0.005],c62_m[0.005]); raw_full_s=spear(q1_m[0.005],c62_m[0.005])
print(f"ANCHOR4354 raw_monthly_corr_cost0.0050 pearson={raw_full:+.4f} vs4354=+0.7329 diff={raw_full-0.7329:+.4f} spearman={raw_full_s:+.4f} vs4354=+0.7168 diff={raw_full_s-0.7168:+.4f} n_months={len(months)}")
assert abs(raw_full-0.7329)<0.0001 and abs(raw_full_s-0.7168)<0.0001,'4354 raw corr anchor failed, stop'
def ols(y,x):
 # y = alpha + beta*x + resid, 含截距
 xm,ym=x.mean(),y.mean()
 beta=float(np.sum((x-xm)*(y-ym))/np.sum((x-xm)**2)); alpha=float(ym-beta*xm)
 resid=y-(alpha+beta*x)
 ss_res=float(np.sum(resid**2)); ss_tot=float(np.sum((y-ym)**2))
 r2=1-ss_res/ss_tot
 return alpha,beta,r2,resid
def resid_block(label,cost,mask,refit=True,full_resid=None):
 x=ew_m[mask]; q=q1_m[cost][mask]; c=c62_m[cost][mask]
 if refit:
  aq,bq,r2q,rq=ols(q,x); ac,bc,r2c,rc=ols(c,x)
 else:
  aq,bq,r2q,_=ols(q1_m[cost],ew_m); ac,bc,r2c,_=ols(c62_m[cost],ew_m)
  rq,rc=full_resid[0][mask],full_resid[1][mask]
 rp,rs=pear(rq,rc),spear(rq,rc)
 rawp,raws=pear(q,c),spear(q,c)
 # 偏相关公式核对(仅refit口径恒等): (r_qc-r_qx*r_cx)/sqrt((1-r_qx^2)(1-r_cx^2))
 rqx,rcx=pear(q,x),pear(c,x)
 partial=(rawp-rqx*rcx)/np.sqrt((1-rqx**2)*(1-rcx**2))
 print(f"RESID {label} cost={cost:.4f} n_months={int(mask.sum())} refit={'yes' if refit else 'no_fullOLS'} EWgross_mean_pct={x.mean()*100:+.4f} EWgross_sd_pct={x.std(ddof=1)*100:.4f} EWgross_term={np.prod(1+x):.4f}")
 print(f"OLS_Q1TRIM {label} cost={cost:.4f} alpha_pct_per_month={aq*100:+.4f} beta_on_EWgross={bq:+.4f} R2={r2q:.4f} corr_with_EWgross={rqx:+.4f} resid_sd_pct={rq.std(ddof=1)*100:.4f} resid_mean_pct={rq.mean()*100:+.6f} y_mean_pct={q.mean()*100:+.4f} y_sd_pct={q.std(ddof=1)*100:.4f}")
 print(f"OLS_COLD62 {label} cost={cost:.4f} alpha_pct_per_month={ac*100:+.4f} beta_on_EWgross={bc:+.4f} R2={r2c:.4f} corr_with_EWgross={rcx:+.4f} resid_sd_pct={rc.std(ddof=1)*100:.4f} resid_mean_pct={rc.mean()*100:+.6f} y_mean_pct={c.mean()*100:+.4f} y_sd_pct={c.std(ddof=1)*100:.4f}")
 print(f"RESID_CORR {label} cost={cost:.4f} n_months={int(mask.sum())} resid_pearson={rp:+.4f} resid_spearman={rs:+.4f} raw_pearson={rawp:+.4f} raw_spearman={raws:+.4f} delta_pearson_resid_minus_raw={rp-rawp:+.4f} delta_spearman_resid_minus_raw={rs-raws:+.4f} partial_corr_formula={partial:+.4f} resid_sign_agree={int((np.sign(rq)==np.sign(rc)).sum())}/{len(rq)} resid_sign_agree_share={(np.sign(rq)==np.sign(rc)).mean()*100:.2f}% resid_both_down={int(((rq<0)&(rc<0)).sum())} resid_both_up={int(((rq>0)&(rc>0)).sum())}")
 return rq,rc
full_mask=np.ones(len(months),bool)
for cost in (0.0025,0.005,0.01):
 rq_full,rc_full=resid_block('FULL',cost,full_mask)
 resid_block('SEG2021_2023',cost,seg1)
 resid_block('SEG2024_2026',cost,seg2)
 # 对照: 全样本OLS残差再分段(不重估)
 resid_block('SEG2021_2023_FULLOLSRESID',cost,seg1,refit=False,full_resid=(rq_full,rc_full))
 resid_block('SEG2024_2026_FULLOLSRESID',cost,seg2,refit=False,full_resid=(rq_full,rc_full))
# 主档逐月残差表(全样本OLS)
aq,bq,r2q,rq=ols(q1_m[0.005],ew_m); ac,bc,r2c,rc=ols(c62_m[0.005],ew_m)
print('TABLE_RESID month EWgross_mret_pct Q1TRIM_mret_pct COLD62_mret_pct Q1TRIM_resid_pct COLD62_resid_pct')
for i,mo in enumerate(months):
 print(f"ROW_RESID {mo} {ew_m[i]*100:+.4f} {q1_m[0.005][i]*100:+.4f} {c62_m[0.005][i]*100:+.4f} {rq[i]*100:+.4f} {rc[i]*100:+.4f}")
print('NOTE 等权PIT为毛收益口径(4235, 未扣成本): beta/alpha/R2与残差均相对毛收益市场代理, Q1/62为净收益(各档成本), alpha含成本拖累与毛净口径差, 不可读作可实现超额; 换净市场代理的结果未核实')
print('NOTE 残差Pearson=控制等权PIT月收益的线性偏相关(公式核对见partial_corr_formula, refit口径恒等); Spearman为残差秩相关, 非秩偏相关; OLS为同期月频线性投影, 非因果分解, 非线性/时变beta未核实')
print('NOTE 两段主口径为段内重新估计OLS后取残差相关; FULLOLSRESID对照为全样本OLS残差直接分段相关, 两者差异反映段间beta/alpha漂移, 不作调参选择')
print('NOTE 62月收益为30种子每日NAV跨种子中位(4235)再聚合, 非任一种子可实现路径; 62成本每笔往返扣于卖出、Q1成本单边费率x月换手月末扣, 同名义档不可直接等同')
print('NOTE 未核实: 退市末段归零/官方退市日、粗复权vs精确复权、isST缺失默认、turn与amount的baostock口径、涨跌停停牌真实成交与冲击、totalShare季报陈旧均沿4329/4222/4354未核实; 残差相关为in-sample描述, 非真样本外; 累计试验背景未核实(本项trial_count=1)')
print('NOTE 定位: Q1版约457只月度组合因子、62为8槽冷门组合, 均非单票十日+50%候选; 本项只判定剔beta后共动, 不调参不报过线不改主线, 纸面only')
print('NOTE 环境: 系统python3(numpy1.26.4)+~/.local pyarrow复现4354锚点; .venv-realtime(numpy2.5.5)下62候选8426 vs 8425多1只、终值中位2.6784 vs 2.7307, 系argsort并列处理差异(实测, 未核实具体并列点), 故固定系统python3复跑')
print('formal_pass=0')
