#!/usr/bin/env python3
"""2737 三主线组合 R1+R2+R3(W4): 等权/风险平价, 相关矩阵, 组合回撤. 纸面only.
冻结定义全部复用既有报告, 不调参, 组合权重事前固定不优化:
 R1 (2721): 周五S9池(前40日涨停>=6且20日收益>=0, 主板3446 PIT非ST 价>=3 周五未涨停),
   t+1涨停组 t+2开盘买, en+5收盘卖(跌停/停牌顺延), 周队列等权, 净=毛均-成本.
 R2 (46号/topic-ann-narrow, 两格已证伪0/5): ctrl_change控股权变更 + earn_up业绩预增,
   PIT signal_date开盘买, en+5收盘卖顺延, 单槽1万整手, 空仓当日随机抽1(种子0-29);
   R2袖套=两格周收益50/50周再平衡(本项事前固定, 非原46号口径, 明示).
 R3=W4 (2722冻结): 前日首板涨停>=9.5% 前2日未涨停 rp60<=0.5 价>=3 非ST,
   次日开盘落前收[0.96,0.97]买 单槽1万整手同日随机抽1, 次日收盘卖跌停顺延.
组合: 共同窗2021-01-04..2026-11-30, 周频(ISO周末交易日锚)袖套收益;
 等权=三袖套周收益均值(周再平衡, 再平衡成本忽略未核实);
 风险平价权重=2021年周收益波动率倒数归一(事前固定公式, 2021为burn-in),
   2022-01起应用, 等权同窗对照; 权重不按终值优化, 成本档/分半共用同一权重.
种子: W4/R2两格各用种子0-29(同原报告), 同种子号配成一条组合路径, 共30条, 报中位/p10/p90.
五线(本项映射, 0.5%): L1终值中位>1.44 L2两段均>1 L3 p10>1
 L4终值中位-主板等权同窗终值>0.2 L5周收益bootstrap(500次/种子)终值p10>1.
奇偶分半: 代码末位奇/偶过滤三袖套全部交易后重跑, 每半单独五线;
 两半都5/5才报过线候选, 否则降级观察. 不换分半, 不扫阈值.
成本0.25/0.5/1%三档(袖套内每笔往返成本, 同原报告). T+1可执行口径同原报告.
R1日净值: 已完成队列复利 x 在持队列MTM(队列级, 顺延折入队列终值, 终端与2721一致性核对);
相邻队列重叠1日全仓复利为2721既有约定(隐含重叠日杠杆, 明示).
窗末截断: 入场>2026-11-30的R1队列不入共同窗; R2/W4在持仓位按窗末MTM不强平.
"""
import hashlib, json, glob, os
import numpy as np, pandas as pd
from datetime import datetime
W='/home/hatch/workspace/18w-work'; DATA=W+'/data'
ANN='/home/hatch/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann'
OUT=os.path.dirname(os.path.abspath(__file__))
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
assert sha(f'{DATA}/cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(f'{W}/bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
d=np.load(f'{DATA}/cache_full5_v2.npz'); O,C,H,L,V=(d[k].astype(float) for k in 'OCHLV')
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
di={x:i for i,x in enumerate(days)}
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([s[-6:][:3] in ('600','601','603','605','000','001','002','003') for s in syms])
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
jdx=np.arange(N); A,B=di['2021-01-04'],di['2026-11-30']
# 周锚
wk={}
for i in range(A,B+1):
 dt=datetime.strptime(days[i],'%Y-%m-%d'); iso=dt.isocalendar()
 wk.setdefault((iso[0],iso[1]),[]).append(i)
anchors=np.array([v[-1] for v in wk.values()]); anchor_dates=[days[i] for i in anchors]
def weekly_rets(eq_at_anchors):
 eq=np.asarray(eq_at_anchors,float)
 return eq/np.concatenate([[1.0],eq[:-1]])-1
# 主板等权对照(2722口径)
traded=np.isfinite(C)&(np.nan_to_num(V)>0); bad=np.abs(R)>0.25
Rc=np.where(bad,0.,R); valid=np.isfinite(C)&~bad
m_=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
ew_eq=np.cumprod(1+mret[A:B+1]); bench_wk=weekly_rets(ew_eq[anchors-A])
# ---------- R1 cohorts (2721 verbatim) ----------
fridays=[t for t,x in enumerate(days) if datetime.strptime(x,'%Y-%m-%d').weekday()==4
 and x>='2021-01-01' and t>=40 and t+2+5<T]
cohorts=[]; funnel_r1=dict(fridays=len(fridays),pool=0,sig=0,trades=0)
for t in fridays:
 en=t+2; ex0=en+5
 lu40=(R[t-40:t]>=np.where(isST[t-40:t],0.048,0.095)).sum(0)
 ret20=Cf[t]/Cf[t-20]-1
 base=np.isfinite(C[t])&(C[t]>=3)&(~isST[t])&(R[t]<0.095)
 s9=base&(lu40>=6)&np.isfinite(ret20)&(ret20>=0)
 t1lu=np.isfinite(C[t+1])&(R[t+1]>=np.where(isST[t+1],0.048,0.095))
 rel=O[en]/C[t+1]-1
 entry_ok=np.isfinite(O[en])&(rel>-0.095)&(rel<0.095)&(O[en]<=100)
 ex=np.full(N,ex0,dtype=np.int32)
 for _ in range(60):
  badx=(~np.isfinite(C[ex,jdx]))|(R[ex,jdx]<=-0.095)
  if not badx.any(): break
  ex=np.where(badx,np.minimum(ex+1,T-1),ex)
 okc=np.isfinite(C[ex,jdx])&(R[ex,jdx]>-0.095)
 ok=entry_ok&okc&(ex>en)
 ret=C[ex,jdx]/O[en]-1
 m=s9&t1lu&ok
 funnel_r1['pool']+=int(s9.sum()); funnel_r1['sig']+=int((s9&t1lu).sum()); funnel_r1['trades']+=int(m.sum())
 if m.sum() and en<=B:
  idx=np.where(m)[0]
  cohorts.append(dict(en=en,ex0=ex0,idx=idx,ret=ret[idx],
   codes=[syms[i][-6:] for i in idx],friday=days[t]))
def r1_weekly(cost,half=None):
 eq=[]
 for at in anchors:
  cap=1.0
  for c in cohorts:
   sel=np.ones(len(c['idx']),bool) if half is None else np.array([int(x[-1])%2==half for x in c['codes']])
   if not sel.any(): continue
   if at>=c['ex0']: cap*=1+float(np.mean(c['ret'][sel]))-cost
   elif at>=c['en']:
    ii=c['idx'][sel]; cap*=1+float(np.mean(Cf[at,ii]/O[c['en'],ii]-1))
  eq.append(cap)
 return weekly_rets(eq),eq[-1]
# ---------- R2 trades (46 verbatim) ----------
cls=pd.concat([pd.read_csv(f,dtype={'code':str},usecols=['code','signal_date','category','stage'])
 for f in sorted(glob.glob(f'{ANN}/classified/ann_classified_20??.csv'))],ignore_index=True)
code_idx={}
for i,s in enumerate(syms): code_idx.setdefault(s[-6:],i)
def exit_day(en,i,hold):
 ex=en+hold
 for _ in range(60):
  if ex>=T: return None
  if np.isfinite(C[ex,i]) and R[ex,i]>-0.095: return ex
  ex+=1
 return None
def r2_by_day(cat,half=None):
 sub=cls[cls.category==cat].copy(); raw=len(sub)
 sub=sub.dropna(subset=['signal_date']); sub['code6']=sub.code.astype(str).str.zfill(6)
 sub=sub.drop_duplicates(['code6','signal_date'],keep='first')
 by={}; buyable=0
 for _,row in sub.iterrows():
  sd=str(row.signal_date)[:10]
  if sd not in di or row.code6 not in code_idx: continue
  en=di[sd]; i=code_idx[row.code6]
  if half is not None and int(row.code6[-1])%2!=half: continue
  if en<1 or en+5>=T or en>B: continue
  prev,o=C[en-1,i],O[en,i]
  if not np.isfinite(prev) or prev<3 or isST[en,i]: continue
  if not np.isfinite(o) or o<=0: continue
  rel=o/prev-1
  if rel>=0.095 or rel<=-0.095: continue
  sh=int(10000//(o*100))*100
  if sh<=0: continue
  ex=exit_day(en,i,5)
  if ex is None: continue
  by.setdefault(en,[]).append((i,ex,o,sh*o/10000.0)); buyable+=1
 return by,dict(raw=int(raw),dedup=int(len(sub)),buyable=buyable,signal_days=len(by))
# ---------- W4 events (2722 verbatim) ----------
Hx=pd.DataFrame(H).rolling(60,min_periods=1).max().values
Lx=pd.DataFrame(L).rolling(60,min_periods=1).min().values
RP60=(Cf-Lx)/np.maximum(Hx-Lx,1e-12)
def w4_by_day(half=None):
 LU=valid&(R>=0.095); by={}
 hm=np.ones(N,bool) if half is None else np.array([int(s[-1])%2==half for s in syms])
 for en in range(max(A,2),B):
  ok=LU[en-1]&main&hm&valid[en-1]&~ISST_[en-1]&(Cf[en-1]>=3)&np.isfinite(RP60[en-1])&(RP60[en-1]<=0.5)
  ok&=~LU[en-2]  # 2722 verbatim: nolu=1 -> only en-2 checked
  lst=[]
  for i in np.where(ok)[0]:
   if not np.isfinite(O[en,i]) or O[en,i]<=0: continue
   op=O[en,i]/Cf[en-1,i]
   if not (0.96<=op<=0.97): continue
   x=en+1
   while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
   if x>=T: continue
   sh=int(10000//(O[en,i]*100))*100; f=sh*O[en,i]/10000 if sh>0 else 0.
   lst.append((int(i),x,float(O[en,i]),float(f)))
  if lst: by[en]=lst
 return by
ISST_=isST
def sleeve_weekly(by,cost,seed):
 """single-slot MTM daily eq -> weekly rets; entry day must be > prev exit (46/W4)."""
 rng=np.random.default_rng(seed); cap=1.0; cur=None; free=-1; eqd={}; ntr=0
 anchor_set=set(int(x) for x in anchors)
 for t in range(A,B+1):
  if cur and t>=cur[1]:
   i,ex,px,f=cur; cap*=1+f*(Cf[min(ex,B),i]/px-1-cost); free=ex; cur=None
  if cur is None and t>free and t in by and t<B:
   lst=by[t]; cur=lst[int(rng.integers(0,len(lst)))]; ntr+=1
  if t in anchor_set:
   eqd[t]=cap*(1+cur[3]*(Cf[t,cur[0]]/cur[2]-1)) if cur else cap
 eq=np.array([eqd[int(x)] for x in anchors])
 return weekly_rets(eq),eq[-1],ntr
# ---------- assemble ----------
def build(half=None):
 r2c,fc=r2_by_day('ctrl_change',half); r2e,fe=r2_by_day('earn_up',half); w4=w4_by_day(half)
 out={}
 for cost in (0.0025,0.005,0.01):
  r1,_=r1_weekly(cost,half)
  paths=[]
  for s in range(30):
   wc,_,nc=sleeve_weekly(r2c,cost,s); we,_,ne=sleeve_weekly(r2e,cost,s)
   ww,_,nw=sleeve_weekly(w4,cost,s)
   r2=0.5*wc+0.5*we
   paths.append(dict(R1=r1,R2=r2,R3=ww,ctrl=wc,earn=we,n=(nc,ne,nw)))
  out[cost]=paths
 return out,dict(ctrl=fc,earn=fe,w4_cand=int(sum(len(v) for v in w4.values())),
  w4_days=len(w4))
full,funnel=build(None)
# RP weights: 2021 inverse vol, median across seeds, from 0.5% full paths
burn=np.array([x<'2022-01-01' for x in anchor_dates])
vols=np.array([[p[k][burn].std(ddof=1) for k in ('R1','R2','R3')] for p in full[0.005]])
inv=1/np.median(vols,axis=0); rp_w=inv/inv.sum()
def combo_rets(paths,weights,mask=None):
 arr=[]
 for p in paths:
  r=sum(weights[j]*p[k] for j,k in enumerate(('R1','R2','R3')))
  arr.append(r[mask] if mask is not None else r)
 return arr
def stats(rets_list,dates,bench_rets,seed0=2737):
 terms=np.array([np.prod(1+r) for r in rets_list])
 eqs=[np.cumprod(1+r) for r in rets_list]
 dd=np.array([(e/np.maximum.accumulate(e)-1).min() for e in eqs])
 def segterm(cond):
  idx=np.array([cond(x) for x in dates])
  return float(np.median([np.prod(1+r[idx]) if idx.any() else np.nan for r in rets_list]))
 seg1=segterm(lambda x:x<'2024-01-01'); seg2=segterm(lambda x:x>='2024-01-01')
 yearly={y:round(segterm(lambda x,y=y:x[:4]==str(y)),4) for y in range(2021,2027)
  if any(x[:4]==str(y) for x in dates)}
 ts=[]; tes=[]
 for r in rets_list:
  for arr,acc in ((r,ts),(r-bench_rets,tes)):
   acc.append(arr.mean()/(arr.std(ddof=1)/np.sqrt(len(arr))) if arr.std(ddof=1)>0 else 0)
 rng=np.random.default_rng(seed0); boots=[]
 for r in rets_list:
  idx=rng.integers(0,len(r),size=(500,len(r))); boots.append(np.prod(1+r[idx],axis=1))
 boot=np.concatenate(boots); bp10=float(np.percentile(boot,10))
 bench_term=float(np.prod(1+bench_rets)); med=float(np.median(terms))
 lines=dict(L1=bool(med>1.44),L2=bool(seg1>1 and seg2>1),L3=bool(np.percentile(terms,10)>1),
  L4=bool(med-bench_term>0.2),L5=bool(bp10>1))
 roll=[]
 rmed=rets_list[int(np.argsort(terms)[len(terms)//2])]
 if len(rmed)>=52:
  roll=[float(np.prod(1+rmed[i:i+52])) for i in range(len(rmed)-51)]
 return dict(weeks=len(dates),term_med=round(med,4),term_p10=round(float(np.percentile(terms,10)),4),
  term_p90=round(float(np.percentile(terms,90)),4),maxdd_med=round(float(np.median(dd)),4),
  seg_pre2024=round(seg1,4),seg_2024plus=round(seg2,4),yearly=yearly,
  weekly_t_med=round(float(np.median(ts)),3),excess_t_med=round(float(np.median(tes)),3),
  bench_term=round(bench_term,4),incr_vs_bench=round(med-bench_term,4),
  boot_p10=round(bp10,4),lines=lines,lines_pass=int(sum(lines.values())),
  roll52=dict(n=len(roll),med=round(float(np.median(roll)),4) if roll else None,
   p10=round(float(np.percentile(roll,10)),4) if roll else None,
   share_gt1=round(float(np.mean(np.array(roll)>1)),4) if roll else None) if roll else None)
res=dict(meta=dict(task='2737 R1+R2+R3(W4) combo EW/RP',paper_only=True,
 window=f'{days[A]}..{days[B]}',weeks=len(anchors),funnel_r1=funnel_r1,funnel=funnel,
 r1_cohorts_in_window=len(cohorts),rp_weights=[round(float(x),4) for x in rp_w],
 sleeve_vol2021_med=[round(float(x),4) for x in np.median(vols,axis=0)],
 trials='2 weight schemes fixed ex ante (EW, inv-vol2021 RP) x3 costs x30 seeds + odd/even split; no weight optimization, no threshold scan'),
 sleeves={},combo={},split={})
lines_out=[]
def emit(s=''): lines_out.append(s); print(s,flush=True)
emit(f"2737 window={days[A]}..{days[B]} weeks={len(anchors)} burn2021_weeks={int(burn.sum())}")
emit(f"FUNNEL R1 {funnel_r1} cohorts_in_window={len(cohorts)} R2/W4 {json.dumps(funnel)}")
emit(f"RP weights R1/R2/R3={[round(float(x),4) for x in rp_w]} vol2021_med={[round(float(x),4) for x in np.median(vols,axis=0)]}")
# sleeve stats 0.5 + costs terminal
for cost in (0.0025,0.005,0.01):
 for k in ('R1','R2','R3','ctrl','earn'):
  terms=np.array([np.prod(1+p[k]) for p in full[cost]])
  res['sleeves'].setdefault(k,{})[str(cost)]=dict(term_med=round(float(np.median(terms)),4),
   p10=round(float(np.percentile(terms,10)),4),p90=round(float(np.percentile(terms,90)),4))
  emit(f"SLEEVE {k} cost={cost} term_med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f}")
# diagnostics (not judged, counted): sleeve weekly vol/maxDD @0.5; EW buy-and-hold (no rebal)
diag={}
for k in ('R1','R2','R3'):
 vols_k=[p[k].std(ddof=1) for p in full[0.005]]
 dds=[(np.cumprod(1+p[k])/np.maximum.accumulate(np.cumprod(1+p[k]))-1).min() for p in full[0.005]]
 diag[k]=dict(weekly_vol_med=round(float(np.median(vols_k)),4),maxdd_med=round(float(np.median(dds)),4))
bh=np.array([np.mean([np.prod(1+p[k]) for k in ('R1','R2','R3')]) for p in full[0.005]])
diag['EW_buyhold_term_med_05']=round(float(np.median(bh)),4)
res['diagnostics']=diag; emit(f"DIAG {json.dumps(diag)}")
# correlation weekly 0.5 median across seeds
pairs=[('R1','R2'),('R1','R3'),('R2','R3'),('ctrl','earn'),('R1','ctrl'),('R1','earn')]
corr={}
for x,y in pairs:
 cs=[np.corrcoef(p[x],p[y])[0,1] for p in full[0.005]]
 corr[f'{x}-{y}']=round(float(np.median(cs)),4)
res['corr_weekly_05']=corr; emit(f"CORR weekly@0.5 median-seed {json.dumps(corr)}")
post=~burn; post_dates=[x for x,m in zip(anchor_dates,post) if m]
for cost in (0.0025,0.005,0.01):
 ew=stats(combo_rets(full[cost],[1/3]*3),anchor_dates,bench_wk)
 ew22=stats(combo_rets(full[cost],[1/3]*3,post),post_dates,bench_wk[post])
 rp=stats(combo_rets(full[cost],rp_w,post),post_dates,bench_wk[post])
 res['combo'][str(cost)]=dict(EW_full=ew,EW_2022plus=ew22,RP_2022plus=rp)
 for nm,st in (('EW_full',ew),('EW_2022+',ew22),('RP_2022+',rp)):
  emit(f"COMBO {nm} cost={cost} weeks={st['weeks']} term_med={st['term_med']} p10={st['term_p10']} p90={st['term_p90']} maxDD_med={st['maxdd_med']} seg={st['seg_pre2024']}/{st['seg_2024plus']} wk_t={st['weekly_t_med']} exc_t={st['excess_t_med']} bench={st['bench_term']} incr={st['incr_vs_bench']} boot_p10={st['boot_p10']} lines={st['lines_pass']}/5 {st['lines']} yearly={st['yearly']} roll52={st['roll52']}")
# split half 0.5 (weights fixed from full)
formal={}
for half,label in ((1,'odd'),(0,'even')):
 paths_h,fun_h=build(half)
 ew=stats(combo_rets(paths_h[0.005],[1/3]*3),anchor_dates,bench_wk,seed0=2738+half)
 rp=stats(combo_rets(paths_h[0.005],rp_w,post),post_dates,bench_wk[post],seed0=2740+half)
 sl={}
 for k in ('R1','R2','R3'):
  terms=np.array([np.prod(1+p[k]) for p in paths_h[0.005]])
  sl[k]=round(float(np.median(terms)),4)
 res['split'][label]=dict(funnel=fun_h,sleeve_term_med_05=sl,EW_full=ew,RP_2022plus=rp)
 formal[label]=(ew['lines_pass'],rp['lines_pass'])
 emit(f"HALF {label} sleeve_term_med={sl} EW term={ew['term_med']} p10={ew['term_p10']} maxDD={ew['maxdd_med']} seg={ew['seg_pre2024']}/{ew['seg_2024plus']} lines={ew['lines_pass']}/5 | RP22 term={rp['term_med']} p10={rp['term_p10']} maxDD={rp['maxdd_med']} seg={rp['seg_pre2024']}/{rp['seg_2024plus']} lines={rp['lines_pass']}/5")
ew_full_pass=res['combo']['0.005']['EW_full']['lines_pass']
rp_pass=res['combo']['0.005']['RP_2022plus']['lines_pass']
formal_ew=1 if (ew_full_pass==5 and formal['odd'][0]==5 and formal['even'][0]==5) else 0
formal_rp=1 if (rp_pass==5 and formal['odd'][1]==5 and formal['even'][1]==5) else 0
res['formal_pass']=dict(EW=formal_ew,RP=formal_rp)
emit(f"FORMAL_PASS EW={formal_ew} RP={formal_rp} (full+odd+even all 5/5 required)")
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
with open(f'{OUT}/output.txt','w') as f: f.write('\n'.join(lines_out)+'\n')
print('DONE')
