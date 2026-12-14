#!/usr/bin/env python3
"""2729 Delisted-stock survivorship check: retain vs exclude, for R1 and W4 (paper only).
Delisted set D (primary): meta.csv status=0 / outDate non-empty (delisting marker),
cross-checked against panel last-finite-close date. EXCLUDE version removes D from the
universe for ALL periods (ex-post lookahead = the survivorship-biased construction);
RETAIN version is the original 3446 universe. Sensitivity: proxy-only D60 = has panel
data and last finite close >=60 trading days before panel end. Current ST names are
never used to delete history; ST filtering is point-in-time isST (bs_aligned_v2) only.
R1 frozen verbatim from 2721 (S9 pool Fri, t+1 limit-up, t+2 open buy, en+5 close sell,
weekly cohort equal weight). W4 frozen verbatim from 2722 (prior-day first limit-up,
no limit-up prior 2d, rp60<=0.5, px>=3, next open in [0.96,0.97] of prior close,
single slot 10k lots seeds 0-29, sell next close defer limit-down/suspension).
Costs 0.25/0.5/1%. Five lines: R1 as 2721/2649, W4 as 2722/1637. Gate on RETAIN
version: full 5/5 AND code-last-digit odd/even halves each 5/5, else observation,
formal pass 0. No re-split, no threshold scan. Trials: 2 frozen rules x 2 universes
(+D60 sensitivity at 0.5%) x 3 costs + random controls + bootstrap + split-half.
Data: cache_full5_v2 + bs_aligned_v2 SHA as 2721; meta.csv auxiliary for D, SHA asserted.
"""
import hashlib, json, os, collections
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
assert sha(f'{DATA}/meta.csv')=='92e4c9d3c00ed18036c269a3323981abccfe4de6efc2dc7a970283f75877e74f'
d=np.load(f'{DATA}/cache_full5_v2.npz'); O,C,H,L,V=(d[k].astype(float) for k in 'OCHLV')
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
di={x:i for i,x in enumerate(days)}
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms]); assert main.all()
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
jdx=np.arange(N)
lines=[]
def emit(s=''): lines.append(str(s)); print(s,flush=True)

# ---------- delisted set: marker vs last-row cross-check ----------
fin=np.isfinite(C); has=fin.any(0)
last=np.where(has,T-1-np.argmax(fin[::-1],axis=0),-1); gap=np.where(has,T-1-last,9999)
meta=pd.read_csv(f'{DATA}/meta.csv',dtype=str); meta['sym']=meta.code.str.replace('.','',regex=False)
mout=dict(zip(meta.sym,meta.outDate)); mst=dict(zip(meta.sym,meta.status))
D=np.array([(mst.get(s)=='0') or pd.notna(mout.get(s)) for s in syms])
D60=has&(gap>=60)
delist=dict(universe=N,meta_rows=int(len(meta)),syms_in_meta=int(sum(s in mst for s in syms)),
 D_marker=int(D.sum()),D_never_traded=int((D&~has).sum()),D_traded=int((D&has).sum()),
 D_gap_ge60=int((D&has&(gap>=60)).sum()),D_gap_1_59=int((D&has&(gap>=1)&(gap<60)).sum()),
 D_last_eq_end=int((D&(last==T-1)).sum()),
 proxy_gap_ge60=int(D60.sum()),proxy60_all_marker=bool(D[D60].all()),
 gap1_59_not_marker=[(syms[i],days[last[i]],int(gap[i])) for i in np.where(has&(gap>=1)&(gap<60)&~D)[0]],
 never_traded_total=int((~has).sum()),never_not_in_meta=int(sum(1 for i in np.where(~has)[0] if syms[i] not in mst)),
 traded_total=int(has.sum()),last_eq_end=int((last==T-1).sum()),
 D_by_outyear=dict(sorted(collections.Counter(str(mout[s])[:4] for s in np.array(syms)[D]).items())),
 D60_lastC_lt1=int(sum(C[last[i],i]<1 for i in np.where(D60)[0])),
 D60_lastC_ge3=int(sum(C[last[i],i]>=3 for i in np.where(D60)[0])),
 D_ever_ST=int(isST[:,D].any(0).sum()))
emit(f"PANEL {days[0]}..{days[-1]} T={T} N={N}")
emit(f"DELIST {json.dumps(delist,ensure_ascii=False)}")
ALLOW={'retain':np.ones(N,bool),'exclude':~D,'exclude60':~D60}

