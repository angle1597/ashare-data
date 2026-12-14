#!/usr/bin/env python3
"""2759 W4中盘入场日大盘涨跌分层(事后归因,不可交易): 纸面only不下单.
基座=base_2742_run.py(2742修正口径): 冻结W4 h=1(信号日s涨停且s-1未涨停,
rp60<=0.5,主板非ST价>=3),入场日en=s+1开盘/昨收 in [0.96,0.97]买入,
再下一日收盘卖(跌停/缺价顺延);中盘=信号日合格宇宙市值三分位中档,
CAP_new=close_bs[s-1]*liqaShare[s](不复权价xPIT流通股本,pubDate<s).
本项唯一新增: 中盘候选按入场日en主板等权涨跌mret[en]三分位分层.
mret[t]=Rc[t]在(main&有限价&量>0&非异常)上的均值(同2742 EW口径),
三分位切点取中盘候选mret[en]分布的1/3,2/3分位(候选层,非全交易日).
注意: mret[en]为入场日全天收盘对收盘涨跌,09:25/开盘买入时点不可知,
本项为事后归因诊断,不可交易,不改冻结规则.
每层: 事件层净收益(扣0.5%)+单槽1万整手种子0-29终值+五线
(L1中位>1.44,L2两段>1,L3 p10>1,L4同档随机增量>0.2,L5重抽p10>1)
+代码末位奇偶分半;成本三档0.25/0.5/1%,0.5%主判.
随机对照: 同入场日(seed0实际入场日)中盘合格池随机抽股同持有期.
试验数: 1冻结规则x(中盘合并+3层)x3成本+每组奇偶分半+bootstrap;
不扫阈值、不换分半、不调参数. 累计已试精确数未核实.
门槛: 事后归因默认formal_pass=0降级观察;即便五线全过且奇偶两半各5/5
也只作归因证据,不报可交易过线候选.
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
CAP_NEW=np.full((T,N),np.nan); CAP_NEW[1:]=close_bs[:-1]*liqa[1:]
print(f"PANEL {days[0]}..{days[-1]} T={T} N={N} fin_rows_used={n_fin} cap_new_valid={np.isfinite(CAP_NEW).mean():.4f}")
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
mret_n=np.array([int(m_[t].sum()) for t in range(T)])
ew_eq=np.cumprod(1+mret[a:bnd+1]); print(f"W4 window entry {days[a]}..{days[bnd]} EW={ew_eq[-1]:.4f} mret_n_med={int(np.median(mret_n[a:bnd+1]))}")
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
 tert,cuts,ncap=tertile(elig,CAP_NEW[s]); TERT[s]=tert
 if cuts: cs.append(cuts[0]/1e8); cl.append(cuts[1]/1e8)
print(f"CUT median yi new small_max={np.median(cs):.2f} large_min={np.median(cl):.2f}")
cand_all=[]
for en,i,x in cand_base:
 s=en-1
 cand_all.append((en,i,x,int(TERT[s,i]),
  float(CAP_NEW[s,i]/1e8) if np.isfinite(CAP_NEW[s,i]) else None))
cnt=Counter(c[3] for c in cand_all)
print(f"new_2742 funnel cand={len(cand_all)} tert small={cnt[0]} mid={cnt[1]} large={cnt[2]} unclassified={cnt[-1]}")
mid_cand=[c for c in cand_all if c[3]==1]
mr=np.array([mret[c[0]] for c in mid_cand])
q1,q2=np.quantile(mr,[1/3,2/3])
def qof(v): return 0 if v<=q1 else (1 if v<=q2 else 2)
# 扩展候选: (en,i,x,tert,cap_yi,mret_en,q)
cand_ext=[(en,i,x,t,cap,float(mret[en]),qof(mret[en])) for en,i,x,t,cap in mid_cand]
qc=Counter(c[6] for c in cand_ext)
print(f"MID n={len(cand_ext)} mret_en cuts q1={q1:.6f} q2={q2:.6f} counts low={qc[0]} mid={qc[1]} high={qc[2]} "
 f"mret_en mean={mr.mean():.6f} med={np.median(mr):.6f} min={mr.min():.6f} max={mr.max():.6f} "
 f"share_pos={np.mean(mr>0):.4f}")
for q in range(3):
 v=np.array([c[5] for c in cand_ext if c[6]==q])
 print(f"Q{q} n={len(v)} mret_en mean={v.mean():.6f} med={np.median(v):.6f} min={v.min():.6f} max={v.max():.6f} entrydays={len(set(c[0] for c in cand_ext if c[6]==q))}")
# 全窗口mret分布对照(仅描述,不作切点)
mw=mret[a:bnd+1]
print(f"MRET window n={len(mw)} mean={mw.mean():.6f} med={np.median(mw):.6f} q33={np.quantile(mw,1/3):.6f} q67={np.quantile(mw,2/3):.6f} share_pos={np.mean(mw>0):.4f}")
wk_idx=[]; _wk={}
for i in range(a,bnd+1):
 dt=pd.Timestamp(days[i]); _wk.setdefault((dt.isocalendar()[0],dt.isocalendar()[1]),[]).append(i)
wk_idx=np.array([v[-1] for v in _wk.values()])
ew_w=np.diff(np.log(np.concatenate([[1.],ew_eq[wk_idx-a]])))
def by_(q=None,parity=None):
 by={}
 for en,i,x,t,cap,mre,qq in cand_ext:
  if q is not None and qq!=q: continue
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
 roll={}
 for y0 in range(2021,2026):
  ds=[i for i,x in enumerate(days) if str(y0)<=x[:4]<=str(y0+1) and a<=i<=bnd]
  if ds: roll[f"{y0}-{y0+1}"]=round(float(np.median([run(by,0.005,sd,ds[0],ds[-1])[0][-1] for sd in range(30)])),4)
 return seg,yrs,roll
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
  pool=np.array([i for i in pool if TERT[s,i]==1])  # 同中盘档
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
def group(q=None,parity=None):
 by=by_(q,parity); cand=sum(len(v) for v in by.values())
 costs={str(c):stats(by,c) for c in (0.0025,0.005,0.01)}
 base=costs['0.005']; seg,yrs,roll=slices(by); nw,tv,t0=weekly_t(base['_eqs'])
 _,_,entries=run(by,0.005,0); rc=random_ctrl(entries,parity); bp,bm=boot(base['_facs'])
 lines=dict(L1=bool(base['med']>1.44),L2=bool(seg['seg21_23']>1 and seg['seg24_26']>1),
  L3=bool(base['p10']>1),L4=bool(base['med']-rc>0.2),L5=bool(bp is not None and bp>1))
 ev=[];gross=[];mre=[];mrx=[];exc=[]
 for en,i,x,t,cap,mre_v,qq in cand_ext:
  if q is not None and qq!=q: continue
  if parity is not None and int(syms[i][-1])%2!=parity: continue
  px=O[en,i]; sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
  r=Cf[min(x,bnd),i]/px-1
  ev.append(f*(r-0.005)); gross.append(r); mre.append(mre_v); mrx.append(float(mret[min(x,bnd)]))
  exc.append(r-((1+mre_v)*(1+mret[min(x,bnd)])-1))
 ev=np.array(ev);gross=np.array(gross);mre=np.array(mre);mrx=np.array(mrx);exc=np.array(exc)
 corr=float(np.corrcoef(gross,mre)[0,1]) if len(ev)>2 and mre.std()>0 else None
 beta=float(np.polyfit(mre,gross,1)[0]) if len(ev)>2 and mre.std()>0 else None
 return dict(cand=cand,entrydays=len(by),
  costs={c:{k:v for k,v in st.items() if not k.startswith('_')} for c,st in costs.items()},
  seg=seg,yearly=yrs,rolling2y=roll,weeks=nw,weekly_t_vsEW=tv,weekly_t_vs0=t0,EW=round(float(ew_eq[-1]),4),
  rand_ctrl=rc,rand_incr=round(base['med']-rc,4),boot_p10=bp,boot_med=bm,
  ev_n=int(len(ev)),ev_mean=round(float(ev.mean()),4) if len(ev) else None,
  ev_med=round(float(np.median(ev)),4) if len(ev) else None,
  ev_win=round(float(np.mean(ev>0)),4) if len(ev) else None,
  gross_mean=round(float(gross.mean()),4) if len(ev) else None,
  mret_en_mean=round(float(mre.mean()),4) if len(ev) else None,
  mret_en_med=round(float(np.median(mre)),4) if len(ev) else None,
  mret_exit_mean=round(float(mrx.mean()),4) if len(ev) else None,
  excess_vs_mktwin_mean=round(float(exc.mean()),4) if len(ev) else None,
  excess_vs_mktwin_med=round(float(np.median(exc)),4) if len(ev) else None,
  corr_gross_mret_en=round(corr,4) if corr is not None else None,
  beta_gross_on_mret_en=round(beta,4) if beta is not None else None,
  lines=lines,lines_pass=int(sum(lines.values())))
res=dict(meta=dict(task='2759 W4中盘入场日大盘涨跌三分位分层(事后归因不可交易)',formal_pass=0,
 note='mret[en]入场日全天涨跌买入时点不可知;事后归因默认降级观察,不报可交易过线候选',
 mret_def='main&finite&vol>0&~bad universe Rc mean; cuts=candidate mret[en] 1/3,2/3 quantiles',
 cuts=dict(q1=round(float(q1),6),q2=round(float(q2),6)),
 trials='1 frozen W4 mid x (pooled+3 mret strata) x 3 costs + odd/even split + bootstrap; no scan, no re-split; cumulative trials 未核实'),
 funnel=dict(cand=len(cand_all),tert=dict(small=cnt[0],mid=cnt[1],large=cnt[2],unclassified=cnt[-1]),
  mid_q_counts=dict(low=qc[0],mid=qc[1],high=qc[2]),EW=round(float(ew_eq[-1]),4)))
for g,q in dict(mid_all=None,q_low=0,q_mid=1,q_high=2).items():
 grp=group(q); grp['odd']=group(q,1); grp['even']=group(q,0); res[g]=grp
 b=grp['costs']['0.005']
 print(f"{g} cand={grp['cand']} entrydays={grp['entrydays']} ntr_med={b['ntr_med']:.0f} "
  f"med025={grp['costs']['0.0025']['med']} med05={b['med']} med10={grp['costs']['0.01']['med']} p10={b['p10']} p90={b['p90']} dd={b['dd']} ge2={b['ge2']}/30 "
  f"seg={grp['seg']} yearly={grp['yearly']} roll2y={grp['rolling2y']} weeks={grp['weeks']} wk_t_vsEW={grp['weekly_t_vsEW']} wk_t_vs0={grp['weekly_t_vs0']} "
  f"EW={grp['EW']} rand={grp['rand_ctrl']} incr={grp['rand_incr']} boot_p10={grp['boot_p10']} boot_med={grp['boot_med']} "
  f"ev_n={grp['ev_n']} ev_mean={grp['ev_mean']} ev_med={grp['ev_med']} win={grp['ev_win']} gross_mean={grp['gross_mean']} "
  f"mret_en_mean={grp['mret_en_mean']} mret_en_med={grp['mret_en_med']} mret_exit_mean={grp['mret_exit_mean']} "
  f"excess_mean={grp['excess_vs_mktwin_mean']} excess_med={grp['excess_vs_mktwin_med']} corr={grp['corr_gross_mret_en']} beta={grp['beta_gross_on_mret_en']} "
  f"lines={grp['lines_pass']}/5 {grp['lines']}")
 for pn in ('odd','even'):
  h=grp[pn]; hb=h['costs']['0.005']
  print(f"{g} {pn} cand={h['cand']} entrydays={h['entrydays']} ntr_med={hb['ntr_med']:.0f} med025={h['costs']['0.0025']['med']} med05={hb['med']} "
   f"med10={h['costs']['0.01']['med']} p10={hb['p10']} p90={hb['p90']} dd={hb['dd']} seg={h['seg']} yearly={h['yearly']} rand={h['rand_ctrl']} "
   f"incr={h['rand_incr']} boot_p10={h['boot_p10']} ev_mean={h['ev_mean']} ev_med={h['ev_med']} win={h['ev_win']} "
   f"mret_en_mean={h['mret_en_mean']} excess_mean={h['excess_vs_mktwin_mean']} lines={h['lines_pass']}/5 {h['lines']}")
print("formal_pass=0 (事后归因降级观察,不报可交易过线候选)")
print("DONE")
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
