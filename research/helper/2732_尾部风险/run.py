#!/usr/bin/env python3
"""2732 月度/年度逐期收益表与最大连续亏损期(尾部风险),对象R1+W4冻结定义.
R1: 同2721(周五S9池,t+1涨停,t+2开盘买,en+5收盘卖,周队列等权,0.5%主判,三档成本).
W4: 同2722基格(前日首板>=9.5%,前2日未涨停,rp60<=0.5,价>=3,次日开盘[0.96,0.97]买,
单槽1万整手,次日收盘卖跌停顺延,种子0-29中位).
新增仅逐期切分: R1按信号周五归月/年复利; W4按连续净值日历月/年/ISO周收益(种子中位+
种子分布). 最大连亏周/月、尾部分位、回撤峰谷与恢复期. 五线+奇偶分半同各对象原口径
(R1=2649映射,W4=1637),两半都过才报过线否则正式过线0. 不扫阈值、不换分半. 纸面only.
数据 cache_full5_v2+bs_aligned_v2 SHA同2721断言."""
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
d=np.load(f'{DATA}/cache_full5_v2.npz'); O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms]); assert main.all()
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
jdx=np.arange(N); di={x:i for i,x in enumerate(days)}
lines=[]
def emit(s=''): lines.append(s); print(s)
def term(c): return float(np.prod([1+x for x in c])) if len(c) else None
def tstat(a):
 a=np.asarray(a,float)
 return float(a.mean()/(a.std(ddof=1)/np.sqrt(len(a)))) if len(a)>1 and a.std(ddof=1)>0 else None
def r4(x): return None if x is None else round(float(x),4)
def consec(returns,labels):
 """returns<0为亏; 返回最大连亏长度、起止标签、该段复利收益"""
 best=(0,None,None,None); cur=0; start=None
 for i,(r,lab) in enumerate(zip(returns,labels)):
  if r<0:
   if cur==0: start=i
   cur+=1
   if cur>best[0]: best=(cur,labels[start],lab,term(returns[start:i+1])-1)
  else: cur=0
 return dict(max_len=best[0],start=best[1],end=best[2],cum_ret=r4(best[3]))
def tail(returns):
 a=np.asarray(returns,float)
 return dict(n=len(a),min=r4(a.min()),p1=r4(np.percentile(a,1)),p5=r4(np.percentile(a,5)),
  p10=r4(np.percentile(a,10)),p25=r4(np.percentile(a,25)),median=r4(np.percentile(a,50)),
  p90=r4(np.percentile(a,90)),max=r4(a.max()),mean=r4(a.mean()),
  frac_neg=r4((a<0).mean()),frac_le_m10=r4((a<=-0.10).mean()),frac_le_m20=r4((a<=-0.20).mean()))
def dd_recovery(eq,labels):
 """eq含起点1.0对应labels[0]='start'; 返回最大回撤峰谷、恢复标签/期数(未恢复=None)"""
 eq=np.asarray(eq,float); peak=np.maximum.accumulate(eq); dd=eq/peak-1
 trough=int(np.argmin(dd)); pk=int(np.argmax(eq[:trough+1]))
 rec=None
 for i in range(trough+1,len(eq)):
  if eq[i]>=eq[pk]: rec=i; break
 # 最长水下期(任一峰到恢复)
 longest=0; cur_peak=0; uw_start=0
 for i in range(1,len(eq)):
  if eq[i]>=eq[cur_peak]: longest=max(longest,i-uw_start if eq[uw_start]<eq[cur_peak] else 0); cur_peak=i; uw_start=i
 longest=max(longest,(len(eq)-1)-cur_peak if eq[-1]<eq[cur_peak] else 0)
 return dict(max_dd=r4(dd[trough]),peak=labels[pk],trough=labels[trough],
  peak_to_trough_periods=trough-pk,recovery=labels[rec] if rec else None,
  trough_to_recovery_periods=(rec-trough) if rec else None,
  peak_to_recovery_periods=(rec-pk) if rec else None,
  longest_underwater_periods=int(longest),end_vs_peak=r4(eq[-1]/eq.max()-1))