# ================= R1 (2721 verbatim, universe-masked) =================
fridays=[t for t,x in enumerate(days) if datetime.strptime(x,'%Y-%m-%d').weekday()==4
         and x>='2021-01-01' and t>=40 and t+2+5<T]
def r1_weeks(allow):
 weeks=[]; funnel=dict(fridays=len(fridays),pool=0,pool_tradable=0,sig=0,trades=0,
                        pool_D=0,trades_D=0,bench_n=0)
 for t in fridays:
  en=t+2; ex0=en+5
  lu40=(R[t-40:t]>=np.where(isST[t-40:t],0.048,0.095)).sum(0)
  ret20=Cf[t]/Cf[t-20]-1
  base=allow&np.isfinite(C[t])&(C[t]>=3)&(~isST[t])&(R[t]<0.095)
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
  funnel['pool_D']+=int((s9&D).sum()); funnel['trades_D']+=int((m&D).sum())
  funnel['bench_n']+=int(bm.sum())
  if m.sum():
   weeks.append(dict(friday=days[t],rule=[float(x) for x in ret[m]],
    codes=[syms[i][-6:] for i in np.where(m)[0]],
    isD=[bool(D[i]) for i in np.where(m)[0]],
    pool=ret[pm].astype(float),bench=float(np.mean(ret[bm]))))
 return weeks,funnel
def term(cohorts): return float(np.prod([1+c for c in cohorts])) if len(cohorts) else None
def tstat(a):
 a=np.asarray(a,float)
 return float(a.mean()/(a.std(ddof=1)/np.sqrt(len(a)))) if len(a)>1 and a.std(ddof=1)>0 else None
def r1_stats(sel,cost=0.005,seed=2721):
 wk=np.array([g-cost for _,g,_,_ in sel]); bn=np.array([x[2] for x in sel])
 tr=term(wk); bt=term(bn); seg={}
 for nm,cond in [('2021-23',lambda x:x<'2024-01-01'),('2024-26',lambda x:x>='2024-01-01')]:
  v=[w for (f,_,_,_),w in zip(sel,wk) if cond(f)]
  seg[nm]=dict(weeks=len(v),terminal=round(term(v),4) if v else None)
 yearly={}
 for y in sorted(set(f[:4] for f,_,_,_ in sel)):
  v=[w for (f,_,_,_),w in zip(sel,wk) if f[:4]==y]
  yearly[y]=dict(weeks=len(v),terminal=round(term(v),4))
 rng=np.random.default_rng(seed); boot=None
 if len(wk):
  idx=rng.integers(0,len(wk),size=(4000,len(wk))); bts=np.prod(1+wk[idx],axis=1)
  boot=dict(p10=round(float(np.percentile(bts,10)),4),median=round(float(np.percentile(bts,50)),4),
            p90=round(float(np.percentile(bts,90)),4))
 eq=np.cumprod(1+wk) if len(wk) else np.array([])
 dd=float((eq/np.maximum.accumulate(eq)-1).min()) if len(eq) else None
 exc=wk-bn
 lines5=dict(L1=bool(tr and bt and tr>bt),
  L2=bool(all(s['terminal'] and s['terminal']>1 for s in seg.values())),
  L3=bool(tstat(wk) is not None and tstat(wk)>=2),
  L4=bool(tr and bt and tr-bt>0.2),L5=bool(boot and boot['p10']>1))
 return dict(weeks=len(sel),trades=int(sum(x[3] for x in sel)),
  weekly_net_mean=round(float(np.mean(wk)),4),weekly_t=round(tstat(wk),4),
  excess_mean=round(float(np.mean(exc)),4),excess_t=round(tstat(exc),4),
  terminal=round(tr,4),terminal_raw=tr,bench_terminal=round(bt,4),bench_raw=bt,term_minus_bench=round(tr-bt,4),
  max_dd=round(dd,4),segments=seg,yearly=yearly,boot=boot,lines=lines5,
  lines_pass=int(sum(lines5.values())))
def r1_full(weeks): return [(w['friday'],float(np.mean(w['rule'])),w['bench'],len(w['rule'])) for w in weeks]
def r1_random(weeks,base_term):
 rng=np.random.default_rng(2721); REPS=1000; rt=np.empty(REPS)
 for r in range(REPS):
  rt[r]=term([float(np.mean(rng.choice(w['pool'],size=len(w['rule']),replace=False)))-0.005 for w in weeks])
 return dict(reps=REPS,seed=2721,term_p10=round(float(np.percentile(rt,10)),4),
  term_p50=round(float(np.percentile(rt,50)),4),term_p90=round(float(np.percentile(rt,90)),4),
  rule_percentile=round(float(np.mean(rt<base_term)*100),2),
  p_random_ge_rule=round(float((np.sum(rt>=base_term)+1)/(REPS+1)),4))
