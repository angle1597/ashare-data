#!/usr/bin/env python3
"""4234 财报不亏过滤对各主线的影响汇总表(终值/回撤/周t), 统一口径一张表(formal_pass=0, 汇总审计)。
不亏过滤(4102披露日对齐口径/冷门定稿草稿): fin_bs按pubDate<=决策日取最近一期, epsTTM<0剔除;
 无财报记录者不剔除(缺失!=亏损, 沿23_earnings_filter), 覆盖率单报。扣非净利润fin_bs无字段, 未测不代理。
统一口径: v2面板1500x3446, 窗口2021-01-04..2026-11-30, 成本0.5%(等权/小市值=月度单边换手x0.5%月末扣,
 W4=逐笔-0.5%, 冷门=每笔0.5%), Rc=Cf前填粗复权|R|>0.25记0。终值=净终值(等权/小市值另报毛)。
回撤=净NAV最大回撤; 周t=净NAV按自然周(周一至周日)取周末NAV的周收益均值/(sd/sqrt(n)), 未做自相关调整。
主线: EW_PIT(4223等权PIT, 资格t-1, 过滤用t-1日eps); Q1_small(4229月末最小市值五分位, 过滤在形成日
 资格池内先剔亏损再分位); W4(4223定义, 信号日eps, 逐笔顺序复利忽略重叠, 非组合终值);
 COLD_D(4223冷门D移植v2, 8槽x10日lag1种子0-29, 信号日t-1 eps过滤候选, 分位排名仍在未过滤elig上算);
 COLD_BURST=62爆发日变体代理(COLD_D+候选数>20日不入槽, 与62定稿口径差未核实)。
冷门终值=30种子终值中位, 回撤/周t取30种子逐日NAV中位序列。试验计数=1(不扫参/不换过滤定义, 不跑五线/奇偶分半)。"""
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
print(f'PANEL T={T} N={N} {days[0]}..{days[-1]} window=2021-01-04..2026-11-30 trial_count=1')
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
Rc=np.where(np.abs(R)>0.25,0.0,R); valid=np.isfinite(C)&(np.abs(R)<=0.25)
idx=[t for t,x in enumerate(days) if '2021-01-04'<=x<='2026-11-30']
# ---- PIT epsTTM + totalShare (pubDate<=day, last record; 4102披露日对齐) ----
fin=pd.read_csv(f'{W}/data/fin_bs.csv.gz',usecols=['code','pubDate','epsTTM','totalShare'],dtype={'code':str})
fin['code']=fin['code'].str.replace('.','',regex=False)
fin=fin.sort_values(['code','pubDate'])
sidx={s:i for i,s in enumerate(syms)}; day_ord=np.array([pd.Timestamp(x).toordinal() for x in days])
eps=np.full((T,N),np.nan); share=np.full((T,N),np.nan)
for code,g in fin.groupby('code'):
 j=sidx.get(code)
 if j is None: continue
 pub=np.array([pd.Timestamp(x).toordinal() for x in g['pubDate']])
 k=np.searchsorted(pub,day_ord,side='right')-1; ok=k>=0
 eps[ok,j]=g['epsTTM'].values.astype(float)[k[ok]]
 g2=g[g['totalShare']>0]
 if len(g2):
  pub2=np.array([pd.Timestamp(x).toordinal() for x in g2['pubDate']])
  k2=np.searchsorted(pub2,day_ord,side='right')-1; ok2=k2>=0
  share[ok2,j]=g2['totalShare'].values.astype(float)[k2[ok2]]