# ================= R1 (2721引擎原样) =================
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
   codes=[syms[i][-6:] for i in np.where(m)[0]],bench=float(np.mean(ret[bm]))))
def r1_stats(sel,cost=0.005,seed=2732):
 wk=np.array([g-cost for _,g,_,_ in sel]); bn=np.array([x[2] for x in sel])
 tr,bt=term(wk),term(bn); seg={}
 for nm,cond in [('2021-23',lambda x:x<'2024-01-01'),('2024-26',lambda x:x>='2024-01-01')]:
  v=[w for (f,_,_,_),w in zip(sel,wk) if cond(f)]
  seg[nm]=dict(weeks=len(v),terminal=r4(term(v)) if v else None)
 yearly={}
 for y in sorted(set(f[:4] for f,_,_,_ in sel)):
  v=[w for (f,_,_,_),w in zip(sel,wk) if f[:4]==y]
  yearly[y]=dict(weeks=len(v),terminal=r4(term(v)),ret=r4(term(v)-1))
 rng=np.random.default_rng(seed); boot=None
 if len(wk):
  idx=rng.integers(0,len(wk),size=(4000,len(wk))); bts=np.prod(1+wk[idx],axis=1)
  boot=dict(p10=r4(np.percentile(bts,10)),median=r4(np.percentile(bts,50)),p90=r4(np.percentile(bts,90)))
 eq=np.cumprod(1+wk) if len(wk) else np.array([])
 dd=float((eq/np.maximum.accumulate(eq)-1).min()) if len(eq) else None
 exc=wk-bn
 L=dict(L1=bool(tr and bt and tr>bt),L2=bool(all(s['terminal'] and s['terminal']>1 for s in seg.values())),
  L3=bool(tstat(wk) is not None and tstat(wk)>=2),L4=bool(tr and bt and tr-bt>0.2),
  L5=bool(boot and boot['p10']>1))
 return dict(weeks=len(sel),trades=int(sum(x[3] for x in sel)),weekly_net_mean=r4(np.mean(wk)),
  weekly_t=r4(tstat(wk)),excess_mean=r4(np.mean(exc)),excess_t=r4(tstat(exc)),
  terminal=r4(tr),bench_terminal=r4(bt),term_minus_bench=r4(tr-bt),max_dd=r4(dd),
  segments=seg,yearly=yearly,boot=boot,lines=L,lines_pass=int(sum(L.values())))
full=[(w['friday'],float(np.mean(w['rule'])),w['bench'],len(w['rule'])) for w in weeks]
r1_costs={str(c):r1_stats(full,c,seed=2732+i) for i,c in enumerate((0.0025,0.005,0.01))}
def r1_split(parity,seed):
 sel=[]
 for w in weeks:
  rs=[r for r,c in zip(w['rule'],w['codes']) if int(c[-1])%2==parity]
  if rs: sel.append((w['friday'],float(np.mean(rs)),w['bench'],len(rs)))
 return r1_stats(sel,0.005,seed=seed)
r1_odd,r1_even=r1_split(1,2733),r1_split(0,2734)
r1_formal=1 if (r1_costs['0.005']['lines_pass']==5 and r1_odd['lines_pass']==5 and r1_even['lines_pass']==5) else 0
# R1逐期(0.5%)
wk_dates=[f for f,_,_,_ in full]; wk_ret=np.array([g-0.005 for _,g,_,_ in full])
months=sorted(set(f[:7] for f in wk_dates))
m_ret=[]; m_n=[]
for mo in months:
 v=[r for f,r in zip(wk_dates,wk_ret) if f[:7]==mo]; m_ret.append(term(v)-1); m_n.append(len(v))
