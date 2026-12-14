#!/usr/bin/env python3
"""2731 成本三档下盈亏平衡换手率: R1(2721冻结,周队列) + R3/W4(2722冻结,单票全仓单槽).
定义: 年化毛对数边际 G=ln(毛终值)/年数(对现金; 另报对主板等权超额版).
盈亏平衡年化换手 tau* = G / c, c=单次往返全仓成本率(0.25/0.5/1%三档, 线性近似,
与回测内扣成本方式一致: R1周队列收益=毛均值-c; W4单笔因子=1+f*(r-c)).
tau 单位=每年全仓往返次数(单边换手=2*tau). G<=0 时 tau*<=0, 无正解(明示).
前提: G 视为固定年化毛边际, tau 为可承受的总换手预算(含无边际的额外周转);
若换手与交易同比例缩放(每笔边际不变), 盈亏符号只由每笔毛边际 vs c 决定, 另报每笔口径.
五线+奇偶分半门槛同2721/2722, 两半都过才报过线, 否则降级观察 formal_pass=0.
纸面only, 不下单. 数据 cache_full5_v2+bs_aligned_v2 SHA同2721断言.
试验数: 2冻结规则 x (毛+3成本) + R1同池随机1000/bootstrap4000 + W4随机30/重抽500x30
+ 两规则奇偶分半; 不扫阈值、不换分半. 累计试验精确数未核实.
"""
import hashlib, json, os
from datetime import datetime
import numpy as np, pandas as pd
W='/home/hatch/workspace/18w-work'; DATA=W+'/data'; OUT=os.path.dirname(os.path.abspath(__file__))
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
assert sha(f'{DATA}/cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(f'{W}/bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
d=np.load(f'{DATA}/cache_full5_v2.npz'); b=np.load(f'{W}/bs_aligned_v2.npz')
O,C,H,L,V=(d[k].astype(float) for k in 'OCHLV')
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
isST=b['isST'].astype(bool); assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms]); assert main.all()
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
jdx=np.arange(N); di={x:i for i,x in enumerate(days)}
COSTS=(0.0025,0.005,0.01)
lines=[]
def emit(s=''): lines.append(s); print(s)
def term(coh): return float(np.prod([1+c for c in coh])) if len(coh) else None
def tstat(a):
 a=np.asarray(a,float)
 return float(a.mean()/(a.std(ddof=1)/np.sqrt(len(a)))) if len(a)>1 and a.std(ddof=1)>0 else None
def be(G):
 """breakeven turnover per cost; None = no positive solution"""
 return {str(c): (round(G/c,2) if G>0 else None) for c in COSTS}

# ---------------- R1 (2721 verbatim logic) ----------------
fridays=[t for t,x in enumerate(days) if datetime.strptime(x,'%Y-%m-%d').weekday()==4
         and x>='2021-01-01' and t>=40 and t+2+5<T]
weeks=[]; funnel=dict(fridays=len(fridays),pool=0,pool_tradable=0,sig=0,trades=0)
for t in fridays:
 en=t+2; ex0=en+5
 lu40=(R[t-40:t]>=np.where(isST[t-40:t],0.048,0.095)).sum(0)
 ret20=Cf[t]/Cf[t-20]-1
 base=np.isfinite(C[t])&(C[t]>=3)&(~isST[t])&(R[t]<0.095)
 s9=base&(lu40>=6)&np.isfinite(ret20)&(ret20>=0)
 t1lu=np.isfinite(C[t+1])&(R[t+1]>=np.where(isST[t+1],0.048,0.095))
 rel=O[en]/C[t+1]-1
 entry_ok=np.isfinite(O[en])&(rel>-0.095)&(rel<0.095)&(O[en]<=100)
 ex=np.full(N,ex0,dtype=np.int32)
 for _ in range(60):
  bad=(~np.isfinite(C[ex,jdx]))|(R[ex,jdx]<=-0.095)
  if not bad.any(): break
  ex=np.where(bad,np.minimum(ex+1,T-1),ex)
 okc=np.isfinite(C[ex,jdx])&(R[ex,jdx]>-0.095)
 ok=entry_ok&okc&(ex>en)
 ret=C[ex,jdx]/O[en]-1
 m=s9&t1lu&ok; bm=base&ok; pm=s9&ok
 funnel['pool']+=int(s9.sum()); funnel['pool_tradable']+=int(pm.sum())
 funnel['sig']+=int((s9&t1lu).sum()); funnel['trades']+=int(m.sum())
 if m.sum():
  weeks.append(dict(friday=days[t],rule=[float(x) for x in ret[m]],
   codes=[syms[i][-6:] for i in np.where(m)[0]],
   pool=ret[pm].astype(float),bench=float(np.mean(ret[bm]))))
