#!/usr/bin/env python3
"""2764 W4中盘与合并同日冲突/单槽挤出诊断(事后选层已降级, 只量化机会成本, 纸面only).
基座=2742修正口径(close_bs不复权价xPIT liqaShare三分位), 合并=全档候选247, 中盘83.
冻结W4: h=1+离场顺延, 带[0.96,0.97], rp60<=0.5, 信号涨停且前日未涨停, 主板非ST价>=3,
单槽1万整手种子0-29, 扣0.5%主判(三档0.25/0.5/1%), 五线同2722, 代码末位奇偶分半.
改造: by_保留tert, run()记录每笔成交tert/净收益/log因子; 决策追踪复刻run()随机序列并逐种子断言一致,
统计中盘入场日同日冲突/同日被非中盘挤掉/被在仓占用挡住. 不扫阈值不换分半不改规则.
formal_pass=0固定(诊断项). 三文件SHA断言保留. 累计试验精确数未核实.
"""
import hashlib, json, os
from collections import Counter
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
# ---- 不复权价源核实 ----
both=np.isfinite(C)&np.isfinite(close_bs)&(close_bs>0)
ratio=np.where(both,C/np.where(close_bs>0,close_bs,np.nan),np.nan)
src=dict(close_bs_finite_share=round(float(np.isfinite(close_bs).mean()),4),
 C_finite_share=round(float(np.isfinite(C).mean()),4),
 ratio_gt_1p01_share=round(float(np.nanmean(ratio[both]>1.01)),4),
 ratio_lt_0p99_share=round(float(np.nanmean(ratio[both]<0.99)),4),
 ratio_last_day_median=round(float(np.nanmedian(ratio[-1])),4),
 ratio_by_year={})
for y in range(2020,2027):
 m=np.array([x.startswith(str(y)) for x in days])
 r=ratio[m][both[m]]
 if len(r): src['ratio_by_year'][str(y)]=dict(n=int(len(r)),lt099=round(float((r<0.99).mean()),4),
  p5=round(float(np.percentile(r,5)),4),median=round(float(np.median(r)),4))
print(f"SRC close_bs(baostock unadjusted per 03_align_bs.py) {json.dumps(src)}")
# ---- PIT liqaShare (同2734) ----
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
CAP_OLD=np.full((T,N),np.nan); CAP_OLD[1:]=C[:-1]*liqa[1:]        # 2734: 前复权价x原始股本
CAP_NEW=np.full((T,N),np.nan); CAP_NEW[1:]=close_bs[:-1]*liqa[1:] # 2742: 不复权价x原始股本
print(f"PANEL {days[0]}..{days[-1]} T={T} N={N} fin_rows_used={n_fin} "
 f"cap_old_valid={np.isfinite(CAP_OLD).mean():.4f} cap_new_valid={np.isfinite(CAP_NEW).mean():.4f}")
def tertile(elig,cap):
 tert=np.full(N,-1,dtype=int); cuts=None
 ok=elig&np.isfinite(cap)&(cap>0)
 if ok.sum()>=30:
  q1,q2=np.quantile(cap[ok],[1/3,2/3]); cuts=(float(q1),float(q2))
  tert[ok&(cap<=q1)]=0; tert[ok&(cap>q1)&(cap<=q2)]=1; tert[ok&(cap>q2)]=2
 return tert,cuts,int(ok.sum())