def r1_rolling(full):
 wk=np.array([g-0.005 for _,g,_,_ in full])
 roll=np.array([term(wk[i:i+52]) for i in range(len(wk)-51)])
 fwd=[x for x in full if x[0]>='2025-07-01']
 return dict(n_windows=int(len(roll)),term_p10=round(float(np.percentile(roll,10)),4),
  term_median=round(float(np.percentile(roll,50)),4),term_p90=round(float(np.percentile(roll,90)),4),
  share_gt1=round(float(np.mean(roll>1)),4),last52=round(float(roll[-1]),4),
  forward_2025_07=dict(weeks=len(fwd),terminal=round(term([g-0.005 for _,g,_,_ in fwd]),4),
   bench=round(term([bn for _,_,bn,_ in fwd]),4)))
R1={}
for ver in ('retain','exclude','exclude60'):
 weeks,funnel=r1_weeks(ALLOW[ver]); full=r1_full(weeks)
 costs={str(c):r1_stats(full,c,seed=2721+i) for i,c in enumerate((0.0025,0.005,0.01))}
 dtr=[r for w in weeks for r,dd in zip(w['rule'],w['isD']) if dd]
 R1[ver]=dict(funnel=funnel,signal_weeks=len(weeks),
  first=weeks[0]['friday'],last=weeks[-1]['friday'],costs=costs,
  D_trades_by_year=dict(sorted(collections.Counter(w['friday'][:4] for w in weeks for dd in w['isD'] if dd).items())),
  D_trades=dict(n=len(dtr),mean_gross=round(float(np.mean(dtr)),4) if dtr else None,
                median_gross=round(float(np.median(dtr)),4) if dtr else None),
  random_same_pool=r1_random(weeks,costs['0.005']['terminal']) if ver!='exclude60' else None,
  rolling=r1_rolling(full) if ver!='exclude60' else None)
 emit(f"R1 {ver} funnel={funnel} signal_weeks={len(weeks)} {weeks[0]['friday']}..{weeks[-1]['friday']} D_trades={R1[ver]['D_trades']}")
 for c,st in costs.items():
  emit(f"R1 {ver} cost={c} weeks={st['weeks']} trades={st['trades']} wk_mean={st['weekly_net_mean']} wk_t={st['weekly_t']} exc_t={st['excess_t']} term={st['terminal']} bench={st['bench_terminal']} maxDD={st['max_dd']} seg={st['segments']} boot={st['boot']} lines={st['lines_pass']}/5")
 emit(f"R1 {ver} yearly@0.5% {json.dumps(costs['0.005']['yearly'])} random={R1[ver]['random_same_pool']} rolling={R1[ver]['rolling']}")
# R1 split-half on retain (gate)
weeks_ret,_=r1_weeks(ALLOW['retain'])
def r1_split(parity,seed):
 sel=[]
 for w in weeks_ret:
  rs=[r for r,c in zip(w['rule'],w['codes']) if int(c[-1])%2==parity]
  if rs: sel.append((w['friday'],float(np.mean(rs)),w['bench'],len(rs)))
 return r1_stats(sel,0.005,seed=seed)
r1_odd=r1_split(1,2722); r1_even=r1_split(0,2723)
r1_formal=1 if (R1['retain']['costs']['0.005']['lines_pass']==5 and r1_odd['lines_pass']==5 and r1_even['lines_pass']==5) else 0
for nm,st in (('odd',r1_odd),('even',r1_even)):
 emit(f"R1 retain split {nm} weeks={st['weeks']} trades={st['trades']} wk_t={st['weekly_t']} term={st['terminal']} bench={st['bench_terminal']} seg={st['segments']} boot={st['boot']} lines={st['lines_pass']}/5")
emit(f"R1 formal_pass={r1_formal}")