# 日历月(含无信号月=0) 2021-01..2026-11
cal_months=[f"{y}-{mm:02d}" for y in range(2021,2027) for mm in range(1,13) if f"{y}-{mm:02d}"<='2026-11']
cal_ret=[m_ret[months.index(mo)] if mo in months else 0.0 for mo in cal_months]
r1_period=dict(
 monthly={mo:dict(signal_weeks=n,ret=r4(r)) for mo,n,r in zip(months,m_n,m_ret)},
 worst10_months=[dict(month=months[i],signal_weeks=m_n[i],ret=r4(m_ret[i]))
   for i in np.argsort(m_ret)[:10]],
 best5_months=[dict(month=months[i],signal_weeks=m_n[i],ret=r4(m_ret[i]))
   for i in np.argsort(m_ret)[-5:][::-1]],
 yearly=r1_costs['0.005']['yearly'],
 consec_losing_signal_weeks=consec(list(wk_ret),wk_dates),
 consec_losing_signal_months=consec(m_ret,months),
 consec_losing_calendar_months=consec(cal_ret,cal_months),
 n_signal_months=len(months),n_calendar_months=len(cal_months),
 n_empty_months=len(cal_months)-len(months),
 weekly_tail=tail(wk_ret),monthly_tail=tail(m_ret),
 worst10_weeks=[dict(friday=wk_dates[i],ret=r4(wk_ret[i])) for i in np.argsort(wk_ret)[:10]],
 dd_recovery_weekly=dd_recovery(np.concatenate([[1.],np.cumprod(1+wk_ret)]),['start']+wk_dates),
 dd_recovery_monthly=dd_recovery(np.concatenate([[1.],np.cumprod(1+np.array(m_ret))]),['start']+months))
emit(f"FUNNEL R1 fridays={funnel['fridays']} pool={funnel['pool']} pool_tradable={funnel['pool_tradable']} sig={funnel['sig']} trades={funnel['trades']} signal_weeks={len(weeks)} {wk_dates[0]}..{wk_dates[-1]}")
for c,st in r1_costs.items():
 emit(f"R1 cost={c} term={st['terminal']} bench={st['bench_terminal']} wk_mean={st['weekly_net_mean']} wk_t={st['weekly_t']} exc_t={st['excess_t']} maxDD={st['max_dd']} seg={st['segments']} boot={st['boot']} lines={st['lines_pass']}/5 {st['lines']}")
emit(f"R1 yearly@0.5% {json.dumps(r1_period['yearly'])}")
emit(f"R1 monthly signal_months={len(months)} calendar_months={len(cal_months)} empty={r1_period['n_empty_months']}")
for mo in months: emit(f"R1_MONTH {mo} weeks={m_n[months.index(mo)]} ret={r4(m_ret[months.index(mo)])}")
emit(f"R1 worst10_months {json.dumps(r1_period['worst10_months'])}")
emit(f"R1 best5_months {json.dumps(r1_period['best5_months'])}")
emit(f"R1 consec_losing_signal_weeks {json.dumps(r1_period['consec_losing_signal_weeks'])}")
emit(f"R1 consec_losing_signal_months {json.dumps(r1_period['consec_losing_signal_months'])}")
emit(f"R1 consec_losing_calendar_months {json.dumps(r1_period['consec_losing_calendar_months'])}")
emit(f"R1 weekly_tail {json.dumps(r1_period['weekly_tail'])}")
emit(f"R1 monthly_tail {json.dumps(r1_period['monthly_tail'])}")
emit(f"R1 worst10_weeks {json.dumps(r1_period['worst10_weeks'])}")
emit(f"R1 dd_recovery_weekly {json.dumps(r1_period['dd_recovery_weekly'])}")
emit(f"R1 dd_recovery_monthly {json.dumps(r1_period['dd_recovery_monthly'])}")
for nm,st in (('odd',r1_odd),('even',r1_even)):
 emit(f"R1 split {nm} weeks={st['weeks']} trades={st['trades']} term={st['terminal']} wk_t={st['weekly_t']} seg={st['segments']} boot={st['boot']} lines={st['lines_pass']}/5 {st['lines']}")
emit(f"R1 formal_pass={r1_formal}")