Hx=pd.DataFrame(H).rolling(60,min_periods=1).max().values
Lx=pd.DataFrame(L).rolling(60,min_periods=1).min().values
RP60=(Cf-Lx)/np.maximum(Hx-Lx,1e-12)
a,bnd=di["2021-01-04"],di["2026-11-30"]
m_=main&np.isfinite(C)&(np.nan_to_num(V)>0)&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
ew_eq=np.cumprod(1+mret[a:bnd+1]); print(f"W4 window entry {days[a]}..{days[bnd]} EW={ew_eq[-1]:.4f}")
LU=valid&(R>=0.095)
# ---- 冻结W4候选(与口径无关, 同2734) ----
cand_base=[]  # (en,i,x)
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
print(f"W4 funnel cand={len(cand_base)} entrydays={len(set(c[0] for c in cand_base))} (2734应为247/186)")
# ---- 两口径分档 ----
def build_tert(CAP):
 TERT=np.full((T,N),-1,dtype=np.int8); cs=[];cl=[]; elig_n=0; changed_ref=None
 for s in range(a-1,bnd):
  elig=main&valid[s]&~isST[s]&(Cf[s]>=3)
  tert,cuts,ncap=tertile(elig,CAP[s]); TERT[s]=tert; elig_n+=ncap
  if cuts: cs.append(cuts[0]/1e8); cl.append(cuts[1]/1e8)
 return TERT,round(float(np.median(cs)),2),round(float(np.median(cl)),2),elig_n
TERT_OLD,oc_s,oc_l,_=build_tert(CAP_OLD)
TERT_NEW,nc_s,nc_l,_=build_tert(CAP_NEW)
print(f"CUT median yi old small_max={oc_s} large_min={oc_l} | new small_max={nc_s} large_min={nc_l}")
# 合格宇宙档位迁移(信号日横截面, 两口径均已分档者)
mig=np.zeros((3,3),dtype=int); elig_tot=0
for s in range(a-1,bnd):
 elig=main&valid[s]&~isST[s]&(Cf[s]>=3)
 m=elig&(TERT_OLD[s]>=0)&(TERT_NEW[s]>=0); elig_tot+=int(m.sum())
 for u in range(3):
  for v in range(3): mig[u,v]+=int((m&(TERT_OLD[s]==u)&(TERT_NEW[s]==v)).sum())
print(f"ELIG migration old->new rows=old cols=new {mig.tolist()} total={elig_tot} "
 f"changed_share={1-np.trace(mig)/max(elig_tot,1):.4f}")
def cand_with(TERT,CAP):
 out=[]
 for en,i,x in cand_base:
  s=en-1
  age=int(day_ord[s]-pub_ord[s,i]) if np.isfinite(pub_ord[s,i]) else None
  out.append((en,i,x,int(TERT[s,i]),float(CAP[s,i]/1e8) if np.isfinite(CAP[s,i]) else None,age))
 return out
cand_old=cand_with(TERT_OLD,CAP_OLD); cand_new=cand_with(TERT_NEW,CAP_NEW)
cmig=np.zeros((3,3),dtype=int); both_cls=0
for co,cn in zip(cand_old,cand_new):
 if co[3]>=0 and cn[3]>=0:
  cmig[co[3],cn[3]]+=1; both_cls+=1
dist=[cn[4]/co[4] for co,cn in zip(cand_old,cand_new) if co[4] and cn[4]]
print(f"CAND migration old->new {cmig.tolist()} both_classified={both_cls} "
 f"changed={both_cls-int(np.trace(cmig))} cap_new/old median={np.median(dist):.4f} "
 f"p90={np.percentile(dist,90):.4f} max={np.max(dist):.4f} share_gt1p01={np.mean(np.array(dist)>1.01):.4f}")
# ---- 单槽模拟/五线 (同2734 W4段, 参数化口径) ----
wk_idx=[]; _wk={}
for i in range(a,bnd+1):
 dt=pd.Timestamp(days[i]); _wk.setdefault((dt.isocalendar()[0],dt.isocalendar()[1]),[]).append(i)
