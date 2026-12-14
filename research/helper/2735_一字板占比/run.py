#!/usr/bin/env python3
"""2735 涨停买不进真实比例: R1/W4入场日一字板/封死跳过率及乐观偏差 (纸面only).
与2651区别: 2651=全样本涨停信号次日封死6.30%; 本项只聚焦两条冻结规则的入场日:
 R1(2721冻结): 周五S9池->t+1涨停信号869->t+2开盘买, 分解869->783的跳过原因;
 W4(2722冻结代码): 前日首板等条件成立的带宽前信号->次日开盘[0.96,0.97]候选247,
   分解带宽前信号中一字/封死/带宽内/其他开盘占比.
定义: 一字=(H-L)/前收<=0.001且|O-C|/前收<=0.001(前复权价,相对容差;另报H==L精确计数作敏感性);
 一字涨停=一字且当日收盘涨幅>=阈值(非ST 9.5%/ST 4.8%, 入场日isST); 开盘封死=O/前收-1>=阈值.
 R1冻结跳过口径为固定9.5%(2721 entry_ok原样), 故ST一字/封死(4.8%~9.5%)可能残留在可交易内,
 单独量化为残留泄漏并算严格剔除版. W4带宽天然排除一切封死.
乐观偏差: 虚假成交版(naive)=把封死信号也按开盘价全额买入(现实买不进,仅诊断,永不判过线),
 与可执行版比终值/周均/每信号pp; R1另算现金稀释版(跳过信号按0收益计入周等权分母).
五线+奇偶分半只判可执行基格(R1同2721映射, W4同2722/1637口径); 两半都过才报过线.
试验数: 2冻结规则 + R1五版x3成本+现金稀释 + W4四版x3成本 + 随机/重抽/分半; 不扫阈值、不换分半.
数据 cache_full5_v2+bs_aligned_v2, SHA同2721断言.
"""
import hashlib, json, os
from collections import Counter, defaultdict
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
d=np.load(f'{DATA}/cache_full5_v2.npz')
O,C,H,L,V=(d[k].astype(float) for k in 'OCHLV')
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
di={x:i for i,x in enumerate(days)}
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms]); assert main.all()
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
jdx=np.arange(N)
lines=[]
def emit(s=''): lines.append(s); print(s)
def term(coh): return float(np.prod([1+c for c in coh])) if len(coh) else None
def tstat(a):
 a=np.asarray(a,float)
 return float(a.mean()/(a.std(ddof=1)/np.sqrt(len(a)))) if len(a)>1 and a.std(ddof=1)>0 else None
def r4(x): return None if x is None else round(float(x),4)
def r6(x): return None if x is None else round(float(x),6)
def grp_stats(rets):
 a=np.array(rets,float)
 if len(a)==0: return dict(n=0)
 return dict(n=int(len(a)),mean=r6(a.mean()),median=r6(np.median(a)),
  win=r4(np.mean(a>0)),p10=r6(np.percentile(a,10)),p90=r6(np.percentile(a,90)))
def classify(en,i):
 """入场日分类要素. prev=Cf[en-1]"""
 prev=Cf[en-1,i]; thr=0.048 if isST[en,i] else 0.095
 fin=np.isfinite(O[en,i]) and O[en,i]>0
 rel=(O[en,i]/prev-1) if fin else np.nan
 finohlc=all(np.isfinite(x[en,i]) for x in (O,C,H,L))
 yizi=bool(finohlc and (H[en,i]-L[en,i])/prev<=0.001 and abs(O[en,i]-C[en,i])/prev<=0.001)
 yizi_exact=bool(finohlc and H[en,i]==L[en,i])
 return dict(fin=bool(fin),rel=float(rel) if fin else None,thr=thr,yizi=yizi,
  yizi_exact=yizi_exact,yizi_lu=bool(yizi and R[en,i]>=thr),
  sealed=bool(fin and rel>=thr),sealed95=bool(fin and rel>=0.095))