def r1_stats(sel,cost=0.005,seed=2731):
 wk=np.array([g-cost for _,g,_,_ in sel]); bn=np.array([x[2] for x in sel])
 tr=term(wk); bt=term(bn)
 seg={}
 for nm,cond in [('2021-23',lambda x:x<'2024-01-01'),('2024-26',lambda x:x>='2024-01-01')]:
  v=[w for (f,_,_,_),w in zip(sel,wk) if cond(f)]
  seg[nm]=dict(weeks=len(v),terminal=round(term(v),6) if v else None)
 yearly={}
 for y in sorted(set(f[:4] for f,_,_,_ in sel)):
  v=[w for (f,_,_,_),w in zip(sel,wk) if f[:4]==y]
  yearly[y]=dict(weeks=len(v),terminal=round(term(v),6))
 rng=np.random.default_rng(seed)
 idx=rng.integers(0,len(wk),size=(4000,len(wk))); bts=np.prod(1+wk[idx],axis=1)
 boot=dict(p10=round(float(np.percentile(bts,10)),6),median=round(float(np.percentile(bts,50)),6),
           p90=round(float(np.percentile(bts,90)),6))
 eq=np.cumprod(1+wk); dd=float((eq/np.maximum.accumulate(eq)-1).min())
 exc=wk-bn
 ln=dict(L1=bool(tr>bt),L2=bool(all(s['terminal']>1 for s in seg.values())),
  L3=bool(tstat(wk)>=2),L4=bool(tr-bt>0.2),L5=bool(boot['p10']>1))
 return dict(weeks=len(sel),trades=int(sum(x[3] for x in sel)),
  weekly_mean=round(float(np.mean(wk)),6),weekly_t=round(tstat(wk),4),
  excess_mean=round(float(np.mean(exc)),6),excess_t=round(tstat(exc),4),
  terminal=round(tr,6),bench_terminal=round(bt,6),term_minus_bench=round(tr-bt,6),
  max_dd=round(dd,4),segments=seg,yearly=yearly,boot=boot,lines=ln,
  lines_pass=int(sum(ln.values())))
full=[(w['friday'],float(np.mean(w['rule'])),w['bench'],len(w['rule'])) for w in weeks]
r1={str(c):r1_stats(full,c,seed=2731+i) for i,c in enumerate((0.0,)+COSTS)}
r1base=r1['0.005']
rng=np.random.default_rng(2731); REPS=1000; rand_terms=np.empty(REPS)
for r in range(REPS):
 cohorts=[float(np.mean(rng.choice(w['pool'],size=len(w['rule']),replace=False)))-0.005 for w in weeks]
 rand_terms[r]=term(cohorts)
r1_rand=dict(reps=REPS,seed=2731,term_p10=round(float(np.percentile(rand_terms,10)),6),
 term_p50=round(float(np.percentile(rand_terms,50)),6),term_p90=round(float(np.percentile(rand_terms,90)),6),
 rule_percentile=round(float(np.mean(rand_terms<r1base['terminal'])*100),2),
 p_random_ge_rule=round(float((np.sum(rand_terms>=r1base['terminal'])+1)/(REPS+1)),4))
def r1_split(parity,seed):
 sel=[]
 for w in weeks:
  rs=[r for r,c in zip(w['rule'],w['codes']) if int(c[-1])%2==parity]
  if rs: sel.append((w['friday'],float(np.mean(rs)),w['bench'],len(rs)))
 return r1_stats(sel,0.005,seed=seed)
r1_odd=r1_split(1,2732); r1_even=r1_split(0,2733)
r1_formal=1 if (r1base['lines_pass']==5 and r1_odd['lines_pass']==5 and r1_even['lines_pass']==5) else 0
wk=np.array([g-0.005 for _,g,_,_ in full])
roll=np.array([term(wk[i:i+52]) for i in range(len(wk)-51)])
r1_roll=dict(window=52,n=int(len(roll)),term_p10=round(float(np.percentile(roll,10)),6),
 term_median=round(float(np.percentile(roll,50)),6),term_p90=round(float(np.percentile(roll,90)),6),
 share_gt1=round(float(np.mean(roll>1)),4),last52=round(float(roll[-1]),6))
