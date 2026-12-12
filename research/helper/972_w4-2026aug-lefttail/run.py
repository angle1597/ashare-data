#!/usr/bin/env python3
"""972 W4的2026-08左尾月构成: 当月15笔/gross<=-0.05共7笔占比0.4667逐笔分布与2026-07/2026其余月/2021-25的8月对照, 只描述不立过滤. 复用967口径/引擎. (原967 W4的2026-07尾部聚集月构成: 当月信号/尾部/单笔分布与2026其余月及2021-25的7月对照, 只描述不立过滤. 复用962口径/引擎. (原962: W4昨收>=20桶2026尾部6笔逐笔构成: 入场日/昨收/开盘比/rp60/gross
与同桶非尾部对照, 只描述不立过滤. 沿957/953口径. 原953口径: 全期单笔毛收益<=-10%笔数/逐年/落点特征与2026占比,
判尾部是否变厚, 只描述. 冻结W4中心格 trials=1, 不调参, 不改判.
口径同942/944/948: t-1涨停(R>=0.095)且t-2未涨停, 主板v2, 时点isST剔除(t-1),
昨收>=3, rp60(t-1)<=0.5, 开盘/昨收 in [0.96,0.97] 开盘买, 次日收盘卖
(缺失/跌停顺延), T+1可执行. 942计数口径: end=E 时入场日 t<E,
全期=入场<2026-12-11 共255笔(锚247=入场<2026-11-30).
尾部主定义: 事件层单笔毛收益 gross=C[exit]/O[entry]-1 <= -0.10;
对照定义: 净收益(扣0.5%)<=-0.10 即 gross<=-0.095, 只作口径敏感性, 不选优.
数据: ~/workspace/helper942/*_v3_ext.npz (942延后, 本地, 不联网;
12-09~11 isST占位False未核实). 组合层复刻948 w4两遍式 seeds0-29
单只1万100股取整, 仅作P2固定表对账."""
import hashlib, json, collections, datetime, os
import numpy as np, pandas as pd
from scipy import stats
H942=os.path.expanduser("~/workspace/helper942")
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
print('SHA cache_ext',sha(f'{H942}/cache_full5_v3_ext.npz'))
print('SHA bs_ext',sha(f'{H942}/bs_aligned_v3_ext.npz'))
d=np.load(f'{H942}/cache_full5_v3_ext.npz'); O,C,H,L,V=(d[k].astype(float) for k in 'OCHLV')
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
b=np.load(f'{H942}/bs_aligned_v3_ext.npz'); ISST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
print(f'panel {T}x{N} {days[0]}..{days[-1]}')
main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms]); assert main.all()
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
valid=np.isfinite(C)&~bad; LU=valid&(R>=0.095)
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().to_numpy()
L60=pd.DataFrame(L).rolling(60,min_periods=1).min().to_numpy()
H60[:60]=np.nan; L60[:60]=np.nan
with np.errstate(invalid='ignore',divide='ignore'):
 rp60=(Cf-L60)/(H60-L60)
S=days.index('2021-01-04'); didx={x:i for i,x in enumerate(days)}
def exit_next(en,i):
 x=en+1
 while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
 return x if x<T and np.isfinite(C[x,i]) else None
def lotf(p):
 sh=int(10000//(p*100))*100; return sh*p/10000 if sh>0 else 0.0

sig={}
for t in range(S+1,T):
 cand=np.where(LU[t-1]&~LU[t-2]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)
               &np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5))[0]
 if len(cand)==0: continue
 op=O[t,cand]/Cf[t-1,cand]
 keep=cand[(op>=0.96)&(op<=0.97)]
 if len(keep): sig[t]=[int(i) for i in keep]
def ev(t,i):
 x=exit_next(t,i)
 r=float(C[x,i]/O[t,i]-1) if x is not None else None
 return dict(en=days[t],yr=int(days[t][:4]),t=t,sym=syms[i],
  prev_close=round(float(Cf[t-1,i]),4),open=round(float(O[t,i]),4),
  op=round(float(O[t,i]/Cf[t-1,i]),4),rp60=round(float(rp60[t-1,i]),4),
  prev_ret=round(float(R[t-1,i]),4),
  ex=days[x] if x is not None else None,
  ex_close=round(float(C[x,i]),4) if x is not None else None,
  hold_td=(x-t) if x is not None else None,
  entry_intra=round(float(C[t,i]/O[t,i]-1),4) if np.isfinite(C[t,i]) else None,
  post_entry=round(float(C[x,i]/C[t,i]-1),4) if x is not None and np.isfinite(C[t,i]) else None,
  gross=round(r,4) if r is not None else None,
  net05=round(r-0.005,4) if r is not None else None,f=round(lotf(O[t,i]),4))
all_ev=[ev(t,i) for t in sorted(sig) for i in sig[t]]
anchor=[e for e in all_ev if e['t']<didx['2026-11-30']]
ext=[e for e in all_ev if e['t']<didx['2026-12-11']]
assert all(e['gross'] is not None for e in ext), '全期255笔应全部到期'
print(f"COUNT anchor(<2026-11-30)={len(anchor)} ext(<2026-12-11)={len(ext)} entry1211={len(all_ev)-len(ext)}")
assert (len(anchor),len(ext))==(247,255), '942/948计数未复现'

def is_tail(e): return e['gross']<=-0.10
tail=[e for e in ext if is_tail(e)]; nontail=[e for e in ext if not is_tail(e)]
tail_net=[e for e in ext if e['net05']<=-0.10]
print(f"\nTAIL主定义 gross<=-0.10: n={len(tail)}/{len(ext)} rate={len(tail)/len(ext):.4f}")
print(f"TAIL对照 net05<=-0.10 (gross<=-0.095): n={len(tail_net)}/{len(ext)} rate={len(tail_net)/len(ext):.4f} "
      f"仅净口径多出={len(tail_net)-len(tail)}笔")
