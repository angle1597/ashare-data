#!/usr/bin/env python3
"""2806 组合层面三线等权组合复核 (2026-12-14)
三线=W4中盘/62冷门R1/R2公告窄口(重构), 初始各1/3三槽并行不再平衡,
同seed终值均值. 复核2805 (0.5%中位1.6680/回撤-0.2622/周t1.811),
补: 三档成本组合终值/回撤/周t/两段/逐年, 五线映射(2737: L1中位>1.44
L2两段均>1 L3 p10>1 L4中位-主板等权1.3631>0.2 L5周收益bootstrap
500次/seed终值p10>1), 代码末位奇偶分半(每半三轨候选均按末位过滤后
重跑, 权重1/3固定不重估, 每半单独五线; L4对照仍全窗等权1.3631未分半,
明示). 与2737区别: 2737三袖套=R1周五池/R2两格50-50周再平衡/W4全宇宙,
周再平衡等权0.1396; 本项三线=W4中盘/62/R2单槽重构, 不再平衡.
诊断不合成新策略, 三槽不合单票纪律, formal_pass=0, 不报候选.
引擎逐字复用2805 (62锚2.3442/W4中盘锚2.5830 assert; R2重构协议差未核实).
试验数: 3冻结轨x30seedx3成本x(全集+奇偶两半)+组合/五线/bootstrap诊断,
无参数搜索不扫阈值不换分半. 累计已试精确数未核实.
"""
import hashlib, json, os, warnings
warnings.filterwarnings("ignore")
from datetime import datetime
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw
W='/home/hatch/workspace/18w-work'; DATA=W+'/data'; OUT=os.path.dirname(os.path.abspath(__file__))
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
assert sha(f'{DATA}/cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(f'{W}/bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
assert sha(f'{DATA}/fin_bs.csv.gz')=='a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e'
print("SHA 3 files OK")
d=np.load(f'{DATA}/cache_full5_v2.npz',allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in "OCHLV"]
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
di={x:i for i,x in enumerate(days)}
bs=np.load(f'{W}/bs_aligned_v2.npz',allow_pickle=True)
assert list(bs['days'])==days and list(bs['syms'])==syms
ISST=bs['isST'].astype(bool); RAW=bs['close_bs'].astype(float); AMTBS=bs['amt'].astype(float)
main=np.array([s[-6:][:3] in ('600','601','603','605','000','001','002','003') for s in syms])
assert main.all()
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.,R); valid=np.isfinite(C)&~bad
a,bnd=di["2021-01-04"],di["2026-11-30"]; nd=bnd-a+1
COSTS=(0.0025,0.005,0.01)
print(f"PANEL {days[0]}..{days[-1]} T={T} N={N} window {days[a]}..{days[bnd]} ndays={nd}")

# ================= 62轨 (1641引擎逐字) =================
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
 cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