# R1 turnover / breakeven
yrs1=(datetime.strptime(weeks[-1]['friday'],'%Y-%m-%d')-datetime.strptime(weeks[0]['friday'],'%Y-%m-%d')).days/365.25
gross1=r1['0.0']['terminal']; G1=float(np.log(gross1)/yrs1)
G1x=float(np.log(gross1/r1base['bench_terminal'])/yrs1)
alltr=np.array([x for w in weeks for x in w['rule']])
r1_be=dict(years=round(yrs1,3),gross_terminal=gross1,G_ann_log=round(G1,4),
 G_ann_excess_vs_bench=round(G1x,4),breakeven_tau_roundtrip_per_year=be(G1),
 breakeven_tau_excess=be(G1x),
 actual=dict(signal_weeks=len(weeks),tau_roundtrip_per_year=round(len(weeks)/yrs1,2),
  oneway_per_year=round(2*len(weeks)/yrs1,2),trades_per_year=round(funnel['trades']/yrs1,1),
  trades_per_signal_week=round(funnel['trades']/len(weeks),2)),
 per_trade_gross=dict(n=int(len(alltr)),mean=round(float(alltr.mean()),6),
  median=round(float(np.median(alltr)),6)),
 per_cohort_gross_mean=round(float(np.mean([g for _,g,_,_ in full])),6),
 yearly_gross={y:dict(weeks=r1['0.0']['yearly'][y]['weeks'],
   gross_terminal=r1['0.0']['yearly'][y]['terminal'],
   G_log_approx=round(float(np.log(r1['0.0']['yearly'][y]['terminal'])),4),
   breakeven_tau=be(float(np.log(r1['0.0']['yearly'][y]['terminal']))))
   for y in r1['0.0']['yearly']},
 segments_gross={k:dict(weeks=v['weeks'],gross_terminal=v['terminal'])
   for k,v in r1['0.0']['segments'].items()})
emit(f"FUNNEL R1 fridays={funnel['fridays']} pool={funnel['pool']} pool_tradable={funnel['pool_tradable']} sig={funnel['sig']} trades={funnel['trades']} signal_weeks={len(weeks)} {weeks[0]['friday']}..{weeks[-1]['friday']}")
for c,st in r1.items():
 emit(f"R1 cost={c} wk_mean={st['weekly_mean']} wk_t={st['weekly_t']} exc_t={st['excess_t']} term={st['terminal']} bench={st['bench_terminal']} maxDD={st['max_dd']} seg={st['segments']} boot={st['boot']} lines={st['lines_pass']}/5")
emit(f"R1 yearly@0.5% {json.dumps(r1base['yearly'])}")
emit(f"R1 random_same_pool1000 {json.dumps(r1_rand)}")
for nm,st in (('odd',r1_odd),('even',r1_even)):
 emit(f"R1 split {nm} weeks={st['weeks']} trades={st['trades']} term={st['terminal']} wk_t={st['weekly_t']} lines={st['lines_pass']}/5")
emit(f"R1 rolling52 {json.dumps(r1_roll)} formal_pass={r1_formal}")
emit(f"R1 BREAKEVEN {json.dumps(r1_be,ensure_ascii=False)}")

# ---------------- W4 (2722 BASE verbatim logic) ----------------
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
bad=np.abs(R)>0.25; Rc=np.where(bad,0.,R); valid=np.isfinite(C)&~bad
Hx=pd.DataFrame(H).rolling(60,min_periods=1).max().values
Lx=pd.DataFrame(L).rolling(60,min_periods=1).min().values
RP=(Cf-Lx)/np.maximum(Hx-Lx,1e-12)
a,bnd=di['2021-01-04'],di['2026-11-30']
m_=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
ew_eq=np.cumprod(1+mret[a:bnd+1]); EW=float(ew_eq[-1])
BASE=dict(lu=0.095,rp=0.5,lo=0.96,hi=0.97,px=3.0,nolu=1)
def events(half=None):
 LU=valid&(R>=BASE['lu'])
 hm=np.ones(N,bool) if half is None else np.array([int(s[-1])%2==half for s in syms])
 by={}
 for en in range(max(a,2),bnd):
  ok=LU[en-1]&main&hm&valid[en-1]&~isST[en-1]&(Cf[en-1]>=BASE['px'])&np.isfinite(RP[en-1])&(RP[en-1]<=BASE['rp'])
  for k in range(1,BASE['nolu']+1): ok&=~LU[en-1-k]
  lst=[]
  for i in np.where(ok)[0]:
   if not np.isfinite(O[en,i]) or O[en,i]<=0: continue
   op=O[en,i]/Cf[en-1,i]
   if not (BASE['lo']<=op<=BASE['hi']): continue
   x=en+1
   while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
   if x>=T: continue
   lst.append((int(i),x))
  if lst: by[en]=lst
 return by