# ================= W4 (2722基格引擎原样) =================
ISST=isST; traded=np.isfinite(C)&(np.nan_to_num(V)>0)
bad=np.abs(R)>0.25; Rc=np.where(bad,0.,R); valid=np.isfinite(C)&~bad
Hx=pd.DataFrame(H).rolling(60,min_periods=1).max().values
Lx=pd.DataFrame(L).rolling(60,min_periods=1).min().values
RP60=(Cf-Lx)/np.maximum(Hx-Lx,1e-12)
a,bnd=di["2021-01-04"],di["2026-11-30"]
m_=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
ew_eq=np.cumprod(1+mret[a:bnd+1]); ew_term=float(ew_eq[-1])
BASE=dict(lu=0.095,rp=0.5,lo=0.96,hi=0.97,px=3.0,nolu=1)
def w4_events(half=None):
 LU=valid&(R>=BASE['lu']); by={}
 hm=np.ones(N,bool) if half is None else np.array([int(s[-1])%2==half for s in syms])
 for en in range(max(a,2),bnd):
  ok=LU[en-1]&main&hm&valid[en-1]&~ISST[en-1]&(Cf[en-1]>=BASE['px'])&np.isfinite(RP60[en-1])&(RP60[en-1]<=BASE['rp'])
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
 terms=[];eqs=[];ntr=[];allfac=[]
 for s in seeds:
  eq,facs,_=w4_run(by,cost,s); terms.append(eq[-1]); eqs.append(eq); ntr.append(len(facs)); allfac.append(facs)
 terms=np.array(terms)
 dd=np.median([(eq/np.maximum.accumulate(eq)-1).min() for eq in eqs])
 return dict(med=r4(np.median(terms)),p10=r4(np.percentile(terms,10)),p90=r4(np.percentile(terms,90)),
  dd=r4(dd),ntr_med=float(np.median(ntr)),terms=terms,eqs=eqs,facs=allfac)
def w4_slices(by):
 out={}
 for name,(s,e) in dict(seg21_23=("2021-01-04","2023-12-29"),seg24_26=("2024-01-02","2026-11-30")).items():
  aa,bb=di[s],di[e]; out[name]=r4(np.median([w4_run(by,0.005,sd,aa,bb)[0][-1] for sd in range(30)]))
 yrs={}
 for y in range(2021,2027):
  ds=[i for i,x in enumerate(days) if x.startswith(str(y)) and a<=i<=bnd]
  yrs[str(y)]=r4(np.median([w4_run(by,0.005,sd,ds[0],ds[-1])[0][-1] for sd in range(30)]))
 return out,yrs
def w4_weekly_t(eqs):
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
 return len(idx),r4(np.median(ts)),r4(np.median(ts0)),idx,list(wk.keys())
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
 allv=np.concatenate(out); return r4(np.percentile(allv,10)),r4(np.median(allv)),r4((allv<1).mean())
def w4_eval(by,half=None):
 st={c:w4_stats(by,c) for c in (0.0025,0.005,0.01)}
 seg,yrs=w4_slices(by); nw,tv,t0,_,_=w4_weekly_t(st[0.005]['eqs'])
 _,_,entries=w4_run(by,0.005,0); rc=w4_random(entries,half=half)
 bp,bm,bf=w4_boot(st[0.005]['facs'])
 L=[st[0.005]['med']>1.44,seg['seg21_23']>1 and seg['seg24_26']>1,st[0.005]['p10']>1,
    st[0.005]['med']-rc>0.2,bp>1]
 return dict(cand=int(sum(len(v) for v in by.values())),entry_days=len(by),
  ntr_med=st[0.005]['ntr_med'],
  costs={str(c):dict(med=st[c]['med'],p10=st[c]['p10'],p90=st[c]['p90'],dd=st[c]['dd']) for c in st},
  segments=seg,yearly_slice=yrs,weeks=nw,weekly_t_vsEW=tv,weekly_t_vs0=t0,
  ew_terminal=r4(ew_term),rand_ctrl_med=rc,rand_incr=r4(st[0.005]['med']-rc),
  boot_p10=bp,boot_med=bm,boot_frac_lt1=bf,
  ge2_seeds=f"{int((st[0.005]['terms']>=2).sum())}/30",
  lines=dict(zip(['L1','L2','L3','L4','L5'],[bool(x) for x in L])),lines_pass=int(sum(L))),st