loss=np.isfinite(eps)&(eps<0); hasfin=np.isfinite(eps)
print(f'FIN rows={len(fin)} codes={fin.code.nunique()} pubDate={fin.pubDate.min()}..{fin.pubDate.max()} syms_with_eps={int(hasfin.any(0).sum())}/{N}')
wi=np.array(idx)
print(f'LOSS window_stockdays={len(idx)*N} hasfin_share%={hasfin[wi].mean()*100:.4f} loss_share_of_hasfin%={loss[wi].sum()/hasfin[wi].sum()*100:.4f} loss_share_all%={loss[wi].mean()*100:.4f}')
mcap=close_bs*share
# ---- metrics ----
def metrics(nav, nav_days):
 nav=np.asarray(nav,float)
 dd=float((np.concatenate([[1],nav])/np.maximum.accumulate(np.concatenate([[1],nav]))-1).min())
 wk={}
 for i,t in enumerate(nav_days):
  ts=pd.Timestamp(days[t]); key=(ts-pd.Timedelta(days=int(ts.weekday()))).strftime('%Y-%m-%d'); wk[key]=nav[i]
 wv=np.array([wk[k] for k in sorted(wk)]); wr=wv[1:]/wv[:-1]-1
 wt=float(wr.mean()/(wr.std(ddof=1)/np.sqrt(len(wr)))) if len(wr)>1 and wr.std(ddof=1)>0 else float('nan')
 return float(nav[-1]),dd,wt,len(wr)
def ew_engine(mask_fn):
 rets=[];ns=[];tm={};pw=None;pt=None
 for t in idx:
  m=valid[t]&mask_fn(t); ns.append(int(m.sum())); r=float(np.mean(Rc[t,m])); rets.append(r)
  if pw is not None:
   tgt=np.where(m,1.0/m.sum(),0.0); tm[days[pt][:7]]=tm.get(days[pt][:7],0)+0.5*float(np.abs(pw-tgt).sum())
  w=np.zeros(N); w[m]=(1.0/m.sum())*(1+Rc[t,m])/(1+r); pw=w; pt=t
 rets=np.array(rets); gnav=np.cumprod(1+rets)
 # net NAV: monthly turnover cost deducted at month-end day
 cf=np.ones(len(idx)); cum=1.0; seen=set()
 for i,t in enumerate(idx):
  mo=days[t][:7]
  nxt=days[idx[i+1]][:7] if i+1<len(idx) else None
  if nxt!=mo and mo in tm: cum*=(1-0.005*tm[mo])
  cf[i]=cum
 nnav=gnav*cf
 return dict(dn=float(np.mean(ns)),gross=float(gnav[-1]),net=metrics(nnav,idx),turn=float(sum(tm.values())))
ROWS=[]
def add(line,filt,term,dd,wt,nwk,extra):
 ROWS.append((line,filt,term,dd,wt,nwk,extra))
 print(f'RES {line} filter={filt} term_net={term:.4f} maxDD_net={dd:.4f} weekly_t={wt:+.4f} n_weeks={nwk} {extra}')
# ---- EW PIT ----
base_ew=lambda t: np.isfinite(C[t-1])&(V[t-1]>0)&(~isST[t-1])&(Cf[t-1]>=3)
for filt,mf in [('none',base_ew),('noloss',lambda t: base_ew(t)&~loss[t-1])]:
 k=ew_engine(mf); add('EW_PIT',filt,k['net'][0],k['net'][1],k['net'][2],k['net'][3],
  f"gross={k['gross']:.4f} daily_n={k['dn']:.1f} turnover={k['turn']:.4f} src=复算(4223口径)")
# ---- Q1 small cap ----
months=sorted({days[t][:7] for t in idx})
def q1_mask(use_filter):
 Q=np.zeros((T,N),bool); elig_n=[];q_n=[]
 for mo in months:
  ft=max(t for t in range(T) if days[t][:7]<mo)
  elig=np.isfinite(C[ft])&(V[ft]>0)&(~isST[ft])&(Cf[ft]>=3)&np.isfinite(mcap[ft])&(mcap[ft]>0)
  if use_filter: elig&=~loss[ft]
  ii=np.where(elig)[0]; order=ii[np.argsort(mcap[ft,ii])]; n1=int(0.2*len(order))
  hold=[t for t in idx if days[t][:7]==mo]; Q[np.ix_(hold,order[:n1])]=True
  elig_n.append(len(ii)); q_n.append(n1)
 return Q,float(np.mean(elig_n)),float(np.mean(q_n))
