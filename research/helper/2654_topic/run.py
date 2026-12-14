#!/usr/bin/env python3
"""2654 R1 parameter-neighbourhood stability heat table (diagnostic, paper only).
R1 frozen definition (from helper2649 / 43_pool_split_tradable_prereg 2026-12-11):
 Friday pool S9: main-board, PIT non-ST, C>=3, R<9.5%, lu40>=6 (limit-ups in prior
 40d, ST 4.8%/non-ST 9.5%), ret20>=0; t+1 limit-up; buy t+2 open (skip sealed/
 missing open, 100-share lot vs 10000); exit en+5 close, defer missing/limit-down.
Grid (pre-stated here, no search beyond it): each key threshold at -40/-20/0/+20/+40%
 one-at-a-time: lu_win 24/32/40/48/56, lu_cnt 4/5/6/7/8 (integer approx -33/-17/+17/+33%),
 ret_win 12/16/20/24/28, ret_thr -4/-2/0/+2/+4pp (0 base: pp steps, % undefined),
 hold 3/4/5/6/7, price_min 1.8/2.4/3.0/3.6/4.2. Plus 2D heat lu_cnt x ret_thr (25 cells).
Full sample Fridays 2021-01-01.. (exit within data), weekly equal-weight, cost 0.5%
 (base also 0.25/1%). Terminal median/p10/p90 = bootstrap weekly resample 4000x.
Five lines (2649 mapping, segments 2021-23/2024-26): L1 term>bench gross, L2 both
 segments>1, L3 weekly t>=2, L4 term-bench>0.2, L5 boot p10>1. Any 5/5 cell must
 pass code-last-digit odd/even split-half each 5/5 to be called passing; else obs.
Spike test: base terminal vs +/-20% neighbours median/max, base rank in grid,
 share of cells term>1 and term>bench.
"""
import hashlib, json, os, itertools
import numpy as np
from datetime import datetime
W='/home/hatch/workspace/18w-work'; DATA=W+'/data'; OUT=os.path.dirname(os.path.abspath(__file__))
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
assert sha(f'{DATA}/cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(f'{W}/bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
d=np.load(f'{DATA}/cache_full5_v2.npz'); O,C=d['O'].astype(float),d['C'].astype(float)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms]); assert main.all()
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
LU=(R>=np.where(isST,0.048,0.095)).astype(np.int32)
LUcum=np.vstack([np.zeros((1,N),np.int32),np.cumsum(LU,axis=0)])
fridays=[t for t,x in enumerate(days) if datetime.strptime(x,'%Y-%m-%d').weekday()==4
         and x>='2021-01-01' and t>=56 and t+2+7<T]
F=len(fridays); jdx=np.arange(N)
parity=np.array([int(s[-1])%2 for s in syms])
# precompute per-friday features
lu_cnt={w:np.stack([LUcum[t]-LUcum[t-w] for t in fridays]) for w in (24,32,40,48,56)}
ret_w={w:np.stack([Cf[t]/Cf[t-w]-1 for t in fridays]) for w in (12,16,20,24,28)}
Ct=np.stack([C[t] for t in fridays]); base0=np.stack([
 np.isfinite(C[t])&(~isST[t])&(R[t]<0.095) for t in fridays])
t1lu=np.stack([np.isfinite(C[t+1])&(R[t+1]>=np.where(isST[t+1],0.048,0.095)) for t in fridays])
entry_ok=np.zeros((F,N),bool); lot_ok=np.zeros((F,N),bool)
for k,t in enumerate(fridays):
 en=t+2; rel=O[en]/C[t+1]-1
 entry_ok[k]=np.isfinite(O[en])&(rel>-0.095)&(rel<0.095)
 lot_ok[k]=np.isfinite(O[en])&(O[en]<=100.0)  # >=100 shares within 10000
def defer_close(ex):
 ex=ex.copy()
 for _ in range(60):
  bad=(~np.isfinite(C[ex,jdx]))|(R[ex,jdx]<=-0.095)
  if not bad.any(): break
  ex=np.where(bad,np.minimum(ex+1,T-1),ex)
 return ex,(np.isfinite(C[ex,jdx])&(R[ex,jdx]>-0.095))