# ================= R1 (2721冻结) =================
fridays=[t for t,x in enumerate(days) if datetime.strptime(x,'%Y-%m-%d').weekday()==4
         and x>='2021-01-01' and t>=40 and t+2+5<T]
r1_recs=[]; r1_pool={}; r1_bench={}
funnel=dict(fridays=len(fridays),pool=0,pool_tradable=0,sig=0,trades=0)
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
  bad=(~np.isfinite(C[ex,jdx]))|(R[ex,jdx]<=-0.095)
  if not bad.any(): break
  ex=np.where(bad,np.minimum(ex+1,T-1),ex)
 okc=np.isfinite(C[ex,jdx])&(R[ex,jdx]>-0.095)
 ok=entry_ok&okc&(ex>en)
 ret=C[ex,jdx]/O[en]-1
 funnel['pool']+=int(s9.sum()); funnel['pool_tradable']+=int((s9&ok).sum())
 funnel['sig']+=int((s9&t1lu).sum()); funnel['trades']+=int((s9&t1lu&ok).sum())
 if (s9&ok).any(): r1_pool[days[t]]=ret[s9&ok].astype(float)
 if (base&ok).any(): r1_bench[days[t]]=float(np.mean(ret[base&ok]))
 for i in np.where(s9&t1lu)[0]:
  cl=classify(en,i)
  exit_ok=bool(okc[i] and ex[i]>en)
  fict=float(ret[i]) if (cl['fin'] and exit_ok) else None
  # 冻结跳过原因(顺序漏斗, 与2721 entry_ok/okc一致)
  if not cl['fin']: cat='missing_open'
  elif cl['yizi_lu'] and cl['rel']>=0.095: cat='yizi_limitup_skip'
  elif cl['rel']>=0.095: cat='sealed_open_non_yizi_skip'
  elif cl['rel']<=-0.095: cat='open_limitdown_skip'
  elif O[en,i]>100: cat='lot_gt100_skip'
  elif not exit_ok: cat='exit_invalid_skip'
  else: cat='executable'
  assert (cat=='executable')==bool(ok[i]), (days[t],syms[i],cat)
  r1_recs.append(dict(friday=days[t],en=days[en],code=syms[i][-6:],cat=cat,
   ret=fict,exit_ok=exit_ok,**{k:cl[k] for k in ('yizi','yizi_exact','yizi_lu','sealed','sealed95','rel')}))
assert funnel['sig']==869 and funnel['trades']==783, funnel
r1_cat=Counter(r['cat'] for r in r1_recs)
r1_leak=[r for r in r1_recs if r['cat']=='executable' and (r['yizi_lu'] or r['sealed'])]
emit(f"R1_FUNNEL {json.dumps(funnel)}")
emit(f"R1_CATEGORIES {json.dumps(dict(r1_cat))} sum={sum(r1_cat.values())}")
for k,v in r1_cat.items(): emit(f"R1_CAT {k} n={v} share_of_869={v/869:.4%}")
emit(f"R1_OVERLAP yizi_any={sum(r['yizi'] for r in r1_recs)} yizi_exact_HL={sum(r['yizi_exact'] for r in r1_recs)} "
 f"yizi_lu_STaware={sum(r['yizi_lu'] for r in r1_recs)} sealed_STaware={sum(r['sealed'] for r in r1_recs)} "
 f"sealed95={sum(r['sealed95'] for r in r1_recs)} exec_residual_leak_yizi_or_sealed_STaware={len(r1_leak)}")
for nm,sel in [('executable',lambda r:r['cat']=='executable'),
  ('yizi_limitup_skip',lambda r:r['cat']=='yizi_limitup_skip'),
  ('sealed_non_yizi_skip',lambda r:r['cat']=='sealed_open_non_yizi_skip'),
  ('sealed_all_skip95',lambda r:r['cat'] in ('yizi_limitup_skip','sealed_open_non_yizi_skip')),
  ('all_skipped_fict',lambda r:r['cat']!='executable'),
  ('exec_residual_leak',lambda r:r in r1_leak)]:
 emit(f"R1_GROUP_RET {nm} {json.dumps(grp_stats([r['ret'] for r in r1_recs if sel(r) and r['ret'] is not None]))} "
      f"n_no_fict={sum(1 for r in r1_recs if sel(r) and r['ret'] is None)}")
