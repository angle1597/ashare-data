#!/usr/bin/env python3
"""2742 W4中盘CAP口径修正版: 冻结W4(2722/2734)仅改分档市值口径, 纸面only不下单.
旧(2734): CAP_old[s]=C_qfq[s-1]*liqaShare[s]  (前复权价x原始股本, 水平失真)
新(2742): CAP_new[s]=close_bs[s-1]*liqaShare[s]
  close_bs = bs_aligned_v2.npz内baostock不复权收盘价(03_align_bs.py注明
  'daily_bs (baostock, unadjusted)'); liqaShare=fin_bs.csv.gz流通股本,
  pubDate<s最新一条(PIT,同2734). 价格/股本均信号日s之前已知.
源核实(本脚本打印): qfq/raw比值<=1、末日=1、close_bs覆盖率; 三文件SHA断言同2734.
其余全部冻结: 合格宇宙(main&valid&~isST&Cf>=3, 价>=3仍前复权口径未改, 明示),
三分位切点每信号日在合格宇宙上取1/3,2/3分位; W4信号/入场带[0.96,0.97]/单槽1万整手
种子0-29/再下一日收盘卖顺延; 五线同2722(L1中位>1.44,L2两段>1,L3 p10>1,
L4同档随机增量>0.2,L5交易因子重抽p10>1); 奇偶分半=代码末位; 三档成本.
旧口径同脚本复跑作复现对照(应与2734逐值一致), 新口径为本项判定对象.
试验数: 1冻结规则x2口径x(合并+3档+剔小盘)x3成本+每档奇偶分半+bootstrap;
不扫阈值、不换分半、不调参数. 累计已试精确数未核实.
门槛: 修正后中盘全样本5/5且奇偶两半各5/5才报过线候选; 否则降级观察只写文件.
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
res=dict(meta=dict(task='2742 W4中盘CAP口径修正版',formal_pass=0,
 cap_old='C_qfq[s-1]*liqaShare[s] (2734)',cap_new='close_bs[s-1]*liqaShare[s], close_bs=baostock unadjusted (03_align_bs.py注明), liqaShare pubDate<s PIT',
 trials='1 frozen W4 x 2 cap calibers x (pooled+3 tertiles+no_small) x 3 costs + odd/even split + bootstrap; no scan, no re-split; cumulative trials 未核实'),
 source_check=src,
 migration=dict(elig_old_to_new=mig.tolist(),elig_total=int(elig_tot),
  elig_changed_share=round(float(1-np.trace(mig)/max(elig_tot,1)),4),
  cand_old_to_new=cmig.tolist(),cand_both_classified=int(both_cls),
  cand_changed=int(both_cls-int(np.trace(cmig))),
  cand_cap_new_over_old=dict(median=round(float(np.median(dist)),4),p90=round(float(np.percentile(dist,90)),4),
   max=round(float(np.max(dist)),4),share_gt1p01=round(float(np.mean(np.array(dist)>1.01)),4))))
for tag,cand_all,TERT,cs_,cl_ in [('old_2734',cand_old,TERT_OLD,oc_s,oc_l),('new_2742',cand_new,TERT_NEW,nc_s,nc_l)]:
 cnt=Counter(c[3] for c in cand_all)
 print(f"{tag} funnel cand={len(cand_all)} tert small={cnt[0]} mid={cnt[1]} large={cnt[2]} unclassified={cnt[-1]} "
  f"stale400={sum(1 for c in cand_all if c[3]>=0 and c[5] is not None and c[5]>400)} cut_median_yi={cs_}/{cl_}")
 group=make_funcs(cand_all,TERT)
 block=dict(cand=len(cand_all),tert_counts=dict(small=cnt[0],mid=cnt[1],large=cnt[2],unclassified=cnt[-1]),
  cut_median_yi=dict(small_max=cs_,large_min=cl_),EW=round(float(ew_eq[-1]),4))
 for g,ts in dict(pooled=None,small=(0,),mid=(1,),large=(2,),no_small=(1,2)).items():
  grp=group(ts); grp['odd']=group(ts,1); grp['even']=group(ts,0)
  if ts is not None and len(ts)==1:
   cs=[c for c in cand_all if c[3]==ts[0]]
   grp['share_classified']=round(len(cs)/max(cnt[0]+cnt[1]+cnt[2],1),4)
   grp['cap_med_yi']=round(float(np.median([c[4] for c in cs if c[4] is not None])),2)
  block[g]=grp; b=grp['costs']['0.005']
  print(f"{tag} {g} cand={grp['cand']} entrydays={grp['entrydays']} ntr_med={b['ntr_med']:.0f} "
   f"med025={grp['costs']['0.0025']['med']} med05={b['med']} med10={grp['costs']['0.01']['med']} p10={b['p10']} p90={b['p90']} dd={b['dd']} "
   f"seg={grp['seg']} yearly={grp['yearly']} weeks={grp['weeks']} wk_t_vsEW={grp['weekly_t_vsEW']} wk_t_vs0={grp['weekly_t_vs0']} "
   f"EW={grp['EW']} rand={grp['rand_ctrl']} incr={grp['rand_incr']} boot_p10={grp['boot_p10']} "
   f"ev_n={grp['ev_n']} ev_mean={grp['ev_mean']} ev_med={grp['ev_med']} win={grp['ev_win']} lines={grp['lines_pass']}/5 {grp['lines']}")
  for pn in ('odd','even'):
   h=grp[pn]; hb=h['costs']['0.005']
   print(f"{tag} {g} {pn} cand={h['cand']} ntr_med={hb['ntr_med']:.0f} med025={h['costs']['0.0025']['med']} med05={hb['med']} "
    f"med10={h['costs']['0.01']['med']} p10={hb['p10']} dd={hb['dd']} seg={h['seg']} yearly={h['yearly']} rand={h['rand_ctrl']} "
    f"incr={h['rand_incr']} boot_p10={h['boot_p10']} lines={h['lines_pass']}/5 {h['lines']}")
 res[tag]=block
mid=res['new_2742']['mid']
formal=1 if (mid['lines_pass']==5 and mid['odd']['lines_pass']==5 and mid['even']['lines_pass']==5) else 0
res['meta']['formal_pass']=formal
print(f"formal_pass_corrected_mid={formal} (full {mid['lines_pass']}/5 odd {mid['odd']['lines_pass']}/5 even {mid['even']['lines_pass']}/5)")
print("DONE")
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