wk_idx=np.array([v[-1] for v in _wk.values()])
ew_w=np.diff(np.log(np.concatenate([[1.],ew_eq[wk_idx-a]])))
def make_funcs(cand_all,TERT):
 def by_(terts=None,parity=None):
  by={}
  for en,i,x,tert,cap,age in cand_all:
   if terts is not None and tert not in terts: continue
   if parity is not None and int(syms[i][-1])%2!=parity: continue
   by.setdefault(en,[]).append((i,x,tert))
  return by
 def run(by,cost,seed,aa=None,bb=None):
  aa=a if aa is None else aa; bb=bnd if bb is None else bb
  rng=np.random.default_rng(seed); cap=1.0; eq=np.ones(bb-aa+1); cur=None; free=-1; facs=[]; entries=[]; trades=[]
  for t in range(aa,bb+1):
   if cur and t>=cur[2]:
    i,en,x,px,f,tert=cur; r=Cf[x,i]/px-1; cap*=(1+f*(r-cost)); facs.append(1+f*(r-cost)); free=x; cur=None
    trades.append(dict(entry=en,sym=syms[i],tert=int(tert),exit=x,net=float(f*(r-cost)),fac=float(1+f*(r-cost))))
   if cur is None and t>free and t in by and t<bb:
    lst=by[t]; i,x,tert=lst[int(rng.choice(len(lst)))]; px=O[t,i]
    sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
    cur=(i,t,min(x,bb),px,f,tert); entries.append(t)
   eq[t-aa]=cap*(1+cur[4]*(Cf[t,cur[0]]/cur[3]-1)) if cur else cap
  if cur:
   i,en,x,px,f,tert=cur; r=Cf[bb,i]/px-1; facs.append(1+f*(r-cost)); eq[-1]=cap*(1+f*(r-cost))
   trades.append(dict(entry=en,sym=syms[i],tert=int(tert),exit=bb,net=float(f*(r-cost)),fac=float(1+f*(r-cost))))
  return eq,facs,entries,trades
 def stats(by,cost=0.005):
  terms=[];eqs=[];ntr=[];allfac=[]
  for s in range(30):
   eq,facs,_,_=run(by,cost,s); terms.append(eq[-1]); eqs.append(eq); ntr.append(len(facs)); allfac.append(facs)
  terms=np.array(terms)
  return dict(med=round(float(np.median(terms)),4),p10=round(float(np.percentile(terms,10)),4),
   p90=round(float(np.percentile(terms,90)),4),
   dd=round(float(np.median([(eq/np.maximum.accumulate(eq)-1).min() for eq in eqs])),4),
   ntr_med=float(np.median(ntr)),ge2=int((terms>=2).sum()),_eqs=eqs,_facs=allfac)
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
 def random_ctrl(entries,terts=None,parity=None):
  pools={}
  for en in set(entries):
   s=en-1
   pool=np.where(main&valid[s]&~isST[s]&(Cf[s]>=3)&np.isfinite(O[en])&(O[en]>0))[0]
   if terts is not None: pool=np.array([i for i in pool if TERT[s,i] in terts])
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
 def group(terts=None,parity=None):
  by=by_(terts,parity); cand=sum(len(v) for v in by.values())
  costs={str(c):stats(by,c) for c in (0.0025,0.005,0.01)}
  base=costs['0.005']; seg,yrs=slices(by); nw,tv,t0=weekly_t(base['_eqs'])
  _,_,entries,_=run(by,0.005,0); rc=random_ctrl(entries,terts,parity); bp,bm=boot(base['_facs'])
  lines=dict(L1=bool(base['med']>1.44),L2=bool(seg['seg21_23']>1 and seg['seg24_26']>1),
   L3=bool(base['p10']>1),L4=bool(base['med']-rc>0.2),L5=bool(bp is not None and bp>1))
  ev=[]
  for en,i,x,tert,cap,age in cand_all:
   if terts is not None and tert not in terts: continue
   if parity is not None and int(syms[i][-1])%2!=parity: continue
   px=O[en,i]; sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
   ev.append(f*(Cf[min(x,bnd),i]/px-1-0.005))
  ev=np.array(ev)
  return dict(cand=cand,entrydays=len(by),
   costs={c:{k:v for k,v in st.items() if not k.startswith('_')} for c,st in costs.items()},
   seg=seg,yearly=yrs,weeks=nw,weekly_t_vsEW=tv,weekly_t_vs0=t0,EW=round(float(ew_eq[-1]),4),
   rand_ctrl=rc,rand_incr=round(base['med']-rc,4),boot_p10=bp,boot_med=bm,
   ev_n=int(len(ev)),ev_mean=round(float(ev.mean()),4) if len(ev) else None,
   ev_med=round(float(np.median(ev)),4) if len(ev) else None,
   ev_win=round(float(np.mean(ev>0)),4) if len(ev) else None,
   lines=lines,lines_pass=int(sum(lines.values())))
 return group,by_,run

