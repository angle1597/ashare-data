#!/usr/bin/env python3
"""2741 W4中盘候选多重比较校正. 纸面only,不下单,不改冻结参数,不扫阈值,不换分半.
背景: 2734中盘单槽中位2.7071(0.5%)五线5/5奇偶两半5/5,但为2规则x3档诊断中事后胜出档;
2736审计因CAP前复权价水平失真+事后选层降级观察. 本项只问: 校正事后选择后证据还剩多少.
试验族(主判,事前按题面写死): F8 = {R1,W4} x {小,中,大,剔小盘} 共8组, 0.5%成本.
统计量(主): 事件层净收益单侧t(vs0). R1=每笔r-cost; W4=整手权重f*(r-cost),同2734 ev口径.
  注: 事件t忽略同日/同周相关与单槽串行约束, 是对五线复合判据的近似校正,非五线本身的p值;
  五线阈值未经p值校准, 本项不声称给出'5/5的校正p值'.
校正: (1)Bonferroni/Holm/BH/Sidak作用于8组t分布单侧p; (2)置换max统计量(Westfall-Young单步):
  零假设=规则内市值档标签与事件收益无关; 保持每规则收益多重集与各档笔数, 标签在规则内
  全局置换20000次(种子2741), 每组t重算(含剔小盘重叠组,相关性由置换自动保留),
  p_adj(i)=P(max_F8 t >= t_i); 另报W4四组max/W4三档max两个子族(选择范围敏感),
  及按入场日/信号周分层内置换5000次(保持日期构成)敏感.
扩大家族敏感(只计数折扣,不重算每格p): 2734全格2x5组x3成本=30, +奇偶分半20=50;
  累计规则搜索约15k参数集量级(2728口径,精确累计未核实)仅作量级折扣示意.
复刻断言: R1 783/分档760(186/342/232), W4 247(110/83/47), 中盘ev_mean与单槽中位同2734.
"""
import hashlib, json, os
import numpy as np, pandas as pd
from datetime import datetime
from scipy import stats
W='/home/hatch/workspace/18w-work'; DATA=W+'/data'; OUT=os.path.dirname(os.path.abspath(__file__))
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
assert sha(f'{DATA}/cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(f'{W}/bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
assert sha(f'{DATA}/fin_bs.csv.gz')=='a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e'
d=np.load(f'{DATA}/cache_full5_v2.npz'); O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
di={x:i for i,x in enumerate(days)}
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms]); assert main.all()
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.,R); valid=np.isfinite(C)&~bad
fin=pd.read_csv(f'{DATA}/fin_bs.csv.gz',usecols=['code','pubDate','statDate','liqaShare'])
fin=fin[fin.liqaShare>0].copy(); fin['sym']=fin.code.str.replace('.','',regex=False)
fin=fin.sort_values(['pubDate','statDate']); sym_idx={s:i for i,s in enumerate(syms)}
liqa=np.full((T,N),np.nan)
day_ord=np.array([datetime.strptime(x,'%Y-%m-%d').toordinal() for x in days])
for code,pub,liq in zip(fin.sym,fin.pubDate,fin.liqaShare):
 i=sym_idx.get(code)
 if i is None: continue
 po=datetime.strptime(str(pub)[:10],'%Y-%m-%d').toordinal()
 t=int(np.searchsorted(day_ord,po,side='right'))
 if t<T: liqa[t,i]=liq
for t in range(1,T):
 m=~np.isfinite(liqa[t]); liqa[t,m]=liqa[t-1,m]
CAP=np.full((T,N),np.nan); CAP[1:]=C[:-1]*liqa[1:]
print(f"PANEL {days[0]}..{days[-1]} T={T} N={N} SHA_OK=3")
def tertile(elig,cap):
 tert=np.full(N,-1,dtype=int); ok=elig&np.isfinite(cap)&(cap>0)
 if ok.sum()>=30:
  q1,q2=np.quantile(cap[ok],[1/3,2/3])
  tert[ok&(cap<=q1)]=0; tert[ok&(cap>q1)&(cap<=q2)]=1; tert[ok&(cap>q2)]=2
 return tert