# per hold: trade return matrix, exit ok, bench weekly gross (base price>=3)
hold_ret={}; hold_ok={}; bench={}
for h in (3,4,5,6,7):
 rr=np.full((F,N),np.nan); ok=np.zeros((F,N),bool); bn=[]
 for k,t in enumerate(fridays):
  en=t+2; ex0=en+h
  ex,okc=defer_close(np.full(N,ex0,dtype=np.int32))
  ok[k]=okc&(ex>en)
  with np.errstate(invalid='ignore',divide='ignore'):
   rr[k]=C[ex,jdx]/O[en]-1
  bm=base0[k]&(Ct[k]>=3)&entry_ok[k]&ok[k]&np.isfinite(C[ex0])
  bn.append(float(np.mean(C[ex0,bm]/O[en,bm]-1)) if bm.sum() else np.nan)
 hold_ret[h]=rr; hold_ok[h]=ok; bench[h]=np.array(bn)

BASE=dict(lu_win=40,lu_cnt=6,ret_win=20,ret_thr=0.0,hold=5,price=3.0)
GRID=dict(lu_win=[24,32,40,48,56],lu_cnt=[4,5,6,7,8],ret_win=[12,16,20,24,28],
          ret_thr=[-0.04,-0.02,0.0,0.02,0.04],hold=[3,4,5,6,7],price=[1.8,2.4,3.0,3.6,4.2])
def weekly(p,par=None):
 """returns list of (friday, gross_ret, bench_gross, ntrades), funnel dict"""
 pool=base0&(Ct>=p['price'])&(lu_cnt[p['lu_win']]>=p['lu_cnt'])&(ret_w[p['ret_win']]>=p['ret_thr'])
 sig=pool&t1lu
 ok=entry_ok&lot_ok&hold_ok[p['hold']]
 tr=sig&ok
 if par is not None: tr=tr&(parity[None,:]==par)
 rr=hold_ret[p['hold']]
 out=[]
 for k in range(F):
  m=tr[k]
  if m.sum(): out.append((days[fridays[k]],float(np.mean(rr[k,m])),float(bench[p['hold']][k]),int(m.sum())))
 fun=dict(pool=int(pool.sum()),sig=int(sig.sum()),trades=int(tr.sum()),weeks=len(out))
 return out,fun
def tstat(a):
 a=np.asarray(a,float)
 return float(a.mean()/(a.std(ddof=1)/np.sqrt(len(a)))) if len(a)>1 and a.std(ddof=1)>0 else None
def stats(p,cost=0.005,par=None,seed=2654):
 sel,fun=weekly(p,par)
 wk=np.array([g-cost for _,g,_,_ in sel]); bn=np.array([x[2] for x in sel])
 term=float(np.prod(1+wk)) if len(wk) else None
 bterm=float(np.prod(1+bn)) if len(bn) else None
 seg={}
 for nm,cond in [('2021-23',lambda x:x<'2024-01-01'),('2024-26',lambda x:x>='2024-01-01')]:
  v=[w for (f,_,_,_),w in zip(sel,wk) if cond(f)]
  seg[nm]=dict(weeks=len(v),terminal=round(float(np.prod([1+x for x in v])),4) if v else None)
 rng=np.random.default_rng(seed); boot=None
 if len(wk):
  idx=rng.integers(0,len(wk),size=(4000,len(wk)))
  bt=np.prod(1+wk[idx],axis=1)
  boot=dict(p10=round(float(np.percentile(bt,10)),4),median=round(float(np.percentile(bt,50)),4),
            p90=round(float(np.percentile(bt,90)),4))
 eq=np.cumprod(1+wk) if len(wk) else np.array([])
 dd=float((eq/np.maximum.accumulate(eq)-1).min()) if len(eq) else None
 yearly={}
 for y in sorted(set(f[:4] for f,_,_,_ in sel)):
  v=[w for (f,_,_,_),w in zip(sel,wk) if f[:4]==y]
  yearly[y]=dict(weeks=len(v),terminal=round(float(np.prod([1+x for x in v])),4))
 exc=wk-bn
 lines=dict(L1=bool(term and bterm and term>bterm),
  L2=bool(all(s['terminal'] and s['terminal']>1 for s in seg.values())),
  L3=bool(tstat(wk) is not None and tstat(wk)>=2),
  L4=bool(term and bterm and term-bterm>0.2),
  L5=bool(boot and boot['p10']>1))
 return dict(params=p,funnel=fun,weeks=len(sel),trades=int(sum(x[3] for x in sel)),
  weekly_net_mean=round(float(np.mean(wk)),4) if len(wk) else None,
  weekly_t=round(tstat(wk),4) if tstat(wk) is not None else None,
  excess_mean=round(float(np.mean(exc)),4) if len(wk) else None,
  excess_t=round(tstat(exc),4) if tstat(exc) is not None else None,
  terminal=round(term,4) if term else None,bench_terminal=round(bterm,4) if bterm else None,
  term_minus_bench=round(term-bterm,4) if term and bterm else None,
  max_dd=round(dd,4) if dd is not None else None,segments=seg,yearly=yearly,boot=boot,
  lines=lines,lines_pass=int(sum(lines.values())))