for thr in (-0.05,-0.08,-0.10,-0.12,-0.15):
 a=sum(1 for e in ext if e['gross']<=thr)
 a26=sum(1 for e in ext if e['yr']==2026 and e['gross']<=thr)
 a25=sum(1 for e in ext if e['yr']<=2025 and e['gross']<=thr)
 n26=sum(1 for e in ext if e['yr']==2026); n25=len(ext)-n26
 print(f"THR gross<={thr}: 全期{a}({a/len(ext):.4f}) 2021-25 {a25}({a25/n25:.4f}) 2026 {a26}({a26/n26:.4f})")

def logsum(evs): return float(np.sum(np.log1p(np.array([e['f'] for e in evs])*(np.array([e['gross'] for e in evs])-0.005)))) if evs else 0.0
def summ(label,evs):
 if not evs: print(label,'n=0'); return
 r=np.array([e['gross'] for e in evs]); tl=[e for e in evs if is_tail(e)]
 tr=np.array([e['gross'] for e in tl]) if tl else np.array([])
 neg_log=sum(min(0.0,float(np.log1p(e['f']*(e['gross']-0.005)))) for e in evs)
 out=dict(label=label,n=len(evs),tail=len(tl),tail_rate=round(len(tl)/len(evs),4),
  tail_share_of_all_tail=round(len(tl)/len(tail),4) if tail else None,
  gross_mean=round(float(r.mean()),4),gross_med=round(float(np.median(r)),4),
  gross_min=round(float(r.min()),4),
  p5=round(float(np.percentile(r,5)),4),p10=round(float(np.percentile(r,10)),4),
  p25=round(float(np.percentile(r,25)),4),
  tail_mean=round(float(tr.mean()),4) if len(tr) else None,
  tail_med=round(float(np.median(tr)),4) if len(tr) else None,
  tail_min=round(float(tr.min()),4) if len(tr) else None,
  nontail_mean=round(float(np.mean([e['gross'] for e in evs if not is_tail(e)])),4),
  win=round(float((r>0).mean()),3),
  logsum_net05=round(logsum(evs),4),tail_logsum_net05=round(logsum(tl),4),
  tail_share_neg_log=round(logsum(tl)/neg_log,4) if neg_log<0 else None)
 print('PERIOD',json.dumps(out,ensure_ascii=False)); return out
print('\n逐年:')
for y in range(2021,2027): summ(str(y),[e for e in ext if e['yr']==y])
print('分段:')
summ('2021-23',[e for e in ext if e['yr']<=2023])
summ('2024-25',[e for e in ext if 2024<=e['yr']<=2025])
summ('2021-25',[e for e in ext if e['yr']<=2025])
summ('2026',[e for e in ext if e['yr']==2026])
summ('ALL255',ext)
n26=sum(1 for e in ext if e['yr']==2026); t26=sum(1 for e in tail if e['yr']==2026)
print(f"SHARE2026 信号占比={n26}/{len(ext)}={n26/len(ext):.4f} 尾部占比={t26}/{len(tail)}={t26/len(tail):.4f} "
      f"尾部占比/信号占比={(t26/len(tail))/(n26/len(ext)):.4f}")
print(f"RATE_DIFF 2026尾部率-2021-25尾部率={t26/n26-(len(tail)-t26)/(len(ext)-n26):.4f} "
      f"比值={(t26/n26)/((len(tail)-t26)/(len(ext)-n26)):.4f}")

def feat(label,evs):
 if not evs: print('FEAT',label,'n=0'); return
 def arr(k): return np.array([e[k] for e in evs if e[k] is not None],dtype=float)
 op,rp,pc,pr,ei,pe=arr('op'),arr('rp60'),arr('prev_close'),arr('prev_ret'),arr('entry_intra'),arr('post_entry')
 out=dict(label=label,n=len(evs),
  op_mean=round(float(op.mean()),4),op_med=round(float(np.median(op)),4),
  op_lowhalf_share=round(float((op<0.965).mean()),3),
  rp60_mean=round(float(rp.mean()),4),rp60_med=round(float(np.median(rp)),4),
  rp_le025=round(float((rp<=0.25).mean()),3),rp_025_04=round(float(((rp>0.25)&(rp<=0.4)).mean()),3),
  rp_gt04=round(float((rp>0.4).mean()),3),
  prev_close_mean=round(float(pc.mean()),2),prev_close_med=round(float(np.median(pc)),2),
  pc_lt5=round(float((pc<5).mean()),3),pc_5_10=round(float(((pc>=5)&(pc<10)).mean()),3),
  pc_10_20=round(float(((pc>=10)&(pc<20)).mean()),3),pc_ge20=round(float((pc>=20).mean()),3),
  prev_ret_med=round(float(np.median(pr)),4),
  hold_gt1=sum(1 for e in evs if e['hold_td']>1),
  hold_max=max(e['hold_td'] for e in evs),
  entry_intra_mean=round(float(ei.mean()),4),entry_intra_med=round(float(np.median(ei)),4),
  post_entry_mean=round(float(pe.mean()),4),post_entry_med=round(float(np.median(pe)),4),
  gross_mean=round(float(np.mean([e['gross'] for e in evs])),4),
  gross_med=round(float(np.median([e['gross'] for e in evs])),4))
 print('FEAT',json.dumps(out,ensure_ascii=False)); return out
print('\n落点特征对照:')
feat('尾部 gross<=-10%',tail); feat('非尾部',nontail); feat('全期255',ext)
feat('尾部2021-25',[e for e in tail if e['yr']<=2025]); feat('尾部2026',[e for e in tail if e['yr']==2026])
feat('非尾部2026',[e for e in nontail if e['yr']==2026])

print('\n分桶条件尾部率 (桶内尾部/桶内n; 只描述, 不作筛选规则):')
def bucket(label,fn,bins):
 for lo,hi,name in bins:
  evs=[e for e in ext if lo<=fn(e)<hi]; tl=sum(1 for e in evs if is_tail(e))
  e26=[e for e in evs if e['yr']==2026]; t26b=sum(1 for e in e26 if is_tail(e))
  print(f"BUCKET {label} {name}: n={len(evs)} tail={tl} rate={tl/max(len(evs),1):.4f} | 2026 n={len(e26)} tail={t26b} rate={t26b/max(len(e26),1):.4f}")
