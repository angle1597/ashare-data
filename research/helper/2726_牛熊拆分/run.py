#!/usr/bin/env python3
"""2726 2021前后两段与牛熊三态拆分: R1 / R3(W4) 在上涨/震荡/下跌月份各自表现.
冻结口径复用不调参:
 R1 (2721): 周五S9池(前40日涨停>=6且20日收益>=0,主板3446含退市,PIT非ST,价>=3,周五未涨停),
   t+1涨停后t+2开盘买(封板/无开盘/100股>1万跳过),en+5收盘卖(停牌/跌停顺延),周队列等权复利.
 W4 (2722冻结): 前日首板涨停>=9.5%,前2日未涨停,rp60<=0.5,价>=3,非ST;次日开盘落前收[0.96,0.97]买,
   单槽1万整手同日多信号种子随机抽1,再下一日收盘卖(跌停/停牌顺延),种子0-29中位.
牛熊三态(事前冻结阈值,事后分层诊断非择时规则): 主板等权(日收益等权复利)日历月收益
 >+3% 上涨, <-3% 下跌, 其余震荡; 按入场所在月归属(R1=t+2入场月,W4=周末日所在月/入场月计笔数).
 同月收益含入场后信息,仅作诊断分层,不可作择时信号;不扫阈值.
五线: R1同2721(L1终值>等权毛,L2两段>1,L3周t>=2,L4终值-对照>0.2,L5 bootstrap p10>1);
 W4同2722(L1中位>1.44,L2两段>1,L3 p10>1,L4随机增量>0.2,L5重抽p10>1).
 奇偶分半每半五线,两半都过才报过线候选,否则降级观察正式过线0;不换分半.
成本0.25/0.5/1%,主判0.5%. 纸面only不下单. 数据SHA断言同2721.
"""
import hashlib, json, os
import numpy as np, pandas as pd
from datetime import datetime
W='/home/hatch/workspace/18w-work'; DATA=W+'/data'; OUT=os.path.dirname(os.path.abspath(__file__))
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
assert sha(f'{DATA}/cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(f'{W}/bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
d=np.load(f'{DATA}/cache_full5_v2.npz'); b=np.load(f'{W}/bs_aligned_v2.npz')
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
ISST=b['isST'].astype(bool); T,N=C.shape; di={x:i for i,x in enumerate(days)}
assert list(b['days'])==days and list(b['syms'])==syms
MAIN3=("600","601","603","605","000","001","002","003")
main=np.array([s[-6:][:3] in MAIN3 for s in syms]); assert main.all() and N==3446
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.,R); valid=np.isfinite(C)&~bad
lines=[]
def emit(s=''): lines.append(s); print(s,flush=True)
emit(f"PANEL {days[0]}..{days[-1]} T={T} N={N} main={int(main.sum())} sha_ok=1")

# ---- 牛熊三态: 主板等权月收益 +-3% ----
m_=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
months={}
for t,x in enumerate(days):
 if '2021-01'<=x[:7]<='2026-11': months.setdefault(x[:7],[]).append(t)
mret_m={k:float(np.prod(1+mret[v])-1) for k,v in months.items()}
def regime_of_month(mo):
 r=mret_m.get(mo,0.0); return 'up' if r>0.03 else ('down' if r<-0.03 else 'flat')
reg_months={k:regime_of_month(k) for k in mret_m}
from collections import Counter
emit(f"REGIME_DEF EW monthly >+3% up / <-3% down / else flat (post-hoc diagnostic, not timing) months={len(mret_m)} counts={dict(Counter(reg_months.values()))}")
emit("REGIME_MONTHS "+" ".join(f"{k}:{mret_m[k]:+.4f}/{reg_months[k]}" for k in sorted(mret_m)))

def term(a): return float(np.prod([1+x for x in a])) if len(a) else None
def tstat(a):
 a=np.asarray(a,float)
 return float(a.mean()/(a.std(ddof=1)/np.sqrt(len(a)))) if len(a)>1 and a.std(ddof=1)>0 else None
def r4(x): return None if x is None else round(float(x),4)