def wrun(by,cost,seed,aa=None,bb=None):
 aa=a if aa is None else aa; bb=bnd if bb is None else bb
 rng=np.random.default_rng(seed); cap=1.0; eq=np.ones(bb-aa+1); cur=None; free=-1
 facs=[]; entries=[]; trades=[]
 for t in range(aa,bb+1):
  if cur and t>=cur[2]:
   i,en,x,px,f=cur; r=Cf[x,i]/px-1; cap*=(1+f*(r-cost)); facs.append(1+f*(r-cost))
   trades.append((en,f,r)); free=x; cur=None
  if cur is None and t>free and t in by and t<bb:
   lst=by[t]; i,x=lst[int(rng.choice(len(lst)))]; px=O[t,i]
   sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
   cur=(i,t,min(x,bb),px,f); entries.append(t)
  eq[t-aa]=cap*(1+cur[4]*(Cf[t,cur[0]]/cur[3]-1)) if cur else cap
 if cur:
  i,en,x,px,f=cur; r=Cf[bb,i]/px-1; facs.append(1+f*(r-cost)); trades.append((en,f,r))
  eq[-1]=cap*(1+f*(r-cost))
 return eq,facs,entries,trades
def wstats(by,cost,seeds=range(30)):
 terms=[];eqs=[];ntr=[];allfac=[];alltrades=[]
 for s in seeds:
  eq,facs,_,tr=wrun(by,cost,s); terms.append(eq[-1]); eqs.append(eq); ntr.append(len(facs))
  allfac.append(facs); alltrades.append(tr)
 terms=np.array(terms)
 dd=np.median([(eq/np.maximum.accumulate(eq)-1).min() for eq in eqs])
 return dict(med=float(np.median(terms)),p10=float(np.percentile(terms,10)),
  p90=float(np.percentile(terms,90)),dd=float(dd),ntr=float(np.median(ntr)),
  terms=terms,eqs=eqs,facs=allfac,trades=alltrades)
def wslices(by,cost=0.005):
 out={}
 for name,(s,e) in dict(seg21_23=('2021-01-04','2023-12-29'),seg24_26=('2024-01-02','2026-11-30')).items():
  aa,bb=di[s],di[e]; out[name]=float(np.median([wrun(by,cost,sd,aa,bb)[0][-1] for sd in range(30)]))
 yrs={}
 for y in range(2021,2027):
  ds=[i for i,x in enumerate(days) if x.startswith(str(y)) and a<=i<=bnd]
  yrs[str(y)]=float(np.median([wrun(by,cost,sd,ds[0],ds[-1])[0][-1] for sd in range(30)]))
 return out,yrs
def weekly_t(eqs):
 wk={}
 for i in range(a,bnd+1):
  dt=pd.Timestamp(days[i]); wk.setdefault((dt.isocalendar()[0],dt.isocalendar()[1]),[]).append(i)
 idx=np.array([v[-1] for v in wk.values()])
 ew_w=np.diff(np.log(np.concatenate([[1.],ew_eq[idx-a]])))
 ts=[];ts0=[]
 for eq in eqs:
  w=np.diff(np.log(np.concatenate([[1.],eq[idx-a]])))
  for arr,acc in ((w-ew_w,ts),(w,ts0)):
   acc.append(arr.mean()/(arr.std(ddof=1)/np.sqrt(len(arr))) if arr.std()>0 else 0)
 return len(idx),float(np.median(ts)),float(np.median(ts0))