bucket('op',lambda e:e['op'],[(0.96,0.9634,'[0.960,0.9634)'),(0.9634,0.9667,'[0.9634,0.9667)'),(0.9667,0.9701,'[0.9667,0.970]')])
bucket('rp60',lambda e:e['rp60'],[(-9,0.25,'<=0.25'),(0.25,0.4,'(0.25,0.4]'),(0.4,9,'(0.4,0.5]')])
bucket('prev_close',lambda e:e['prev_close'],[(0,5,'<5'),(5,10,'[5,10)'),(10,20,'[10,20)'),(20,1e9,'>=20')])
bucket('prev_ret',lambda e:e['prev_ret'],[(0,0.099,'<0.099'),(0.099,0.101,'[0.099,0.101)'),(0.101,9,'>=0.101')])

print('\n尾部逐笔 (入场日 代码 昨收 开盘 开盘比 rp60 昨涨幅 入场日日内 入场后至出场 出场日 持有 毛收益 净收益0.5%):')
for e in sorted(tail,key=lambda x:(x['en'],x['sym'])):
 print(json.dumps({k:e[k] for k in ('en','sym','prev_close','open','op','rp60','prev_ret',
  'entry_intra','post_entry','ex','hold_td','gross','net05','f')},ensure_ascii=False))
byday=collections.Counter(e['en'] for e in tail); bymon=collections.Counter(e['en'][:7] for e in tail)
print('TAIL_CLUSTER 同日尾部>=2:',{k:v for k,v in sorted(byday.items()) if v>=2},
      '尾部入场日数=',len(byday),'单日最大=',max(byday.values()) if byday else 0)
print('TAIL_BY_MONTH',dict(sorted(bymon.items())))


print('\n===957 昨收分桶 x 逐年/两段 (沿953四桶 <5/[5,10)/[10,20)/>=20; 只描述不立过滤) ===')
# 独立周/入场日
import datetime as _dt
weeks=set(); edays=set()
for e in ext:
    d=_dt.date.fromisoformat(e['en']); weeks.add(d.isocalendar()[:2]); edays.add(e['en'])
print(f"INDEP 事件255 入场日数={len(edays)} 独立ISO周数={len(weeks)}")
BUCKETS=[(0,5,'<5'),(5,10,'[5,10)'),(10,20,'[10,20)'),(20,1e18,'>=20')]
PERIODS=[('2021',lambda y:y==2021),('2022',lambda y:y==2022),('2023',lambda y:y==2023),
 ('2024',lambda y:y==2024),('2025',lambda y:y==2025),('2026',lambda y:y==2026),
 ('2021-23',lambda y:y<=2023),('2024-26',lambda y:y>=2024),
 ('2021-25',lambda y:y<=2025),('ALL255',lambda y:True)]
def bucket_of(e):
    pc=e['prev_close']
    for lo,hi,name in BUCKETS:
        if lo<=pc<hi: return name
    raise ValueError(pc)
for lo,hi,bname in BUCKETS:
    bev=[e for e in ext if lo<=e['prev_close']<hi]
    for pname,pfn in PERIODS:
        evs=[e for e in bev if pfn(e['yr'])]
        tl=sum(1 for e in evs if is_tail(e))
        rate=tl/len(evs) if evs else None
        small=' 小样本(n<10)' if len(evs)<10 else (' 小样本(n<30)' if len(evs)<30 else '')
        print(f"PCBUCKET {bname} {pname}: n={len(evs)} tail={tl} rate={rate:.4f}{small}" if rate is not None else f"PCBUCKET {bname} {pname}: n=0 tail=0 rate=NA 小样本(n<10)")
# 复核953 >=20 0.1481
ge=[e for e in ext if e['prev_close']>=20]; get=sum(1 for e in ge if is_tail(e))
print(f"RECHECK >=20 ALL: n={len(ge)} tail={get} rate={get/len(ge):.4f} (953: 8/54=0.1481)")
assert (len(ge),get)==(54,8) and round(get/len(ge),4)==0.1481
for pname,pfn in PERIODS:
    evs=[e for e in ge if pfn(e['yr'])]; tl=sum(1 for e in evs if is_tail(e))
    print(f"RECHECK >=20 {pname}: n={len(evs)} tail={tl} rate={(tl/len(evs) if evs else 0):.4f}")
ge26=[e for e in ge if e['yr']==2026]; ge25=[e for e in ge if e['yr']<=2025]
t26g=sum(1 for e in ge26 if is_tail(e)); t25g=sum(1 for e in ge25 if is_tail(e))
print(f"GE20_2026_SHARE n占比={len(ge26)}/{len(ge)}={len(ge26)/len(ge):.4f} tail占比={t26g}/{get}={t26g/get:.4f} 2021-25 n={len(ge25)} tail={t25g} rate={t25g/len(ge25):.4f} 2026 n={len(ge26)} tail={t26g} rate={t26g/len(ge26):.4f}")
# 每年桶构成(占当年信号) + 每桶2026占比
for y in range(2021,2027):
    yev=[e for e in ext if e['yr']==y]
    parts=[]
    for lo,hi,bname in BUCKETS:
        n=sum(1 for e in yev if lo<=e['prev_close']<hi)
        parts.append(f"{bname}:{n}({n/len(yev):.4f})" if yev else f"{bname}:0")
    print(f"YEARCOMP {y} n={len(yev)} "+" ".join(parts))
for lo,hi,bname in BUCKETS:
    bev=[e for e in ext if lo<=e['prev_close']<hi]
    n26b=sum(1 for e in bev if e['yr']==2026); t26b=sum(1 for e in bev if e['yr']==2026 and is_tail(e)); tb=sum(1 for e in bev if is_tail(e))
    print(f"BUCKET2026SHARE {bname}: n2026/n={n26b}/{len(bev)}={n26b/len(bev):.4f} tail2026/tail={t26b}/{tb}={(t26b/tb if tb else 0):.4f}")
