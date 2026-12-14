#!/usr/bin/env python3
"""2746 W4中盘尾部贡献: 冻结2742修正口径(83候选), 纸面only不下单.
事件层逐笔净收益(主口径,同2742 ev): net = f*(exit_close/entry_open-1-0.005),
 f=1万整手权重; 附报未加权 r-0.005. Top按主口径net降序.
预先写死诊断: 剔除Top1/3/5笔候选后, 在剩余候选池上重跑单槽(种子0-29)
 +五线(L1中位>1.44,L2两段>1,L3 p10>1,L4同档随机增量>0.2,L5重抽p10>1)
 +代码末位奇偶分半每半五线. 不扫其他k、不调参、不换分半.
剔除是事后诊断(未来赢家不可事前剔除), 不是可交易规则.
定级: 中盘事后选层+2741置换校正p=0.0751不显著, formal_pass=0恒定,
 降级观察、纸面only、不报过线(无论本项五线如何).
试验数: 1冻结规则 x (基线+预写k=1,3,5) x (全+奇+偶) x 3成本
 +随机对照+bootstrap; 累计已试精确数未核实.
"""
import hashlib, json, os
from collections import Counter
from datetime import datetime
import numpy as np, pandas as pd
W='/home/hatch/workspace/18w-work'; DATA=W+'/data'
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
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool); close_bs=b['close_bs'].astype(float)
assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms]); assert main.all()
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.,R); valid=np.isfinite(C)&~bad
# ---- PIT liqaShare + 2742修正CAP (close_bs不复权价 x liqaShare) ----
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
CAP=np.full((T,N),np.nan); CAP[1:]=close_bs[:-1]*liqa[1:]
print(f"PANEL {days[0]}..{days[-1]} T={T} N={N} fin_rows_used={n_fin} cap_valid={np.isfinite(CAP).mean():.4f}")
def tertile(elig,cap):
 tert=np.full(N,-1,dtype=int); cuts=None
 ok=elig&np.isfinite(cap)&(cap>0)
 if ok.sum()>=30:
  q1,q2=np.quantile(cap[ok],[1/3,2/3]); cuts=(float(q1),float(q2))
  tert[ok&(cap<=q1)]=0; tert[ok&(cap>q1)&(cap<=q2)]=1; tert[ok&(cap>q2)]=2
 return tert,cuts
Hx=pd.DataFrame(H).rolling(60,min_periods=1).max().values
Lx=pd.DataFrame(L).rolling(60,min_periods=1).min().values
RP60=(Cf-Lx)/np.maximum(Hx-Lx,1e-12)
a,bnd=di["2021-01-04"],di["2026-11-30"]
m_=main&np.isfinite(C)&(np.nan_to_num(V)>0)&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
ew_eq=np.cumprod(1+mret[a:bnd+1]); print(f"W4 window entry {days[a]}..{days[bnd]} EW={ew_eq[-1]:.4f}")
LU=valid&(R>=0.095)
cand_base=[]
for en in range(max(a,2),bnd):
 s=en-1
 ok=LU[s]&main&valid[s]&~isST[s]&(Cf[s]>=3)&np.isfinite(RP60[s])&(RP60[s]<=0.5)&~LU[s-1]
 for i in np.where(ok)[0]:
  if not np.isfinite(O[en,i]) or O[en,i]<=0: continue
  if not (0.96<=O[en,i]/Cf[s,i]<=0.97): continue
  x=en+1
  while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
  if x>=T: continue
  cand_base.append((en,int(i),x))
print(f"W4 funnel cand={len(cand_base)} entrydays={len(set(c[0] for c in cand_base))} (2742应为247/186)")
TERT=np.full((T,N),-1,dtype=np.int8); cs=[];cl=[]
for s in range(a-1,bnd):
 elig=main&valid[s]&~isST[s]&(Cf[s]>=3)
 tert,cuts=tertile(elig,CAP[s]); TERT[s]=tert
 if cuts: cs.append(cuts[0]/1e8); cl.append(cuts[1]/1e8)
print(f"CUT median yi small_max={np.median(cs):.2f} large_min={np.median(cl):.2f} (2742应为36.46/99.15)")
cand=[]
for en,i,x in cand_base:
 s=en-1
 if int(TERT[s,i])!=1: continue
 px=O[en,i]; sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
 r=Cf[min(x,bnd),i]/px-1
 cand.append(dict(en=en,i=i,x=x,code=syms[i],f=f,r=r,net=f*(r-0.005),net_raw=r-0.005,
  cap_yi=float(CAP[s,i]/1e8)))
print(f"MID funnel cand={len(cand)} entrydays={len(set(c['en'] for c in cand))} "
 f"odd={sum(int(c['code'][-1])%2==1 for c in cand)} even={sum(int(c['code'][-1])%2==0 for c in cand)} "
 f"(2742应为83/70/35/48)")