by=w4_events(); w4,w4st=w4_eval(by)
w4_odd,_=w4_eval(w4_events(half=1),half=1)
w4_even,_=w4_eval(w4_events(half=0),half=0)
w4_formal=1 if (w4['lines_pass']==5 and w4_odd['lines_pass']==5 and w4_even['lines_pass']==5) else 0
# W4逐期: 连续净值(0.5%,种子0-29)日历月/年/ISO周收益
eqs=w4st[0.005]['eqs']  # 每种子 a..bnd 日净值
win_days=days[a:bnd+1]
def period_rets(labels_all):
 """labels_all与win_days等长; 返回有序标签、每种子收益矩阵(种子x期)"""
 labs=[]; last_idx=[]
 for i,lab in enumerate(labels_all):
  if not labs or labs[-1]!=lab: labs.append(lab)
  if i==len(labels_all)-1 or labels_all[i+1]!=lab: last_idx.append(i)
 M=[]
 for eq in eqs:
  prev=1.0; row=[]
  for j in last_idx: row.append(eq[j]/prev-1); prev=eq[j]
  M.append(row)
 return labs,np.array(M)
mo_lab,mo_M=period_rets([x[:7] for x in win_days])
yr_lab,yr_M=period_rets([x[:4] for x in win_days])
wk_lab_raw=[f"{pd.Timestamp(x).isocalendar()[0]}-W{pd.Timestamp(x).isocalendar()[1]:02d}" for x in win_days]
wk_lab,wk_M=period_rets(wk_lab_raw)
def period_summary(labs,M):
 med=np.median(M,axis=0)
 worst=[dict(period=labs[i],median_ret=r4(med[i]),p10_seed=r4(np.percentile(M[:,i],10)),
   p90_seed=r4(np.percentile(M[:,i],90)),frac_seeds_neg=r4((M[:,i]<0).mean()))
   for i in np.argsort(med)[:10]]
 best=[dict(period=labs[i],median_ret=r4(med[i])) for i in np.argsort(med)[-5:][::-1]]
 consec_med=consec(list(med),labs)
 consec_seeds=[consec(list(M[s]),labs)['max_len'] for s in range(M.shape[0])]
 return dict(n_periods=len(labs),median_series={labs[i]:r4(med[i]) for i in range(len(labs))},
  worst10=worst,best5=best,consec_losing_median_series=consec_med,
  consec_losing_seed_dist=dict(min=int(min(consec_seeds)),median=float(np.median(consec_seeds)),
   p90=r4(np.percentile(consec_seeds,90)),max=int(max(consec_seeds))),
  tail_median_series=tail(med),tail_pooled_seed_period=tail(M.ravel()))
w4_monthly=period_summary(mo_lab,mo_M)
w4_yearly_cont=period_summary(yr_lab,yr_M)
w4_weekly=period_summary(wk_lab,wk_M)
# W4回撤恢复: 逐种子日净值
dd_seeds=[dd_recovery(np.concatenate([[1.],eq]),['start']+win_days) for eq in eqs]
def med_or_none(vals):
 v=[x for x in vals if x is not None]; return float(np.median(v)) if v else None
w4_dd=dict(
 max_dd_median=r4(np.median([x['max_dd'] for x in dd_seeds])),
 max_dd_worst_seed=r4(min(x['max_dd'] for x in dd_seeds)),
 peak_to_trough_days_median=med_or_none([x['peak_to_trough_periods'] for x in dd_seeds]),
 trough_to_recovery_days_median=med_or_none([x['trough_to_recovery_periods'] for x in dd_seeds]),
 peak_to_recovery_days_median=med_or_none([x['peak_to_recovery_periods'] for x in dd_seeds]),
 n_seeds_unrecovered=int(sum(1 for x in dd_seeds if x['recovery'] is None)),
 longest_underwater_days_median=med_or_none([x['longest_underwater_periods'] for x in dd_seeds]),
 longest_underwater_days_max=int(max(x['longest_underwater_periods'] for x in dd_seeds)),
 seed0=dd_seeds[0])