# 逐年/两段分解
def yearly_table(recs,datekey,cats,label):
 out={}
 for y in sorted(set(r[datekey][:4] for r in recs)):
  sub=[r for r in recs if r[datekey][:4]==y]; c=Counter(r['cat'] for r in sub)
  sealed=c.get('yizi_limitup_skip',0)+c.get('sealed_open_non_yizi_skip',0)+c.get('yizi_limitup',0)+c.get('sealed_non_yizi',0)
  out[y]=dict(n=len(sub),cats=dict(c),sealed_n=int(sealed),sealed_share=r4(sealed/len(sub)) if sub else None)
  emit(f"{label}_YEAR {y} n={len(sub)} sealed={sealed} sealed_share={sealed/len(sub):.4%} cats={json.dumps(dict(c))}")
 for nm,cond in [('2021-23',lambda r:r[datekey]<'2024-01-01'),('2024-26',lambda r:r[datekey]>='2024-01-01')]:
  sub=[r for r in recs if cond(r)]; c=Counter(r['cat'] for r in sub)
  sealed=c.get('yizi_limitup_skip',0)+c.get('sealed_open_non_yizi_skip',0)+c.get('yizi_limitup',0)+c.get('sealed_non_yizi',0)
  out[nm]=dict(n=len(sub),cats=dict(c),sealed_n=int(sealed),sealed_share=r4(sealed/len(sub)))
  emit(f"{label}_SEG {nm} n={len(sub)} sealed={sealed} sealed_share={sealed/len(sub):.4%} cats={json.dumps(dict(c))}")
 return out
r1_yearly=yearly_table(r1_recs,'friday',r1_cat,'R1')

def r1_variant(sel,cost=0.005,seed=2735,cash_diluted=False):
 by=defaultdict(list); nsig=Counter(); nexe=Counter()
 for r in r1_recs:
  nsig[r['friday']]+=1
  if sel(r) and r['ret'] is not None:
   by[r['friday']].append(r['ret']); nexe[r['friday']]+=1
 fridays_v=sorted(nsig) if cash_diluted else sorted(by)
 wk=[]; bn=[]; ntr=0
 for f in fridays_v:
  rs=by.get(f,[]); ntr+=len(rs)
  if cash_diluted: wk.append((sum(rs)-len(rs)*cost)/nsig[f])
  else: wk.append(float(np.mean(rs))-cost)
  bn.append(r1_bench[f])
 wk=np.array(wk); bn=np.array(bn); tr=term(wk); bt=term(bn)
 seg={}; yearly={}
 for nm,cond in [('2021-23',lambda x:x<'2024-01-01'),('2024-26',lambda x:x>='2024-01-01')]:
  v=[w for f,w in zip(fridays_v,wk) if cond(f)]; seg[nm]=dict(weeks=len(v),terminal=r6(term(v)))
 for y in sorted(set(f[:4] for f in fridays_v)):
  v=[w for f,w in zip(fridays_v,wk) if f[:4]==y]; yearly[y]=dict(weeks=len(v),terminal=r6(term(v)))
 rng=np.random.default_rng(seed)
 idx=rng.integers(0,len(wk),size=(4000,len(wk))); bts=np.prod(1+wk[idx],axis=1)
 boot=dict(p10=r6(np.percentile(bts,10)),median=r6(np.percentile(bts,50)),p90=r6(np.percentile(bts,90)))
 eq=np.cumprod(1+wk); dd=float((eq/np.maximum.accumulate(eq)-1).min())
 exc=wk-bn
 lines5=dict(L1=bool(tr>bt),L2=bool(all(s['terminal']>1 for s in seg.values())),
  L3=bool(tstat(wk)>=2),L4=bool(tr-bt>0.2),L5=bool(boot['p10']>1))
 return dict(weeks=len(fridays_v),trades=int(ntr),weekly_net_mean=r6(wk.mean()),
  weekly_t=r4(tstat(wk)),excess_mean=r6(exc.mean()),excess_t=r4(tstat(exc)),
  terminal=r6(tr),bench_terminal=r6(bt),term_minus_bench=r6(tr-bt),max_dd=r4(dd),
  segments=seg,yearly=yearly,boot=boot,lines=lines5,lines_pass=int(sum(lines5.values())),
  _wk=wk,_fridays=fridays_v)
