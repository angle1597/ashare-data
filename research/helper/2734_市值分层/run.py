#!/usr/bin/env python3
"""2734 市值分层: R1(2721/2659冻结) + W4(2722冻结) 按信号时点流通市值三分位
小/中/大三组, 看是否仅小盘驱动. 纸面only, 不下单.
市值源复用2659真点时源: fin_bs.csv.gz liqaShare(流通股本,pubDate公告日).
信号日s市值 = C[s-1] * 最新已公告(pubDate<s)liqaShare; 价格与股本均信号日前已知.
三分位切点: 每信号日在该规则当日合格宇宙(市值有效)上取1/3,2/3分位(PIT,无全样本阈值).
 R1合格宇宙=2659 BASE(周五价>=3,非ST,周五未涨停); W4合格宇宙=主板&valid&非ST&Cf>=3(信号日en-1).
R1: 周五S9池(lu40>=6,ret20>=0), t+1涨停, t+2开盘买, en+5收盘卖(顺延), 周等权复利,
 对照=同周同档BASE等权同窗毛收益; 五线同2659映射.
W4: 前日首板涨停>=9.5%,前2日未涨停,rp60<=0.5,价>=3, 次日开盘落前收[0.96,0.97]买,
 单槽1万整手同日多信号种子随机抽1(种子0-29), 再下一日收盘卖(顺延);
 分层=候选限制在该档内再单槽模拟; 对照=主板等权 + 同入场日同档随机(种子1000-1029);
 五线同2722映射(L1中位>1.44,L2两段>1,L3 p10>1,L4随机增量>0.2,L5重抽p10>1).
另报剔小盘(中+大合并)诊断. 每档奇偶分半每半五线; 全样本5/5且两半都5/5才formal=1.
试验数: 2冻结规则 x (合并+3档+剔小盘) x 3成本 + 每档奇偶分半 + bootstrap; 不扫阈值/不换分半.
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
# PIT liqaShare panel (同2659): panel[t]仅含pubDate<days[t]
fin=pd.read_csv(f'{DATA}/fin_bs.csv.gz',usecols=['code','pubDate','statDate','liqaShare'])
fin=fin[fin.liqaShare>0].copy(); fin['sym']=fin.code.str.replace('.','',regex=False)
fin=fin.sort_values(['pubDate','statDate']); sym_idx={s:i for i,s in enumerate(syms)}
liqa=np.full((T,N),np.nan); pub_ord=np.full((T,N),np.nan)
day_ord=np.array([datetime.strptime(x,'%Y-%m-%d').toordinal() for x in days]); n_fin=0
for code,pub,liq in zip(fin.sym,fin.pubDate,fin.liqaShare):
 i=sym_idx.get(code)
 if i is None: continue
 po=datetime.strptime(str(pub)[:10],'%Y-%m-%d').toordinal()
 t=int(np.searchsorted(day_ord,po,side='right'))
 if t>=T: continue
 liqa[t,i]=liq; pub_ord[t,i]=po; n_fin+=1
for t in range(1,T):
 m=~np.isfinite(liqa[t]); liqa[t,m]=liqa[t-1,m]; pub_ord[t,m]=pub_ord[t-1,m]
CAP=np.full((T,N),np.nan); CAP[1:]=C[:-1]*liqa[1:]  # 信号日s: C[s-1]*liqa[s]
print(f"PANEL {days[0]}..{days[-1]} T={T} N={N} fin_rows_used={n_fin} cap_valid_share={np.isfinite(CAP).mean():.4f}")
def tertile(elig,cap):
 tert=np.full(N,-1,dtype=int); cuts=None
 ok=elig&np.isfinite(cap)&(cap>0)
 if ok.sum()>=30:
  q1,q2=np.quantile(cap[ok],[1/3,2/3]); cuts=(float(q1),float(q2))
  tert[ok&(cap<=q1)]=0; tert[ok&(cap>q1)&(cap<=q2)]=1; tert[ok&(cap>q2)]=2
 return tert,cuts,int(ok.sum())
def tstat(a):
 a=np.asarray(a,float)
 return float(a.mean()/(a.std(ddof=1)/np.sqrt(len(a)))) if len(a)>1 and a.std(ddof=1)>0 else None
NAMES={0:'small',1:'mid',2:'large'}
res=dict(meta=dict(task='2734 市值分层 R1+W4 float-cap tertiles',formal_pass=0,
 cap_def='C[s-1]*liqaShare latest pubDate<s (fin_bs.csv.gz, 复用2659); tertile cuts PIT per signal day on rule-eligible universe',
 trials='2 frozen rules x (pooled+3 tertiles+no_small) x 3 costs + odd/even split per tertile + bootstrap; no scan, no re-split'))

# ================= R1 (同2659逐字口径) =================
fridays=[t for t,x in enumerate(days) if datetime.strptime(x,'%Y-%m-%d').weekday()==4
         and x>='2021-01-01' and t>=40 and t+2+5<T]
jdx=np.arange(N)
def defer_close(ex):
 ex=ex.copy()
 for _ in range(60):
  badm=(~np.isfinite(C[ex,jdx]))|(R[ex,jdx]<=-0.095)
  if not badm.any(): break
  ex=np.where(badm,np.minimum(ex+1,T-1),ex)
 return ex,(np.isfinite(C[ex,jdx])&(R[ex,jdx]>-0.095))
weeks=[]; funnel=dict(base=0,base_cap_valid=0,s9_pool=0,s9_sig=0,trades=0,trades_classified=0,stale400=0)
cut_s=[];cut_l=[]
for t in fridays:
 en=t+2; ex0=en+5
 lu40=(R[t-40:t]>=np.where(isST[t-40:t],0.048,0.095)).sum(0)
 ret20=Cf[t]/Cf[t-20]-1
 base=np.isfinite(C[t])&(C[t]>=3)&(~isST[t])&(R[t]<0.095)
 tert,cuts,ncap=tertile(base,CAP[t])
 if cuts: cut_s.append(cuts[0]/1e8); cut_l.append(cuts[1]/1e8)
 s9=base&(lu40>=6)&np.isfinite(ret20)&(ret20>=0)
 t1lu=np.isfinite(C[t+1])&(R[t+1]>=np.where(isST[t+1],0.048,0.095))
 rel=O[en]/C[t+1]-1
 entry_ok=np.isfinite(O[en])&(rel>-0.095)&(rel<0.095)
 ex,okc=defer_close(np.full(N,ex0,dtype=np.int32)); ok=entry_ok&okc&(ex>en)
 trades=[]
 for i in np.where(s9&t1lu&ok)[0]:
  ep=O[en,i]; sh=int(10000//(ep*100))*100
  if sh<=0: continue
  age=int(day_ord[t]-pub_ord[t,i]) if np.isfinite(pub_ord[t,i]) else None
  trades.append(dict(code=syms[i][-6:],r=float(C[ex[i],i]/ep-1),tert=int(tert[i]),
    cap_yi=float(CAP[t,i]/1e8) if np.isfinite(CAP[t,i]) else None,pub_age=age))
 bench={}
 for k in range(3):
  bm=base&ok&np.isfinite(C[ex0])&(tert==k)
  bench[k]=dict(r=float(np.mean(C[ex0,bm]/O[en,bm]-1)) if bm.sum() else None,n=int(bm.sum()))
 funnel['base']+=int(base.sum()); funnel['base_cap_valid']+=ncap
 funnel['s9_pool']+=int(s9.sum()); funnel['s9_sig']+=int((s9&t1lu).sum())
 funnel['trades']+=len(trades); funnel['trades_classified']+=sum(x['tert']>=0 for x in trades)
 funnel['stale400']+=sum(x['tert']>=0 and x['pub_age'] is not None and x['pub_age']>400 for x in trades)
 weeks.append(dict(friday=days[t],trades=trades,bench=bench))
print(f"R1 funnel {json.dumps(funnel)} fridays={len(fridays)} {days[fridays[0]]}..{days[fridays[-1]]} cut_median_yi small_max={np.median(cut_s):.2f} large_min={np.median(cut_l):.2f}")
def r1_stats(sel,cost=0.005,seed=2734):
 wk=[float(np.mean(rs))-cost for _,rs,_ in sel]
 bn=[bb for _,_,bb in sel if bb is not None]
 exc=[w-bb for w,(_,_,bb) in zip(wk,sel) if bb is not None]
 term=float(np.prod([1+w for w in wk])) if wk else None
 bterm=float(np.prod([1+x for x in bn])) if bn else None
 seg={}
 for nm,cond in [('2021-23',lambda x:x<'2024-01-01'),('2024-26',lambda x:x>='2024-01-01')]:
  v=[w for (f,_,_),w in zip(sel,wk) if cond(f)]; bv=[bb for (f,_,bb) in sel if cond(f) and bb is not None]
  seg[nm]=dict(weeks=len(v),terminal=round(float(np.prod([1+x for x in v])),4) if v else None,
               bench_terminal=round(float(np.prod([1+x for x in bv])),4) if bv else None)
 yearly={y:round(float(np.prod([1+w for (f,_,_),w in zip(sel,wk) if f[:4]==y])),4)
         for y in sorted(set(f[:4] for f,_,_ in sel))}
 rng=np.random.default_rng(seed); boot=None
 if wk:
  idx=rng.integers(0,len(wk),size=(10000,len(wk))); bt=np.prod(1+np.asarray(wk)[idx],axis=1)
  boot=dict(p10=round(float(np.percentile(bt,10)),4),median=round(float(np.percentile(bt,50)),4),p90=round(float(np.percentile(bt,90)),4))
 eq=np.cumprod([1+w for w in wk]) if wk else np.array([])
 dd=float((eq/np.maximum.accumulate(eq)-1).min()) if len(eq) else None
 # rolling 52 signal weeks
 roll=np.array([float(np.prod([1+x for x in wk[i:i+52]])) for i in range(len(wk)-51)]) if len(wk)>=52 else np.array([])
 allr=[r-cost for _,rs,_ in sel for r in rs]
 lines=dict(L1=bool(term and bterm and term>bterm),
  L2=bool(all(s['terminal'] and s['terminal']>1 for s in seg.values())),
  L3=bool(tstat(wk) is not None and tstat(wk)>=2),
  L4=bool(term and bterm and term-bterm>0.2),L5=bool(boot and boot['p10']>1))
 return dict(weeks=len(sel),trades=len(allr),wk_mean=round(float(np.mean(wk)),4) if wk else None,
  wk_t=round(tstat(wk),4) if tstat(wk) is not None else None,
  bench_wk_t=round(tstat(bn),4) if tstat(bn) is not None else None,
  exc_mean=round(float(np.mean(exc)),4) if exc else None,
  exc_t=round(tstat(exc),4) if tstat(exc) is not None else None,
  term=round(term,4) if term else None,bench_gross=round(bterm,4) if bterm else None,
  diff=round(term-bterm,4) if term and bterm else None,max_dd=round(dd,4) if dd is not None else None,
  seg=seg,yearly=yearly,boot=boot,
  roll52=dict(n=int(len(roll)),median=round(float(np.median(roll)),4) if len(roll) else None,
              share_gt1=round(float(np.mean(roll>1)),4) if len(roll) else None,
              last=round(float(roll[-1]),4) if len(roll) else None),
  ev_mean=round(float(np.mean(allr)),4) if allr else None,
  ev_med=round(float(np.median(allr)),4) if allr else None,
  win=round(float(np.mean(np.asarray(allr)>0)),4) if allr else None,
  lines=lines,lines_pass=int(sum(lines.values())))
def r1_sel(terts=None,parity=None):
 out=[]
 for w in weeks:
  rs=[x['r'] for x in w['trades'] if (terts is None or x['tert'] in terts)
      and (parity is None or int(x['code'][-1])%2==parity)]
  if rs:
   if terts is None or len(terts)>1:
    ks=range(3) if terts is None else terts
    tot=sum(w['bench'][k]['n'] for k in ks)
    bb=sum(w['bench'][k]['r']*w['bench'][k]['n'] for k in ks if w['bench'][k]['r'] is not None)/tot if tot else None
   else: bb=w['bench'][terts[0]]['r']
   out.append((w['friday'],rs,bb))
 return out
r1_groups=dict(pooled=None,small=(0,),mid=(1,),large=(2,),no_small=(1,2))
res['R1']=dict(funnel=funnel,cut_median_yi=dict(small_max=round(float(np.median(cut_s)),2),large_min=round(float(np.median(cut_l)),2)))
for g,ts in r1_groups.items():
 res['R1'][g]=dict(costs={str(c):r1_stats(r1_sel(ts),c) for c in (0.0025,0.005,0.01)},
   odd=r1_stats(r1_sel(ts,1)),even=r1_stats(r1_sel(ts,0)))
 if ts is not None and len(ts)==1:
  tr=[x for w in weeks for x in w['trades'] if x['tert']==ts[0]]
  res['R1'][g]['share_classified']=round(len(tr)/max(funnel['trades_classified'],1),4)
  res['R1'][g]['cap_med_yi']=round(float(np.median([x['cap_yi'] for x in tr])),2)
 for c,st in res['R1'][g]['costs'].items():
  print(f"R1 {g} cost={c} weeks={st['weeks']} trades={st['trades']} wk_mean={st['wk_mean']} wk_t={st['wk_t']} exc_t={st['exc_t']} term={st['term']} bench={st['bench_gross']} diff={st['diff']} maxDD={st['max_dd']} seg={st['seg']} yearly={st['yearly']} boot={st['boot']} roll52={st['roll52']} ev_mean={st['ev_mean']} ev_med={st['ev_med']} win={st['win']} lines={st['lines_pass']}/5")
 for pn in ('odd','even'):
  st=res['R1'][g][pn]
  print(f"R1 {g} {pn} weeks={st['weeks']} trades={st['trades']} wk_t={st['wk_t']} term={st['term']} bench={st['bench_gross']} seg={st['seg']} boot_p10={st['boot']['p10'] if st['boot'] else None} lines={st['lines_pass']}/5")

# ================= W4 (同2722冻结) =================
Hx=pd.DataFrame(H).rolling(60,min_periods=1).max().values
Lx=pd.DataFrame(L).rolling(60,min_periods=1).min().values
RP60=(Cf-Lx)/np.maximum(Hx-Lx,1e-12)
a,bnd=di["2021-01-04"],di["2026-11-30"]
m_=main&np.isfinite(C)&(np.nan_to_num(V)>0)&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
ew_eq=np.cumprod(1+mret[a:bnd+1]); print(f"W4 window entry {days[a]}..{days[bnd]} EW={ew_eq[-1]:.4f}")
# 每日W4合格宇宙三分位(信号日s=en-1口径, 预计算)
TERT_W=np.full((T,N),-1,dtype=np.int8); wcut_s=[];wcut_l=[]
for s in range(a-1,bnd):
 elig=main&valid[s]&~isST[s]&(Cf[s]>=3)
 tert,cuts,_=tertile(elig,CAP[s]); TERT_W[s]=tert
 if cuts: wcut_s.append(cuts[0]/1e8); wcut_l.append(cuts[1]/1e8)
print(f"W4 cut_median_yi small_max={np.median(wcut_s):.2f} large_min={np.median(wcut_l):.2f}")
LU=valid&(R>=0.095)
cand_all=[]  # (en,i,x,tert,cap_yi,pub_age)
for en in range(max(a,2),bnd):
 s=en-1
 ok=LU[s]&main&valid[s]&~isST[s]&(Cf[s]>=3)&np.isfinite(RP60[s])&(RP60[s]<=0.5)&~LU[s-1]  # 2722冻结代码nolu=1: 仅信号日前一日未涨停(复现BASE cand=247)
 for i in np.where(ok)[0]:
  if not np.isfinite(O[en,i]) or O[en,i]<=0: continue
  op=O[en,i]/Cf[s,i]
  if not (0.96<=op<=0.97): continue
  x=en+1
  while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
  if x>=T: continue
  age=int(day_ord[s]-pub_ord[s,i]) if np.isfinite(pub_ord[s,i]) else None
  cand_all.append((en,int(i),x,int(TERT_W[s,i]),
    float(CAP[s,i]/1e8) if np.isfinite(CAP[s,i]) else None,age))
from collections import Counter
cnt=Counter(c[3] for c in cand_all)
print(f"W4 funnel cand={len(cand_all)} entrydays={len(set(c[0] for c in cand_all))} tert_counts small={cnt[0]} mid={cnt[1]} large={cnt[2]} unclassified={cnt[-1]} stale400={sum(1 for c in cand_all if c[3]>=0 and c[5] is not None and c[5]>400)}")
def w4_by(terts=None,parity=None):
 by={}
 for en,i,x,tert,cap,age in cand_all:
  if terts is not None and tert not in terts: continue
  if parity is not None and int(syms[i][-1])%2!=parity: continue
  by.setdefault(en,[]).append((i,x))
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
def w4_stats(by,cost=0.005):
 terms=[];eqs=[];ntr=[];allfac=[]
 for s in range(30):
  eq,facs,_=w4_run(by,cost,s); terms.append(eq[-1]); eqs.append(eq); ntr.append(len(facs)); allfac.append(facs)
 terms=np.array(terms)
 return dict(med=round(float(np.median(terms)),4),p10=round(float(np.percentile(terms,10)),4),
  p90=round(float(np.percentile(terms,90)),4),
  dd=round(float(np.median([(eq/np.maximum.accumulate(eq)-1).min() for eq in eqs])),4),
  ntr_med=float(np.median(ntr)),ge2=int((terms>=2).sum()),_eqs=eqs,_facs=allfac)
def w4_slices(by):
 seg={}
 for name,(s,e) in dict(seg21_23=("2021-01-04","2023-12-29"),seg24_26=("2024-01-02","2026-11-30")).items():
  aa,bb=di[s],di[e]; seg[name]=round(float(np.median([w4_run(by,0.005,sd,aa,bb)[0][-1] for sd in range(30)])),4)
 yrs={}
 for y in range(2021,2027):
  ds=[i for i,x in enumerate(days) if x.startswith(str(y)) and a<=i<=bnd]
  yrs[str(y)]=round(float(np.median([w4_run(by,0.005,sd,ds[0],ds[-1])[0][-1] for sd in range(30)])),4)
 return seg,yrs
wk_idx=[]
_wk={}
for i in range(a,bnd+1):
 dt=pd.Timestamp(days[i]); _wk.setdefault((dt.isocalendar()[0],dt.isocalendar()[1]),[]).append(i)
wk_idx=np.array([v[-1] for v in _wk.values()])
ew_w=np.diff(np.log(np.concatenate([[1.],ew_eq[wk_idx-a]])))
def w4_weekly_t(eqs):
 ts=[];ts0=[]
 for eq in eqs:
  w=np.diff(np.log(np.concatenate([[1.],eq[wk_idx-a]])))
  for arr,acc in ((w-ew_w,ts),(w,ts0)):
   acc.append(arr.mean()/(arr.std(ddof=1)/np.sqrt(len(arr))) if arr.std()>0 else 0)
 return len(wk_idx),round(float(np.median(ts)),3),round(float(np.median(ts0)),3)
def w4_random(entries,terts=None,parity=None):
 # 同入场日、同档(及同奇偶)合格池随机, 同离场规则, 0.5%, 种子1000-1029
 pools={}
 for en in set(entries):
  s=en-1
  pool=np.where(main&valid[s]&~isST[s]&(Cf[s]>=3)&np.isfinite(O[en])&(O[en]>0))[0]
  if terts is not None: pool=np.array([i for i in pool if TERT_W[s,i] in terts])
  if parity is not None: pool=np.array([i for i in pool if int(syms[i][-1])%2==parity])
  pools[en]=pool
 rng=np.random.default_rng(1000); terms=[]
 for s in range(30):
  cap=1.0
  for en in entries:
   pool=pools[en]
   if len(pool)==0: continue
   i=int(rng.choice(pool)); px=O[en,i]; x=en+1
   while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
   if x>=T: continue
   sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
   cap*=(1+f*(Cf[min(x,bnd),i]/px-1-0.005))
  terms.append(cap)
 return round(float(np.median(terms)),4)
def w4_boot(facs_list):
 rng=np.random.default_rng(20261211); out=[]
 for facs in facs_list:
  f=np.array(facs)
  if len(f)==0: continue
  idx=rng.integers(0,len(f),size=(500,len(f))); out.append(np.prod(f[idx],axis=1))
 if not out: return None,None
 allv=np.concatenate(out); return round(float(np.percentile(allv,10)),4),round(float(np.percentile(allv,50)),4)
def w4_group(terts=None,parity=None):
 by=w4_by(terts,parity); cand=sum(len(v) for v in by.values())
 costs={str(c):w4_stats(by,c) for c in (0.0025,0.005,0.01)}
 base=costs['0.005']; seg,yrs=w4_slices(by); nw,tv,t0=w4_weekly_t(base['_eqs'])
 _,_,entries=w4_run(by,0.005,0); rc=w4_random(entries,terts,parity); bp,bm=w4_boot(base['_facs'])
 lines=dict(L1=bool(base['med']>1.44),L2=bool(seg['seg21_23']>1 and seg['seg24_26']>1),
  L3=bool(base['p10']>1),L4=bool(base['med']-rc>0.2),L5=bool(bp is not None and bp>1))
 # 事件层(全部候选, 非单槽, 0.5%净, 整手权重近似f)
 ev=[]
 for en,i,x,tert,cap,age in cand_all:
  if terts is not None and tert not in terts: continue
  if parity is not None and int(syms[i][-1])%2!=parity: continue
  px=O[en,i]; sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
  ev.append(f*(Cf[min(x,bnd),i]/px-1-0.005))
 ev=np.array(ev)
 out=dict(cand=cand,entrydays=len(by),
  costs={c:{k:v for k,v in st.items() if not k.startswith('_')} for c,st in costs.items()},
  seg=seg,yearly=yrs,weeks=nw,weekly_t_vsEW=tv,weekly_t_vs0=t0,EW=round(float(ew_eq[-1]),4),
  rand_ctrl=rc,rand_incr=round(base['med']-rc,4),boot_p10=bp,boot_med=bm,
  ev_n=int(len(ev)),ev_mean=round(float(ev.mean()),4) if len(ev) else None,
  ev_med=round(float(np.median(ev)),4) if len(ev) else None,
  ev_win=round(float(np.mean(ev>0)),4) if len(ev) else None,
  lines=lines,lines_pass=int(sum(lines.values())))
 return out
w4_groups=dict(pooled=None,small=(0,),mid=(1,),large=(2,),no_small=(1,2))
res['W4']=dict(cand=len(cand_all),tert_counts=dict(small=cnt[0],mid=cnt[1],large=cnt[2],unclassified=cnt[-1]),
 cut_median_yi=dict(small_max=round(float(np.median(wcut_s)),2),large_min=round(float(np.median(wcut_l)),2)),
 EW=round(float(ew_eq[-1]),4))
for g,ts in w4_groups.items():
 grp=w4_group(ts); grp['odd']=w4_group(ts,1); grp['even']=w4_group(ts,0)
 if ts is not None and len(ts)==1:
  cs=[c for c in cand_all if c[3]==ts[0]]
  grp['share_classified']=round(len(cs)/max(cnt[0]+cnt[1]+cnt[2],1),4)
  grp['cap_med_yi']=round(float(np.median([c[4] for c in cs])),2)
 res['W4'][g]=grp
 b=grp['costs']['0.005']
 print(f"W4 {g} cand={grp['cand']} entrydays={grp['entrydays']} ntr_med={b['ntr_med']:.0f} med025={grp['costs']['0.0025']['med']} med05={b['med']} med10={grp['costs']['0.01']['med']} p10={b['p10']} p90={b['p90']} dd={b['dd']} seg={grp['seg']} yearly={grp['yearly']} weeks={grp['weeks']} wk_t_vsEW={grp['weekly_t_vsEW']} wk_t_vs0={grp['weekly_t_vs0']} EW={grp['EW']} rand={grp['rand_ctrl']} incr={grp['rand_incr']} boot_p10={grp['boot_p10']} ev_n={grp['ev_n']} ev_mean={grp['ev_mean']} ev_med={grp['ev_med']} win={grp['ev_win']} lines={grp['lines_pass']}/5 {grp['lines']}")
 for pn in ('odd','even'):
  h=grp[pn]; hb=h['costs']['0.005']
  print(f"W4 {g} {pn} cand={h['cand']} ntr_med={hb['ntr_med']:.0f} med025={h['costs']['0.0025']['med']} med05={hb['med']} med10={h['costs']['0.01']['med']} p10={hb['p10']} dd={hb['dd']} seg={h['seg']} rand={h['rand_ctrl']} incr={h['rand_incr']} boot_p10={h['boot_p10']} lines={h['lines_pass']}/5 {h['lines']}")
# formal: 任一档全样本5/5且两半5/5才=1 (合并/剔小盘为诊断不计)
formal=0
for rule in ('R1','W4'):
 for g in ('small','mid','large'):
  grp=res[rule][g]
  full=grp['costs']['0.005']['lines_pass'] if rule=='R1' else grp['lines_pass']
  if full==5 and grp['odd']['lines_pass']==5 and grp['even']['lines_pass']==5: formal=1
res['meta']['formal_pass']=formal
print(f"formal_pass={formal}")
print("DONE")
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