def random_ctrl(entries,half=None):
 rng=np.random.default_rng(1000); terms=[]
 hm=np.ones(N,bool) if half is None else np.array([int(s[-1])%2==half for s in syms])
 for s in range(30):
  cap=1.0
  for en in entries:
   pool=np.where(main&hm&valid[en-1]&~isST[en-1]&(Cf[en-1]>=3)&np.isfinite(O[en])&(O[en]>0))[0]
   if len(pool)==0: continue
   i=int(rng.choice(pool)); px=O[en,i]; x=en+1
   while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
   if x>=T: continue
   sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
   cap*=(1+f*(Cf[min(x,bnd),i]/px-1-0.005))
  terms.append(cap)
 return float(np.median(terms))
def boot_p10(facs_list):
 rng=np.random.default_rng(20261211); out=[]
 for facs in facs_list:
  f=np.array(facs)
  if len(f)==0: continue
  idx=rng.integers(0,len(f),size=(500,len(f))); out.append(np.prod(f[idx],axis=1))
 allv=np.concatenate(out); return float(np.percentile(allv,10)),float(np.median(allv))
by=events(); cand=sum(len(v) for v in by.values())
wst={c:wstats(by,c) for c in (0.0,)+COSTS}
seg,yrs=wslices(by,0.005); seg0,yrs0=wslices(by,0.0)
nw,tv,t0=weekly_t(wst[0.005]['eqs'])
_,_,entries0,_=wrun(by,0.005,0); rc=random_ctrl(entries0)
bp,bm=boot_p10(wst[0.005]['facs'])
L=[wst[0.005]['med']>1.44, seg['seg21_23']>1 and seg['seg24_26']>1, wst[0.005]['p10']>1,
   wst[0.005]['med']-rc>0.2, bp>1]
emit(f"FUNNEL W4 cand={cand} entry_days={len(by)} ntr_med={wst[0.005]['ntr']:.0f} window={days[a]}..{days[bnd]} EW={EW:.4f}")
for c in (0.0,)+COSTS:
 s=wst[c]; emit(f"W4 cost={c} med={s['med']:.4f} p10={s['p10']:.4f} p90={s['p90']:.4f} dd_med={s['dd']:.4f} ntr_med={s['ntr']:.0f}")
emit(f"W4 seg@0.5% {seg['seg21_23']:.4f}/{seg['seg24_26']:.4f} years@0.5% "+" ".join(f"{y}:{yrs[y]:.4f}" for y in yrs))
emit(f"W4 weeks={nw} weekly_t_vsEW_med={tv:.4f} weekly_t_vs0_med={t0:.4f} rand_ctrl_med={rc:.4f} rand_incr={wst[0.005]['med']-rc:.4f} boot_p10={bp:.4f} boot_med={bm:.4f}")
emit(f"W4 FIVELINE score={sum(L)}/5 L={L}")
halves={}
for half,label in ((1,'odd'),(0,'even')):
 bh=events(half=half); sh=wstats(bh,0.005); sgh,_=wslices(bh,0.005)
 _,_,eh,_=wrun(bh,0.005,0); rch=random_ctrl(eh,half=half); bph,_=boot_p10(sh['facs'])
 sh25=wstats(bh,0.0025); sh10=wstats(bh,0.01)
 Lh=[sh['med']>1.44, sgh['seg21_23']>1 and sgh['seg24_26']>1, sh['p10']>1, sh['med']-rch>0.2, bph>1]
 halves[label]=dict(cand=sum(len(v) for v in bh.values()),ntr_med=sh['ntr'],
  med025=round(sh25['med'],4),med05=round(sh['med'],4),med10=round(sh10['med'],4),
  p10=round(sh['p10'],4),p90=round(sh['p90'],4),dd=round(sh['dd'],4),
  seg=[round(sgh['seg21_23'],4),round(sgh['seg24_26'],4)],rand=round(rch,4),
  incr=round(sh['med']-rch,4),boot_p10=round(bph,4),lines_pass=int(sum(Lh)))
 emit(f"W4 HALF {label} {json.dumps(halves[label])}")