r1_defs={
 'exec_frozen':lambda r:r['cat']=='executable',
 'exec_strict_no_STleak':lambda r:r['cat']=='executable' and not (r['yizi_lu'] or r['sealed']),
 'naive_yizi_fill_FICT':lambda r:r['cat'] in ('executable','yizi_limitup_skip'),
 'naive_sealed_fill_FICT':lambda r:r['cat'] in ('executable','yizi_limitup_skip','sealed_open_non_yizi_skip'),
 'naive_all_finite_FICT':lambda r:r['ret'] is not None,
}
r1_vars={}
for nm,sel in r1_defs.items():
 r1_vars[nm]={str(c):r1_variant(sel,c,seed=2735+i) for i,c in enumerate((0.0025,0.005,0.01))}
 for c,st in r1_vars[nm].items():
  emit(f"R1_VAR {nm} cost={c} weeks={st['weeks']} trades={st['trades']} wk_mean={st['weekly_net_mean']} "
   f"wk_t={st['weekly_t']} term={st['terminal']} bench={st['bench_terminal']} maxDD={st['max_dd']} "
   f"seg={st['segments']['2021-23']['terminal']}/{st['segments']['2024-26']['terminal']} boot={json.dumps(st['boot'])} lines={st['lines_pass']}/5")
r1_cash={str(c):r1_variant(r1_defs['exec_frozen'],c,seed=2740+i,cash_diluted=True)
         for i,c in enumerate((0.0025,0.005,0.01))}
for c,st in r1_cash.items():
 emit(f"R1_VAR cash_diluted_skipped0 cost={c} weeks={st['weeks']} trades={st['trades']} wk_mean={st['weekly_net_mean']} "
  f"wk_t={st['weekly_t']} term={st['terminal']} bench={st['bench_terminal']} maxDD={st['max_dd']} lines={st['lines_pass']}/5")
r1_exec=r1_vars['exec_frozen']['0.005']
assert abs(r1_exec['terminal']-0.000715)<2e-6, r1_exec['terminal']
# 乐观偏差量化(0.5%)
for nm in ('naive_yizi_fill_FICT','naive_sealed_fill_FICT','naive_all_finite_FICT'):
 st=r1_vars[nm]['0.005']
 emit(f"R1_BIAS {nm} term_ratio_vs_exec={st['terminal']/r1_exec['terminal']:.4f} "
  f"wk_mean_diff_pp={(st['weekly_net_mean']-r1_exec['weekly_net_mean'])*100:.4f} "
  f"term_diff={st['terminal']-r1_exec['terminal']:.6f}")
st=r1_vars['exec_strict_no_STleak']['0.005']
emit(f"R1_BIAS strict_vs_frozen term_ratio={st['terminal']/r1_exec['terminal']:.4f} "
 f"wk_mean_diff_pp={(st['weekly_net_mean']-r1_exec['weekly_net_mean'])*100:.4f} leak_n={len(r1_leak)}")
# 同池随机对照(exec周, 同2721口径, 种子2735)
rng=np.random.default_rng(2735); REPS=1000; rand_terms=np.empty(REPS)
exec_weeks=[(f,[r['ret'] for r in r1_recs if r['friday']==f and r['cat']=='executable'])
            for f in r1_exec['_fridays']]
for rep in range(REPS):
 rand_terms[rep]=term([float(np.mean(rng.choice(r1_pool[f],size=len(rs),replace=False)))-0.005
                        for f,rs in exec_weeks])