# ================= W4 (2722 verbatim, universe-masked) =================
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
bad=np.abs(R)>0.25; Rc=np.where(bad,0.,R); valid=np.isfinite(C)&~bad
Hx=pd.DataFrame(H).rolling(60,min_periods=1).max().values
Lx=pd.DataFrame(L).rolling(60,min_periods=1).min().values
RP60=(Cf-Lx)/np.maximum(Hx-Lx,1e-12)
a,bnd=di['2021-01-04'],di['2026-11-30']
def ew_terminal(allow):
 m_=main&allow&traded&~bad&(np.arange(T)[:,None]>0)
 mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
 eq=np.cumprod(1+mret[a:bnd+1]); return float(eq[-1]),eq
def w4_events(allow,half=None):
 LU=valid&(R>=0.095); by={}
 hm=np.ones(N,bool) if half is None else np.array([int(s[-1])%2==half for s in syms])
 for en in range(max(a,2),bnd):
  ok=LU[en-1]&main&allow&hm&valid[en-1]&~isST[en-1]&(Cf[en-1]>=3.0)&np.isfinite(RP60[en-1])&(RP60[en-1]<=0.5)
  ok&=~LU[en-2]  # 2722 frozen code nolu=1: only en-2 checked (verbatim, reproduces 247 cand / 3.7996)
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
 rng=np.random.default_rng(seed); cap=1.0; eq=np.ones(bb-aa+1); cur=None; free=-1; facs=[]; entries=[]; picked=[]
 for t in range(aa,bb+1):
  if cur and t>=cur[2]:
   i,en,x,px,f=cur; r=Cf[x,i]/px-1; cap*=(1+f*(r-cost)); facs.append(1+f*(r-cost)); free=x; cur=None
  if cur is None and t>free and t in by and t<bb:
   lst=by[t]; i,x=lst[int(rng.choice(len(lst)))]; px=O[t,i]
   sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
   cur=(i,t,min(x,bb),px,f); entries.append(t); picked.append(i)
  eq[t-aa]=cap*(1+cur[4]*(Cf[t,cur[0]]/cur[3]-1)) if cur else cap
 if cur:
  i,en,x,px,f=cur; r=Cf[bb,i]/px-1; facs.append(1+f*(r-cost)); eq[-1]=cap*(1+f*(r-cost))
 return eq,facs,entries,picked
def w4_stats(by,cost=0.005,seeds=range(30)):
 terms=[];eqs=[];ntr=[];allfac=[];pickD=[]
 for s in seeds:
  eq,facs,_,picked=w4_run(by,cost,s); terms.append(eq[-1]); eqs.append(eq)
  ntr.append(len(facs)); allfac.append(facs); pickD.append(int(D[picked].sum()) if picked else 0)
 terms=np.array(terms)
 dd=np.median([(eq/np.maximum.accumulate(eq)-1).min() for eq in eqs])
 return dict(med=float(np.median(terms)),p10=float(np.percentile(terms,10)),
  p90=float(np.percentile(terms,90)),dd=float(dd),ntr=float(np.median(ntr)),
  terms=terms,eqs=eqs,facs=allfac,picked_D_median=float(np.median(pickD)))
def w4_slices(by):
 out={}
 for name,(s,e) in dict(seg21_23=('2021-01-04','2023-12-29'),seg24_26=('2024-01-02','2026-11-30')).items():
  aa,bb=di[s],di[e]; out[name]=float(np.median([w4_run(by,0.005,sd,aa,bb)[0][-1] for sd in range(30)]))
 yrs={}
 for y in range(2021,2027):
  ds=[i for i,x in enumerate(days) if x.startswith(str(y)) and a<=i<=bnd]
  yrs[str(y)]=float(np.median([w4_run(by,0.005,sd,ds[0],ds[-1])[0][-1] for sd in range(30)]))
 return out,yrs
def w4_weekly_t(eqs,ew_eq):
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
def w4_random(entries,allow,half=None):
 rng=np.random.default_rng(1000); terms=[]
 hm=np.ones(N,bool) if half is None else np.array([int(s[-1])%2==half for s in syms])
 for s in range(30):
  cap=1.0
  for en in entries:
   pool=np.where(main&allow&hm&valid[en-1]&~isST[en-1]&(Cf[en-1]>=3)&np.isfinite(O[en])&(O[en]>0))[0]
   if len(pool)==0: continue
   i=int(rng.choice(pool)); px=O[en,i]; x=en+1
   while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
   if x>=T: continue
   sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
   cap*=(1+f*(Cf[min(x,bnd),i]/px-1-0.005))
  terms.append(cap)
 return float(np.median(terms))