print('trials=1 (分桶沿用953既有定义, 非新扫; 只描述, 禁止立过滤/调参)')


print('\n===962 昨收>=20桶: 2026尾部6笔逐笔 vs 2026非尾部19笔 vs 2021-25尾部2笔 (只描述不立过滤) ===')
ge_all=[e for e in ext if e['prev_close']>=20]
g26t=sorted([e for e in ge_all if e['yr']==2026 and is_tail(e)],key=lambda x:(x['en'],x['sym']))
g26n=sorted([e for e in ge_all if e['yr']==2026 and not is_tail(e)],key=lambda x:(x['en'],x['sym']))
g25t=sorted([e for e in ge_all if e['yr']<=2025 and is_tail(e)],key=lambda x:(x['en'],x['sym']))
g25n=sorted([e for e in ge_all if e['yr']<=2025 and not is_tail(e)],key=lambda x:(x['en'],x['sym']))
print(f"GE20_SPLIT all={len(ge_all)} tail={sum(1 for e in ge_all if is_tail(e))} 2026_tail={len(g26t)} 2026_nontail={len(g26n)} 2021-25_tail={len(g25t)} 2021-25_nontail={len(g25n)}")
assert (len(ge_all),len(g26t),len(g26n),len(g25t))==(54,6,19,2)
for tag,evs in [('TAIL6_2026',g26t),('TAIL2_2021-25',g25t)]:
 print(tag,'逐笔 入场日 代码 昨收 开盘 开盘比 rp60 昨涨幅 入场日内 入场后 出场日 持有 gross net05 f:')
 for e in evs:
  print(tag,json.dumps({k:e[k] for k in ('en','sym','prev_close','open','op','rp60','prev_ret','entry_intra','post_entry','ex','hold_td','gross','net05','f')},ensure_ascii=False))
print('NONTAIL19_2026逐笔(同字段):')
for e in g26n:
 print('NONTAIL19_2026',json.dumps({k:e[k] for k in ('en','sym','prev_close','open','op','rp60','prev_ret','entry_intra','post_entry','ex','hold_td','gross','net05','f')},ensure_ascii=False))
def dist(label,evs):
 def q(k):
  a=np.array([e[k] for e in evs if e[k] is not None],dtype=float)
  return dict(min=round(float(a.min()),4),p25=round(float(np.percentile(a,25)),4),med=round(float(np.median(a)),4),mean=round(float(a.mean()),4),p75=round(float(np.percentile(a,75)),4),max=round(float(a.max()),4))
 out=dict(label=label,n=len(evs),prev_close=q('prev_close'),op=q('op'),rp60=q('rp60'),gross=q('gross'),
  entry_intra=q('entry_intra'),post_entry=q('post_entry'),f=q('f'),prev_ret=q('prev_ret'),
  hold_counts=dict(collections.Counter(e['hold_td'] for e in evs)),
  op_lowhalf=round(float(np.mean([e['op']<0.965 for e in evs])),4),
  rp_le025=round(float(np.mean([e['rp60']<=0.25 for e in evs])),4),
  rp_gt04=round(float(np.mean([e['rp60']>0.4 for e in evs])),4),
  pc_ge50=round(float(np.mean([e['prev_close']>=50 for e in evs])),4),
  pc_ge100=round(float(np.mean([e['prev_close']>=100 for e in evs])),4),
  gross_le_005=sum(1 for e in evs if e['gross']<=-0.05),
  win=round(float(np.mean([e['gross']>0 for e in evs])),4),
  months=dict(sorted(collections.Counter(e['en'][:7] for e in evs).items())),
  entry_days=len(set(e['en'] for e in evs)))
 print('DIST962',json.dumps(out,ensure_ascii=False)); return out
dist('2026尾部6',g26t); dist('2026非尾部19',g26n); dist('2021-25尾部2',g25t)
dist('2021-25非尾部27',g25n); dist('>=20全桶54',ge_all); dist('2026>=20桶25',g26t+g26n)
# 排名位置: 尾部6各字段在2026桶25笔中的分位(<=该值占比), 只描述
pool=g26t+g26n
for e in g26t:
 ranks={k:round(float(np.mean([x[k]<=e[k] for x in pool])),4) for k in ('prev_close','op','rp60','gross')}
 print('RANK25',e['en'],e['sym'],json.dumps(ranks,ensure_ascii=False))
print('trials=1 (962只描述构成, 禁止立过滤/调参/选阈值)')