jdx=np.arange(N)
# ---- R1事件(同2734/2659冻结) ----
fridays=[t for t,x in enumerate(days) if datetime.strptime(x,'%Y-%m-%d').weekday()==4
         and x>='2021-01-01' and t>=40 and t+2+5<T]
def defer_close(ex):
 ex=ex.copy()
 for _ in range(60):
  badm=(~np.isfinite(C[ex,jdx]))|(R[ex,jdx]<=-0.095)
  if not badm.any(): break
  ex=np.where(badm,np.minimum(ex+1,T-1),ex)
 return ex,(np.isfinite(C[ex,jdx])&(R[ex,jdx]>-0.095))
r1_ev=[]  # (friday_idx, tert, gross_r)
for t in fridays:
 en=t+2; ex0=en+5
 lu40=(R[t-40:t]>=np.where(isST[t-40:t],0.048,0.095)).sum(0)
 ret20=Cf[t]/Cf[t-20]-1
 base=np.isfinite(C[t])&(C[t]>=3)&(~isST[t])&(R[t]<0.095)
 tert=tertile(base,CAP[t])
 s9=base&(lu40>=6)&np.isfinite(ret20)&(ret20>=0)
 t1lu=np.isfinite(C[t+1])&(R[t+1]>=np.where(isST[t+1],0.048,0.095))
 rel=O[en]/C[t+1]-1
 entry_ok=np.isfinite(O[en])&(rel>-0.095)&(rel<0.095)
 ex,okc=defer_close(np.full(N,ex0,dtype=np.int32)); ok=entry_ok&okc&(ex>en)
 for i in np.where(s9&t1lu&ok)[0]:
  ep=O[en,i]; sh=int(10000//(ep*100))*100
  if sh<=0: continue
  r1_ev.append((t,int(tert[i]),float(C[ex[i],i]/ep-1)))
# ---- W4事件(同2734/2722冻结) ----
Hx=pd.DataFrame(H).rolling(60,min_periods=1).max().values
Lx=pd.DataFrame(L).rolling(60,min_periods=1).min().values
RP60=(Cf-Lx)/np.maximum(Hx-Lx,1e-12)
a,bnd=di["2021-01-04"],di["2026-11-30"]
TERT_W=np.full((T,N),-1,dtype=np.int8)
for s in range(a-1,bnd):
 TERT_W[s]=tertile(main&valid[s]&~isST[s]&(Cf[s]>=3),CAP[s])
LU=valid&(R>=0.095); cand=[]
for en in range(max(a,2),bnd):
 s=en-1
 ok=LU[s]&main&valid[s]&~isST[s]&(Cf[s]>=3)&np.isfinite(RP60[s])&(RP60[s]<=0.5)&~LU[s-1]
 for i in np.where(ok)[0]:
  if not np.isfinite(O[en,i]) or O[en,i]<=0: continue
  if not (0.96<=O[en,i]/Cf[s,i]<=0.97): continue
  x=en+1
  while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
  if x>=T: continue
  px=O[en,i]; sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
  cand.append((en,int(i),x,int(TERT_W[s,i]),float(f*(Cf[min(x,bnd),i]/px-1)),float(f)))
from collections import Counter
c1=Counter(e[1] for e in r1_ev); c4=Counter(e[3] for e in cand)
print(f"FUNNEL R1 trades={len(r1_ev)} classified={sum(c1[k] for k in range(3))} small={c1[0]} mid={c1[1]} large={c1[2]} uncl={c1[-1]}")
print(f"FUNNEL W4 cand={len(cand)} small={c4[0]} mid={c4[1]} large={c4[2]} uncl={c4[-1]} entrydays={len(set(e[0] for e in cand))}")
assert len(r1_ev)==783 and (c1[0],c1[1],c1[2])==(186,342,232)
assert len(cand)==247 and (c4[0],c4[1],c4[2])==(110,83,47)
# 事件净收益数组(仅已分档): R1 gross-cost; W4 f*gross - f*cost
def arrays(rule,cost=0.005):
 if rule=='R1':
  dt=np.array([e[0] for e in r1_ev if e[1]>=0]); lab=np.array([e[1] for e in r1_ev if e[1]>=0])
  y=np.array([e[2]-cost for e in r1_ev if e[1]>=0])
 else:
  dt=np.array([e[0] for e in cand if e[3]>=0]); lab=np.array([e[3] for e in cand if e[3]>=0])
  y=np.array([e[4]-e[5]*cost for e in cand if e[3]>=0])
 return dt,lab,y
GROUPS=[('small',(0,)),('mid',(1,)),('large',(2,)),('no_small',(1,2))]
def t_of(y):
 n=len(y); sd=y.std(ddof=1)
 return float(y.mean()/(sd/np.sqrt(n))) if n>1 and sd>0 else 0.0
obs={}  # (rule,group)->dict
for rule in ('R1','W4'):
 dt,lab,y=arrays(rule)
 for g,ts in GROUPS:
  yy=y[np.isin(lab,ts)]; t=t_of(yy)
  obs[(rule,g)]=dict(n=int(len(yy)),mean=round(float(yy.mean()),6),med=round(float(np.median(yy)),6),
   sd=round(float(yy.std(ddof=1)),6),win=round(float((yy>0).mean()),4),t=round(t,4),
   p_raw=float(stats.t.sf(t,len(yy)-1)))
  o=obs[(rule,g)]
  print(f"OBS {rule} {g} n={o['n']} mean={o['mean']:.6f} med={o['med']:.6f} sd={o['sd']:.6f} win={o['win']} t={o['t']} p_raw={o['p_raw']:.6g}")
assert abs(obs[('W4','mid')]['mean']-0.0188)<0.00005, obs[('W4','mid')]
# 三成本中盘t/p敏感
cost_sens={}
for cost in (0.0025,0.005,0.01):
 dt,lab,y=arrays('W4',cost); yy=y[lab==1]; t=t_of(yy)
 cost_sens[str(cost)]=dict(mean=round(float(yy.mean()),6),t=round(t,4),p_raw=float(stats.t.sf(t,len(yy)-1)))
 print(f"COST W4 mid cost={cost} mean={cost_sens[str(cost)]['mean']} t={round(t,4)} p_raw={cost_sens[str(cost)]['p_raw']:.6g}")
# 合并(已分档)与中盘vs其余对照: 区分'中盘>0'与'中盘优于其他档'
contrast={}
for rule in ('R1','W4'):
 dt,lab,y=arrays(rule); t=t_of(y)
 print(f"POOLED_CLASSIFIED {rule} n={len(y)} mean={y.mean():.6f} t={t:.4f} p_raw={stats.t.sf(t,len(y)-1):.6g}")
 for nm,mask in [('mid_vs_rest',lab!=1),('mid_vs_small',lab==0),('mid_vs_large',lab==2)]:
  u,v=y[lab==1],y[mask]; tw,pw=stats.ttest_ind(u,v,equal_var=False,alternative='greater')
  contrast[f'{rule}_{nm}']=dict(diff=round(float(u.mean()-v.mean()),6),t=round(float(tw),4),p_raw=float(pw))
  print(f"CONTRAST {rule} {nm} diff={u.mean()-v.mean():.6f} welch_t={tw:.4f} p_raw={pw:.6g}")
# ---- 解析校正 F8 ----
keys=[(r,g) for r in ('R1','W4') for g,_ in GROUPS]
ps=np.array([obs[k]['p_raw'] for k in keys]); m=len(ps)
order=np.argsort(ps); ranked=ps[order]
holm_rank=np.maximum.accumulate((m-np.arange(m))*ranked)
bh_rank=np.minimum.accumulate(((m/(np.arange(m)+1))*ranked)[::-1])[::-1]
adj={}
for rank,idx in enumerate(order):
 k=keys[idx]
 adj[k]=dict(bonf=min(1.0,m*ps[idx]),holm=min(1.0,float(holm_rank[rank])),
             bh=min(1.0,float(bh_rank[rank])),sidak=1-(1-ps[idx])**m)
for k in keys:
 a_=adj[k]; print(f"ADJ {k[0]} {k[1]} p_raw={obs[k]['p_raw']:.6g} bonf8={a_['bonf']:.6g} holm8={a_['holm']:.6g} bh8={a_['bh']:.6g} sidak8={a_['sidak']:.6g}")
print(f"FWER_indep alpha=0.05: m=3 {1-0.95**3:.4f} m=4 {1-0.95**4:.4f} m=8 {1-0.95**8:.4f} m=30 {1-0.95**30:.4f} m=50 {1-0.95**50:.4f}; E[FP|m=8]={8*0.05:.2f}")
pmid=obs[('W4','mid')]['p_raw']
for mm in (3,4,8,30,50,15000):
 print(f"EXPAND mid bonf m={mm} p_adj={min(1.0,mm*pmid):.6g} alpha_per={0.05/mm:.6g}")
# ---- 置换max ----
def group_ts(lab,y):
 out=[]
 for g,ts in GROUPS:
  yy=y[np.isin(lab,ts)]; out.append(t_of(yy))
 return np.array(out)
def perm_ts(rule,B,seed,stratified=False):
 dt,lab,y=arrays(rule); rng=np.random.default_rng(seed)
 ind=np.zeros((len(y),4))
 for j,(g,ts) in enumerate(GROUPS): ind[:,j]=np.isin(lab,ts)
 ns=ind.sum(0); TS=np.empty((B,4))
 if not stratified:
  # 置换收益相对固定标签 == 置换标签; 矩阵化
  keys_r=rng.random((B,len(y))); perm=np.argsort(keys_r,axis=1)
  Yp=y[perm]
  S=Yp@ind; S2=(Yp**2)@ind
  mean=S/ns; var=(S2-ns*mean**2)/(ns-1)
  TS=mean/np.sqrt(var/ns)
 else:
  for bb in range(B):
   # 日内/周内置换: 按(dt,随机键)排序后收益重排,标签固定
   o=np.lexsort((rng.random(len(y)),dt))  # 按dt分组,组内随机序
   p=np.argsort(dt,kind='stable')          # dt排序槽位
   yp=np.empty(len(y)); yp[p]=y[o]         # 组内收益填回同组槽位=块内置换
   TS[bb]=group_ts(lab,yp)
 return TS
# 分层置换正确性抽查: 每dt块收益多重集不变
_dt,_lab,_y=arrays('W4'); _rng=np.random.default_rng(1); _o=np.lexsort((_rng.random(len(_y)),_dt)); _p=np.argsort(_dt,kind='stable'); _yp=np.empty(len(_y)); _yp[_p]=_y[_o]
assert all(sorted(_y[_dt==v])==sorted(_yp[_dt==v]) for v in np.unique(_dt))
assert (_yp!=_y).sum()>20, (_yp!=_y).sum()  # 非恒等
B=20000
TS={r:perm_ts(r,B,2741) for r in ('R1','W4')}
allTS=np.hstack([TS['R1'],TS['W4']])  # 列序=keys
max8=allTS.max(1); max_w4=TS['W4'].max(1); max_w4_tert=TS['W4'][:,:3].max(1); max_r1=TS['R1'].max(1)
perm_res={}
for j,k in enumerate(keys):
 perm_res[k]=dict(p_max8=float((1+(max8>=obs[k]['t']).sum())/(B+1)))
for j,(g,_) in enumerate(GROUPS):
 perm_res[('W4',g)]['p_max_w4_4']=float((1+(max_w4>=obs[('W4',g)]['t']).sum())/(B+1))
 if j<3: perm_res[('W4',g)]['p_max_w4_tert3']=float((1+(max_w4_tert>=obs[('W4',g)]['t']).sum())/(B+1))
for k in keys:
 print(f"PERM {k[0]} {k[1]} t={obs[k]['t']} p_max8={perm_res[k]['p_max8']:.6g}"+
       (f" p_maxW4_4={perm_res[k].get('p_max_w4_4',float('nan')):.6g} p_maxW4_tert3={perm_res[k].get('p_max_w4_tert3',float('nan')):.6g}" if k[0]=='W4' else ""))
for nm,mx in [('max8',max8),('maxW4_4',max_w4),('maxW4_tert3',max_w4_tert),('maxR1_4',max_r1)]:
 print(f"PERM_DIST {nm} median={np.median(mx):.4f} p90={np.percentile(mx,90):.4f} p95={np.percentile(mx,95):.4f} p99={np.percentile(mx,99):.4f} max={mx.max():.4f} share_ge_tmid={float((mx>=obs[('W4','mid')]['t']).mean()):.6g}")
# 置换下'胜出档'均值分布(赢家诅咒量级): W4三档max mean
dt,lab,y=arrays('W4'); rng=np.random.default_rng(2742)
ind=np.zeros((len(y),3))
for j in range(3): ind[:,j]=(lab==j)
Yp=y[np.argsort(rng.random((B,len(y))),axis=1)]; means=(Yp@ind)/ind.sum(0); mxmean=means.max(1)
print(f"PERM_WINNER W4 tertile max_mean median={np.median(mxmean):.6f} p90={np.percentile(mxmean,90):.6f} p95={np.percentile(mxmean,95):.6f} obs_mid_mean={obs[('W4','mid')]['mean']} share_ge_obs={float((mxmean>=obs[('W4','mid')]['mean']).mean()):.6g}")
# 分层置换敏感 B=5000
BS=5000; TSs={r:perm_ts(r,BS,2743,stratified=True) for r in ('R1','W4')}
max8s=np.hstack([TSs['R1'],TSs['W4']]).max(1); maxw4s=TSs['W4'].max(1)
tmid=obs[('W4','mid')]['t']
strat=dict(p_max8=float((1+(max8s>=tmid).sum())/(BS+1)),p_max_w4_4=float((1+(maxw4s>=tmid).sum())/(BS+1)),
           max8_median=round(float(np.median(max8s)),4),max8_p95=round(float(np.percentile(max8s,95)),4))
print(f"PERM_STRAT B={BS} mid p_max8={strat['p_max8']:.6g} p_maxW4_4={strat['p_max_w4_4']:.6g} max8_median={strat['max8_median']} max8_p95={strat['max8_p95']}")
# ---- W4单槽复刻(中盘/剔小盘/合并,三成本+回撤+两段+逐年+周t) ----
def w4_by(terts=None):
 by={}
 for en,i,x,tert,ev,f in cand:
  if terts is not None and tert not in terts: continue
  by.setdefault(en,[]).append((i,x))
 return by
def w4_run(by,cost,seed,aa=None,bb=None):
 aa=a if aa is None else aa; bb=bnd if bb is None else bb
 rng=np.random.default_rng(seed); cap=1.0; eq=np.ones(bb-aa+1); cur=None; free=-1
 for t in range(aa,bb+1):
  if cur and t>=cur[2]:
   i,en,x,px,f=cur; cap*=(1+f*(Cf[x,i]/px-1-cost)); free=x; cur=None
  if cur is None and t>free and t in by and t<bb:
   lst=by[t]; i,x=lst[int(rng.choice(len(lst)))]; px=O[t,i]
   sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
   cur=(i,t,min(x,bb),px,f)
  eq[t-aa]=cap*(1+cur[4]*(Cf[t,cur[0]]/cur[3]-1)) if cur else cap
 if cur:
  i,en,x,px,f=cur; eq[-1]=cap*(1+f*(Cf[bb,i]/px-1-cost))
 return eq
m_=main&np.isfinite(C)&(np.nan_to_num(V)>0)&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
ew_eq=np.cumprod(1+mret[a:bnd+1])
_wk={}
for i in range(a,bnd+1):
 dt_=pd.Timestamp(days[i]); _wk.setdefault((dt_.isocalendar()[0],dt_.isocalendar()[1]),[]).append(i)
wk_idx=np.array([v[-1] for v in _wk.values()]); ew_w=np.diff(np.log(np.concatenate([[1.],ew_eq[wk_idx-a]])))
slot={}
for g,ts in [('pooled',None),('small',(0,)),('mid',(1,)),('large',(2,)),('no_small',(1,2))]:
 by=w4_by(ts); entry={}
 for cost in (0.0025,0.005,0.01):
  terms=np.array([w4_run(by,cost,s)[-1] for s in range(30)])
  entry[str(cost)]=dict(med=round(float(np.median(terms)),4),p10=round(float(np.percentile(terms,10)),4),p90=round(float(np.percentile(terms,90)),4))
 eqs=[w4_run(by,0.005,s) for s in range(30)]
 entry['dd']=round(float(np.median([(e/np.maximum.accumulate(e)-1).min() for e in eqs])),4)
 seg={}
 for nm,(s,e) in dict(seg21_23=("2021-01-04","2023-12-29"),seg24_26=("2024-01-02","2026-11-30")).items():
  seg[nm]=round(float(np.median([w4_run(by,0.005,sd,di[s],di[e])[-1] for sd in range(30)])),4)
 yrs={}
 for yr in range(2021,2027):
  ds=[i for i,x in enumerate(days) if x.startswith(str(yr)) and a<=i<=bnd]
  yrs[str(yr)]=round(float(np.median([w4_run(by,0.005,sd,ds[0],ds[-1])[-1] for sd in range(30)])),4)
 ts_ew=[];ts_0=[]
 for e in eqs:
  w=np.diff(np.log(np.concatenate([[1.],e[wk_idx-a]])))
  ts_ew.append((w-ew_w).mean()/((w-ew_w).std(ddof=1)/np.sqrt(len(w))))
  ts_0.append(w.mean()/(w.std(ddof=1)/np.sqrt(len(w))))
 entry.update(seg=seg,yearly=yrs,weeks=int(len(wk_idx)),wk_t_vsEW=round(float(np.median(ts_ew)),3),wk_t_vs0=round(float(np.median(ts_0)),3))
 slot[g]=entry
 print(f"SLOT W4 {g} med025={entry['0.0025']['med']} med05={entry['0.005']['med']} med10={entry['0.01']['med']} p10={entry['0.005']['p10']} p90={entry['0.005']['p90']} dd={entry['dd']} seg={seg} yearly={yrs} wk_t_vsEW={entry['wk_t_vsEW']} wk_t_vs0={entry['wk_t_vs0']}")
assert slot['mid']['0.005']['med']==2.7071 and slot['pooled']['0.005']['med']==3.7996
print(f"EW terminal={ew_eq[-1]:.4f} weeks={len(wk_idx)}")
# 周t口径Bonferroni敏感(中盘周t vs0/vsEW, df=weeks-1近似)
for nm,tv in [('vs0',slot['mid']['wk_t_vs0']),('vsEW',slot['mid']['wk_t_vsEW'])]:
 pw=float(stats.t.sf(tv,slot['mid']['weeks']-1))
 print(f"WEEKLY mid {nm} t={tv} p_raw={pw:.6g} bonf8={min(1,8*pw):.6g} bonf3={min(1,3*pw):.6g}")
res=dict(meta=dict(task='2741 W4中盘多重比较校正',formal_pass=0,
 family='F8={R1,W4}x{small,mid,large,no_small} 0.5%事件t单侧; perm max B=20000 seed2741; stratified B=5000 seed2743',
 trials='0新策略;8组校正+20000全局置换+5000分层置换+扩大家族计数敏感;不扫阈值不换分半;累计已试精确数未核实'),
 obs={f"{r}_{g}":obs[(r,g)] for r,g in keys},cost_sens_mid=cost_sens,
 adj8={f"{r}_{g}":adj[(r,g)] for r,g in keys},
 perm={f"{r}_{g}":perm_res[(r,g)] for r,g in keys},
 perm_dist={nm:dict(median=round(float(np.median(mx)),4),p90=round(float(np.percentile(mx,90)),4),
   p95=round(float(np.percentile(mx,95)),4),p99=round(float(np.percentile(mx,99)),4),max=round(float(mx.max()),4))
   for nm,mx in [('max8',max8),('maxW4_4',max_w4),('maxW4_tert3',max_w4_tert),('maxR1_4',max_r1)]},
 perm_winner=dict(max_mean_median=round(float(np.median(mxmean)),6),max_mean_p95=round(float(np.percentile(mxmean,95)),6),
   share_ge_obs_mid=float((mxmean>=obs[('W4','mid')]['mean']).mean())),
 strat=strat,contrast=contrast,slot=slot,EW=round(float(ew_eq[-1]),4),
 expand={str(mm):min(1.0,mm*pmid) for mm in (3,4,8,30,50,15000)})
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
print("formal_pass=0 (校正不恢复2736降级;CAP口径未修)")
print("DONE")