combos={}  # key -> (label, params)
def key(p): return tuple(p[k] for k in ('lu_win','lu_cnt','ret_win','ret_thr','hold','price'))
combos[key(BASE)]=('base',BASE)
oat={}
for param,vals in GRID.items():
 oat[param]=[]
 for v in vals:
  p=dict(BASE); p[param]=v; oat[param].append(v)
  combos.setdefault(key(p),(f'OAT {param}={v}',p))
heat={}
for lc,rt in itertools.product(GRID['lu_cnt'],GRID['ret_thr']):
 p=dict(BASE); p['lu_cnt']=lc; p['ret_thr']=rt; heat[(lc,rt)]=key(p)
 combos.setdefault(key(p),(f'heat lu_cnt={lc} ret_thr={rt}',p))
results={}
for i,(k,(label,p)) in enumerate(sorted(combos.items(),key=lambda kv:str(kv[0]))):
 st=stats(p,seed=2654+i); st['label']=label; results[str(k)]=st
base_st=results[str(key(BASE))]
# spike diagnostics
neigh20=[]; oat_terms=[]
for param,vals in GRID.items():
 for idx,v in enumerate(vals):
  p=dict(BASE); p[param]=v; t=results[str(key(p))]['terminal']; oat_terms.append(t)
  if idx in (1,3): neigh20.append(t)
heat_terms=[results[str(heat[(lc,rt)])]['terminal'] for lc in GRID['lu_cnt'] for rt in GRID['ret_thr']]
all_terms=[r['terminal'] for r in results.values()]
best=max(results.values(),key=lambda r:r['terminal'])
diag=dict(n_unique_combos=len(combos),base_terminal=base_st['terminal'],
 neigh20_median=round(float(np.median(neigh20)),4),neigh20_max=round(float(np.max(neigh20)),4),
 neigh20_min=round(float(np.min(neigh20)),4),
 base_over_neigh20_median=round(base_st['terminal']/float(np.median(neigh20)),4),
 base_rank_oat=int(1+sum(t>base_st['terminal'] for t in oat_terms)),oat_cells=len(oat_terms),
 base_rank_all=int(1+sum(t>base_st['terminal'] for t in all_terms)),
 share_term_gt1=round(float(np.mean([t>1 for t in all_terms])),4),
 share_term_gt_bench=round(float(np.mean([r['terminal']>r['bench_terminal'] for r in results.values()])),4),
 heat_min=round(float(np.min(heat_terms)),4),heat_median=round(float(np.median(heat_terms)),4),
 heat_max=round(float(np.max(heat_terms)),4),
 best_label=best['label'],best_params=best['params'],best_terminal=best['terminal'],
 best_lines=best['lines_pass'],cells_5of5=[r['label'] for r in results.values() if r['lines_pass']==5])