amt_raw=rsum(np.where(traded&np.isfinite(AMTBS)&(AMTBS>0),AMTBS/100.0,0.0),20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
base_elig=traded&(nhist>=120)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&main&(~ISST)
elig=base_elig&np.isfinite(RAW)&(RAW>=3)&(amt_raw>0)
def pct_within(x,el):
 Pp=np.full_like(x,np.nan)
 for t in range(T):
  idx=np.where(el[t])[0]
  if len(idx)<300: continue
  o=np.argsort(np.argsort(x[t,idx])); Pp[t,idx]=(o+0.5)/len(idx)
 return Pp
P=np.cumprod(1+Rc,axis=0)
m_=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma
mask=elig&(pct_within(r20,elig)>0.6)&(pct_within(amt_raw,elig)<=0.2)&(pct_within(off60,elig)<=0.2)
cands62=[None]*T
for t in range(a,bnd):
 if not above[t-1]: continue
 idx=np.where(mask[t-1]&traded[t]&elig[t])[0]
 if len(idx): cands62[t]=idx
print(f"FUNNEL62 elig_days_med={np.median(elig[a:bnd].sum(1)):.0f} mask_days_med={np.median(mask[a:bnd].sum(1)):.0f} "
 f"gate_days={int(above[a:bnd].sum())}/{bnd-a} cand_entry_days={sum(c is not None for c in cands62)} "
 f"cand_stockdays={sum(len(c) for c in cands62 if c is not None)}")
def cold_run1(cands_):
 """1641 cold_run K=1, 另记录入场日/持仓日集合."""
 nc=len(COSTS); curves=[]; stats_l=[]
 for k in range(30):
  cap=np.full(nc,1.0); hold=-1; ent=0; exd=0; pend=-1; eq=np.zeros((nd,nc))
  ntr=att=blk=sub=nosub=0; entries=[]; holdset=set()
  for t in range(a,bnd+1):
   if hold>=0 and t>=exd and (traded[t,hold] and not dnS[t,hold] or t==bnd):
    r=P[t,hold]/P[ent,hold]-1; cap*=(1+r-np.array(COSTS)); hold=-1; ntr+=1
   if t<bnd and pend>=0 and traded[t,pend] and not luS[t,pend]:
    hold=pend; ent=t; exd=t+10; pend=-1; entries.append(t)
   if t<bnd and cands_[t] is not None and hold<0 and pend<0:
    cl=[int(i) for i in cands_[t]]
    rng=np.random.default_rng((k,t)); rng.shuffle(cl); i=cl[0]; att+=1
    rest=[j for j in cl[1:] if not luS[t,j]]
    if luS[t,i]:
     blk+=1
     if rest: pend=rest[0]; sub+=1
     else: nosub+=1
    else: hold=i; ent=t; exd=t+10; entries.append(t)
   if hold>=0: holdset.add(t)
   eq[t-a]=cap*(P[t,hold]/P[ent,hold]) if hold>=0 else cap
  curves.append(eq); stats_l.append(dict(ntr=ntr,att=att,blk=blk,sub=sub,nosub=nosub,
   entries=entries,holdset=holdset))
 return np.array(curves),stats_l
cur62,st62=cold_run1(cands62)
med62={str(c):round(float(np.median(cur62[:,-1,ci])),4) for ci,c in enumerate(COSTS)}
print(f"TRACK62 single med025={med62['0.0025']} med05={med62['0.005']} med10={med62['0.01']} "
 f"p10_05={np.percentile(cur62[:,-1,1],10):.4f} p90_05={np.percentile(cur62[:,-1,1],90):.4f} "
 f"entries_med={np.median([len(s['entries']) for s in st62]):.0f} att_med={np.median([s['att'] for s in st62]):.0f} "
 f"hold_days_med={np.median([len(s['holdset']) for s in st62]):.0f}")
assert abs(med62['0.005']-2.3442)<0.00005, med62
print("ANCHOR62 med05=2.3442 match=True (1641)")

# ================= W4中盘轨 (2751引擎逐字, 仅CAP_NEW) =================
fin=pd.read_csv(f'{DATA}/fin_bs.csv.gz',usecols=['code','pubDate','statDate','liqaShare'])
fin=fin[fin.liqaShare>0].copy(); fin['sym']=fin.code.str.replace('.','',regex=False)
fin=fin.sort_values(['pubDate','statDate']); sym_idx={s:i for i,s in enumerate(syms)}
liqa=np.full((T,N),np.nan); day_ord=np.array([datetime.strptime(x,'%Y-%m-%d').toordinal() for x in days])
for code,pub,liq in zip(fin.sym,fin.pubDate,fin.liqaShare):
 i=sym_idx.get(code)
 if i is None: continue
 po=datetime.strptime(str(pub)[:10],'%Y-%m-%d').toordinal()
 t=int(np.searchsorted(day_ord,po,side='right'))
 if t>=T: continue
 liqa[t,i]=liq
for t in range(1,T):
 mm=~np.isfinite(liqa[t]); liqa[t,mm]=liqa[t-1,mm]
CAP_NEW=np.full((T,N),np.nan); CAP_NEW[1:]=RAW[:-1]*liqa[1:]
def tertile(el,cap):
 tert=np.full(N,-1,dtype=int); ok=el&np.isfinite(cap)&(cap>0)
 if ok.sum()>=30:
  q1,q2=np.quantile(cap[ok],[1/3,2/3])
  tert[ok&(cap<=q1)]=0; tert[ok&(cap>q1)&(cap<=q2)]=1; tert[ok&(cap>q2)]=2
 return tert
Hx=pd.DataFrame(H).rolling(60,min_periods=1).max().values
Lx=pd.DataFrame(L).rolling(60,min_periods=1).min().values
RP60=(Cf-Lx)/np.maximum(Hx-Lx,1e-12)
LU=valid&(R>=0.095)
TT=np.full((T,N),-1,dtype=np.int8)
for s in range(a-1,bnd): TT[s]=tertile(main&valid[s]&~ISST[s]&(Cf[s]>=3),CAP_NEW[s])
cand=[]
for en in range(max(a,2),bnd):
 s=en-1
 ok=LU[s]&main&valid[s]&~ISST[s]&(Cf[s]>=3)&np.isfinite(RP60[s])&(RP60[s]<=0.5)&~LU[s-1]
 for i in np.where(ok)[0]:
  i=int(i)
  if not np.isfinite(O[en,i]) or O[en,i]<=0: continue
  if not (0.96<=O[en,i]/Cf[s,i]<=0.97): continue
  x=en+1
  while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
  if x>=T: continue
  cand.append(dict(en=en,i=i,x=x,s=s,tert=int(TT[s,i])))
mid=[c for c in cand if c['tert']==1]
print(f"FUNNELW4 cand={len(cand)} entrydays={len(set(c['en'] for c in cand))} mid={len(mid)} "
 f"mid_entrydays={len(set(c['en'] for c in mid))}")
assert len(cand)==247 and len(mid)==83
by={}
for c in mid: by.setdefault(c['en'],[]).append((c['i'],c['x']))
def w4_run(cost,seed,byd=None):
 byd=by if byd is None else byd
 rng=np.random.default_rng(seed); cap=1.0; eq=np.ones(nd); cur=None; free=-1
 entries=[]; holdset=set(); facs=[]
 for t in range(a,bnd+1):
  if cur and t>=cur[2]:
   i,en,x,px,f=cur; r=Cf[x,i]/px-1; cap*=(1+f*(r-cost)); facs.append(1+f*(r-cost)); free=x; cur=None
  if cur is None and t>free and t in byd and t<bnd:
   lst=byd[t]; i,x=lst[int(rng.choice(len(lst)))]; px=O[t,i]
   sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
   cur=(i,t,min(x,bnd),px,f); entries.append(t)
  if cur: holdset.add(t)
  eq[t-a]=cap*(1+cur[4]*(Cf[t,cur[0]]/cur[3]-1)) if cur else cap
 if cur:
  i,en,x,px,f=cur; r=Cf[bnd,i]/px-1; facs.append(1+f*(r-cost)); eq[-1]=cap*(1+f*(r-cost))
 return eq,entries,holdset,facs
curW=np.zeros((30,nd,3)); stW=[]
for ci,cost in enumerate(COSTS):
 for k in range(30):
  eq,en_,hs,facs=w4_run(cost,k); curW[k,:,ci]=eq
  if ci==1: stW.append(dict(entries=en_,holdset=hs,ntr=len(facs)))
medW={str(c):round(float(np.median(curW[:,-1,ci])),4) for ci,c in enumerate(COSTS)}
print(f"TRACKW4 mid med025={medW['0.0025']} med05={medW['0.005']} med10={medW['0.01']} "
 f"p10_05={np.percentile(curW[:,-1,1],10):.4f} p90_05={np.percentile(curW[:,-1,1],90):.4f} "
 f"entries_med={np.median([len(s['entries']) for s in stW]):.0f} ntr_med={np.median([s['ntr'] for s in stW]):.0f} "
 f"hold_days_med={np.median([len(s['holdset']) for s in stW]):.0f}")
assert abs(medW['0.005']-2.5830)<0.00005, medW
print("ANCHORW4 mid med05=2.5830 match=True (2751/2742)")

# ================= R2公告窄口 (ctrl_change+earn_up两格, 2389事件口径重构单槽) =================
# 本地无R2既有净值序列; 用2389 classified表+可买口径重构: en=signal_date开盘买,
# 持5日(en+5收盘卖, 跌停/停牌顺延), 单槽占用不新开, 同日多候选seed随机选1,
# 整手1万; 另算事件层日收益近似(活跃事件等权日收益, 成本按每事件0.5%在退出日
# 按活跃数均摊)作对照. 与1997锚(可成交5136笔/持5三档中位0.2637/0.1476/0.0460)
# 对照打印, 精确协议差异未核实.
import glob
ANN='/home/hatch/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified'
cls=pd.concat([pd.read_csv(f,dtype=str) for f in sorted(glob.glob(f'{ANN}/ann_classified_20??.csv'))],ignore_index=True)
sub=cls[cls.category.isin(['ctrl_change','earn_up'])].drop_duplicates(['code','signal_date'],keep='first')
code_idx={}
for i,s in enumerate(syms): code_idx.setdefault(s[-6:],i)
open_gap=np.full_like(C,np.nan); open_gap[1:]=O[1:]/Cf[:-1]-1
r2by={}; funnel=dict(raw2=len(sub),kept=0)
for code,sd in zip(sub.code,sub.signal_date):
 if sd not in di: continue
 en=di[sd]
 if en<a or en>bnd-5: continue
 i=code_idx.get(str(code).zfill(6))
 if i is None or not main[i] or ISST[en,i]: continue
 if not (np.isfinite(RAW[en-1,i]) and RAW[en-1,i]>=3): continue
 if not (traded[en,i] and np.isfinite(O[en,i]) and O[en,i]>0): continue
 if not (np.isfinite(open_gap[en,i]) and open_gap[en,i]<0.095): continue  # 剔涨停买不进
 x=en+5
 while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
 if x>=T: continue
 r2by.setdefault(en,[]).append((i,min(x,bnd))); funnel['kept']+=1
print(f"FUNNELR2 {funnel} entrydays={len(r2by)} (1997可成交5136笔对照, 协议差未核实)")
def r2_run(cost,seed,byd=None):
 byd=r2by if byd is None else byd
 rng=np.random.default_rng(seed); cap=1.0; eq=np.ones(nd); cur=None; free=-1; entries=[]
 for t in range(a,bnd+1):
  if cur and t>=cur[2]:
   i,en,x,px,f=cur; cap*=(1+f*(Cf[x,i]/px-1-cost)); free=x; cur=None
  if cur is None and t>free and t in byd and t<bnd:
   lst=byd[t]; i,x=lst[int(rng.choice(len(lst)))]; px=O[t,i]
   sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
   cur=(i,t,x,px,f); entries.append(t)
  eq[t-a]=cap*(1+cur[4]*(Cf[t,cur[0]]/cur[3]-1)) if cur else cap
 if cur:
  i,en,x,px,f=cur; eq[-1]=cap*(1+f*(Cf[bnd,i]/px-1-cost))
 return eq,entries
curR=np.zeros((30,nd,3)); stR=[]
for ci,cost in enumerate(COSTS):
 for k in range(30):
  eq,en_=r2_run(cost,k); curR[k,:,ci]=eq
  if ci==1: stR.append(en_)
medR={str(c):round(float(np.median(curR[:,-1,ci])),4) for ci,c in enumerate(COSTS)}
print(f"TRACKR2 single-slot med025={medR['0.0025']} med05={medR['0.005']} med10={medR['0.01']} "
 f"p10_05={np.percentile(curR[:,-1,1],10):.4f} p90_05={np.percentile(curR[:,-1,1],90):.4f} "
 f"entries_med={np.median([len(e) for e in stR]):.0f} (1997锚0.2637/0.1476/0.0460)")
# 事件层日收益近似 (0.5%): 活跃事件 en..x, 首日O->C, 其后C->C; 退出日扣cost/n_active
ev_daily=np.zeros(nd); 
for en,lst in r2by.items():
 for i,x in lst:
  for t in range(en,x+1):
   r=(Cf[t,i]/O[en,i]-1) if t==en else R[t,i]
   ev_daily[t-a]+=r
cnt=np.zeros(nd); exits=np.zeros(nd)
for en,lst in r2by.items():
 for i,x in lst:
  cnt[en-a:x-a+1]+=1; exits[x-a]+=1
ev_daily=np.where(cnt>0,ev_daily/np.maximum(cnt,1),0)-np.where(cnt>0,0.005*exits/np.maximum(cnt,1),0)
ev_curve=np.cumprod(1+ev_daily)
print(f"R2_EVENTLAYER approx terminal05={ev_curve[-1]:.4f} active_days={int((cnt>0).sum())}/{nd} "
 f"active_med={np.median(cnt[cnt>0]):.0f} daily_mean={ev_daily.mean():+.5f} (近似, 未核实)")

# ================= 等权组合复核 + 五线 + 奇偶分半 (诊断) =================
dts=days[a:bnd+1]
wk=pd.Series(dts).str[:4]+"-"+pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
groups=list(wk.groupby(wk).indices.values())
def weekly(cur):
 ext=np.hstack([np.ones((len(cur),1)),cur])
 return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in groups] for k in range(len(cur))])