# ---- 2764 中盘 vs 合并同日冲突 ----
from collections import defaultdict
cnt=Counter(c[3] for c in cand_new)
mid_cand=[c for c in cand_new if c[3]==1]
by_day=defaultdict(list)
for c in cand_new: by_day[c[0]].append(c)
mid_days=sorted(set(c[0] for c in mid_cand))
print(f"REPRO pooled_cand={len(cand_new)} pooled_entrydays={len(by_day)} tert small={cnt[0]} mid={cnt[1]} large={cnt[2]} unclassified={cnt[-1]} mid_entrydays={len(mid_days)} (应247/186, 中盘83/70)")
assert len(cand_new)==247 and len(mid_cand)==83 and len(mid_days)==70
conf_days=[t for t in mid_days if any(c[3]!=1 for c in by_day[t])]
only_mid_days=[t for t in mid_days if all(c[3]==1 for c in by_day[t])]
mid_on_conf=sum(1 for c in mid_cand if c[0] in set(conf_days))
nonmid_on_conf=sum(1 for t in conf_days for c in by_day[t] if c[3]!=1)
comp_conf=Counter(c[3] for t in conf_days for c in by_day[t])
per_day=[dict(date=days[t],mid=sum(1 for c in by_day[t] if c[3]==1),nonmid=sum(1 for c in by_day[t] if c[3]!=1),
 small=sum(1 for c in by_day[t] if c[3]==0),large=sum(1 for c in by_day[t] if c[3]==2),uncl=sum(1 for c in by_day[t] if c[3]==-1)) for t in mid_days]
conflict=dict(mid_cand=83,mid_entrydays=70,pooled_cand=247,pooled_entrydays=len(by_day),
 tert_counts=dict(small=cnt[0],mid=cnt[1],large=cnt[2],unclassified=cnt[-1]),
 conflict_days=len(conf_days),conflict_share_of_mid_days=round(len(conf_days)/70,4),
 only_mid_days=len(only_mid_days),only_mid_share=round(len(only_mid_days)/70,4),
 mid_cand_on_conflict_days=mid_on_conf,mid_cand_on_conflict_share=round(mid_on_conf/83,4),
 nonmid_cand_on_conflict_days=nonmid_on_conf,
 conflict_day_composition=dict(small=comp_conf[0],mid=comp_conf[1],large=comp_conf[2],unclassified=comp_conf[-1]),
 mid_per_midday_dist=dict(sorted(Counter(p['mid'] for p in per_day).items())),
 nonmid_per_midday_dist=dict(sorted(Counter(p['nonmid'] for p in per_day).items())),
 nonmid_per_conflict_day_mean=round(nonmid_on_conf/max(len(conf_days),1),4),
 nonmid_per_conflict_day_max=max([p['nonmid'] for p in per_day],default=0),
 expected_mid_pick_share_conflict_days=round(float(np.mean([p['mid']/(p['mid']+p['nonmid']) for p in per_day if p['nonmid']>0])),4) if conf_days else None,
 per_mid_day=per_day)
print(f"CONFLICT mid_days=70 conflict={len(conf_days)} share={conflict['conflict_share_of_mid_days']} only_mid={len(only_mid_days)} "
 f"mid_cand_on_conf={mid_on_conf}/83={conflict['mid_cand_on_conflict_share']} nonmid_on_conf={nonmid_on_conf} comp={conflict['conflict_day_composition']} "
 f"nonmid_per_conf_mean={conflict['nonmid_per_conflict_day_mean']} max={conflict['nonmid_per_conflict_day_max']} exp_mid_pick_share={conflict['expected_mid_pick_share_conflict_days']}")