r1_rand=dict(reps=REPS,seed=2735,term_p10=r6(np.percentile(rand_terms,10)),
 term_p50=r6(np.percentile(rand_terms,50)),term_p90=r6(np.percentile(rand_terms,90)),
 rule_percentile=r4(np.mean(rand_terms<r1_exec['terminal'])*100),
 p_random_ge_rule=r4((np.sum(rand_terms>=r1_exec['terminal'])+1)/(REPS+1)))
emit(f"R1_RANDOM_SAMEPOOL {json.dumps(r1_rand)}")
# 奇偶分半(exec)
r1_split={}
for parity,nm in ((1,'odd'),(0,'even')):
 st=r1_variant(lambda r,p=parity:r['cat']=='executable' and int(r['code'][-1])%2==p,0.005,seed=2750+parity)
 r1_split[nm]=st
 emit(f"R1_SPLIT {nm} weeks={st['weeks']} trades={st['trades']} wk_t={st['weekly_t']} term={st['terminal']} "
  f"bench={st['bench_terminal']} seg={st['segments']['2021-23']['terminal']}/{st['segments']['2024-26']['terminal']} "
  f"boot_p10={st['boot']['p10']} lines={st['lines_pass']}/5 {st['lines']}")
wk=r1_exec['_wk']
roll=np.array([term(wk[i:i+52]) for i in range(len(wk)-51)])
r1_roll=dict(window=52,n_windows=int(len(roll)),term_min=r6(roll.min()),term_p10=r6(np.percentile(roll,10)),
 term_median=r6(np.percentile(roll,50)),term_p90=r6(np.percentile(roll,90)),term_max=r6(roll.max()),
 share_gt1=r4(np.mean(roll>1)),last52=r6(roll[-1]))
emit(f"R1_ROLLING52 {json.dumps(r1_roll)}")

# ================= W4 (2722冻结代码) =================
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
bad=np.abs(R)>0.25; Rc=np.where(bad,0.,R); valid=np.isfinite(C)&~bad
Hx=pd.DataFrame(H).rolling(60,min_periods=1).max().values
Lx=pd.DataFrame(L).rolling(60,min_periods=1).min().values
RP60=(Cf-Lx)/np.maximum(Hx-Lx,1e-12)
a,bnd=di['2021-01-04'],di['2026-11-30']
m_=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
ew_eq=np.cumprod(1+mret[a:bnd+1]); EW=float(ew_eq[-1])
emit(f"W4_PANEL {days[0]}..{days[-1]} entry {days[a]}..{days[bnd]} EW={EW:.4f}")
w4_recs=[]
for en in range(max(a,2),bnd):
 ok=valid[en-1]&(R[en-1]>=0.095)&main&valid[en-1]&~isST[en-1]&(Cf[en-1]>=3) \
    &np.isfinite(RP60[en-1])&(RP60[en-1]<=0.5)&~(valid[en-2]&(R[en-2]>=0.095))
 for i in np.where(ok)[0]:
  cl=classify(en,i)
  x=en+1
  while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
  exit_ok=x<T
  fict=float(Cf[min(x,bnd),i]/O[en,i]-1) if (cl['fin'] and exit_ok) else None
  op=(O[en,i]/Cf[en-1,i]) if cl['fin'] else None
  if not cl['fin']: cat='missing_open'
  elif cl['yizi_lu']: cat='yizi_limitup'
  elif cl['sealed']: cat='sealed_non_yizi'
  elif 0.96<=op<=0.97: cat='in_band' if exit_ok else 'in_band_exit_invalid'
  elif op>0.97: cat='other_open_high'
  else: cat='other_open_low'
  w4_recs.append(dict(en=days[en],en_idx=int(en),code=syms[i][-6:],i=int(i),x=int(x),
   cat=cat,ret=fict,exit_ok=bool(exit_ok),op=r6(op) if op else None,
   **{k:cl[k] for k in ('yizi','yizi_exact','yizi_lu','sealed','sealed95','rel')}))