# ================= R1 (2721 verbatim logic) =================
jdx=np.arange(N)
fridays=[t for t,x in enumerate(days) if datetime.strptime(x,'%Y-%m-%d').weekday()==4
         and x>='2021-01-01' and t>=40 and t+2+5<T]
weeks=[]; funnel=dict(fridays=len(fridays),pool=0,pool_tradable=0,sig=0,trades=0)
for t in fridays:
 en=t+2; ex0=en+5
 lu40=(R[t-40:t]>=np.where(ISST[t-40:t],0.048,0.095)).sum(0)
 ret20=Cf[t]/Cf[t-20]-1
 base=np.isfinite(C[t])&(C[t]>=3)&(~ISST[t])&(R[t]<0.095)
 s9=base&(lu40>=6)&np.isfinite(ret20)&(ret20>=0)
 t1lu=np.isfinite(C[t+1])&(R[t+1]>=np.where(ISST[t+1],0.048,0.095))
 rel=O[en]/C[t+1]-1
 entry_ok=np.isfinite(O[en])&(rel>-0.095)&(rel<0.095)&(O[en]<=100)
 ex=np.full(N,ex0,dtype=np.int32)
 for _ in range(60):
  bd=(~np.isfinite(C[ex,jdx]))|(R[ex,jdx]<=-0.095)
  if not bd.any(): break
  ex=np.where(bd,np.minimum(ex+1,T-1),ex)
 okc=np.isfinite(C[ex,jdx])&(R[ex,jdx]>-0.095)
 ok=entry_ok&okc&(ex>en)
 ret=C[ex,jdx]/O[en]-1
 mm=s9&t1lu&ok; bm=base&ok; pm=s9&ok
 funnel['pool']+=int(s9.sum()); funnel['pool_tradable']+=int(pm.sum())
 funnel['sig']+=int((s9&t1lu).sum()); funnel['trades']+=int(mm.sum())
 if mm.sum():
  weeks.append(dict(friday=days[t],entry=days[en],rule=[float(x) for x in ret[mm]],
   codes=[syms[i][-6:] for i in np.where(mm)[0]],
   pool=ret[pm].astype(float),bench=float(np.mean(ret[bm]))))
emit(f"R1_FUNNEL {json.dumps(funnel)} signal_weeks={len(weeks)} {weeks[0]['friday']}..{weeks[-1]['friday']}")

def r1_stats(sel,cost=0.005,seed=2726):
 wk=np.array([g-cost for _,g,_,_ in sel]); bn=np.array([x[2] for x in sel])
 tr,bt=term(wk),term(bn); seg={}
 for nm,cond in [('2021-23',lambda x:x<'2024-01-01'),('2024-26',lambda x:x>='2024-01-01')]:
  v=[w for (f,_,_,_),w in zip(sel,wk) if cond(f)]
  seg[nm]=dict(weeks=len(v),terminal=r4(term(v)) if v else None)
 yearly={}
 for y in sorted(set(f[:4] for f,_,_,_ in sel)):
  v=[w for (f,_,_,_),w in zip(sel,wk) if f[:4]==y]
  yearly[y]=dict(weeks=len(v),terminal=r4(term(v)))
 rng=np.random.default_rng(seed); boot=None
 if len(wk):
  idx=rng.integers(0,len(wk),size=(4000,len(wk))); bts=np.prod(1+wk[idx],axis=1)
  boot=dict(p10=r4(np.percentile(bts,10)),median=r4(np.percentile(bts,50)),p90=r4(np.percentile(bts,90)))
 eq=np.cumprod(1+wk) if len(wk) else np.array([])
 dd=float((eq/np.maximum.accumulate(eq)-1).min()) if len(eq) else None
 exc=wk-bn
 ln=dict(L1=bool(tr and bt and tr>bt),L2=bool(all(s['terminal'] and s['terminal']>1 for s in seg.values())),
  L3=bool(tstat(wk) is not None and tstat(wk)>=2),L4=bool(tr and bt and tr-bt>0.2),
  L5=bool(boot and boot['p10']>1))
 return dict(weeks=len(sel),trades=int(sum(x[3] for x in sel)),weekly_net_mean=r4(np.mean(wk)),
  weekly_t=r4(tstat(wk)),excess_mean=r4(np.mean(exc)),excess_t=r4(tstat(exc)),
  terminal=r4(tr),bench_terminal=r4(bt),term_minus_bench=r4(tr-bt),max_dd=r4(dd),
  segments=seg,yearly=yearly,boot=boot,lines=ln,lines_pass=int(sum(ln.values())))