assert len(cand)==83
# ---- 事件层分布与尾部贡献 ----
net=np.array([c['net'] for c in cand]); raw=np.array([c['net_raw'] for c in cand])
order=np.argsort(-net); ranked=[cand[j] for j in order]; snet=net[order]
pos=net[net>0]; neg=net[net<0]
def dist(v):
 q=np.percentile(v,[0,5,10,25,50,75,90,95,100])
 return dict(n=len(v),mean=round(float(v.mean()),4),sd=round(float(v.std(ddof=1)),4),
  min=round(float(q[0]),4),p5=round(float(q[1]),4),p10=round(float(q[2]),4),
  p25=round(float(q[3]),4),med=round(float(q[4]),4),p75=round(float(q[5]),4),
  p90=round(float(q[6]),4),p95=round(float(q[7]),4),max=round(float(q[8]),4),
  win=round(float(np.mean(v>0)),4),n_pos=int((v>0).sum()),n_neg=int((v<0).sum()),n_zero=int((v==0).sum()))
print(f"EV dist weighted f*(r-0.005) {json.dumps(dist(net))}")
print(f"EV dist unweighted r-0.005 {json.dumps(dist(raw))}")
print(f"EV sums sum_net={net.sum():.4f} sum_pos={pos.sum():.4f} sum_neg={neg.sum():.4f} "
 f"mean_pos={pos.mean():.4f} mean_neg={neg.mean():.4f}")
for k in (1,3,5):
 print(f"TOP{k} sum={snet[:k].sum():.4f} share_of_pos={snet[:k].sum()/pos.sum():.4f} "
  f"share_of_net_sum={snet[:k].sum()/net.sum():.4f} codes={[c['code'] for c in ranked[:k]]}")
# 对照: 底部同k笔负贡献量级(仅描述对称性, 非新试验)
sasc=np.sort(net)
for k in (1,3,5):
 print(f"BOTTOM{k} sum={sasc[:k].sum():.4f} share_of_abs_neg={abs(sasc[:k].sum()/neg.sum()):.4f}")
bins=[-1,-0.05,-0.02,0,0.02,0.05,0.10,1]
hist=np.histogram(net,bins=bins)[0]
print(f"EV hist bins={bins} counts={hist.tolist()}")
print("TOP10 rank code entry exit f r net_raw net cap_yi cum_share_pos")
cum=0.
for j,c in enumerate(ranked[:10],1):
 cum+=c['net']
 print(f"TOP{j} {c['code']} {days[c['en']]} {days[min(c['x'],bnd)]} f={c['f']:.4f} r={c['r']:.4f} "
  f"net_raw={c['net_raw']:.4f} net={c['net']:.4f} cap_yi={c['cap_yi']:.2f} cum_share_pos={cum/pos.sum():.4f}")
print("BOTTOM5 rank code entry exit f r net_raw net cap_yi")
for j,c in enumerate(ranked[-5:],1):
 print(f"BOT{j} {c['code']} {days[c['en']]} {days[min(c['x'],bnd)]} f={c['f']:.4f} r={c['r']:.4f} "
  f"net_raw={c['net_raw']:.4f} net={c['net']:.4f} cap_yi={c['cap_yi']:.2f}")
# 逐年事件层(描述尾部落点)
for y in range(2021,2027):
 v=np.array([c['net'] for c in cand if days[c['en']].startswith(str(y))])
 if len(v): print(f"EV year {y} n={len(v)} mean={v.mean():.4f} med={np.median(v):.4f} win={np.mean(v>0):.4f} max={v.max():.4f} sum={v.sum():.4f}")
# ---- 单槽模拟/五线 (同2742, 候选池可剔除) ----
wk_idx=[]; _wk={}
for i in range(a,bnd+1):
 dt=pd.Timestamp(days[i]); _wk.setdefault((dt.isocalendar()[0],dt.isocalendar()[1]),[]).append(i)
wk_idx=np.array([v[-1] for v in _wk.values()])
ew_w=np.diff(np.log(np.concatenate([[1.],ew_eq[wk_idx-a]])))
def run(by,cost,seed,aa=None,bb=None):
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
def stats(by,cost=0.005):
 terms=[];eqs=[];ntr=[];allfac=[]
 for s in range(30):
  eq,facs,_=run(by,cost,s); terms.append(eq[-1]); eqs.append(eq); ntr.append(len(facs)); allfac.append(facs)
 terms=np.array(terms)
 return dict(med=round(float(np.median(terms)),4),p10=round(float(np.percentile(terms,10)),4),
  p90=round(float(np.percentile(terms,90)),4),
  dd=round(float(np.median([(eq/np.maximum.accumulate(eq)-1).min() for eq in eqs])),4),
  ntr_med=float(np.median(ntr)),_eqs=eqs,_facs=allfac)