emit(f"FUNNEL W4 cand={w4['cand']} entry_days={w4['entry_days']} ntr_med={w4['ntr_med']:.0f} window={days[a]}..{days[bnd]} days={bnd-a+1} EW={r4(ew_term)}")
for c in ('0.0025','0.005','0.01'):
 s=w4['costs'][c]; emit(f"W4 cost={c} med={s['med']} p10={s['p10']} p90={s['p90']} dd_med={s['dd']}")
emit(f"W4 seg={w4['segments']} yearly_slice={w4['yearly_slice']} weeks={w4['weeks']} weekly_t_vsEW={w4['weekly_t_vsEW']} weekly_t_vs0={w4['weekly_t_vs0']} rand={w4['rand_ctrl_med']} incr={w4['rand_incr']} boot_p10={w4['boot_p10']} lines={w4['lines_pass']}/5 {w4['lines']}")
emit(f"W4 yearly_continuous_median_ret {json.dumps(w4_yearly_cont['median_series'])}")
for mo in mo_lab: emit(f"W4_MONTH {mo} median_ret={w4_monthly['median_series'][mo]}")
emit(f"W4 worst10_months {json.dumps(w4_monthly['worst10'])}")
emit(f"W4 best5_months {json.dumps(w4_monthly['best5'])}")
emit(f"W4 consec_losing_months_median {json.dumps(w4_monthly['consec_losing_median_series'])} seed_dist={json.dumps(w4_monthly['consec_losing_seed_dist'])}")
emit(f"W4 consec_losing_weeks_median {json.dumps(w4_weekly['consec_losing_median_series'])} seed_dist={json.dumps(w4_weekly['consec_losing_seed_dist'])} n_weeks={w4_weekly['n_periods']}")
emit(f"W4 monthly_tail_median_series {json.dumps(w4_monthly['tail_median_series'])}")
emit(f"W4 monthly_tail_pooled {json.dumps(w4_monthly['tail_pooled_seed_period'])}")
emit(f"W4 weekly_tail_median_series {json.dumps(w4_weekly['tail_median_series'])}")
emit(f"W4 weekly_tail_pooled {json.dumps(w4_weekly['tail_pooled_seed_period'])}")
emit(f"W4 worst10_weeks {json.dumps(w4_weekly['worst10'])}")
emit(f"W4 dd_recovery {json.dumps(w4_dd)}")
for nm,st in (('odd',w4_odd),('even',w4_even)):
 emit(f"W4 split {nm} cand={st['cand']} ntr_med={st['ntr_med']:.0f} med05={st['costs']['0.005']['med']} p10={st['costs']['0.005']['p10']} seg={st['segments']} rand={st['rand_ctrl_med']} incr={st['rand_incr']} boot_p10={st['boot_p10']} lines={st['lines_pass']}/5 {st['lines']}")
emit(f"W4 formal_pass={w4_formal}")
formal=max(r1_formal,w4_formal)
emit(f"formal_pass_any={formal} (R1={r1_formal} W4={w4_formal})")
res=dict(meta=dict(task='2732 monthly/annual period returns + max consecutive losses (tail risk), R1+W4 frozen',
  formal_pass=formal,data=f'cache_full5_v2 {T}x{N} {days[0]}..{days[-1]} sha d302e4b9..1f1f605; bs_aligned_v2 sha 9da1f181..863acf',
  trials='2 frozen rules (R1,W4) x3 costs + odd/even split each; W4 seeds0-29; no threshold scan, no re-split; period slicing only'),
 r1=dict(funnel=funnel,signal_weeks=len(weeks),first=wk_dates[0],last=wk_dates[-1],
  costs=r1_costs,split=dict(odd=r1_odd,even=r1_even),period=r1_period,formal_pass=r1_formal),
 w4=dict(eval=w4,split=dict(odd=w4_odd,even=w4_even),monthly=w4_monthly,
  yearly_continuous=w4_yearly_cont,weekly=w4_weekly,dd_recovery=w4_dd,formal_pass=w4_formal),
 formal_pass=formal)
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
with open(f'{OUT}/output.txt','w') as f: f.write('\n'.join(lines)+'\n')
