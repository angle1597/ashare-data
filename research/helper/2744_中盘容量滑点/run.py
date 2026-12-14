#!/usr/bin/env python3
"""2744 W4中盘容量与滑点: 2734中盘83候选(冻结规则复刻) 成交额参与率 +
开盘入场滑点0.3/0.6/1%敏感(叠加0.5%成本) + 五线/奇偶分半. 纸面only.
中盘候选已2736审计降级观察(CAP前复权水平失真+事后选层), 本项只判可执行边界,
formal_pass恒0, 不包装过线. 不扫阈值/不换分半.
参与率: 订单额/成交额(amt, bs_aligned_v2, 元). 入场日全天amt为分母上界->
参与率为下界; 竞价时段成交额无字段, 未核实. 另报信号日前20日均amt(s-19..s).
滑点: 入场有效价=O[en]*(1+slip), 整手按有效价, 收益=Cf[x]/有效价-1-0.5%成本;
随机对照同滑点同成本. 五线同2722/2734映射."""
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
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool); amt=b['amt'].astype(float)
assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms]); assert main.all()
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.,R); valid=np.isfinite(C)&~bad
# PIT liqaShare + CAP (同2734)
fin=pd.read_csv(f'{DATA}/fin_bs.csv.gz',usecols=['code','pubDate','statDate','liqaShare'])
fin=fin[fin.liqaShare>0].copy(); fin['sym']=fin.code.str.replace('.','',regex=False)
fin=fin.sort_values(['pubDate','statDate']); sym_idx={s:i for i,s in enumerate(syms)}
liqa=np.full((T,N),np.nan)
day_ord=np.array([datetime.strptime(x,'%Y-%m-%d').toordinal() for x in days])
for code,pub,liq in zip(fin.sym,fin.pubDate,fin.liqaShare):
 i=sym_idx.get(code)
 if i is None: continue
 po=datetime.strptime(str(pub)[:10],'%Y-%m-%d').toordinal()
 t=int(np.searchsorted(day_ord,po,side='right'))
 if t>=T: continue
 liqa[t,i]=liq
for t in range(1,T):
 m=~np.isfinite(liqa[t]); liqa[t,m]=liqa[t-1,m]
CAP=np.full((T,N),np.nan); CAP[1:]=C[:-1]*liqa[1:]
def tertile(elig,cap):
 tert=np.full(N,-1,dtype=int); ok=elig&np.isfinite(cap)&(cap>0)
 if ok.sum()>=30:
  q1,q2=np.quantile(cap[ok],[1/3,2/3])
  tert[ok&(cap<=q1)]=0; tert[ok&(cap>q1)&(cap<=q2)]=1; tert[ok&(cap>q2)]=2
 return tert
Hx=pd.DataFrame(H).rolling(60,min_periods=1).max().values
Lx=pd.DataFrame(L).rolling(60,min_periods=1).min().values
RP60=(Cf-Lx)/np.maximum(Hx-Lx,1e-12)
a,bnd=di["2021-01-04"],di["2026-11-30"]
m_=main&np.isfinite(C)&(np.nan_to_num(V)>0)&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
ew_eq=np.cumprod(1+mret[a:bnd+1])
TERT_W=np.full((T,N),-1,dtype=np.int8)
for s in range(a-1,bnd):
 TERT_W[s]=tertile(main&valid[s]&~isST[s]&(Cf[s]>=3),CAP[s])
LU=valid&(R>=0.095)
cand=[]  # mid only: (en,i,x)
ncand_all=0
for en in range(max(a,2),bnd):
 s=en-1
 ok=LU[s]&main&valid[s]&~isST[s]&(Cf[s]>=3)&np.isfinite(RP60[s])&(RP60[s]<=0.5)&~LU[s-1]
 for i in np.where(ok)[0]:
  if not np.isfinite(O[en,i]) or O[en,i]<=0: continue
  op=O[en,i]/Cf[s,i]
  if not (0.96<=op<=0.97): continue
  x=en+1
  while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
  if x>=T: continue
  ncand_all+=1
  if TERT_W[s,i]==1: cand.append((en,int(i),x))