TRACKS={'W4mid':curW,'cold62':cur62,'R2':curR}
print(f"WEEKS n={len(groups)} {wk.iloc[0]}..{wk.iloc[-1]} ndays={nd}")
ew_eq=np.cumprod(1+mret[a:bnd+1]); ew_w=weekly(ew_eq[None,:])[0]; EWTERM=float(ew_eq[-1])
print(f"EW terminal={EWTERM:.4f}")
def mdd(cur):
 ext=np.hstack([np.ones((len(cur),1)),cur])
 return float(np.median((ext/np.maximum.accumulate(ext,1)-1).min(1)))
def wk_t(cur):
 w=weekly(cur); t0=[]; tew=[]
 for k in range(len(cur)):
  for arr,acc in ((w[k],t0),(w[k]-ew_w,tew)):
   acc.append(arr.mean()/(arr.std(ddof=1)/np.sqrt(len(arr))) if arr.std()>0 else 0)
 return round(float(np.median(t0)),3),round(float(np.median(tew)),3)
def segyr(cur):
 out=[]
 for y0,y1 in [(2021,2023),(2024,2026)]+[(y,y) for y in range(2021,2027)]:
  idx=[i for i,x in enumerate(dts) if y0<=int(x[:4])<=y1]
  base=cur[:,idx[0]-1] if idx[0]>0 else np.ones(len(cur))
  out.append(round(float(np.median(cur[:,idx[-1]]/base)),4))
 return out