print('\n===967 2026-07尾部聚集月构成 vs 2026其余月 vs 2021-25的7月 (只描述不立过滤) ===')
# 断言对齐962已知数
assert len(ext)==255 and len(tail)==12, (len(ext),len(tail))
ge26_tail=[e for e in ext if e['yr']==2026 and e['prev_close']>=20 and is_tail(e)]
ge26_tail_jul=[e for e in ge26_tail if e['en'][:7]=='2026-07']
assert len(ge26_tail)==6 and len(ge26_tail_jul)==4, (len(ge26_tail),len(ge26_tail_jul))
jul26=sorted([e for e in ext if e['en'][:7]=='2026-07'],key=lambda x:(x['en'],x['sym']))
jul26t=[e for e in jul26 if is_tail(e)]; jul26n=[e for e in jul26 if not is_tail(e)]
rest26=sorted([e for e in ext if e['yr']==2026 and e['en'][:7]!='2026-07'],key=lambda x:(x['en'],x['sym']))
all26=[e for e in ext if e['yr']==2026]
jul2125=sorted([e for e in ext if e['yr']<=2025 and e['en'][5:7]=='07'],key=lambda x:(x['en'],x['sym']))
print(f"ASSERT967 ext=255 tail=12 ge20_2026_tail=6 ge20_2026_tail_2026-07=4 jul26_n={len(jul26)} jul26_tail={len(jul26t)} rest26_n={len(rest26)} rest26_tail={sum(1 for e in rest26 if is_tail(e))} all26_n={len(all26)} all26_tail={sum(1 for e in all26 if is_tail(e))} jul2021-25_n={len(jul2125)} jul2021-25_tail={sum(1 for e in jul2125 if is_tail(e))}")
print(f"SHARE967 2026-07信号占2026={len(jul26)}/{len(all26)}={len(jul26)/len(all26):.4f} 占全期={len(jul26)}/255={len(jul26)/255:.4f} 尾部占2026尾部={len(jul26t)}/{sum(1 for e in all26 if is_tail(e))}={len(jul26t)/max(sum(1 for e in all26 if is_tail(e)),1):.4f} 占全期尾部={len(jul26t)}/12={len(jul26t)/12:.4f}")
print(f"RATE967 2026-07尾部率={len(jul26t)}/{len(jul26)}={len(jul26t)/len(jul26):.4f} 2026其余月={sum(1 for e in rest26 if is_tail(e))}/{len(rest26)}={sum(1 for e in rest26 if is_tail(e))/len(rest26):.4f} 差={len(jul26t)/len(jul26)-sum(1 for e in rest26 if is_tail(e))/len(rest26):.4f} 比值={(len(jul26t)/len(jul26))/(sum(1 for e in rest26 if is_tail(e))/len(rest26)):.4f} 2021-25的7月尾部率={sum(1 for e in jul2125 if is_tail(e))}/{len(jul2125)}={(sum(1 for e in jul2125 if is_tail(e))/len(jul2125) if jul2125 else 0):.4f}")
print('MONTH2026 逐月 信号/尾部/尾部率/gross中位/均值/胜率/<= -0.05数/>=20数/>=20尾部:')
for m in range(1,13):
 ym=f'2026-{m:02d}'; evs=[e for e in ext if e['en'][:7]==ym]; tl=[e for e in evs if is_tail(e)]
 if evs:
  g=np.array([e['gross'] for e in evs])
  print(f"MONTH2026 {ym} n={len(evs)} tail={len(tl)} rate={len(tl)/len(evs):.4f} gross_med={float(np.median(g)):.4f} gross_mean={float(g.mean()):.4f} gross_min={float(g.min()):.4f} win={float((g>0).mean()):.4f} le005={sum(1 for e in evs if e['gross']<=-0.05)} le005_share={sum(1 for e in evs if e['gross']<=-0.05)/len(evs):.4f} ge20={sum(1 for e in evs if e['prev_close']>=20)} ge20_tail={sum(1 for e in evs if e['prev_close']>=20 and is_tail(e))} entry_days={len(set(e['en'] for e in evs))}")
 else:
  print(f"MONTH2026 {ym} n=0 tail=0 rate=NA")
print('JULY_BY_YEAR 2021-2026逐年7月:')
for y in range(2021,2027):
 evs=[e for e in ext if e['yr']==y and e['en'][5:7]=='07']; tl=[e for e in evs if is_tail(e)]
 if evs:
  g=np.array([e['gross'] for e in evs])
  print(f"JULY {y}-07 n={len(evs)} tail={len(tl)} rate={len(tl)/len(evs):.4f} gross_med={float(np.median(g)):.4f} gross_mean={float(g.mean()):.4f} gross_min={float(g.min()):.4f} win={float((g>0).mean()):.4f} le005={sum(1 for e in evs if e['gross']<=-0.05)} ge20={sum(1 for e in evs if e['prev_close']>=20)} ge20_tail={sum(1 for e in evs if e['prev_close']>=20 and is_tail(e))}")
 else:
  print(f"JULY {y}-07 n=0 tail=0 rate=NA")
def dist967(label,evs):
 if not evs: print('DIST967',label,'n=0'); return
 def q(k):
  a=np.array([e[k] for e in evs if e[k] is not None],dtype=float)
  return dict(min=round(float(a.min()),4),p25=round(float(np.percentile(a,25)),4),med=round(float(np.median(a)),4),mean=round(float(a.mean()),4),p75=round(float(np.percentile(a,75)),4),max=round(float(a.max()),4))
 out=dict(label=label,n=len(evs),tail=sum(1 for e in evs if is_tail(e)),
  tail_rate=round(float(np.mean([is_tail(e) for e in evs])),4),
  gross=q('gross'),prev_close=q('prev_close'),op=q('op'),rp60=q('rp60'),
  entry_intra=q('entry_intra'),post_entry=q('post_entry'),f=q('f'),
  win=round(float(np.mean([e['gross']>0 for e in evs])),4),
  gross_le_005=sum(1 for e in evs if e['gross']<=-0.05),
  gross_le_005_share=round(float(np.mean([e['gross']<=-0.05 for e in evs])),4),
  gross_le_008=sum(1 for e in evs if e['gross']<=-0.08),
  pc_lt5=sum(1 for e in evs if e['prev_close']<5),pc_5_10=sum(1 for e in evs if 5<=e['prev_close']<10),
  pc_10_20=sum(1 for e in evs if 10<=e['prev_close']<20),pc_ge20=sum(1 for e in evs if e['prev_close']>=20),
  pc_ge20_share=round(float(np.mean([e['prev_close']>=20 for e in evs])),4),
  pc_ge50_share=round(float(np.mean([e['prev_close']>=50 for e in evs])),4),
  op_lowhalf=round(float(np.mean([e['op']<0.965 for e in evs])),4),
  rp_le025=round(float(np.mean([e['rp60']<=0.25 for e in evs])),4),
  rp_gt04=round(float(np.mean([e['rp60']>0.4 for e in evs])),4),
  hold_counts=dict(collections.Counter(e['hold_td'] for e in evs)),
  entry_days=len(set(e['en'] for e in evs)),
  logsum_net05=round(logsum(evs),4))
 print('DIST967',json.dumps(out,ensure_ascii=False)); return out