r1_full=[(w['friday'],float(np.mean(w['rule'])),w['bench'],len(w['rule'])) for w in weeks]
r1_costs={str(c):r1_stats(r1_full,c,seed=2726+i) for i,c in enumerate((0.0025,0.005,0.01))}
for c,st in r1_costs.items():
 emit(f"R1 cost={c} weeks={st['weeks']} trades={st['trades']} wk_mean={st['weekly_net_mean']} wk_t={st['weekly_t']} exc_t={st['excess_t']} term={st['terminal']} bench={st['bench_terminal']} diff={st['term_minus_bench']} maxDD={st['max_dd']} seg={st['segments']} boot={st['boot']} lines={st['lines_pass']}/5 {st['lines']}")
emit(f"R1 yearly@0.5% {json.dumps(r1_costs['0.005']['yearly'])}")
# R1 regime (entry month, 0.5%)
r1_reg={}
for rg in ('up','flat','down'):
 sel=[(w,float(np.mean(w['rule']))-0.005) for w in weeks if regime_of_month(w['entry'][:7])==rg]
 wk=np.array([x[1] for x in sel]); bn=np.array([x[0]['bench'] for x in sel])
 r1_reg[rg]=dict(weeks=len(sel),trades=int(sum(len(x[0]['rule']) for x in sel)),
  terminal=r4(term(wk)),bench_terminal=r4(term(bn)),weekly_mean=r4(np.mean(wk)) if len(wk) else None,
  weekly_t=r4(tstat(wk)),excess_mean=r4(np.mean(wk-bn)) if len(wk) else None,excess_t=r4(tstat(wk-bn)))
 emit(f"R1_REGIME {rg} {json.dumps(r1_reg[rg])}")
# R1 same-pool random control 1000 (as 2721)
rng=np.random.default_rng(2721); REPS=1000; rt=np.empty(REPS)
for r in range(REPS):
 rt[r]=term([float(np.mean(rng.choice(w['pool'],size=len(w['rule']),replace=False)))-0.005 for w in weeks])
r1_rand=dict(reps=REPS,term_p10=r4(np.percentile(rt,10)),term_p50=r4(np.percentile(rt,50)),
 term_p90=r4(np.percentile(rt,90)),rule_percentile=r4(np.mean(rt<r1_costs['0.005']['terminal'])*100))
emit(f"R1_RANDOM_SAME_POOL {json.dumps(r1_rand)}")
def r1_split(parity,seed):
 sel=[]
 for w in weeks:
  rs=[r for r,c in zip(w['rule'],w['codes']) if int(c[-1])%2==parity]
  if rs: sel.append((w['friday'],float(np.mean(rs)),w['bench'],len(rs)))
 return r1_stats(sel,0.005,seed=seed)
r1_odd,r1_even=r1_split(1,2727),r1_split(0,2728)
for nm,st in (('odd',r1_odd),('even',r1_even)):
 emit(f"R1_SPLIT {nm} weeks={st['weeks']} trades={st['trades']} wk_t={st['weekly_t']} term={st['terminal']} bench={st['bench_terminal']} seg={st['segments']} boot={st['boot']} lines={st['lines_pass']}/5 {st['lines']}")
r1_formal=1 if (r1_costs['0.005']['lines_pass']==5 and r1_odd['lines_pass']==5 and r1_even['lines_pass']==5) else 0
wk=np.array([g-0.005 for _,g,_,_ in r1_full])
roll=np.array([term(wk[i:i+52]) for i in range(len(wk)-51)])
r1_roll=dict(window=52,n=int(len(roll)),min=r4(roll.min()),p10=r4(np.percentile(roll,10)),
 median=r4(np.percentile(roll,50)),p90=r4(np.percentile(roll,90)),max=r4(roll.max()),
 share_gt1=r4(np.mean(roll>1)),last52=r4(roll[-1]))
