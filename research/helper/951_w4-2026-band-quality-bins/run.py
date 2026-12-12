#!/usr/bin/env python3
"""951 W4 2026落带质塌细分: 冻结中心格(trials=1), 85信号按开盘比/rp60分档对照2021-25, 只描述不立过滤.
分档口径写死: 开盘比低半带[0.96,0.965) / 高半带[0.965,0.97]; rp60低位<=0.25 / 中位(0.25,0.5].
复用44号W4口径: t-1涨停且t-2未涨停, rp60<=0.5, 开盘比[0.96,0.97]买, 次日收盘卖(缺失/跌停顺延).
数据: ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz (本地, 不联网)."""
import hashlib, json, collections, datetime
import numpy as np
WORK='/home/hatch/workspace/18w-work'; DATA=WORK+'/data'; CAP=10000.0
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
print('SHA cache',sha(f'{DATA}/cache_full5_v2.npz'))
print('SHA bs',sha(f'{WORK}/bs_aligned_v2.npz'))
d=np.load(f'{DATA}/cache_full5_v2.npz'); O,C,H,L,V=(d[k].astype(float) for k in 'OCHLV')
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
b=np.load(f'{WORK}/bs_aligned_v2.npz'); ISST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms]); assert main.all()
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
valid=np.isfinite(C)&~(np.abs(R)>0.25); LU=valid&(R>=0.095)
yrs=np.array([int(x[:4]) for x in days]); didx={x:i for i,x in enumerate(days)}
s,e=didx['2021-01-04'],didx['2026-11-30']
import pandas as pd  # rolling等价44号逐日nanmax/nanmin窗[t-59,t], 仅加速
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().to_numpy(); L60=pd.DataFrame(L).rolling(60,min_periods=1).min().to_numpy()
H60[:60]=np.nan; L60[:60]=np.nan
rp60=(Cf-L60)/(H60-L60)
def exit_next(en,i):
 x=en+1
 while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
 return x if x<T and np.isfinite(C[x,i]) else None
def lotf(p):
 if not np.isfinite(p) or p<=0: return 0.0
 sh=int(CAP//(p*100))*100; return sh*p/CAP if sh>0 else 0.0

# 逐年漏斗+事件
sig={}; allpool={}
years=list(range(2021,2027))
fun={y:collections.Counter() for y in years}; cand_days={y:set() for y in years}
events=[]  # dict yr,en,i,op,r,rp
for t in range(s+1,e):
 y=int(yrs[t])
 cand=np.where(LU[t-1]&~LU[t-2]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)&np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5))[0]
 if len(cand)==0: continue
 fun[y]['cand']+=len(cand); cand_days[y].add(t)
 op=O[t,cand]/Cf[t-1,cand]
 for j,i in enumerate(cand):
  r=op[j]
  if not np.isfinite(r): fun[y]['open_missing']+=1
  elif r<0.905: fun[y]['lt0905']+=1
  elif r<0.96: fun[y]['0905_096']+=1
  elif r<=0.97: fun[y]['band']+=1
  elif r<1.095: fun[y]['097_1095']+=1
  else: fun[y]['sealed']+=1
 keep=cand[(op>=0.96)&(op<=0.97)]
 if len(keep): sig[t]=[int(i) for i in keep]
 for i in keep:
  x=exit_next(t,int(i))
  if x is not None and x>t:
   events.append(dict(yr=y,en=t,i=int(i),op=float(O[t,i]/Cf[t-1,i]),r=float(C[x,i]/O[t,i]-1),rp=float(rp60[t-1,i]),f=lotf(O[t,i])))
 U=np.where(main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3))[0]; allpool[t]=[int(i) for i in U]
print(f"universe T={T} N={N} {days[s]}..{days[e]} signals={sum(len(v) for v in sig.values())} sigdays={len(sig)} events={len(events)}")
# 交易日数/年(窗口内)
tdays={y:int(np.sum((yrs[s:e]>=y)&(yrs[s:e]<=y))) for y in years}
print('tdays',tdays)
def stats(ev,cost=0.005):
 if not ev: return None
 r=np.array([x['r'] for x in ev]); net=r-cost
 return dict(n=len(ev),mean=round(float(r.mean()),4),median=round(float(np.median(r)),4),
  win=round(float((r>0).mean()),3),net_mean=round(float(net.mean()),4),
  t=round(float(r.mean()/(r.std(ddof=1)/np.sqrt(len(r)))),2) if len(r)>1 else None,
  op_mean=round(float(np.mean([x['op'] for x in ev])),4),
  op_low_share=round(float(np.mean([x['op']<0.965 for x in ev])),3),
  rp_med=round(float(np.median([x['rp'] for x in ev])),3),
  logsum=round(float(np.sum(np.log1p(np.array([x['f'] for x in ev])*(r-cost)))),4))