print(f"CONFLICT dist mid_per_day={conflict['mid_per_midday_dist']} nonmid_per_midday={conflict['nonmid_per_midday_dist']}")
# 事件层各档(扣0.5%)
ev_by={}
for tt,name in [(0,'small'),(1,'mid'),(2,'large'),(-1,'unclassified')]:
 ev=[]
 for en,i,x,tert,cap,age in cand_new:
  if tert!=tt: continue
  px=O[en,i]; sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
  ev.append(f*(Cf[min(x,bnd),i]/px-1-0.005))
 ev=np.array(ev)
 ev_by[name]=dict(n=int(len(ev)),mean=round(float(ev.mean()),4) if len(ev) else None,
  med=round(float(np.median(ev)),4) if len(ev) else None,win=round(float(np.mean(ev>0)),4) if len(ev) else None,
  sum=round(float(ev.sum()),4) if len(ev) else None)
print(f"EVENT_BY_TERT {json.dumps(ev_by)}")
# 五线: 合并 vs 中盘 (全/奇/偶)
group,by_,run=make_funcs(cand_new,TERT_NEW)
def run_block(terts,label):
 grp=group(terts); grp['odd']=group(terts,1); grp['even']=group(terts,0)
 for pn in ('full','odd','even'):
  h=grp if pn=='full' else grp[pn]; hb=h['costs']['0.005']
  print(f"{label} {pn} cand={h['cand']} entrydays={h['entrydays']} ntr_med={hb['ntr_med']:.0f} "
   f"med025={h['costs']['0.0025']['med']} med05={hb['med']} med10={h['costs']['0.01']['med']} p10={hb['p10']} p90={hb['p90']} dd={hb['dd']} ge2={hb['ge2']}/30 "
   f"seg={h['seg']} yearly={h['yearly']} weeks={h['weeks']} wk_t_vsEW={h['weekly_t_vsEW']} wk_t_vs0={h['weekly_t_vs0']} EW={h['EW']} "
   f"rand={h['rand_ctrl']} incr={h['rand_incr']} boot_p10={h['boot_p10']} boot_med={h['boot_med']} "
   f"ev_n={h['ev_n']} ev_mean={h['ev_mean']} ev_med={h['ev_med']} win={h['ev_win']} lines={h['lines_pass']}/5 {h['lines']}")
 return grp
pooled=run_block(None,'POOLED247')
mid=run_block((1,),'MID83')
assert mid['costs']['0.005']['med']==2.5830, mid['costs']['0.005']['med']
print(f"REPRO mid_med05={mid['costs']['0.005']['med']} ==2.5830 OK; pooled_med05={pooled['costs']['0.005']['med']}")
# 合并单槽成交构成 + 中盘挤出决策追踪(复刻run随机序列, 逐种子断言)
by_pool=by_(None); by_mid=by_((1,))
mid_day_set=set(mid_days)
seed_rows=[]; all_trades=[]
for seed in range(30):
 eq,facs,entries,trades=run(by_pool,0.005,seed)
 all_trades += [dict(seed=seed,**t) for t in trades]
 # decision replay
 rng=np.random.default_rng(seed); cur=None; free=-1; dec=Counter(); dec_tert=Counter(); replay=[]
 for t in range(a,bnd+1):
  occupier=cur[5] if cur else None
  exited_today=False
  if cur and t>=cur[2]:
   free=cur[2]; cur=None; exited_today=True
  entered=None
  if cur is None and t>free and t in by_pool and t<bnd:
   lst=by_pool[t]; i,x,tert=lst[int(rng.choice(len(lst)))]; px=O[t,i]
   sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
   cur=(i,t,min(x,bnd),px,f,tert); entered=tert; replay.append((t,tert))
  if t in mid_day_set:
   if entered is not None:
    if entered==1: dec['entered_mid']+=1
    else: dec['entered_nonmid_same_day']+=1; dec_tert[f'same_day_{entered}']+=1
   else:
    dec['blocked']+=1; dec_tert[f'blocked_by_{occupier}']+=1
 assert replay==[(t['entry'],t['tert']) for t in trades], seed
 assert sum(dec.values())==70
 tc=Counter(t['tert'] for t in trades)
 seed_rows.append(dict(seed=seed,terminal=round(float(eq[-1]),4),ntr=len(trades),
  counts=dict(small=tc[0],mid=tc[1],large=tc[2],unclassified=tc[-1]),
  decisions=dict(dec),decision_tert=dict(dec_tert)))