dist967('2026-07全部',jul26); dist967('2026-07尾部',jul26t); dist967('2026-07非尾部',jul26n)
dist967('2026其余月合计',rest26); dist967('2026全部',all26)
dist967('2021-25的7月合计',jul2125)
for y in range(2021,2026): dist967(f'{y}-07',[e for e in ext if e['yr']==y and e['en'][5:7]=='07'])
dist967('2021-25全部',[e for e in ext if e['yr']<=2025]); dist967('全期255',ext)
print('JUL26逐笔 入场日 代码 昨收 开盘 开盘比 rp60 昨涨幅 入场日内 入场后 出场日 持有 gross net05 f tail ge20:')
for e in jul26:
 print('JUL26',json.dumps({**{k:e[k] for k in ('en','sym','prev_close','open','op','rp60','prev_ret','entry_intra','post_entry','ex','hold_td','gross','net05','f')},'tail':is_tail(e),'ge20':e['prev_close']>=20},ensure_ascii=False))
print('JUL2125逐笔(同字段):')
for e in jul2125:
 print('JUL2125',json.dumps({**{k:e[k] for k in ('en','sym','prev_close','open','op','rp60','prev_ret','entry_intra','post_entry','ex','hold_td','gross','net05','f')},'tail':is_tail(e),'ge20':e['prev_close']>=20},ensure_ascii=False))
# 2026-07内昨收桶构成(沿953四桶,只描述)
for lo,hi,bname in BUCKETS:
 for lab,pool in [('2026-07',jul26),('2026其余月',rest26),('2021-25的7月',jul2125)]:
  evs=[e for e in pool if lo<=e['prev_close']<hi]; tl=sum(1 for e in evs if is_tail(e))
  print(f"PC967 {lab} {bname}: n={len(evs)} share={len(evs)/max(len(pool),1):.4f} tail={tl} rate={(tl/len(evs) if evs else 0):.4f}")
print('trials=1 (967只描述2026-07聚集构成, 禁止立过滤/调参/月份剔除)')



print('\n===972 2026-08左尾月构成 vs 2026-07 vs 2026其余月(除8月) vs 2021-25的8月 (左尾主定义gross<=-0.05; 尾部gross<=-0.10附带; 只描述不立过滤) ===')
def is_left(e): return e['gross']<=-0.05
aug26=sorted([e for e in ext if e['en'][:7]=='2026-08'],key=lambda x:(x['en'],x['sym']))
aug26L=[e for e in aug26 if is_left(e)]; aug26NL=[e for e in aug26 if not is_left(e)]
jul26b=sorted([e for e in ext if e['en'][:7]=='2026-07'],key=lambda x:(x['en'],x['sym']))
rest26xAug=sorted([e for e in ext if e['yr']==2026 and e['en'][:7]!='2026-08'],key=lambda x:(x['en'],x['sym']))
rest26xJulAug=sorted([e for e in ext if e['yr']==2026 and e['en'][:7] not in ('2026-07','2026-08')],key=lambda x:(x['en'],x['sym']))
all26b=[e for e in ext if e['yr']==2026]
aug2125=sorted([e for e in ext if e['yr']<=2025 and e['en'][5:7]=='08'],key=lambda x:(x['en'],x['sym']))
assert len(ext)==255 and len(aug26)==15 and len(aug26L)==7 and round(len(aug26L)/len(aug26),4)==0.4667, (len(aug26),len(aug26L))
assert len(jul26b)==20 and sum(1 for e in jul26b if is_left(e))==8
print(f"ASSERT972 ext=255 aug26_n={len(aug26)} aug26_left_le005={len(aug26L)} share={len(aug26L)/len(aug26):.4f} aug26_tail_le010={sum(1 for e in aug26 if is_tail(e))} jul26_n={len(jul26b)} jul26_left={sum(1 for e in jul26b if is_left(e))} jul26_left_share={sum(1 for e in jul26b if is_left(e))/len(jul26b):.4f} rest26xAug_n={len(rest26xAug)} rest26xAug_left={sum(1 for e in rest26xAug if is_left(e))} rest26xAug_left_share={sum(1 for e in rest26xAug if is_left(e))/len(rest26xAug):.4f} rest26xJulAug_n={len(rest26xJulAug)} rest26xJulAug_left={sum(1 for e in rest26xJulAug if is_left(e))} all26_n={len(all26b)} all26_left={sum(1 for e in all26b if is_left(e))} aug2021-25_n={len(aug2125)} aug2021-25_left={sum(1 for e in aug2125 if is_left(e))} aug2021-25_tail={sum(1 for e in aug2125 if is_tail(e))}")
print(f"SHARE972 2026-08信号占2026={len(aug26)}/{len(all26b)}={len(aug26)/len(all26b):.4f} 占全期={len(aug26)}/255={len(aug26)/255:.4f} 左尾占2026左尾={len(aug26L)}/{sum(1 for e in all26b if is_left(e))}={len(aug26L)/sum(1 for e in all26b if is_left(e)):.4f} 占全期左尾={len(aug26L)}/{sum(1 for e in ext if is_left(e))}={len(aug26L)/sum(1 for e in ext if is_left(e)):.4f}")
for lab,pool in [('2026-08',aug26),('2026-07',jul26b),('2026其余月除8月',rest26xAug),('2026除7/8月',rest26xJulAug),('2026全部',all26b),('2021-25的8月',aug2125),('2021-25全部',[e for e in ext if e['yr']<=2025]),('全期255',ext)]:
 print(f"LEFT972 {lab} n={len(pool)} left={sum(1 for e in pool if is_left(e))} left_share={sum(1 for e in pool if is_left(e))/max(len(pool),1):.4f} tail={sum(1 for e in pool if is_tail(e))} tail_rate={sum(1 for e in pool if is_tail(e))/max(len(pool),1):.4f} le008={sum(1 for e in pool if e['gross']<=-0.08)} le008_share={sum(1 for e in pool if e['gross']<=-0.08)/max(len(pool),1):.4f} neg={sum(1 for e in pool if e['gross']<0)} neg_share={sum(1 for e in pool if e['gross']<0)/max(len(pool),1):.4f} win={sum(1 for e in pool if e['gross']>0)/max(len(pool),1):.4f}")