print('\nYEARLY funnel+event (cost0.5% net):')
rows={}
for y in years:
 ev=[x for x in events if x['yr']==y]; st=stats(ev); rows[y]=st
 f=fun[y]
 print(y, f"tdays={tdays[y]} cand={f['cand']} cand/day={f['cand']/tdays[y]:.2f} band={f['band']} hit%={100*f['band']/max(f['cand'],1):.2f} sig/yr_ann={f['band']/tdays[y]*242:.1f}",
       'buckets%', {k:round(100*f[k]/max(f['cand'],1),1) for k in ['lt0905','0905_096','band','097_1095','sealed','open_missing']}, st)
for label,ev in [('2021-25',[x for x in events if x['yr']<=2025]),('2021-23',[x for x in events if x['yr']<=2023]),('2024-25',[x for x in events if 2024<=x['yr']<=2025]),('2026',[x for x in events if x['yr']==2026]),('ALL',events)]:
 print(label,stats(ev))
# 量/质分解: 年化log贡献 = (信号/年化) x 单笔平均log; 对比2026 vs 2021-25年均
def ann_log(ev,td):
 if not ev: return 0,0,0
 r=np.array([x['r'] for x in ev]); lg=np.log1p(np.array([x['f'] for x in ev])*(r-0.005))
 return len(ev)/td*242, float(lg.mean()), len(ev)/td*242*float(lg.mean())
td2125=sum(tdays[y] for y in range(2021,2026))
n0,m0,a0=ann_log([x for x in events if x['yr']<=2025],td2125)
n1,m1,a1=ann_log([x for x in events if x['yr']==2026],tdays[2026])
print(f"\nDECOMP ann: 2021-25 n/yr={n0:.2f} meanlog={m0:.4f} annlog={a0:.4f} | 2026 n/yr={n1:.2f} meanlog={m1:.4f} annlog={a1:.4f}")
print(f"DECOMP delta annlog={a1-a0:.4f} = quantity (n1-n0)*m0={(n1-n0)*m0:.4f} + quality n1*(m1-m0)={n1*(m1-m0):.4f}  (event层全信号, 非组合资金占用)")
# 候选量 vs 落点率分解信号量
c0=sum(fun[y]['cand'] for y in range(2021,2026))/td2125*242; h0=sum(fun[y]['band'] for y in range(2021,2026))/sum(fun[y]['cand'] for y in range(2021,2026))
c1=fun[2026]['cand']/tdays[2026]*242; h1=fun[2026]['band']/max(fun[2026]['cand'],1)
print(f"SIGNAL-QTY cand/yr 21-25={c0:.1f} 2026={c1:.1f}; hitrate 21-25={h0:.4f} 2026={h1:.4f}; implied sig/yr {c0*h0:.1f} vs {c1*h1:.1f}")

# 组合层(44两遍式) 成本三档 + 逐年中位种子贡献 + 回撤
def run_single(cost,seeds=range(30)):
 runs=[]
 for sd in seeds:
  rng=np.random.default_rng(sd); tl=[]; free=s
  for en in sorted(sig):
   if en<free or en>=e: continue
   idx=[i for i in sig[en] if np.isfinite(O[en,i])]
   if not idx: continue
   i=int(rng.choice(idx)); x=exit_next(en,i)
   if x is None or x<=en: continue
   tl.append((en,x,i)); free=x+1
  taken=[]; free2=s
  for en,x,i in tl:
   if en<free2: continue
   f=lotf(O[en,i])
   if f<=0: continue
   taken.append(dict(en=en,ex=x,yr=int(yrs[en]),r=float(C[x,i]/O[en,i]-1),f=f)); free2=x+1
  eq=1.0; curve=[1.0]
  for tr in taken: eq*=1+tr['f']*(tr['r']-cost); curve.append(eq)
  runs.append(dict(term=eq,trades=taken,curve=curve))
 return runs