def slices(by):
 seg={}
 for name,(s,e) in dict(seg21_23=("2021-01-04","2023-12-29"),seg24_26=("2024-01-02","2026-11-30")).items():
  aa,bb=di[s],di[e]; seg[name]=round(float(np.median([run(by,0.005,sd,aa,bb)[0][-1] for sd in range(30)])),4)
 yrs={}
 for y in range(2021,2027):
  ds=[i for i,x in enumerate(days) if x.startswith(str(y)) and a<=i<=bnd]
  yrs[str(y)]=round(float(np.median([run(by,0.005,sd,ds[0],ds[-1])[0][-1] for sd in range(30)])),4)
 return seg,yrs
def weekly_t(eqs):
 ts=[];ts0=[]
 for eq in eqs:
  w=np.diff(np.log(np.concatenate([[1.],eq[wk_idx-a]])))
  for arr,acc in ((w-ew_w,ts),(w,ts0)):
   acc.append(arr.mean()/(arr.std(ddof=1)/np.sqrt(len(arr))) if arr.std()>0 else 0)
 return len(wk_idx),round(float(np.median(ts)),3),round(float(np.median(ts0)),3)
def random_ctrl(entries,parity=None):
 pools={}
 for en in set(entries):
  s=en-1
  pool=np.where(main&valid[s]&~isST[s]&(Cf[s]>=3)&np.isfinite(O[en])&(O[en]>0))[0]
  pool=np.array([i for i in pool if TERT[s,i]==1])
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
def boot(facs_list):
 rng=np.random.default_rng(20261211); out=[]
 for facs in facs_list:
  f=np.array(facs)
  if len(f)==0: continue
  idx=rng.integers(0,len(f),size=(500,len(f))); out.append(np.prod(f[idx],axis=1))
 if not out: return None,None
 allv=np.concatenate(out); return round(float(np.percentile(allv,10)),4),round(float(np.percentile(allv,50)),4)
def group(pool,parity=None):
 by={}
 for c in pool:
  if parity is not None and int(c['code'][-1])%2!=parity: continue
  by.setdefault(c['en'],[]).append((c['i'],c['x']))
 cand_n=sum(len(v) for v in by.values())
 costs={str(c):stats(by,c) for c in (0.0025,0.005,0.01)}
 base=costs['0.005']; seg,yrs=slices(by); nw,tv,t0=weekly_t(base['_eqs'])
 _,_,entries=run(by,0.005,0); rc=random_ctrl(entries,parity); bp,bm=boot(base['_facs'])
 lines=dict(L1=bool(base['med']>1.44),L2=bool(seg['seg21_23']>1 and seg['seg24_26']>1),
  L3=bool(base['p10']>1),L4=bool(base['med']-rc>0.2),L5=bool(bp is not None and bp>1))
 ev=np.array([c['net'] for c in pool if parity is None or int(c['code'][-1])%2==parity])
 return dict(cand=cand_n,entrydays=len(by),
  costs={c:{k:v for k,v in st.items() if not k.startswith('_')} for c,st in costs.items()},
  seg=seg,yearly=yrs,weeks=nw,weekly_t_vsEW=tv,weekly_t_vs0=t0,EW=round(float(ew_eq[-1]),4),
  rand_ctrl=rc,rand_incr=round(base['med']-rc,4),boot_p10=bp,boot_med=bm,
  ev_n=int(len(ev)),ev_mean=round(float(ev.mean()),4),ev_med=round(float(np.median(ev)),4),
  ev_win=round(float(np.mean(ev>0)),4),lines=lines,lines_pass=int(sum(lines.values())))
removed_codes={0:[],1:[c['code'] for c in ranked[:1]],3:[c['code'] for c in ranked[:3]],
 5:[c['code'] for c in ranked[:5]]}
for k in (0,1,3,5):
 drop=set(id(c) for c in ranked[:k]); pool=[c for c in cand if id(c) not in drop]
 tag='base' if k==0 else f'minus_top{k}'
 print(f"SCEN {tag} removed={removed_codes[k]} pool={len(pool)}")
 for pn,par in [('full',None),('odd',1),('even',0)]:
  g=group(pool,par); bb=g['costs']['0.005']
  print(f"{tag} {pn} cand={g['cand']} entrydays={g['entrydays']} ntr_med={bb['ntr_med']:.0f} "
   f"med025={g['costs']['0.0025']['med']} med05={bb['med']} med10={g['costs']['0.01']['med']} "
   f"p10={bb['p10']} p90={bb['p90']} dd={bb['dd']} seg={g['seg']} yearly={g['yearly']} "
   f"weeks={g['weeks']} wk_t_vsEW={g['weekly_t_vsEW']} wk_t_vs0={g['weekly_t_vs0']} EW={g['EW']} "
   f"rand={g['rand_ctrl']} incr={g['rand_incr']} boot_p10={g['boot_p10']} boot_med={g['boot_med']} "
   f"ev_n={g['ev_n']} ev_mean={g['ev_mean']} ev_med={g['ev_med']} win={g['ev_win']} "
   f"lines={g['lines_pass']}/5 {g['lines']}")
print("formal_pass=0 (事后选层+2741置换p=0.0751不显著; 剔除为事后诊断非可交易规则; 降级观察纸面only)")
print("DONE")