for filt,uf in [('none',False),('noloss',True)]:
 Q,en,qn=q1_mask(uf); k=ew_engine(lambda t,Q=Q: Q[t])
 add('Q1_small',filt,k['net'][0],k['net'][1],k['net'][2],k['net'][3],
  f"gross={k['gross']:.4f} daily_n={k['dn']:.1f} turnover={k['turn']:.4f} elig_mean={en:.1f} q1_n_mean={qn:.1f} src=复算(4229口径,过滤在分位前)")
# ---- W4 ----
from numpy.lib.stride_tricks import sliding_window_view as sw
ret=np.full((T,N),np.nan); ret[1:]=C[1:]/C[:-1]-1
limit=np.isfinite(ret)&(ret>=0.098)
lo60=np.full((T,N),np.nan); hi60=np.full((T,N),np.nan)
lo60[59:]=np.nanmin(sw(C,60,axis=0),axis=2); hi60[59:]=np.nanmax(sw(C,60,axis=0),axis=2)
rp60=(C-lo60)/np.where(hi60-lo60==0,np.nan,hi60-lo60)
trades=[]  # (exit_t, entry_day, sym, net, loss_at_signal)
for ti in range(2,T-2):
 if not ('2021-01-01'<=days[ti+1]<='2026-11-30'): continue
 ok=limit[ti]&~limit[ti-1]&~limit[ti-2]&(~isST[ti])&(C[ti]>=3)&np.isfinite(rp60[ti])&(rp60[ti]<=0.5)
 gap=O[ti+1]/C[ti]-1; band=ok&np.isfinite(gap)&(gap>=-0.04)&(gap<=-0.03)
 for j in np.where(band)[0]:
  if all(np.isfinite(x) and x>0 for x in (O[ti+1,j],C[ti+1,j],C[ti+2,j])):
   trades.append((ti+2,days[ti+1],syms[j],float(C[ti+2,j]/O[ti+1,j]-1-0.005),bool(loss[ti,j])))
trades.sort()
print(f'W4 trades_all={len(trades)} loss_at_signal={sum(x[4] for x in trades)}')
for filt,sel in [('none',trades),('noloss',[x for x in trades if not x[4]])]:
 nav=np.ones(len(idx)); pos={t:i for i,t in enumerate(idx)}; cum=1.0; ptr=0
 # step NAV at exit day (clipped into window)
 ev=sorted((min(max(x[0],idx[0]),idx[-1]),x[3]) for x in sel)
 ei=0
 for i,t in enumerate(idx):
  while ei<len(ev) and ev[ei][0]<=t: cum*=1+ev[ei][1]; ei+=1
  nav[i]=cum
 term,dd,wt,nwk=metrics(nav,idx)
 g=np.array([x[3] for x in sel])
 add('W4_seq',filt,term,dd,wt,nwk,f"n={len(sel)} net_mean%={g.mean()*100:+.4f} src=复算(4223定义,逐笔顺序复利忽略重叠,非组合终值)")
# ---- Cold D + burst proxy ----
main=np.array([s[-6:][:3] in ('600','601','603','605','000','001','002','003') for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0); bad=np.abs(R)>0.25
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001); lu=traded&(R>=0.095)
st5=traded&(np.abs(R)>=0.048)&(np.abs(R)<=0.052)&(((R>0)&(Cf>=Hf*0.999))|((R<0)&(Cf<=Lf*1.001)))
def rsum(x,w):
 cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