emit(f"R1_ROLLING52 {json.dumps(r1_roll)} formal_pass={r1_formal}")

# ================= W4 (2722 frozen verbatim logic) =================
Hx=pd.DataFrame(H).rolling(60,min_periods=1).max().values
Lx=pd.DataFrame(L).rolling(60,min_periods=1).min().values
rp60=(Cf-Lx)/np.maximum(Hx-Lx,1e-12)
a,bnd=di["2021-01-04"],di["2026-11-30"]
ew_eq=np.cumprod(1+mret[a:bnd+1]); EW=float(ew_eq[-1])
emit(f"W4_WINDOW entry {days[a]}..{days[bnd]} days={bnd-a+1} EW_terminal={EW:.4f}")
def w4_events(half=None):
 LU=valid&(R>=0.095); by={}
 hm=np.ones(N,bool) if half is None else np.array([int(s[-1])%2==half for s in syms])
 for en in range(max(a,2),bnd):
  ok=LU[en-1]&main&hm&valid[en-1]&~ISST[en-1]&(Cf[en-1]>=3.0)&np.isfinite(rp60[en-1])&(rp60[en-1]<=0.5)
  ok&=~LU[en-2]  # 2722冻结代码nolu=1: 仅查信号日前1日(en-2);文字"前2日"与代码不符,以代码为准复现基格247/3.7996
  lst=[]
  for i in np.where(ok)[0]:
   if not np.isfinite(O[en,i]) or O[en,i]<=0: continue
   op=O[en,i]/Cf[en-1,i]
   if not (0.96<=op<=0.97): continue
   x=en+1
   while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
   if x>=T: continue
   lst.append((int(i),x))
  if lst: by[en]=lst
 return by
def w4_run(by,cost,seed,aa=None,bb=None):
 aa=a if aa is None else aa; bb=bnd if bb is None else bb
 rng=np.random.default_rng(seed); cap=1.0; eq=np.ones(bb-aa+1); cur=None; free=-1; facs=[]; entries=[]
 for t in range(aa,bb+1):
  if cur and t>=cur[2]:
   i,en,x,px,f=cur; r=Cf[x,i]/px-1; cap*=(1+f*(r-cost)); facs.append(1+f*(r-cost)); free=x; cur=None
  if cur is None and t>free and t in by and t<bb:
   lst=by[t]; i,x=lst[int(rng.choice(len(lst)))]; px=O[t,i]
   sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
   cur=(i,t,min(x,bb),px,f); entries.append(t)
  eq[t-aa]=cap*(1+cur[4]*(Cf[t,cur[0]]/cur[3]-1)) if cur else cap
 if cur:
  i,en,x,px,f=cur; r=Cf[bb,i]/px-1; facs.append(1+f*(r-cost)); eq[-1]=cap*(1+f*(r-cost))
 return eq,facs,entries
def w4_stats(by,cost=0.005,seeds=range(30)):
 terms=[];eqs=[];ntr=[];allfac=[];allent=[]
 for s in seeds:
  eq,facs,ent=w4_run(by,cost,s); terms.append(eq[-1]); eqs.append(eq); ntr.append(len(facs)); allfac.append(facs); allent.append(ent)
 terms=np.array(terms)
 dd=np.median([(eq/np.maximum.accumulate(eq)-1).min() for eq in eqs])
 return dict(med=r4(np.median(terms)),p10=r4(np.percentile(terms,10)),p90=r4(np.percentile(terms,90)),
  dd=r4(dd),ntr_med=float(np.median(ntr)),terms=terms,eqs=eqs,facs=allfac,entries=allent)
def w4_slices(by):
 out={}
 for name,(s,e) in dict(seg21_23=("2021-01-04","2023-12-29"),seg24_26=("2024-01-02","2026-11-30")).items():
  aa,bb=di[s],di[e]; out[name]=r4(np.median([w4_run(by,0.005,sd,aa,bb)[0][-1] for sd in range(30)]))
 yrs={}
 for y in range(2021,2027):
  ds=[i for i,x in enumerate(days) if x.startswith(str(y)) and a<=i<=bnd]
  yrs[str(y)]=r4(np.median([w4_run(by,0.005,sd,ds[0],ds[-1])[0][-1] for sd in range(30)]))
 return out,yrs
