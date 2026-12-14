#!/usr/bin/env python3
"""2756 W4中盘离场可成交性(事后诊断, 不改冻结规则, 纸面only不下单).
基座=2742修正口径(close_bs不复权价xPIT liqaShare分档), 中盘83笔候选.
冻结: h=1(入场en开盘买, 名义卖出en+1收盘), 带[0.96,0.97], rp60<=0.5,
信号s=en-1涨停且s-1未涨停, 主板非ST价>=3; 卖出顺延=名义卖日及以后
停牌/无行情(C非有限)或跌停代理(valid且R<=-9.5%)则顺延至首个可卖日收盘.
诊断: 顺延占比/天数分布/首因(停牌vs跌停代理, 封单不可见=未核实)/收益贡献
(事件层净收益, 扣0.5%, 整手仓位比例f; 名义日收盘为不可成交假设对照);
剔除顺延笔(用了未来离场信息, 不可交易, 仅诊断)后单槽种子0-29终值+五线
(L1中位>1.44,L2两段>1,L3 p10>1,L4随机增量>0.2,L5重抽p10>1)+代码末位奇偶分半.
三档成本0.25/0.5/1%, 主判0.5%. 试验数: 1冻结规则x(全83+剔顺延)x(全+奇+偶)
x3成本+bootstrap; 不扫阈值、不换分半. 累计已试精确数未核实.
门槛: 事后诊断分层默认formal_pass=0降级观察只写文件; 五线全过也须奇偶两半各5/5.
三文件SHA断言保留(同2742). 数据只读~/workspace/18w-work/三文件.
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
   by.setdefault(en,[]).append((i,x))
  return by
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
  _,_,entries=run(by,0.005,0); rc=random_ctrl(entries,terts,parity); bp,bm=boot(base['_facs'])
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
 return group

# ---- 2756 中盘离场顺延诊断 ----
mid_cand=[c for c in cand_new if c[3]==1]
print(f"MID2742 cand={len(mid_cand)} (任务口径应为83)")
assert len(mid_cand)==83, len(mid_cand)
rows=[]
for en,i,x,tert,cap,age in mid_cand:
 defer=x-(en+1); reasons=[]
 for t in range(en+1,x):
  if not np.isfinite(C[t,i]): reasons.append('susp_missing')
  elif valid[t,i] and R[t,i]<=-0.095: reasons.append('limitdown_proxy')
  else: reasons.append('other')
 px=O[en,i]; sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
 ret_act=f*(Cf[min(x,bnd),i]/px-1-0.005)
 ret_nom=f*(Cf[en+1,i]/px-1-0.005)
 rows.append(dict(entry=days[en],sym=syms[i],parity=int(syms[i][-1])%2,year=days[en][:4],
  nominal_sell=days[en+1],actual_sell=days[min(x,bnd)],defer=int(defer),
  first_reason=reasons[0] if reasons else 'none',reasons=reasons,
  hold_td=int(min(x,bnd)-en),cap_yi=round(cap,2) if cap else None,
  ret_net=round(float(ret_act),6),ret_nominal_hypo=round(float(ret_nom),6),
  defer_effect=round(float(ret_act-ret_nom),6),exit_capped=bool(x>bnd)))
def agg(rs):
 if not rs: return dict(n=0)
 rn=np.array([r['ret_net'] for r in rs]); de=np.array([r['defer_effect'] for r in rs])
 return dict(n=len(rs),share_of_83=round(len(rs)/83,4),
  defer_days=dict(sorted(Counter(r['defer'] for r in rs).items())),
  ret_net_sum=round(float(rn.sum()),4),ret_net_mean=round(float(rn.mean()),4),
  ret_net_med=round(float(np.median(rn)),4),win=round(float((rn>0).mean()),4),
  log_sum=round(float(np.log1p(np.clip(rn,-0.999,None)).sum()),4),
  defer_effect_sum=round(float(de.sum()),4),defer_effect_mean=round(float(de.mean()),4),
  hold_td_med=float(np.median([r['hold_td'] for r in rs])),
  hold_td_max=int(max(r['hold_td'] for r in rs)))
deferred=[r for r in rows if r['defer']>0]; nondef=[r for r in rows if r['defer']==0]
allagg=agg(rows); defagg=agg(deferred); nonagg=agg(nondef)
diag=dict(all=allagg,deferred=defagg,non_deferred=nonagg,
 defer_share=round(len(deferred)/83,4),
 defer_days_dist=dict(sorted(Counter(r['defer'] for r in rows).items())),
 defer_days_mean_all=round(float(np.mean([r['defer'] for r in rows])),4),
 defer_days_mean_deferred=round(float(np.mean([r['defer'] for r in deferred])),4) if deferred else None,
 defer_days_max=int(max(r['defer'] for r in rows)),
 first_reason_counts=dict(Counter(r['first_reason'] for r in rows)),
 deferred_day_reason_counts=dict(Counter(x for r in rows for x in r['reasons'])),
 by_first_reason={k:agg([r for r in rows if r['first_reason']==k]) for k in sorted(set(r['first_reason'] for r in rows))},
 by_defer_bucket={k:agg([r for r in rows if (r['defer']==0 if k=='0' else r['defer']==1 if k=='1' else r['defer']==2 if k=='2' else r['defer']>=3)]) for k in ('0','1','2','>=3')},
 by_year={y:dict(n=len([r for r in rows if r['year']==y]),
   deferred=len([r for r in deferred if r['year']==y]),
   defer_share=round(len([r for r in deferred if r['year']==y])/max(len([r for r in rows if r['year']==y]),1),4),
   ret_net_sum=round(float(sum(r['ret_net'] for r in rows if r['year']==y)),4),
   deferred_ret_net_sum=round(float(sum(r['ret_net'] for r in deferred if r['year']==y)),4))
  for y in sorted(set(r['year'] for r in rows))},
 by_parity={str(p):dict(n=len([r for r in rows if r['parity']==p]),
   deferred=len([r for r in deferred if r['parity']==p])) for p in (0,1)},
 contribution=dict(
  deferred_ret_sum_share_of_total=(round(defagg['ret_net_sum']/allagg['ret_net_sum'],4) if deferred and allagg['ret_net_sum']!=0 else None),
  deferred_log_sum_share_of_total=(round(defagg['log_sum']/allagg['log_sum'],4) if deferred and allagg['log_sum']!=0 else None),
  note='事件层等权求和(每笔整手f加权净收益), 非单槽复利贡献; 名义日收益为不可成交假设'),
 exit_capped_n=int(sum(r['exit_capped'] for r in rows)),
 deferred_rows=deferred)
print(f"DIAG defer={len(deferred)}/83 share={diag['defer_share']} dist={diag['defer_days_dist']} "
 f"max={diag['defer_days_max']} mean_all={diag['defer_days_mean_all']} mean_deferred={diag['defer_days_mean_deferred']}")
print(f"DIAG first_reason={diag['first_reason_counts']} deferred_day_reasons={diag['deferred_day_reason_counts']} exit_capped={diag['exit_capped_n']}")
print(f"DIAG all={json.dumps(allagg,ensure_ascii=False)}")
print(f"DIAG deferred={json.dumps(defagg,ensure_ascii=False)}")
print(f"DIAG non_deferred={json.dumps(nonagg,ensure_ascii=False)}")
print(f"DIAG by_first_reason={json.dumps(diag['by_first_reason'],ensure_ascii=False)}")
print(f"DIAG by_defer_bucket={json.dumps(diag['by_defer_bucket'],ensure_ascii=False)}")
print(f"DIAG by_year={json.dumps(diag['by_year'],ensure_ascii=False)} by_parity={json.dumps(diag['by_parity'])}")
print(f"DIAG contribution={json.dumps(diag['contribution'],ensure_ascii=False)}")
for r in deferred:
 print(f"DEFER_ROW {r['entry']} {r['sym']} nominal={r['nominal_sell']} actual={r['actual_sell']} defer={r['defer']} "
  f"first={r['first_reason']} reasons={r['reasons']} ret_net={r['ret_net']} hypo_nominal={r['ret_nominal_hypo']} effect={r['defer_effect']}")
# ---- 单槽: 全83 vs 剔顺延(事后信息, 诊断) ----
def run_block(cand_all,label):
 group=make_funcs(cand_all,TERT_NEW); grp=group((1,)); grp['odd']=group((1,),1); grp['even']=group((1,),0)
 for pn in ('full','odd','even'):
  h=grp if pn=='full' else grp[pn]; hb=h['costs']['0.005']
  print(f"{label} {pn} cand={h['cand']} entrydays={h['entrydays']} ntr_med={hb['ntr_med']:.0f} "
   f"med025={h['costs']['0.0025']['med']} med05={hb['med']} med10={h['costs']['0.01']['med']} p10={hb['p10']} p90={hb['p90']} dd={hb['dd']} ge2={hb['ge2']}/30 "
   f"seg={h['seg']} yearly={h['yearly']} weeks={h['weeks']} wk_t_vsEW={h['weekly_t_vsEW']} wk_t_vs0={h['weekly_t_vs0']} EW={h['EW']} "
   f"rand={h['rand_ctrl']} incr={h['rand_incr']} boot_p10={h['boot_p10']} boot_med={h['boot_med']} "
   f"ev_n={h['ev_n']} ev_mean={h['ev_mean']} ev_med={h['ev_med']} win={h['ev_win']} lines={h['lines_pass']}/5 {h['lines']}")
 return grp
incl=run_block(cand_new,'INCL83')
cand_excl=[c for c in cand_new if not (c[3]==1 and c[2]>c[0]+1)]
print(f"EXCL cand_mid={sum(1 for c in cand_excl if c[3]==1)} removed={83-sum(1 for c in cand_excl if c[3]==1)}")
excl=run_block(cand_excl,'EXCL_DEFERRED')
res=dict(meta=dict(task='2756 W4中盘离场顺延诊断',formal_pass=0,
 note='事后诊断分层(剔顺延用了未来离场信息, 不可交易); 默认降级观察只写文件, 不报过线候选',
 frozen='h=1,band[0.96,0.97],rp60<=0.5,2742修正中盘,扣0.5%主判,三档0.25/0.5/1%',
 trials='1 frozen W4 x (incl83+excl_deferred) x (full+odd+even) x 3 costs + bootstrap; no scan, no re-split; cumulative trials 未核实',
 unverified='跌停封单/排队不可见, 以valid且R<=-9.5%为跌停代理; 停牌以C非有限代理; 名义日收益为不可成交假设'),
 source_check=src,diag=diag,incl83=incl,excl_deferred=excl)
print(f"formal_pass=0 (diagnostic; excl full {excl['lines_pass']}/5 odd {excl['odd']['lines_pass']}/5 even {excl['even']['lines_pass']}/5; "
 f"incl full {incl['lines_pass']}/5 odd {incl['odd']['lines_pass']}/5 even {incl['even']['lines_pass']}/5)")
print("DONE")
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