# 中盘单独成交数
mid_alone=[]
for seed in range(30):
 eq,facs,entries,trades=run(by_mid,0.005,seed)
 mid_alone.append(dict(seed=seed,terminal=round(float(eq[-1]),4),terminal_raw=float(eq[-1]),ntr=len(trades)))
def med(key,rows=seed_rows): return float(np.median([r[key] for r in rows]))
comp={}
tot_log=sum(np.log(t['fac']) for t in all_trades); tot_net=sum(t['net'] for t in all_trades)
for tt,name in [(0,'small'),(1,'mid'),(2,'large'),(-1,'unclassified')]:
 ts=[t for t in all_trades if t['tert']==tt]; nets=np.array([t['net'] for t in ts])
 logs=np.array([np.log(t['fac']) for t in ts]) if ts else np.array([])
 per_seed_counts=[r['counts'][name] for r in seed_rows]
 per_seed_share=[r['counts'][name]/r['ntr'] for r in seed_rows]
 comp[name]=dict(trades_all_seeds=len(ts),share_all_seeds=round(len(ts)/len(all_trades),4),
  count_per_seed_med=float(np.median(per_seed_counts)),count_per_seed_mean=round(float(np.mean(per_seed_counts)),4),
  share_per_seed_med=round(float(np.median(per_seed_share)),4),
  net_mean=round(float(nets.mean()),4) if len(ts) else None,net_med=round(float(np.median(nets)),4) if len(ts) else None,
  win=round(float(np.mean(nets>0)),4) if len(ts) else None,
  net_sum_per_seed=round(float(nets.sum()/30),4) if len(ts) else 0.0,
  log_sum_per_seed=round(float(logs.sum()/30),4) if len(ts) else 0.0,
  log_share=round(float(logs.sum()/tot_log),4) if len(ts) and tot_log else None,
  net_sum_share=round(float(nets.sum()/tot_net),4) if len(ts) and tot_net else None)
print(f"COMPOSITION pooled_trades_all_seeds={len(all_trades)} ntr_med={med('ntr')} terminal_med={med('terminal')}")
for name in ('mid','small','large','unclassified'):
 print(f"COMP {name} {json.dumps(comp[name])}")