# weekly anchors (ISO week last trading day, as 2722)
wkmap={}
for i in range(a,bnd+1):
 dt=pd.Timestamp(days[i]); wkmap.setdefault((dt.isocalendar()[0],dt.isocalendar()[1]),[]).append(i)
wk_idx=np.array([v[-1] for v in wkmap.values()])
wk_reg=[regime_of_month(days[i][:7]) for i in wk_idx]
ew_w=np.diff(np.log(np.concatenate([[1.],ew_eq[wk_idx-a]])))
def w4_weekly(eqs):
 ts=[];ts0=[];means=[]
 for eq in eqs:
  w=np.diff(np.log(np.concatenate([[1.],eq[wk_idx-a]])))
  means.append(np.expm1(w).mean())
  for arr,acc in ((w-ew_w,ts),(w,ts0)):
   acc.append(arr.mean()/(arr.std(ddof=1)/np.sqrt(len(arr))) if arr.std()>0 else 0)
 return dict(weeks=len(wk_idx),weekly_mean_med=r4(np.median(means)),
  t_vsEW_med=r4(np.median(ts)),t_vs0_med=r4(np.median(ts0)))
def w4_regime(eqs,allent):
 out={}
 for rg in ('up','flat','down'):
  sel=np.array([i for i,x in enumerate(wk_reg) if x==rg])
  terms=[];means=[];ts=[];exc_t=[]
  for eq in eqs:
   w=np.diff(np.log(np.concatenate([[1.],eq[wk_idx-a]])))
   terms.append(float(np.exp(w[sel].sum()))); means.append(float(np.expm1(w[sel]).mean()))
   ts.append(tstat(w[sel])); exc_t.append(tstat(w[sel]-ew_w[sel]))
  tr_counts=[sum(1 for en in ent if regime_of_month(days[en][:7])==rg) for ent in allent]
  out[rg]=dict(weeks=int(len(sel)),trades_med=float(np.median(tr_counts)),
   terminal_med=r4(np.median(terms)),terminal_p10=r4(np.percentile(terms,10)),
   terminal_p90=r4(np.percentile(terms,90)),weekly_mean_med=r4(np.median(means)),
   weekly_t_med=r4(np.median([x for x in ts if x is not None])),
   excess_t_med=r4(np.median([x for x in exc_t if x is not None])),
   ew_terminal=r4(np.exp(ew_w[sel].sum())))
  emit(f"W4_REGIME {rg} {json.dumps(out[rg])}")
 return out
def w4_random(entries,half=None):
 rng=np.random.default_rng(1000); terms=[]
 hm=np.ones(N,bool) if half is None else np.array([int(s[-1])%2==half for s in syms])
 for s in range(30):
  cap=1.0
  for en in entries:
   pool=np.where(main&hm&valid[en-1]&~ISST[en-1]&(Cf[en-1]>=3)&np.isfinite(O[en])&(O[en]>0))[0]
   if len(pool)==0: continue
   i=int(rng.choice(pool)); px=O[en,i]; x=en+1
   while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
   if x>=T: continue
   sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
   cap*=(1+f*(Cf[min(x,bnd),i]/px-1-0.005))
  terms.append(cap)
 return r4(np.median(terms))
def w4_boot(facs_list):
 rng=np.random.default_rng(20261211); out=[]
 for facs in facs_list:
  f=np.array(facs)
  if len(f)==0: continue
  idx=rng.integers(0,len(f),size=(500,len(f))); out.append(np.prod(f[idx],axis=1))
 allv=np.concatenate(out); return r4(np.percentile(allv,10)),r4(np.median(allv))