def boot_p10(cur,seed0=2806):
 w=weekly(cur); rng=np.random.default_rng(seed0); boots=[]
 for k in range(len(cur)):
  idx=rng.integers(0,len(w[k]),size=(500,len(w[k])))
  boots.append(np.prod(1+w[k][idx],axis=1))
 return round(float(np.percentile(np.concatenate(boots),10)),4)
def combo_stats(cur,label):
 t=cur[:,-1]; med=float(np.median(t)); sy=segyr(cur); bp=boot_p10(cur)
 lines=dict(L1=bool(med>1.44),L2=bool(sy[0]>1 and sy[1]>1),
  L3=bool(np.percentile(t,10)>1),L4=bool(med-EWTERM>0.2),L5=bool(bp>1))
 st=dict(med=round(med,4),p10=round(float(np.percentile(t,10)),4),
  p90=round(float(np.percentile(t,90)),4),mdd_med=round(mdd(cur),4),
  wk_t=wk_t(cur),seg_years=sy,boot_p10=bp,lines=lines,
  lines_pass=int(sum(lines.values())),incr_vs_ew=round(med-EWTERM,4))
 print(f"{label} med={st['med']:.4f} p10={st['p10']:.4f} p90={st['p90']:.4f} "
  f"mdd_med={st['mdd_med']:.4f} wk_t_vs0/vsEW={st['wk_t']} seg={sy[:2]} years={sy[2:]} "
  f"boot_p10={bp:.4f} incr_vs_ew={st['incr_vs_ew']:.4f} lines={st['lines_pass']}/5 {lines}")
 return st