w4_cat=Counter(r['cat'] for r in w4_recs); NW=len(w4_recs)
emit(f"W4_PREBAND_SIGNALS n={NW} cats={json.dumps(dict(w4_cat))}")
for k,v in w4_cat.items(): emit(f"W4_CAT {k} n={v} share={v/NW:.4%}")
w4_sealed_n=w4_cat.get('yizi_limitup',0)+w4_cat.get('sealed_non_yizi',0)
emit(f"W4_SEALED_TOTAL n={w4_sealed_n} share={w4_sealed_n/NW:.4%} yizi_lu={w4_cat.get('yizi_limitup',0)} "
 f"yizi_any={sum(r['yizi'] for r in w4_recs)} yizi_exact_HL={sum(r['yizi_exact'] for r in w4_recs)} "
 f"in_band={w4_cat.get('in_band',0)} in_band_share={w4_cat.get('in_band',0)/NW:.4%}")
assert w4_cat.get('in_band',0)==247
for nm,sel in [('in_band',lambda r:r['cat']=='in_band'),
  ('yizi_limitup',lambda r:r['cat']=='yizi_limitup'),
  ('sealed_non_yizi',lambda r:r['cat']=='sealed_non_yizi'),
  ('sealed_all',lambda r:r['cat'] in ('yizi_limitup','sealed_non_yizi')),
  ('other_open_high',lambda r:r['cat']=='other_open_high'),
  ('other_open_low',lambda r:r['cat']=='other_open_low'),
  ('all_finite',lambda r:r['ret'] is not None)]:
 emit(f"W4_GROUP_RET1D {nm} {json.dumps(grp_stats([r['ret'] for r in w4_recs if sel(r) and r['ret'] is not None]))} "
      f"n_no_fict={sum(1 for r in w4_recs if sel(r) and r['ret'] is None)}")
w4_yearly=yearly_table(w4_recs,'en',w4_cat,'W4')
# 入场日层面: 有带宽候选的日 vs 只有封死/无带宽的日
by_day=defaultdict(list)
for r in w4_recs: by_day[r['en']].append(r)
day_band=sum(1 for v in by_day.values() if any(r['cat']=='in_band' for r in v))
day_sealed_only=sum(1 for v in by_day.values()
 if any(r['cat'] in ('yizi_limitup','sealed_non_yizi') for r in v)
 and not any(r['cat']=='in_band' for r in v))
emit(f"W4_DAYS signal_days={len(by_day)} days_with_band={day_band} days_sealed_but_no_band={day_sealed_only}")

def w4_by(sel,parity=None):
 by=defaultdict(list)
 for r in w4_recs:
  if sel(r) and r['exit_ok'] and (parity is None or int(r['code'][-1])%2==parity):
   by[r['en_idx']].append((r['i'],r['x']))
 return dict(by)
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
def w4_stats(by,cost=0.005,seeds=range(30)):
 terms=[];eqs=[];ntr=[];allfac=[]
 for s in seeds:
  eq,facs,_=w4_run(by,cost,s); terms.append(eq[-1]); eqs.append(eq); ntr.append(len(facs)); allfac.append(facs)
 terms=np.array(terms)
 dd=np.median([(eq/np.maximum.accumulate(eq)-1).min() for eq in eqs])
 return dict(med=r4(np.median(terms)),p10=r4(np.percentile(terms,10)),p90=r4(np.percentile(terms,90)),
  dd=r4(dd),ntr_med=float(np.median(ntr)),terms=terms,eqs=eqs,facs=allfac)
def w4_slices(by):
 seg={}
 for name,(s,e) in dict(seg21_23=('2021-01-04','2023-12-29'),seg24_26=('2024-01-02','2026-11-30')).items():
  aa,bb=di[s],di[e]; seg[name]=r4(np.median([w4_run(by,0.005,sd,aa,bb)[0][-1] for sd in range(30)]))
 yrs={}
 for y in range(2021,2027):
  ds=[i for i,x in enumerate(days) if x.startswith(str(y)) and a<=i<=bnd]
  yrs[str(y)]=r4(np.median([w4_run(by,0.005,sd,ds[0],ds[-1])[0][-1] for sd in range(30)]))
 return seg,yrs