def w4_full(half=None,label='BASE'):
 by=w4_events(half); cand=sum(len(v) for v in by.values())
 sts={str(c):w4_stats(by,c) for c in (0.0025,0.005,0.01)}
 st=sts['0.005']; seg,yrs=w4_slices(by); wkly=w4_weekly(st['eqs'])
 rc=w4_random(st['entries'][0],half=half); bp,bm=w4_boot(st['facs'])
 ln=dict(L1=bool(st['med']>1.44),L2=bool(seg['seg21_23']>1 and seg['seg24_26']>1),
  L3=bool(st['p10']>1),L4=bool(st['med']-rc>0.2),L5=bool(bp>1))
 emit(f"W4_{label} cand={cand} entrydays={len(by)} ntr_med={st['ntr_med']:.0f} "
  f"med025={sts['0.0025']['med']} med05={st['med']} med10={sts['0.01']['med']} p10={st['p10']} p90={st['p90']} dd={st['dd']} "
  f"seg={seg['seg21_23']}/{seg['seg24_26']} years={json.dumps(yrs)} weekly={json.dumps(wkly)} "
  f"EW={EW:.4f} rand={rc} incr={r4(st['med']-rc)} boot_p10={bp} boot_med={bm} "
  f"lines={sum(ln.values())}/5 {ln}")
 reg=w4_regime(st['eqs'],st['entries']) if half is None else None
 # rolling 52-week terminals (seed-median weekly log rets, pseudo-OOS)
 wmed=np.median(np.array([np.diff(np.log(np.concatenate([[1.],eq[wk_idx-a]]))) for eq in st['eqs']]),axis=0)
 rollw=np.exp(np.array([wmed[i:i+52].sum() for i in range(len(wmed)-51)]))
 roll=dict(window_weeks=52,n=int(len(rollw)),min=r4(rollw.min()),p10=r4(np.percentile(rollw,10)),
  median=r4(np.percentile(rollw,50)),p90=r4(np.percentile(rollw,90)),max=r4(rollw.max()),
  share_gt1=r4(np.mean(rollw>1)),last52=r4(rollw[-1]))
 if half is None: emit(f"W4_ROLLING52 {json.dumps(roll)}")
 return dict(cand=cand,entrydays=len(by),costs={k:{kk:vv for kk,vv in v.items() if kk not in ('terms','eqs','facs','entries')} for k,v in sts.items()},
  segments=seg,yearly=yrs,weekly=wkly,ew_terminal=r4(EW),random_ctrl=rc,random_incr=r4(st['med']-rc),
  boot_p10=bp,boot_med=bm,lines=ln,lines_pass=int(sum(ln.values())),regime=reg,rolling=roll)
w4_base=w4_full(None,'BASE')
w4_odd=w4_full(1,'SPLIT_odd'); w4_even=w4_full(0,'SPLIT_even')
w4_formal=1 if (w4_base['lines_pass']==5 and w4_odd['lines_pass']==5 and w4_even['lines_pass']==5) else 0
emit(f"FORMAL R1={r1_formal} W4={w4_formal} formal_pass_total={r1_formal+w4_formal}")
res=dict(meta=dict(task='2726 two-segment + bull/bear regime split R1 vs W4',
 regime_def='EW monthly >+3% up, <-3% down, else flat; post-hoc diagnostic not timing; no threshold scan',
 regime_month_counts=dict(Counter(reg_months.values())),ew_monthly={k:r4(v) for k,v in sorted(mret_m.items())},
 trials='2 frozen rules x3 costs + R1 random1000/bootstrap4000 + W4 seeds30/random30/boot500x30 + odd/even split each; regime 1 frozen threshold pair',
 data=f'cache_full5_v2 {T}x{N} {days[0]}..{days[-1]}; bs_aligned_v2; SHA asserted'),
 r1=dict(funnel=funnel,signal_weeks=len(weeks),costs=r1_costs,regime=r1_reg,random=r1_rand,
  split=dict(odd=r1_odd,even=r1_even),rolling=r1_roll,formal_pass=r1_formal),
 w4=dict(base=w4_base,split=dict(odd=w4_odd,even=w4_even),formal_pass=w4_formal))
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
with open(f'{OUT}/output.txt','w') as f: f.write('\n'.join(lines)+'\n')
emit("DONE")