def w4_boot(facs_list):
 rng=np.random.default_rng(20261211); out=[]
 for facs in facs_list:
  f=np.array(facs)
  if len(f)==0: continue
  idx=rng.integers(0,len(f),size=(500,len(f))); out.append(np.prod(f[idx],axis=1))
 allv=np.concatenate(out); return float(np.percentile(allv,10)),float(np.median(allv))
def w4_pack(by,allow,half=None,full=True):
 cand=sum(len(v) for v in by.values()); candD=sum(int(D[i]) for v in by.values() for i,_ in v)
 st={c:w4_stats(by,c) for c in (0.0025,0.005,0.01)}
 ew,ew_eq=ew_terminal(allow if half is None else allow&np.array([int(s[-1])%2==half for s in syms]))
 seg,yrs=w4_slices(by); nw,tv,t0=w4_weekly_t(st[0.005]['eqs'],ew_eq)
 _,_,entries,_=w4_run(by,0.005,0); rc=w4_random(entries,allow,half)
 bp,bm=w4_boot(st[0.005]['facs'])
 L=[st[0.005]['med']>1.44, seg['seg21_23']>1 and seg['seg24_26']>1, st[0.005]['p10']>1,
    st[0.005]['med']-rc>0.2, bp>1]
 return dict(candidates=int(cand),candidates_D=int(candD),entry_days=len(by),
  ntr_median=st[0.005]['ntr'],picked_D_median=st[0.005]['picked_D_median'],
  med={str(c):round(st[c]['med'],4) for c in st},med_raw={str(c):st[c]['med'] for c in st},
  p10=round(st[0.005]['p10'],4),p90=round(st[0.005]['p90'],4),dd=round(st[0.005]['dd'],4),
  seg={k:round(v,4) for k,v in seg.items()},yearly={k:round(v,4) for k,v in yrs.items()},
  weeks=nw,weekly_t_vsEW=round(tv,3),weekly_t_vs0=round(t0,3),EW=round(ew,4),
  rand_ctrl=round(rc,4),rand_incr=round(st[0.005]['med']-rc,4),
  boot_p10=round(bp,4),boot_med=round(bm,4),lines=[bool(x) for x in L],lines_pass=int(sum(L)),
  terms05=[round(float(x),4) for x in st[0.005]['terms']])
W4={}
for ver in ('retain','exclude','exclude60'):
 by=w4_events(ALLOW[ver]); W4[ver]=w4_pack(by,ALLOW[ver])
 emit(f"W4 {ver} cand={W4[ver]['candidates']} cand_D={W4[ver]['candidates_D']} entry_days={W4[ver]['entry_days']} ntr_med={W4[ver]['ntr_median']:.0f} picked_D_med={W4[ver]['picked_D_median']:.0f} med025={W4[ver]['med']['0.0025']} med05={W4[ver]['med']['0.005']} med10={W4[ver]['med']['0.01']} p10={W4[ver]['p10']} p90={W4[ver]['p90']} dd={W4[ver]['dd']} seg={W4[ver]['seg']} EW={W4[ver]['EW']} rand={W4[ver]['rand_ctrl']} incr={W4[ver]['rand_incr']} boot_p10={W4[ver]['boot_p10']} lines={W4[ver]['lines_pass']}/5 {W4[ver]['lines']}")
 emit(f"W4 {ver} yearly {json.dumps(W4[ver]['yearly'])} weeks={W4[ver]['weeks']} weekly_t_vsEW={W4[ver]['weekly_t_vsEW']} weekly_t_vs0={W4[ver]['weekly_t_vs0']}")
by_ret=w4_events(ALLOW['retain']); dcand=[]
for en,lst in sorted(by_ret.items()):
 for i,x in lst:
  if D[i]: dcand.append(dict(entry=days[en],code=syms[i],outDate=str(mout.get(syms[i])),
   sole_candidate=len(lst)==1,n_candidates_that_day=len(lst),exit=days[min(x,bnd)],
   gross_ret=round(float(Cf[min(x,bnd),i]/O[en,i]-1),4)))