def w4_weekly_t(eqs):
 wk={}
 for i in range(a,bnd+1):
  dt=pd.Timestamp(days[i]); wk.setdefault((dt.isocalendar()[0],dt.isocalendar()[1]),[]).append(i)
 idx=np.array([v[-1] for v in wk.values()])
 ew_w=np.diff(np.log(np.concatenate([[1.],ew_eq[idx-a]])))
 ts=[];ts0=[]
 for eq in eqs:
  w=np.diff(np.log(np.concatenate([[1.],eq[idx-a]])))
  for arr,acc in ((w-ew_w,ts),(w,ts0)):
   acc.append(arr.mean()/(arr.std(ddof=1)/np.sqrt(len(arr))) if arr.std()>0 else 0)
 return len(idx),r4(np.median(ts)),r4(np.median(ts0))
def w4_random(entries,parity=None):
 rng=np.random.default_rng(1000); terms=[]
 hm=np.ones(N,bool) if parity is None else np.array([int(s[-1])%2==parity for s in syms])
 for s in range(30):
  cap=1.0
  for en in entries:
   pool=np.where(main&hm&valid[en-1]&~isST[en-1]&(Cf[en-1]>=3)&np.isfinite(O[en])&(O[en]>0))[0]
   if len(pool)==0: continue
   i=int(rng.choice(pool)); px=O[en,i]; x=en+1
   while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
   if x>=T: continue
   sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
   cap*=(1+f*(Cf[min(x,bnd),i]/px-1-0.005))
  terms.append(cap)
 return r4(np.median(terms))
def w4_boot(facs_list):
 rng=np.random.default_rng(20261211); out=[]
 for facs in facs_list:
  f=np.array(facs)
  if len(f)==0: continue
  idx=rng.integers(0,len(f),size=(500,len(f))); out.append(np.prod(f[idx],axis=1))
 allv=np.concatenate(out)
 return r4(np.percentile(allv,10)),r4(np.median(allv)),r4(np.mean(allv<1))
def w4_full(sel,parity=None,label=''):
 by=w4_by(sel,parity); cand=sum(len(v) for v in by.values())
 st={c:w4_stats(by,c) for c in (0.0025,0.005,0.01)}
 seg,yrs=w4_slices(by); nw,tv,t0=w4_weekly_t(st[0.005]['eqs'])
 _,_,entries=w4_run(by,0.005,0); rc=w4_random(entries,parity)
 bp,bm,bf=w4_boot(st[0.005]['facs'])
 L=dict(L1=st[0.005]['med']>1.44,L2=seg['seg21_23']>1 and seg['seg24_26']>1,
  L3=st[0.005]['p10']>1,L4=st[0.005]['med']-rc>0.2,L5=bp>1)
 out=dict(cand=int(cand),entry_days=len(by),ntr_med=st[0.005]['ntr_med'],
  med={str(c):st[c]['med'] for c in st},p10=st[0.005]['p10'],p90=st[0.005]['p90'],
  dd=st[0.005]['dd'],seg=seg,yearly=yrs,weeks=nw,weekly_t_vsEW=tv,weekly_t_vs0=t0,
  EW=r4(EW),rand_ctrl=rc,rand_incr=r4(st[0.005]['med']-rc),boot_p10=bp,boot_med=bm,
  lines=L,lines_pass=int(sum(L.values())))
 emit(f"W4_VAR {label} cand={cand} entrydays={len(by)} ntr_med={st[0.005]['ntr_med']:.0f} "
  f"med025={st[0.0025]['med']} med05={st[0.005]['med']} med10={st[0.01]['med']} p10={st[0.005]['p10']} "
  f"p90={st[0.005]['p90']} dd={st[0.005]['dd']} seg={seg['seg21_23']}/{seg['seg24_26']} "
  f"years={json.dumps(yrs)} weeks={nw} wk_t_vsEW={tv} wk_t_vs0={t0} rand={rc} incr={out['rand_incr']} "
  f"boot_p10={bp} lines={out['lines_pass']}/5 {L}")
 return out