print(f"DIFF972 左尾占比差 2026-08减2026-07={len(aug26L)/len(aug26)-sum(1 for e in jul26b if is_left(e))/len(jul26b):.4f} 减2026其余月除8月={len(aug26L)/len(aug26)-sum(1 for e in rest26xAug if is_left(e))/len(rest26xAug):.4f} 减2021-25的8月={(len(aug26L)/len(aug26)-(sum(1 for e in aug2125 if is_left(e))/len(aug2125) if aug2125 else 0)):.4f}")
print('MONTH2026_972 逐月:')
for m in range(1,13):
 ym=f'2026-{m:02d}'; evs=[e for e in ext if e['en'][:7]==ym]
 if evs:
  g=np.array([e['gross'] for e in evs])
  print(f"MONTH972 {ym} n={len(evs)} left={sum(1 for e in evs if is_left(e))} left_share={sum(1 for e in evs if is_left(e))/len(evs):.4f} tail={sum(1 for e in evs if is_tail(e))} gross_med={float(np.median(g)):.4f} gross_mean={float(g.mean()):.4f} gross_min={float(g.min()):.4f} gross_max={float(g.max()):.4f} win={float((g>0).mean()):.4f} ge20={sum(1 for e in evs if e['prev_close']>=20)} entry_days={len(set(e['en'] for e in evs))}")
 else: print(f"MONTH972 {ym} n=0")
print('AUG_BY_YEAR 2021-2026逐年8月:')
for y in range(2021,2027):
 evs=[e for e in ext if e['yr']==y and e['en'][5:7]=='08']
 if evs:
  g=np.array([e['gross'] for e in evs])
  print(f"AUG972 {y}-08 n={len(evs)} left={sum(1 for e in evs if is_left(e))} left_share={sum(1 for e in evs if is_left(e))/len(evs):.4f} tail={sum(1 for e in evs if is_tail(e))} gross_med={float(np.median(g)):.4f} gross_mean={float(g.mean()):.4f} gross_min={float(g.min()):.4f} gross_max={float(g.max()):.4f} win={float((g>0).mean()):.4f} ge20={sum(1 for e in evs if e['prev_close']>=20)}")
 else: print(f"AUG972 {y}-08 n=0 left=0 left_share=NA tail=0")
def dist972(label,evs):
 if not evs: print('DIST972',label,'n=0'); return
 def q(k):
  a=np.array([e[k] for e in evs if e[k] is not None],dtype=float)
  return dict(min=round(float(a.min()),4),p25=round(float(np.percentile(a,25)),4),med=round(float(np.median(a)),4),mean=round(float(a.mean()),4),p75=round(float(np.percentile(a,75)),4),max=round(float(a.max()),4))
 out=dict(label=label,n=len(evs),left=sum(1 for e in evs if is_left(e)),left_share=round(float(np.mean([is_left(e) for e in evs])),4),
  tail=sum(1 for e in evs if is_tail(e)),tail_rate=round(float(np.mean([is_tail(e) for e in evs])),4),
  gross=q('gross'),prev_close=q('prev_close'),op=q('op'),rp60=q('rp60'),entry_intra=q('entry_intra'),post_entry=q('post_entry'),f=q('f'),
  win=round(float(np.mean([e['gross']>0 for e in evs])),4),neg_share=round(float(np.mean([e['gross']<0 for e in evs])),4),
  gross_le_008=sum(1 for e in evs if e['gross']<=-0.08),
  pc_lt5=sum(1 for e in evs if e['prev_close']<5),pc_5_10=sum(1 for e in evs if 5<=e['prev_close']<10),
  pc_10_20=sum(1 for e in evs if 10<=e['prev_close']<20),pc_ge20=sum(1 for e in evs if e['prev_close']>=20),
  pc_ge20_share=round(float(np.mean([e['prev_close']>=20 for e in evs])),4),
  pc_ge50_share=round(float(np.mean([e['prev_close']>=50 for e in evs])),4),
  op_lowhalf=round(float(np.mean([e['op']<0.965 for e in evs])),4),
  rp_le025=round(float(np.mean([e['rp60']<=0.25 for e in evs])),4),rp_gt04=round(float(np.mean([e['rp60']>0.4 for e in evs])),4),
  hold_counts=dict(collections.Counter(e['hold_td'] for e in evs)),entry_days=len(set(e['en'] for e in evs)),
  logsum_net05=round(logsum(evs),4))
 print('DIST972',json.dumps(out,ensure_ascii=False)); return out
dist972('2026-08全部',aug26); dist972('2026-08左尾7',aug26L); dist972('2026-08非左尾8',aug26NL)
dist972('2026-07全部',jul26b); dist972('2026-07左尾8',[e for e in jul26b if is_left(e)])
dist972('2026其余月除8月',rest26xAug); dist972('2026除7/8月',rest26xJulAug); dist972('2026全部',all26b)
dist972('2021-25的8月合计',aug2125)
for y in range(2021,2026): dist972(f'{y}-08',[e for e in ext if e['yr']==y and e['en'][5:7]=='08'])
dist972('2021-25全部',[e for e in ext if e['yr']<=2025]); dist972('全期255',ext)
# gross分档分布(只描述)
GBINS=[(-9,-0.10,'<=-0.10'),(-0.10,-0.08,'(-0.10,-0.08]'),(-0.08,-0.05,'(-0.08,-0.05]'),(-0.05,0,'(-0.05,0]'),(0,0.05,'(0,0.05]'),(0.05,9,'>0.05')]
for lab,pool in [('2026-08',aug26),('2026-07',jul26b),('2026其余月除8月',rest26xAug),('2021-25的8月',aug2125)]:
 parts=[]
 for lo,hi,name in GBINS:
  n=sum(1 for e in pool if (e['gross']<=hi if lo==-9 else lo<e['gross']<=hi))
  parts.append(f"{name}:{n}({n/max(len(pool),1):.4f})")
 print(f"GBIN972 {lab} n={len(pool)} "+" ".join(parts))