emit(f"W4 D_candidates {json.dumps(dcand,ensure_ascii=False)}")
# paired-seed terminal diff (same seeds 0-29, pick mapping changes with candidate list)
pdiff=np.array(W4['exclude']['terms05'])-np.array(W4['retain']['terms05'])
emit(f"W4 paired_seed_diff exclude-retain median={np.median(pdiff):.4f} p10={np.percentile(pdiff,10):.4f} p90={np.percentile(pdiff,90):.4f} share_pos={np.mean(pdiff>0):.3f}")
# W4 split-half on retain (gate; EW/random restricted to half as 2722)
w4_half={}
for half,label in ((1,'odd'),(0,'even')):
 by=w4_events(ALLOW['retain'],half=half); pk=w4_pack(by,ALLOW['retain'],half=half)
 w4_half[label]=pk
 emit(f"W4 retain split {label} cand={pk['candidates']} ntr_med={pk['ntr_median']:.0f} med025={pk['med']['0.0025']} med05={pk['med']['0.005']} med10={pk['med']['0.01']} p10={pk['p10']} dd={pk['dd']} seg={pk['seg']} rand={pk['rand_ctrl']} incr={pk['rand_incr']} boot_p10={pk['boot_p10']} lines={pk['lines_pass']}/5 {pk['lines']}")
w4_formal=1 if (W4['retain']['lines_pass']==5 and w4_half['odd']['lines_pass']==5 and w4_half['even']['lines_pass']==5) else 0
emit(f"W4 formal_pass={w4_formal}")

# ---------- headline diffs ----------
def diffs():
 out={}
 for nm,ret,exc in [('R1',R1['retain']['costs']['0.005'],R1['exclude']['costs']['0.005'])]:
  out[nm]=dict(term_retain=ret['terminal'],term_exclude=exc['terminal'],
   diff_pp=round((exc['terminal_raw']-ret['terminal_raw'])*100,4),
   ratio=round(exc['terminal_raw']/ret['terminal_raw'],4),
   trades_retain=ret['trades'],trades_exclude=exc['trades'],
   trades_diff=exc['trades']-ret['trades'],
   bench_retain=ret['bench_terminal'],bench_exclude=exc['bench_terminal'],
   bench_diff_pp=round((exc['bench_raw']-ret['bench_raw'])*100,2),
   yearly_diff_pp={y:round((exc['yearly'][y]['terminal']-ret['yearly'][y]['terminal'])*100,2) for y in ret['yearly']})
 r,e=W4['retain'],W4['exclude']
 out['W4']=dict(term_retain=r['med']['0.005'],term_exclude=e['med']['0.005'],
  diff_pp=round((e['med_raw']['0.005']-r['med_raw']['0.005'])*100,2),
  ratio=round(e['med_raw']['0.005']/r['med_raw']['0.005'],4),
  cand_retain=r['candidates'],cand_exclude=e['candidates'],cand_diff=e['candidates']-r['candidates'],
  ntr_med_retain=r['ntr_median'],ntr_med_exclude=e['ntr_median'],
  EW_retain=r['EW'],EW_exclude=e['EW'],EW_diff_pp=round((e['EW']-r['EW'])*100,2),
  yearly_diff_pp={y:round((e['yearly'][y]-r['yearly'][y])*100,2) for y in r['yearly']},
  paired_seed_diff_median=round(float(np.median(pdiff)),4))
 return out
DIFF=diffs(); emit(f"DIFF {json.dumps(DIFF,ensure_ascii=False)}")
emit(f"SENSITIVITY exclude60 R1 term05={R1['exclude60']['costs']['0.005']['terminal']} trades={R1['exclude60']['costs']['0.005']['trades']} | W4 med05={W4['exclude60']['med']['0.005']} cand={W4['exclude60']['candidates']}")
formal=max(r1_formal,w4_formal); emit(f"formal_pass_overall={formal} (R1={r1_formal} W4={w4_formal})")
res=dict(meta=dict(task='2729 delisted survivorship retain-vs-exclude R1+W4',formal_pass=formal,
 data=f'cache_full5_v2 {T}x{N} {days[0]}..{days[-1]} sha d302e4b9..1f1f605; bs_aligned_v2 sha 9da1f181..863acf; meta.csv sha 92e4c9d3..75877e74 (auxiliary delisting marker only)',
 trials='2 frozen rules x 2 universes (+D60 sensitivity) x 3 costs + random controls + bootstrap + odd/even split on retain; no threshold scan, no re-split'),
 delist=delist,W4_D_candidates=dcand,R1=R1,R1_split=dict(odd=r1_odd,even=r1_even),W4=W4,W4_split=w4_half,diff=DIFF,
 formal=dict(R1=r1_formal,W4=w4_formal,overall=formal))
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
with open(f'{OUT}/output.txt','w') as f: f.write('\n'.join(lines)+'\n')
emit('DONE')