w4_exec=w4_full(lambda r:r['cat']=='in_band',label='exec_band')
assert abs(w4_exec['med']['0.005']-3.7996)<1e-4, w4_exec['med']
w4_naive_yizi=w4_full(lambda r:r['cat'] in ('in_band','yizi_limitup'),
 label='naive_yizi_fill_FICT')
w4_naive_sealed=w4_full(lambda r:r['cat'] in ('in_band','yizi_limitup','sealed_non_yizi'),
 label='naive_sealed_fill_FICT')
w4_naive_all=w4_full(lambda r:r['ret'] is not None,label='naive_all_open_FICT')
for nm,st in [('naive_yizi_fill_FICT',w4_naive_yizi),('naive_sealed_fill_FICT',w4_naive_sealed),('naive_all_open_FICT',w4_naive_all)]:
 emit(f"W4_BIAS {nm} med_ratio_vs_exec={st['med']['0.005']/w4_exec['med']['0.005']:.4f} "
  f"med_diff={st['med']['0.005']-w4_exec['med']['0.005']:.4f} cand={st['cand']} vs exec_cand={w4_exec['cand']}")
w4_split={}
for parity,nm in ((1,'odd'),(0,'even')):
 w4_split[nm]=w4_full(lambda r:r['cat']=='in_band',parity=parity,label=f'exec_split_{nm}')
formal=1 if (r1_exec['lines_pass']==5 and r1_split['odd']['lines_pass']==5
             and r1_split['even']['lines_pass']==5) else 0
formal_w4=1 if (w4_exec['lines_pass']==5 and w4_split['odd']['lines_pass']==5
                and w4_split['even']['lines_pass']==5) else 0
emit(f"FORMAL_PASS R1={formal} W4={formal_w4} overall={max(formal,formal_w4)} "
 f"(naive虚假成交版不判过线)")
emit("DONE")

def clean(o):
 if isinstance(o,dict): return {k:clean(v) for k,v in o.items() if not k.startswith('_')
  and k not in ('terms','eqs','facs')}
 if isinstance(o,(np.integer,)): return int(o)
 if isinstance(o,(np.floating,)): return float(o)
 if isinstance(o,(np.bool_,)): return bool(o)
 return o
res=dict(meta=dict(task='2735 一字板占比 R1/W4入场封死跳过率及乐观偏差',
 formal_pass=int(max(formal,formal_w4)),formal_R1=formal,formal_W4=formal_w4,
 diff_2651='2651全样本涨停信号次日封死6.30%; 本项只聚焦R1/W4冻结规则入场日跳过分解与虚假成交偏差',
 data=f'cache_full5_v2 {T}x{N} {days[0]}..{days[-1]} sha d302e4b9..1f1f605; bs_aligned_v2 sha 9da1f181..863acf',
 trials='2冻结规则+R1五版x3成本+现金稀释x3+W4四版x3成本+随机1000/30+重抽+奇偶分半; 不扫阈值不换分半'),
 r1=dict(funnel=funnel,categories=dict(r1_cat),yearly=r1_yearly,
  leak_n=len(r1_leak),variants=r1_vars,cash_diluted=r1_cash,random=r1_rand,
  split=r1_split,rolling=r1_roll),
 w4=dict(preband_n=NW,categories=dict(w4_cat),sealed_n=int(w4_sealed_n),yearly=w4_yearly,
  days=dict(signal_days=len(by_day),with_band=day_band,sealed_no_band=day_sealed_only),
  exec=w4_exec,naive_yizi=w4_naive_yizi,naive_sealed=w4_naive_sealed,naive_all=w4_naive_all,split=w4_split))
with open(f'{OUT}/results.json','w') as f: json.dump(clean(res),f,indent=2,ensure_ascii=False)
with open(f'{OUT}/output.txt','w') as f: f.write('\n'.join(lines)+'\n')