st_cnt=rsum(st5,250); bad60=rsum(bad,61)
AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full((T,N),np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
hi60f=np.full((T,N),np.nan); hi60f[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2); off60=Cf/hi60f-1
nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(st_cnt<3)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
 P=np.full((T,N),np.nan)
 for t in range(T):
  ii=np.where(elig[t])[0]
  if len(ii)<300: continue
  o=np.argsort(np.argsort(x[t,ii])); P[t,ii]=(o+0.5)/len(ii)
 return P
mask=elig&(pct(r20)>0.6)&(pct(amt20)<=0.2)&(pct(off60)<=0.2)
P=np.cumprod(1+Rc,axis=0); s=idx[0]; e=idx[-1]
def cold_cands(use_filter):
 cands=[None]*T; cn=[]
 for t in range(s,e):
  mm=mask[t-1]&traded[t]&~luS[t]&elig[t]
  if use_filter: mm&=~loss[t-1]
  ii=np.where(mm)[0]; cn.append(len(ii))
  if len(ii): cands[t]=ii
 return cands,cn
def run_cold(seed,cands,burst):
 rng=np.random.default_rng(seed); K,Hd,cost=8,10,0.005
 cap=np.full(K,1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K; eq=np.zeros(e-s+1); ntr=0
 for t in range(s,e+1):
  for j in range(K):
   i=hold[j]
   if i>=0 and t>=exd[j] and (traded[t,i] and not dnS[t,i] or t==e):
    cap[j]*=(P[t,i]/P[ent[j],i]-cost); hold[j]=-1; ntr+=1
  if t<e and cands[t] is not None and not (burst and len(cands[t])>20):
   free=[j for j in range(K) if hold[j]<0]
   if free:
    held={h for h in hold if h>=0}; cl=[i for i in cands[t] if i not in held]
    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
  v=cap.copy()
  for j in range(K):
   if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
  eq[t-s]=v.sum()
 return eq,ntr
for line,burst in [('COLD_D',False),('COLD_BURST62proxy',True)]:
 for filt,uf in [('none',False),('noloss',True)]:
  cands,cn=cold_cands(uf)
  eqs=[];ntrs=[]
  for seed in range(30):
   eq,ntr=run_cold(seed,cands,burst); eqs.append(eq); ntrs.append(ntr)
  eqs=np.array(eqs); med=np.median(eqs,axis=0)
  term,dd,wt,nwk=metrics(med,idx)
  add(line,filt,float(np.median(eqs[:,-1])),dd,wt,nwk,
   f"term_p10={np.percentile(eqs[:,-1],10):.4f} term_p90={np.percentile(eqs[:,-1],90):.4f} mednav_term={term:.4f} cand_median={float(np.median(cn)):.1f} cand_mean={np.mean(cn):.1f} trades_median={float(np.median(ntrs)):.1f} src=复算(4223冷门D移植v2{'+爆发日>20不入槽' if burst else ''},终值=30种子中位,回撤/周t=逐日中位NAV)")
# ---- summary table + deltas ----
print('TABLE line filter term_net maxDD_net weekly_t n_weeks (统一口径:2021-01-04..2026-11-30,净0.5%成本;W4逐笔复利非组合;冷门30种子中位)')
for r in ROWS: print(f'ROW {r[0]} {r[1]} {r[2]:.4f} {r[3]:.4f} {r[4]:+.4f} {r[5]}')
D={}
for r in ROWS: D.setdefault(r[0],{})[r[1]]=r
for line in D:
 a,b=D[line]['none'],D[line]['noloss']
 print(f'DELTA {line} term {a[2]:.4f}->{b[2]:.4f} ratio={b[2]/a[2]:.4f} maxDD {a[3]:.4f}->{b[3]:.4f} diff={b[3]-a[3]:+.4f} weekly_t {a[4]:+.4f}->{b[4]:+.4f} diff={b[4]-a[4]:+.4f}')
print('ANCHOR EW_PIT_none gross vs4223_PIT=1.3400 net vs4223=1.2452; Q1_none gross vs4229=2.6658 net vs4229=2.4461; W4_none term vs4223=5.3510 n vs195; COLD_D_none term_median vs4223=2.4943 (见RES行对账)')
print('NOTE 引用锚点: 4223 EW_PIT毛1.3400/成本1.2452/回撤-0.3055, W4 n=195逐笔5.3510, 冷门D终值中位2.4943; 4229 Q1毛2.6658/成本2.4461/回撤-0.4073; 本项全部复算, 锚点仅对账')
print('NOTE 未核实: 4102原文未在本地(披露日对齐按冷门定稿草稿epsTTM<0+pubDate取最新实现); 62定稿爆发日变体2.7307与本项COLD_BURST62proxy口径差(旧面板/真实isST/定稿全口径)未核实, 不混同; 扣非净利润无字段未测; 无财报不剔除; 粗复权vs精确复权; W4重叠资金占用; 周t未做自相关调整')
print('formal_pass=0')