def summ(runs,cost):
 terms=np.array([r['term'] for r in runs]); med=runs[int(np.argsort(terms)[15])]
 curve=np.array(med['curve']); dd=float(np.min(curve/np.maximum.accumulate(curve)-1))
 seg={}
 for nm,fn in [('21-23',lambda y:y<=2023),('24-26',lambda y:y>=2024)]:
  seg[nm]=round(float(np.median([np.prod([1+t['f']*(t['r']-cost) for t in r['trades'] if fn(t['yr'])]) if any(fn(t['yr']) for t in r['trades']) else np.nan for r in runs])),4)
 yr={}
 for y in years:
  vals=[np.prod([1+t['f']*(t['r']-cost) for t in r['trades'] if t['yr']==y]) if any(t['yr']==y for t in r['trades']) else 1.0 for r in runs]
  ntr=[sum(1 for t in r['trades'] if t['yr']==y) for r in runs]
  yr[y]=dict(med_factor=round(float(np.median(vals)),4),med_trades=float(np.median(ntr)))
 return dict(cost=cost,med=round(float(np.median(terms)),4),p10=round(float(np.percentile(terms,10)),4),p90=round(float(np.percentile(terms,90)),4),
  med_trades=int(np.median([len(r['trades']) for r in runs])),maxdd_medseed=round(dd,4),seg=seg,yearly=yr)
for c in (0.005,0.007,0.01):
 print('PORT',json.dumps(summ(run_single(c),c),ensure_ascii=False))
# 随机对照(同信号日全池随机, 44口径) 0.5%
def rc(cost=0.005):
 terms=[]
 for sd in range(30):
  rng=np.random.default_rng(1000+sd); tl=[]; free=s
  for en in sorted(sig):
   if en<free or en>=e: continue
   idx=[i for i in allpool.get(en,[]) if np.isfinite(O[en,i])]
   if not idx: continue
   i=int(rng.choice(idx)); x=exit_next(en,i)
   if x is None or x<=en: continue
   tl.append((en,x,i)); free=x+1
  eq=1.0; free2=s
  for en,x,i in tl:
   if en<free2: continue
   f=lotf(O[en,i])
   if f<=0: continue
   eq*=1+f*(float(C[x,i]/O[en,i]-1)-cost); free2=x+1
  terms.append(eq)
 return round(float(np.median(terms)),4),round(float(np.percentile(terms,10)),4)
print('RANDOM_CONTROL 0.5% med,p10=',rc())
# 周t: 事件按ISO周聚合净收益均值
wk=collections.defaultdict(list)
for x in events:
 dt=datetime.date.fromisoformat(days[x['en']]); wk[dt.isocalendar()[:2]].append(x['r']-0.005)
wm=np.array([np.mean(v) for v in wk.values()])
print(f"WEEKLY weeks={len(wm)} mean_net={wm.mean():.4f} t={wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm))):.2f}")
# ---- 951 分档细分(描述性, 非新规则/非过滤) ----
print('\nBIN951 op bins [0.96,0.965) vs [0.965,0.97]; rp60 bins <=0.25 vs (0.25,0.5]')
periods=[('2021-25',[x for x in events if x['yr']<=2025]),('2026',[x for x in events if x['yr']==2026])]
def binstats(ev,total):
 st=stats(ev)
 if st: st['share']=round(len(ev)/total,3) if total else None
 return st
dims=[('OP',[('op_low_0.960-0.965',lambda x:x['op']<0.965),('op_high_0.965-0.970',lambda x:x['op']>=0.965)]),
      ('RP60',[('rp_le_0.25',lambda x:x['rp']<=0.25),('rp_0.25-0.50',lambda x:x['rp']>0.25)])]
for dname,bins in dims:
 for pname,pev in periods:
  for bname,fn in bins:
   print('BIN',dname,pname,bname,binstats([x for x in pev if fn(x)],len(pev)))
 # shift-share: overall mean change = within-bin (2026权重 x 档内均值差) + composition (权重差 x 2021-25档均值)
 base=dict(periods)['2021-25']; cur=dict(periods)['2026']
 within=comp=0.0
 for bname,fn in bins:
  b=[x for x in base if fn(x)]; c=[x for x in cur if fn(x)]
  wb,wc=len(b)/len(base),len(c)/len(cur)
  mb=float(np.mean([x['r'] for x in b])); mc=float(np.mean([x['r'] for x in c]))
  within+=wc*(mc-mb); comp+=(wc-wb)*mb
  print('BIN_DELTA',dname,bname,f"n {len(b)}->{len(c)} share {wb:.3f}->{wc:.3f} mean {mb:.4f}->{mc:.4f} delta {mc-mb:.4f}")
 print('SHIFT_SHARE',dname,f"overall_delta={float(np.mean([x['r'] for x in cur])-np.mean([x['r'] for x in base])):.4f} within={within:.4f} composition={comp:.4f}")
print('\nBIN951 2x2 op x rp60 (descriptive cells)')
for pname,pev in periods:
 for oname,ofn in dims[0][1]:
  for rname,rfn in dims[1][1]:
   print('CELL',pname,oname,rname,binstats([x for x in pev if ofn(x) and rfn(x)],len(pev)))
print('trials=1 frozen, no tuning; bins descriptive only, no filter proposed')