res=dict(meta=dict(task='2806 三线等权组合复核 W4mid/cold62/R2 1/3不再平衡',
 formal_pass=0,
 note='诊断不合成新策略; 三槽不合单票纪律; 复核2805并补三档/两段/逐年/五线/奇偶分半; 与2737袖套与再平衡口径均不同; R2重构协议差未核实',
 trials='3 frozen tracks x30 seeds x3 costs x(full+odd+even) + combo/five-line/bootstrap; no scan; cumulative 未核实'),
 med={'W4mid':medW,'cold62':med62,'R2':medR},r2_funnel=funnel,
 r2_eventlayer_terminal05=round(float(ev_curve[-1]),4),ew_terminal=round(EWTERM,4),
 combo_by_cost={},tracks05={})
for ci,cost in enumerate(COSTS):
 combo=(curW[:,:,ci]+cur62[:,:,ci]+curR[:,:,ci])/3
 res['combo_by_cost'][str(cost)]=combo_stats(combo,f"COMBO cost={cost}")
 for name,cur in TRACKS.items():
  print(f"TRACK cost={cost} {name} med={np.median(cur[:,-1,ci]):.4f} mdd_med={mdd(cur[:,:,ci]):.4f} wk_t={wk_t(cur[:,:,ci])}")
  if cost==0.005:
   res['tracks05'][name]=dict(med=round(float(np.median(cur[:,-1,ci])),4),
    p10=round(float(np.percentile(cur[:,-1,ci],10)),4),p90=round(float(np.percentile(cur[:,-1,ci],90)),4),
    mdd_med=round(mdd(cur[:,:,ci]),4),wk_t=wk_t(cur[:,:,ci]),seg_years=segyr(cur[:,:,ci]))
   print(f"SEG {name}05 {segyr(cur[:,:,ci])}")