print('AUG26逐笔(按入场日) 入场日 代码 昨收 开盘 开盘比 rp60 昨涨幅 入场日内 入场后 出场日 持有 gross net05 f left tail ge20:')
for e in aug26:
 print('AUG26',json.dumps({**{k:e[k] for k in ('en','sym','prev_close','open','op','rp60','prev_ret','entry_intra','post_entry','ex','hold_td','gross','net05','f')},'left':is_left(e),'tail':is_tail(e),'ge20':e['prev_close']>=20},ensure_ascii=False))
print('AUG26逐笔(按gross升序):')
for e in sorted(aug26,key=lambda x:x['gross']):
 print('AUG26_SORTED',e['en'],e['sym'],f"gross={e['gross']} prev_close={e['prev_close']} op={e['op']} rp60={e['rp60']} left={is_left(e)}")
print('AUG2125逐笔(同字段):')
for e in aug2125:
 print('AUG2125',json.dumps({**{k:e[k] for k in ('en','sym','prev_close','open','op','rp60','prev_ret','entry_intra','post_entry','ex','hold_td','gross','net05','f')},'left':is_left(e),'tail':is_tail(e),'ge20':e['prev_close']>=20},ensure_ascii=False))
for lo,hi,bname in BUCKETS:
 for lab,pool in [('2026-08',aug26),('2026-07',jul26b),('2026其余月除8月',rest26xAug),('2021-25的8月',aug2125)]:
  evs=[e for e in pool if lo<=e['prev_close']<hi]; lf=sum(1 for e in evs if is_left(e))
  print(f"PC972 {lab} {bname}: n={len(evs)} share={len(evs)/max(len(pool),1):.4f} left={lf} left_share={(lf/len(evs) if evs else 0):.4f} tail={sum(1 for e in evs if is_tail(e))}")
print('trials=1 (972只描述2026-08左尾构成, 禁止立过滤/调参/月份剔除)')


# 组合层复刻948 (P2表对账)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
def portfolio(end):
 e=didx[end]; sg={t:v for t,v in sig.items() if t<e}
 fin=np.zeros((30,3)); ntr=[]; curves=[]
 for sd in range(30):
  rng=np.random.default_rng(sd); tl=[]; free=S
  for en in sorted(sg):
   if en<free or en>=e: continue
   idx=[i for i in sg[en] if np.isfinite(O[en,i])]
   if not idx: continue
   i=int(rng.choice(idx)); x=exit_next(en,i)
   if x is None or x<=en: continue
   tl.append((en,x,i)); free=x+1
  taken=[]; free2=S
  for en,x,i in tl:
   if en<free2: continue
   f=lotf(O[en,i])
   if f<=0: continue
   taken.append((en,x,i,f)); free2=x+1
  for ci,c in enumerate((0.0025,0.005,0.01)):
   eq=1.0
   for en,x,i,f in taken: eq*=1+f*(C[x,i]/O[en,i]-1-c)
   fin[sd,ci]=eq
  ntr.append(len(taken)); curve=np.ones(e-S+1); eq=1.0; ti=0
  for t in range(S,e+1):
   while ti<len(taken) and taken[ti][1]==t:
    en,x,i,f=taken[ti]; eq*=1+f*(C[x,i]/O[en,i]-1-0.005); ti+=1
   curve[t-S]=eq
  curves.append(curve)
 mdd=np.array([(cv/np.maximum.accumulate(cv)-1).min() for cv in curves])
 medcurve=curves[int(np.argsort(fin[:,1])[15])]
 bl=np.cumprod(1+mret[S+1:e+1]); bench=float(bl[-1]); bmdd=float((bl/np.maximum.accumulate(bl)-1).min())
 def wk(v,dd):
  lr=np.diff(np.log(np.maximum(v,1e-12))); out={}
  for i,dstr in enumerate(dd[1:]):
   k=datetime.date.fromisoformat(dstr).isocalendar()[:2]; out[k]=out.get(k,0)+lr[i]
  return out
 a=wk(medcurve,days[S:e+1]); bb=wk(np.concatenate([[1.0],bl]),days[S:e+1])
 keys=sorted(set(a)&set(bb)); av=np.array([a[k] for k in keys]); df=np.array([a[k]-bb[k] for k in keys])
 yr={}
 for y in range(2021,2027):
  idx=[i for i,x in enumerate(days[S:e+1]) if x[:4]==str(y)]
  if idx: yr[y]=round(float(medcurve[idx[-1]]/(medcurve[max(idx[0]-1,0)] if y>2021 else 1.0)),4)
 out=dict(end=end,signals=sum(len(v) for v in sg.values()),ntr_med=int(np.median(ntr)),
  costs={str(c):dict(med=round(float(np.median(fin[:,i])),4),p10=round(float(np.percentile(fin[:,i],10)),4),
   p90=round(float(np.percentile(fin[:,i],90)),4),mdd_med=round(float(np.median(mdd)),4)) for i,c in enumerate((0.0025,0.005,0.01))},
  yearly05_medseed=yr,bench=round(bench,4),bench_mdd=round(bmdd,4),
  weekly_n=len(keys),weekly_t=round(float(stats.ttest_1samp(av,0).statistic),3),
  weekly_t_vs_bench=round(float(stats.ttest_1samp(df,0).statistic),3))
 print('PORT',json.dumps(out,ensure_ascii=False)); return out
print('\nPORT组合对账:')
portfolio('2026-11-30'); portfolio('2026-12-11')
portfolio(max(x for x in days if x<='2023-12-31'))
print('trials=1 frozen, descriptive only, no tuning')
print('DONE')