w_formal=1 if (sum(L)==5 and halves['odd']['lines_pass']==5 and halves['even']['lines_pass']==5) else 0
# W4 turnover / breakeven (gross trades from cost=0 runs, seeds 0-29)
yrs_w=(datetime.strptime(days[bnd],'%Y-%m-%d')-datetime.strptime(days[a],'%Y-%m-%d')).days/365.25
gross_w=wst[0.0]['med']; Gw=float(np.log(gross_w)/yrs_w)
Gwx=float(np.log(gross_w/EW)/yrs_w)
ntr_med=float(np.median([len(tr) for tr in wst[0.0]['trades']]))
sumf_med=float(np.median([sum(f for _,f,_ in tr) for tr in wst[0.0]['trades']]))
f_med=float(np.median([f for tr in wst[0.0]['trades'] for _,f,_ in tr]))
r_all=np.array([r for tr in wst[0.0]['trades'] for _,_,r in tr])
# predicted net terminal under linear drag at actual effective turnover, vs actual
pred={str(c):round(float(np.exp(yrs_w*(Gw-(sumf_med/yrs_w)*c))),4) for c in COSTS}
w_be=dict(years=round(yrs_w,3),gross_terminal_med=round(gross_w,4),G_ann_log=round(Gw,4),
 G_ann_excess_vs_EW=round(Gwx,4),breakeven_tau_roundtrip_per_year=be(Gw),
 breakeven_tau_excess=be(Gwx),
 actual=dict(trades_med=ntr_med,tau_trades_per_year=round(ntr_med/yrs_w,2),
  sum_f_med=round(sumf_med,2),tau_effective_fullcapital_per_year=round(sumf_med/yrs_w,2),
  oneway_effective_per_year=round(2*sumf_med/yrs_w,2),f_median=round(f_med,4)),
 per_trade_gross=dict(n_seed_trades=int(len(r_all)),mean=round(float(r_all.mean()),6),
  median=round(float(np.median(r_all)),6)),
 predicted_net_terminal_linear=pred,
 actual_net_terminal_med={str(c):round(wst[c]['med'],4) for c in COSTS},
 headroom_multiple={str(c):(round((Gw/c)/(sumf_med/yrs_w),2) if Gw>0 else None) for c in COSTS},
 yearly_gross={y:dict(gross_terminal_med=round(yrs0[y],4),
   G_log_approx=round(float(np.log(yrs0[y])),4),breakeven_tau=be(float(np.log(yrs0[y]))))
   for y in yrs0},
 segments_gross={k:round(v,4) for k,v in seg0.items()})
emit(f"W4 BREAKEVEN {json.dumps(w_be,ensure_ascii=False)}")
emit(f"formal_pass R1={r1_formal} W4={w_formal} overall=0 (both halves must pass 5/5)")
emit("TRIALS 2 frozen rules x (gross+3 costs) + R1 random1000/bootstrap4000 + W4 random30/boot500x30 + odd/even halves; no scan, no re-split; cumulative trials unverified")
res=dict(meta=dict(task='2731 cost breakeven turnover R1+W4',formal_pass=0,
 data=f'cache_full5_v2 {T}x{N} {days[0]}..{days[-1]} sha d302e4b9..1f1f605; bs_aligned_v2 sha 9da1f181..863acf',
 definition='tau*=G/c, G=ln(gross terminal)/years vs cash (excess variant also given); tau=full-capital round trips/yr, one-way=2tau; G<=0 no positive solution'),
 R1=dict(funnel=funnel,signal_weeks=len(weeks),first=weeks[0]['friday'],last=weeks[-1]['friday'],
  costs=r1,random_same_pool=r1_rand,split=dict(odd=r1_odd,even=r1_even),rolling=r1_roll,
  breakeven=r1_be,formal_pass=r1_formal),
 W4=dict(cand=cand,entry_days=len(by),window=[days[a],days[bnd]],EW_terminal=round(EW,4),
  costs={str(c):dict(med=round(wst[c]['med'],4),p10=round(wst[c]['p10'],4),p90=round(wst[c]['p90'],4),
   dd_med=round(wst[c]['dd'],4),ntr_med=wst[c]['ntr']) for c in (0.0,)+COSTS},
  segments={k:round(v,4) for k,v in seg.items()},yearly={k:round(v,4) for k,v in yrs.items()},
  weeks=nw,weekly_t_vsEW=round(tv,4),weekly_t_vs0=round(t0,4),rand_ctrl_med=round(rc,4),
  rand_incr=round(wst[0.005]['med']-rc,4),boot_p10=round(bp,4),boot_med=round(bm,4),
  lines_pass=int(sum(L)),halves=halves,breakeven=w_be,formal_pass=w_formal))
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
with open(f'{OUT}/output.txt','w') as f: f.write('\n'.join(lines)+'\n')