print(f"PANEL {days[0]}..{days[-1]} T={T} N={N} W4cand={ncand_all} mid={len(cand)} entrydays={len(set(c[0] for c in cand))} EW={ew_eq[-1]:.4f}")
assert ncand_all==247 and len(cand)==83, (ncand_all,len(cand))
res=dict(meta=dict(task='2744 W4 mid capacity+slippage',formal_pass=0,
 note='mid downgraded observation per 2736; capacity/slippage robustness only',
 trials='1 frozen mid rule x slip{0,0.3,0.6,1%} x (full+odd+even) five-lines + base 3 costs + participation grid; no scan/no re-split'))
# ---------- 参与率 ----------
def qstats(v):
 v=np.asarray([x for x in v if x is not None and np.isfinite(x)],float)
 if len(v)==0: return None
 return dict(n=int(len(v)),min=round(float(v.min()),6),p10=round(float(np.percentile(v,10)),6),
  median=round(float(np.median(v)),6),p90=round(float(np.percentile(v,90)),6),max=round(float(v.max()),6))
amt_en=[];amt_s=[];amt_20=[];amt_x=[];op_ratio=[]
for en,i,x in cand:
 s=en-1
 amt_en.append(amt[en,i] if np.isfinite(amt[en,i]) and amt[en,i]>0 else None)
 amt_s.append(amt[s,i] if np.isfinite(amt[s,i]) and amt[s,i]>0 else None)
 w=amt[s-19:s+1,i]; w=w[np.isfinite(w)&(w>0)]
 amt_20.append(float(w.mean()) if len(w)>=10 else None)
 amt_x.append(amt[x,i] if np.isfinite(amt[x,i]) and amt[x,i]>0 else None)
 op_ratio.append(O[en,i]/Cf[s,i])
res['amt_yuan']=dict(entry_day=qstats(amt_en),signal_day=qstats(amt_s),pre20_mean=qstats(amt_20),exit_day=qstats(amt_x))
for k,v in res['amt_yuan'].items(): print(f"AMT {k} {v}")
orders=[10000,100000,500000,1000000,5000000,10000000]
part={}
for denom_name,denom in [('entry_day',amt_en),('pre20_mean',amt_20),('exit_day',amt_x)]:
 part[denom_name]={}
 for od in orders:
  ps=[od/dn for dn in denom if dn]
  st=qstats(ps); pa=np.array(ps)
  st.update(share_gt1pct=round(float(np.mean(pa>0.01)),4),share_gt5pct=round(float(np.mean(pa>0.05)),4),
            share_gt10pct=round(float(np.mean(pa>0.10)),4))
  part[denom_name][str(od)]=st
  print(f"PART denom={denom_name} order={od} med={st['median']} p90={st['p90']} max={st['max']} gt1%={st['share_gt1pct']} gt5%={st['share_gt5pct']} gt10%={st['share_gt10pct']}")
res['participation']=part
# 容量: 参与率上限下可下单额
cap={}
for denom_name,denom in [('entry_day',amt_en),('pre20_mean',amt_20)]:
 cap[denom_name]={}
 for lim in (0.01,0.05,0.10):
  st=qstats([lim*dn for dn in denom if dn]); cap[denom_name][str(lim)]=st
  print(f"CAPACITY denom={denom_name} lim={lim} order_yuan min={st['min']} p10={st['p10']} med={st['median']} p90={st['p90']}")
res['capacity_order_yuan']=cap
# 开盘带位置
opr=np.array(op_ratio)
res['open_band']=dict(ratio=qstats(opr),
 share_le_0965=round(float(np.mean(opr<=0.965)),4),share_gt_0965=round(float(np.mean(opr>0.965)),4))
print(f"OPENBAND ratio={res['open_band']['ratio']} le0965={res['open_band']['share_le_0965']}")
for slip in (0.003,0.006,0.01):
 eff=opr*(1+slip)
 res['open_band'][f'eff_slip{slip}']=dict(share_gt097=round(float(np.mean(eff>0.97)),4),
  share_gt098=round(float(np.mean(eff>0.98)),4),share_ge100=round(float(np.mean(eff>=1.0)),4),
  eff_median=round(float(np.median(eff)),6))
 print(f"OPENBAND slip={slip} eff_med={np.median(eff):.6f} gt097={np.mean(eff>0.97):.4f} gt098={np.mean(eff>0.98):.4f} ge100={np.mean(eff>=1.0):.4f}")