dec_med={k:float(np.median([r['decisions'].get(k,0) for r in seed_rows])) for k in ('entered_mid','entered_nonmid_same_day','blocked')}
dec_mean={k:round(float(np.mean([r['decisions'].get(k,0) for r in seed_rows])),4) for k in dec_med}
free_opp=[r['decisions'].get('entered_mid',0)+r['decisions'].get('entered_nonmid_same_day',0) for r in seed_rows]
squeeze=dict(
 mid_days=70,decisions_per_seed_med=dec_med,decisions_per_seed_mean=dec_mean,
 free_opportunity_days_med=float(np.median(free_opp)),free_opportunity_days_mean=round(float(np.mean(free_opp)),4),
 same_day_squeeze_share_of_free_med=round(float(np.median([r['decisions'].get('entered_nonmid_same_day',0)/max(f,1) for r,f in zip(seed_rows,free_opp)])),4),
 same_day_squeeze_share_of_70_med=round(dec_med['entered_nonmid_same_day']/70,4),
 blocked_share_of_70_med=round(dec_med['blocked']/70,4),
 entered_mid_share_of_70_med=round(dec_med['entered_mid']/70,4),
 decision_tert_per_seed_mean={k:round(float(np.mean([r['decision_tert'].get(k,0) for r in seed_rows])),4)
  for k in sorted(set().union(*[r['decision_tert'].keys() for r in seed_rows]))},
 decision_tert_per_seed_med={k:float(np.median([r['decision_tert'].get(k,0) for r in seed_rows]))
  for k in sorted(set().union(*[r['decision_tert'].keys() for r in seed_rows]))},
 pooled_mid_trades_med=comp['mid']['count_per_seed_med'],
 mid_alone_trades_med=float(np.median([r['ntr'] for r in mid_alone])),
 mid_alone_terminal_med=round(float(np.median([r['terminal_raw'] for r in mid_alone])),4),
 pooled_terminal_med=round(med('terminal'),4))
squeeze['mid_trades_reduction_med']=squeeze['mid_alone_trades_med']-squeeze['pooled_mid_trades_med']
squeeze['mid_trades_reduction_share_of_alone']=round(squeeze['mid_trades_reduction_med']/squeeze['mid_alone_trades_med'],4)
# 被非中盘挤掉合计(同日选非中盘 + 被非中盘在仓挡住), 逐种子
lost_nonmid=[]
for r in seed_rows:
 lost=r['decisions'].get('entered_nonmid_same_day',0)+sum(v for k,v in r['decision_tert'].items() if k.startswith('blocked_by_') and k!='blocked_by_1')
 lost_nonmid.append(lost)
squeeze['mid_days_lost_to_nonmid_per_seed_med']=float(np.median(lost_nonmid))
squeeze['mid_days_lost_to_nonmid_share_of_70_med']=round(float(np.median(lost_nonmid))/70,4)
squeeze['mid_days_lost_to_nonmid_per_seed_mean']=round(float(np.mean(lost_nonmid)),4)
print(f"SQUEEZE {json.dumps(squeeze,ensure_ascii=False)}")
print(f"MID_ALONE ntr_med={squeeze['mid_alone_trades_med']} terminal_med={squeeze['mid_alone_terminal_med']} pooled_mid_trades_med={squeeze['pooled_mid_trades_med']} reduction={squeeze['mid_trades_reduction_med']} ({squeeze['mid_trades_reduction_share_of_alone']})")
res=dict(meta=dict(task='2764 W4中盘与合并同日冲突',formal_pass=0,
 note='事后选层已降级, 本项只量化机会成本; 诊断不改规则, 不报过线候选',
 frozen='2742修正口径, 合并=全档247, 中盘83, h=1+顺延, 带[0.96,0.97], rp60<=0.5, 单槽种子0-29, 扣0.5%主判三档',
 trials='1 frozen W4 x (pooled+mid) x (full+odd+even) x 3 costs + bootstrap + 构成/挤出追踪; no scan, no re-split; cumulative trials 未核实',
 squeeze_def='中盘入场日70天逐日分类: entered_mid/同日选非中盘/被在仓(含当日离场)占用挡住; 决策复刻run随机序列并逐种子断言成交一致'),
 source_check=src,conflict=conflict,event_by_tert=ev_by,pooled=pooled,mid=mid,
 composition=comp,squeeze=squeeze,seed_rows=seed_rows,mid_alone_seed_rows=mid_alone)
print(f"formal_pass=0 (pooled full {pooled['lines_pass']}/5 odd {pooled['odd']['lines_pass']}/5 even {pooled['even']['lines_pass']}/5; "
 f"mid full {mid['lines_pass']}/5 odd {mid['odd']['lines_pass']}/5 even {mid['even']['lines_pass']}/5; diagnostic)")
print("DONE")
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