# 复核2805锚
c05=res['combo_by_cost']['0.005']
assert abs(c05['med']-1.6680)<0.00005 and abs(c05['mdd_med']+0.2622)<0.00005 and abs(c05['wk_t'][0]-1.811)<0.0005, c05
print("ANCHOR2805 combo med=1.6680 mdd=-0.2622 wk_t=1.811 match=True")
# 两两等权对照 (0.5%, 沿2805)
res['pairs05']={}
for x,y in [('W4mid','cold62'),('W4mid','R2'),('cold62','R2')]:
 c2=(TRACKS[x][:,:,1]+TRACKS[y][:,:,1])/2
 res['pairs05'][f'{x}+{y}']=dict(med=round(float(np.median(c2[:,-1])),4),
  mdd_med=round(mdd(c2),4),wk_t=wk_t(c2))
 print(f"PAIR {x}+{y} med={np.median(c2[:,-1]):.4f} mdd_med={mdd(c2):.4f} wk_t={wk_t(c2)}")
# ---- 奇偶分半: 三轨候选按代码末位过滤, 权重固定, 每半单独五线 ----
par=np.array([int(s[-1])%2 for s in syms])
res['halves']={}
for half,label in ((1,'odd'),(0,'even')):
 cands_h=[None]*T
 for t in range(T):
  if cands62[t] is not None:
   sel=cands62[t][par[cands62[t]]==half]
   if len(sel): cands_h[t]=sel
 cur62h,_=cold_run1(cands_h)
 by_h={}
 for c in mid:
  if par[c['i']]==half: by_h.setdefault(c['en'],[]).append((c['i'],c['x']))
 r2_h={en:[(i,x) for i,x in lst if par[i]==half] for en,lst in r2by.items()}
 r2_h={en:lst for en,lst in r2_h.items() if lst}
 print(f"HALF {label} funnel cold62_cand_days={sum(c is not None for c in cands_h)} "
  f"cold62_cand_stockdays={sum(len(c) for c in cands_h if c is not None)} "
  f"W4mid_cand={sum(len(v) for v in by_h.values())} W4mid_entrydays={len(by_h)} "
  f"R2_kept={sum(len(v) for v in r2_h.values())} R2_entrydays={len(r2_h)}")
 curWh=np.zeros((30,nd,3)); curRh=np.zeros((30,nd,3))
 for ci,cost in enumerate(COSTS):
  for k in range(30):
   curWh[k,:,ci]=w4_run(cost,k,by_h)[0]
   curRh[k,:,ci]=r2_run(cost,k,r2_h)[0]
 half_res=dict(track_med_by_cost={},combo_by_cost={})
 for name,cur in [('W4mid',curWh),('cold62',cur62h),('R2',curRh)]:
  half_res['track_med_by_cost'][name]={str(c):round(float(np.median(cur[:,-1,ci])),4) for ci,c in enumerate(COSTS)}
  print(f"HALF {label} TRACK {name} med025/05/10={[half_res['track_med_by_cost'][name][str(c)] for c in COSTS]} "
   f"mdd05={mdd(cur[:,:,1]):.4f} wk_t05={wk_t(cur[:,:,1])} seg05={segyr(cur[:,:,1])[:2]}")
 for ci,cost in enumerate(COSTS):
  combo_h=(curWh[:,:,ci]+cur62h[:,:,ci]+curRh[:,:,ci])/3
  half_res['combo_by_cost'][str(cost)]=combo_stats(combo_h,f"HALF {label} COMBO cost={cost}")
 res['halves'][label]=half_res
print("formal_pass=0 (诊断; 三槽不合单票纪律, 三轨降级/证伪, 事后组合不合成新策略不报候选; 五线/分半仅文件记录)")
print("DONE")
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