# ---------- 单槽模拟 (滑点) ----------
def by_parity(parity=None):
 by={}
 for en,i,x in cand:
  if parity is not None and int(syms[i][-1])%2!=parity: continue
  by.setdefault(en,[]).append((i,x))
 return by
def run(by,cost,slip,seed,aa=None,bb=None):
 aa=a if aa is None else aa; bb=bnd if bb is None else bb
 rng=np.random.default_rng(seed); cap=1.0; eq=np.ones(bb-aa+1); cur=None; free=-1; facs=[]; entries=[]
 for t in range(aa,bb+1):
  if cur and t>=cur[2]:
   i,en,x,px,f=cur; r=Cf[x,i]/px-1; cap*=(1+f*(r-cost)); facs.append(1+f*(r-cost)); free=x; cur=None
  if cur is None and t>free and t in by and t<bb:
   lst=by[t]; i,x=lst[int(rng.choice(len(lst)))]; px=O[t,i]*(1+slip)
   sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
   cur=(i,t,min(x,bb),px,f); entries.append(t)
  eq[t-aa]=cap*(1+cur[4]*(Cf[t,cur[0]]/cur[3]-1)) if cur else cap
 if cur:
  i,en,x,px,f=cur; r=Cf[bb,i]/px-1; facs.append(1+f*(r-cost)); eq[-1]=cap*(1+f*(r-cost))
 return eq,facs,entries
wk_idx=[];_wk={}
for i in range(a,bnd+1):
 dt=pd.Timestamp(days[i]); _wk.setdefault((dt.isocalendar()[0],dt.isocalendar()[1]),[]).append(i)
wk_idx=np.array([v[-1] for v in _wk.values()])
ew_w=np.diff(np.log(np.concatenate([[1.],ew_eq[wk_idx-a]])))
def weekly_t(eqs):
 ts=[];ts0=[]
 for eq in eqs:
  w=np.diff(np.log(np.concatenate([[1.],eq[wk_idx-a]])))
  for arr,acc in ((w-ew_w,ts),(w,ts0)):
   acc.append(arr.mean()/(arr.std(ddof=1)/np.sqrt(len(arr))) if arr.std()>0 else 0)
 return len(wk_idx),round(float(np.median(ts)),3),round(float(np.median(ts0)),3)
def rand_ctrl(entries,parity,cost,slip):
 pools={}
 for en in set(entries):
  s=en-1
  pool=np.where(main&valid[s]&~isST[s]&(Cf[s]>=3)&np.isfinite(O[en])&(O[en]>0))[0]
  pool=np.array([i for i in pool if TERT_W[s,i]==1 and (parity is None or int(syms[i][-1])%2==parity)])
  pools[en]=pool
 rng=np.random.default_rng(1000); terms=[]
 for sd in range(30):
  cap=1.0
  for en in entries:
   pool=pools[en]
   if len(pool)==0: continue
   i=int(rng.choice(pool)); px=O[en,i]*(1+slip); x=en+1
   while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
   if x>=T: continue
   sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
   cap*=(1+f*(Cf[min(x,bnd),i]/px-1-cost))
  terms.append(cap)
 return round(float(np.median(terms)),4)
def boot(facs_list):
 rng=np.random.default_rng(20261211); out=[]
 for facs in facs_list:
  f=np.array(facs)
  if len(f)==0: continue
  idx=rng.integers(0,len(f),size=(500,len(f))); out.append(np.prod(f[idx],axis=1))
 allv=np.concatenate(out); return round(float(np.percentile(allv,10)),4),round(float(np.percentile(allv,50)),4)