# split-half: base + best + any 5/5 cell (formal gate)
split={}
targets={'base':BASE,'best':best['params']}
for r in results.values():
 if r['lines_pass']==5: targets[r['label']]=r['params']
for nm,p in targets.items():
 split[nm]=dict(odd=stats(p,par=1,seed=2701),even=stats(p,par=0,seed=2702))
formal=0
for r in results.values():
 if r['lines_pass']==5:
  s=split[r['label']]
  if s['odd']['lines_pass']==5 and s['even']['lines_pass']==5: formal=1
res=dict(meta=dict(task='2654 R1 neighbourhood heat',formal_pass=formal,
 data=f'cache_full5_v2 {T}x{N} {days[0]}..{days[-1]} sha d302e4b9..1f1f605; bs_aligned_v2 sha 9da1f181..863acf',
 fridays=F,friday_first=days[fridays[0]],friday_last=days[fridays[-1]],
 trials=f"{len(combos)} unique combos (OAT 6 params x5 + heat 5x5, overlaps deduped) + base 3 costs + split-half base/best/any-5of5; no other scan"),
 base_costs={str(c):stats(BASE,c) for c in (0.0025,0.005,0.01)},
 oat={param:[results[str(key({**BASE,param:v}))] for v in vals] for param,vals in GRID.items()},
 heat={f'lu{lc}_ret{rt}':results[str(heat[(lc,rt)])] for lc in GRID['lu_cnt'] for rt in GRID['ret_thr']},
 diag=diag,split=split,formal_pass=formal)
lines=[]
def emit(s=''): lines.append(s); print(s)
emit(f"2654 R1 neighbourhood fridays={F} {days[fridays[0]]}..{days[fridays[-1]]} data_end={days[-1]} unique_combos={len(combos)}")
emit(f"base funnel {json.dumps(base_st['funnel'])}")
for c,st in res['base_costs'].items():
 emit(f"base cost={c} weeks={st['weeks']} trades={st['trades']} wk_mean={st['weekly_net_mean']} wk_t={st['weekly_t']} exc_mean={st['excess_mean']} exc_t={st['excess_t']} term={st['terminal']} bench={st['bench_terminal']} diff={st['term_minus_bench']} maxDD={st['max_dd']} seg={st['segments']} boot={st['boot']} lines={st['lines_pass']}/5 {st['lines']}")
emit(f"base yearly {json.dumps(base_st['yearly'])}")
for param,vals in GRID.items():
 cells=[]
 for v in vals:
  st=results[str(key({**BASE,param:v}))]
  cells.append(f"{v}:term={st['terminal']},bootmed={st['boot']['median']},wk_t={st['weekly_t']},tr={st['trades']},L={st['lines_pass']}/5")
 emit(f"OAT {param} "+" | ".join(cells))
emit("HEAT terminal (rows lu_cnt, cols ret_thr -4/-2/0/+2/+4pp)")
for lc in GRID['lu_cnt']:
 emit(f" lu_cnt={lc} "+" ".join(f"{results[str(heat[(lc,rt)])]['terminal']:.4f}" for rt in GRID['ret_thr']))
emit("HEAT boot-median terminal")
for lc in GRID['lu_cnt']:
 emit(f" lu_cnt={lc} "+" ".join(f"{results[str(heat[(lc,rt)])]['boot']['median']:.4f}" for rt in GRID['ret_thr']))
emit("HEAT trades")
for lc in GRID['lu_cnt']:
 emit(f" lu_cnt={lc} "+" ".join(str(results[str(heat[(lc,rt)])]['trades']) for rt in GRID['ret_thr']))
emit(f"diag {json.dumps(diag,ensure_ascii=False)}")
for nm,s in split.items():
 for par in ('odd','even'):
  st=s[par]
  emit(f"split {nm} {par} weeks={st['weeks']} trades={st['trades']} wk_t={st['weekly_t']} term={st['terminal']} bench={st['bench_terminal']} seg={st['segments']} boot={st['boot']} lines={st['lines_pass']}/5 {st['lines']}")
emit(f"formal_pass={formal}")
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
with open(f'{OUT}/output.txt','w') as f: f.write('\n'.join(lines)+'\n')