def group(parity,slip,cost=0.005,with_slices=True):
 by=by_parity(parity); terms=[];eqs=[];ntr=[];allfac=[]
 for sd in range(30):
  eq,facs,_=run(by,cost,slip,sd); terms.append(eq[-1]); eqs.append(eq); ntr.append(len(facs)); allfac.append(facs)
 terms=np.array(terms)
 seg={}
 for name,(s,e) in dict(seg21_23=("2021-01-04","2023-12-29"),seg24_26=("2024-01-02","2026-11-30")).items():
  aa,bb=di[s],di[e]; seg[name]=round(float(np.median([run(by,cost,slip,sd,aa,bb)[0][-1] for sd in range(30)])),4)
 yrs={}
 if with_slices:
  for y in range(2021,2027):
   ds=[i for i,x in enumerate(days) if x.startswith(str(y)) and a<=i<=bnd]
   yrs[str(y)]=round(float(np.median([run(by,cost,slip,sd,ds[0],ds[-1])[0][-1] for sd in range(30)])),4)
 nw,tv,t0=weekly_t(eqs)
 _,_,entries=run(by,cost,slip,0); rc=rand_ctrl(entries,parity,cost,slip); bp,bm=boot(allfac)
 med=round(float(np.median(terms)),4)
 lines=dict(L1=bool(med>1.44),L2=bool(seg['seg21_23']>1 and seg['seg24_26']>1),
  L3=bool(np.percentile(terms,10)>1),L4=bool(med-rc>0.2),L5=bool(bp>1))
 ev=[]
 for en,i,x in cand:
  if parity is not None and int(syms[i][-1])%2!=parity: continue
  px=O[en,i]*(1+slip); sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
  ev.append(f*(Cf[min(x,bnd),i]/px-1-cost))
 ev=np.array(ev)
 return dict(cand=sum(len(v) for v in by.values()),entrydays=len(by),slip=slip,cost=cost,
  med=med,p10=round(float(np.percentile(terms,10)),4),p90=round(float(np.percentile(terms,90)),4),
  dd=round(float(np.median([(eq/np.maximum.accumulate(eq)-1).min() for eq in eqs])),4),
  ntr_med=float(np.median(ntr)),seg=seg,yearly=yrs,weeks=nw,weekly_t_vsEW=tv,weekly_t_vs0=t0,
  EW=round(float(ew_eq[-1]),4),rand_ctrl=rc,rand_incr=round(med-rc,4),boot_p10=bp,boot_med=bm,
  ev_n=int(len(ev)),ev_mean=round(float(ev.mean()),4),ev_med=round(float(np.median(ev)),4),
  ev_win=round(float(np.mean(ev>0)),4),lines=lines,lines_pass=int(sum(lines.values())))
res['scenarios']={}
for slip in (0.0,0.003,0.006,0.01):
 key=f'slip{slip}'
 full=group(None,slip); odd=group(1,slip,with_slices=False); even=group(0,slip,with_slices=False)
 res['scenarios'][key]=dict(full=full,odd=odd,even=even)
 for nm,g in [('full',full),('odd',odd),('even',even)]:
  print(f"SLIP {slip} {nm} cand={g['cand']} ntr_med={g['ntr_med']:.0f} med={g['med']} p10={g['p10']} p90={g['p90']} dd={g['dd']} seg={g['seg']} yearly={g['yearly']} wk_t_vsEW={g['weekly_t_vsEW']} wk_t_vs0={g['weekly_t_vs0']} rand={g['rand_ctrl']} incr={g['rand_incr']} boot_p10={g['boot_p10']} ev_mean={g['ev_mean']} ev_med={g['ev_med']} win={g['ev_win']} lines={g['lines_pass']}/5 {g['lines']}")
# 基线三档成本(无滑点, 复刻2734中盘)
res['base_costs']={}
for cost in (0.0025,0.005,0.01):
 g=group(None,0.0,cost=cost,with_slices=False)
 res['base_costs'][str(cost)]=g
 print(f"BASECOST {cost} med={g['med']} p10={g['p10']} p90={g['p90']} dd={g['dd']} seg={g['seg']} rand={g['rand_ctrl']} boot_p10={g['boot_p10']} lines={g['lines_pass']}/5")
# 滑点+成本等效总摩擦提示: slip1%+cost0.5% vs 纯成本1.5%(诊断)
g=group(None,0.0,cost=0.015,with_slices=False); res['diag_cost15']=g
print(f"DIAG purecost1.5% med={g['med']} p10={g['p10']} seg={g['seg']} lines={g['lines_pass']}/5")
print("formal_pass=0 (2736 downgrade; robustness only)")
print("DONE")
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
