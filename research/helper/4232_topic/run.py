#!/usr/bin/env python3
"""4232 连板股次日可买性与收益: T+1、涨停买不进限制后的真实可得收益(formal_pass=0,描述性审计)。
数据: 本地面板 cache_full5_v2+bs_aligned_v2(1500日x3446股,2020-09-28..2026-12-08),窗口信号日2021-01-04..2026-11-30。
连板定义: t日收盘涨幅 C[t]/C[t-1]-1>=9.8%(4224涨停近似)且t-1亦涨停,即连板数>=2;
 连板数=截至t的连续涨停天数;分档 2 / 3 / 4 / >=5。资格(PIT,t日): 主板面板内、t有成交(V>0)、非ST(isST[t]=0)、C[t]>=3。
次日可买性(4224封死口径): en=t+1,开盘封涨停 O[en]/C[t]-1>=9.5% 记买不进(保守上界);
 严格一字=主口径且(H-L)[en]/C[t]<=0.1%;附>=9.8%计数。可买子集=非封死。
收益(T+1可执行,扣0.5%往返): en开盘买,分别 en+1/en+5/en+10 收盘卖 net=C[ex]/O[en]-1-0.005;
 另报 en当日收盘相对开盘(不可卖,仅诊断,标记diag)。naive=含封死假装开盘买入;buyable=可买子集;sealed=封死子集假装买入。
另: 顺延买入(defer,4224口径): 封死事件顺延至en..en+5首个非封死开盘买、持有同长(en+1口径),无则剔除。
 逐年(信号年)、分连板档、分gap档(可买子集内)报。试验计数=1,不扫阈值、不跑五线/分半过线判定。
未核实: 竞价排队/封单/盘中开板后可买性、复权/除权对涨幅近似的影响、停牌日en无开盘的处理(计入no_entry剔除)。
"""
import warnings, hashlib
warnings.filterwarnings("ignore")
import numpy as np
from collections import defaultdict, Counter
W='/home/hatch/workspace/18w-work'
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()[:16]
print('SHA cache_full5_v2',sha(f'{W}/data/cache_full5_v2.npz'),'bs_aligned_v2',sha(f'{W}/bs_aligned_v2.npz'))
d=np.load(f'{W}/data/cache_full5_v2.npz'); O,C,H,L,V=(d[k].astype(float) for k in 'OCHLV')
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
print(f'PANEL T={T} N={N} {days[0]}..{days[-1]} signal_window=2021-01-04..2026-11-30 trial_count=1')
print('DEF limitup ret>=9.8%; lianban streak>=2; sealed_next O[en]/C[t]-1>=9.5%(4224); oneword + (H-L)[en]/C[t]<=0.1%')
print('HOLD en=t+1 open buy, sell en+1/en+5/en+10 close, net=gross-0.5%; en_close_diag not sellable(T+1)')
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
ret=np.full((T,N),np.nan); ret[1:]=C[1:]/C[:-1]-1
limit=(ret>=0.098)&traded
# streak
streak=np.zeros((T,N),dtype=int)
for t in range(T):
 streak[t]=np.where(limit[t],(streak[t-1]+1 if t>0 else 1),0)
elig=traded&(~isST)&(C>=3)
sig=np.zeros((T,N),bool)
for t in range(T):
 if '2021-01-04'<=days[t]<='2026-11-30':
  sig[t]=elig[t]&(streak[t]>=2)
print(f'FUNNEL limitup_stockdays_window={int((limit&elig)[[t for t in range(T) if "2021-01-04"<=days[t]<="2026-11-30"]].sum())} lianban_ge2_raw={int(sig.sum())}')
for lab,lo,hi in [('streak2',2,2),('streak3',3,3),('streak4',4,4),('streak_ge5',5,999)]:
 print(f'FUNNEL {lab}={int((sig&(streak>=lo)&(streak<=hi)).sum())}')
# events
ev=[]; no_entry=0
for t in range(T-1):
 for j in np.where(sig[t])[0]:
  en=t+1
  if not (np.isfinite(O[en,j]) and O[en,j]>0 and traded[en,j]):
   no_entry+=1; continue
  gap=O[en,j]/C[t,j]-1
  sealed=gap>=0.095
  oneword=sealed and np.isfinite(H[en,j]) and np.isfinite(L[en,j]) and (H[en,j]-L[en,j])/C[t,j]<=0.001
  nets={}
  for h in (1,5,10):
   ex=en+h
   nets[h]=float(C[ex,j]/O[en,j]-1-0.005) if ex<T and np.isfinite(C[ex,j]) and C[ex,j]>0 else np.nan
  diag=float(C[en,j]/O[en,j]-1-0.005) if np.isfinite(C[en,j]) else np.nan
  # defer (hold1)
  net_d=np.nan; delay=-1
  for dd in range(0,6):
   e2=en+dd
   if e2+1>=T: break
   if not (np.isfinite(O[e2,j]) and O[e2,j]>0 and traded[e2,j] and np.isfinite(C[e2-1,j]) and C[e2-1,j]>0): continue
   if O[e2,j]/C[e2-1,j]-1>=0.095: continue
   if not (np.isfinite(C[e2+1,j]) and C[e2+1,j]>0): continue
   net_d=float(C[e2+1,j]/O[e2,j]-1-0.005); delay=dd; break
  ev.append(dict(t=t,j=int(j),streak=int(streak[t,j]),gap=float(gap),sealed=bool(sealed),oneword=bool(oneword),
                 sealed98=bool(gap>=0.098),nets=nets,diag=diag,net_d=net_d,delay=delay,year=days[t][:4]))
n=len(ev); ns=sum(e['sealed'] for e in ev); no=sum(e['oneword'] for e in ev); n98=sum(e['sealed98'] for e in ev)
print(f'EVENTS raw={int(sig.sum())} no_entry_nextday={no_entry} events={n} signal_days={len(set(e["t"] for e in ev))} range={days[ev[0]["t"]]}..{days[ev[-1]["t"]]}')
print(f'BUYABLE sealed={ns} sealed_share%={100*ns/n:.4f} oneword={no} oneword_share%={100*no/n:.4f} sealed98={n98} sealed98_share%={100*n98/n:.4f} buyable={n-ns} buyable_share%={100*(n-ns)/n:.4f}')
def stats(a):
 a=np.array([x for x in a if np.isfinite(x)])
 if len(a)==0: return 'n=0'
 return f'n={len(a)} mean%={100*a.mean():+.4f} median%={100*np.median(a):+.4f} win%={100*(a>0).mean():.2f} p10%={100*np.percentile(a,10):+.4f} p90%={100*np.percentile(a,90):+.4f}'
for lab,sel in [('naive_all',ev),('buyable',[e for e in ev if not e['sealed']]),('sealed_hypothetical',[e for e in ev if e['sealed']]),('oneword_hypothetical',[e for e in ev if e['oneword']])]:
 for h in (1,5,10):
  print(f'RET {lab} hold{h} '+stats([e['nets'][h] for e in sel]))
 print(f'RET {lab} en_close_diag '+stats([e['diag'] for e in sel]))
# defer combined: buyable as-is + sealed deferred (hold1); dropped if no defer
comb=[e['nets'][1] if not e['sealed'] else e['net_d'] for e in ev]
print('RET defer_combined hold1 '+stats(comb)+f' dropped_no_defer={sum(1 for e in ev if e["sealed"] and not np.isfinite(e["net_d"]))}')
print(f'DEFER sealed_delay_dist={dict(sorted(Counter(e["delay"] for e in ev if e["sealed"]).items()))}')
# by streak
for lab,lo,hi in [('streak2',2,2),('streak3',3,3),('streak4',4,4),('streak_ge5',5,999)]:
 sel=[e for e in ev if lo<=e['streak']<=hi]; s=sum(e['sealed'] for e in sel); o=sum(e['oneword'] for e in sel)
 print(f'STREAK {lab} n={len(sel)} sealed={s}({100*s/max(len(sel),1):.4f}%) oneword={o}({100*o/max(len(sel),1):.4f}%) buyable={len(sel)-s}')
 for sub,ss in [('buyable',[e for e in sel if not e['sealed']]),('naive',sel)]:
  print(f'RET {lab}_{sub} hold1 '+stats([e['nets'][1] for e in ss])+' | hold5 '+stats([e['nets'][5] for e in ss]))
# by year
for y in sorted(set(e['year'] for e in ev)):
 sel=[e for e in ev if e['year']==y]; s=sum(e['sealed'] for e in sel); o=sum(e['oneword'] for e in sel)
 buy=[e for e in sel if not e['sealed']]
 print(f'YEAR {y} n={len(sel)} sealed={s}({100*s/len(sel):.4f}%) oneword={o}({100*o/len(sel):.4f}%) buyable={len(buy)}')
 print(f'RET year{y}_buyable hold1 '+stats([e['nets'][1] for e in buy])+' | hold5 '+stats([e['nets'][5] for e in buy])+' | hold10 '+stats([e['nets'][10] for e in buy]))
 print(f'RET year{y}_naive hold1 '+stats([e['nets'][1] for e in sel]))
# gap bands within buyable (hold1)
bands=[('gap_lt0',-9,0),('gap_0_3',0,0.03),('gap_3_6',0.03,0.06),('gap_6_9.5',0.06,0.095)]
for lab,lo,hi in bands:
 sel=[e for e in ev if not e['sealed'] and lo<=e['gap']<hi]
 print(f'GAPBAND {lab} n={len(sel)} share_of_buyable%={100*len(sel)/max(n-ns,1):.4f} hold1 '+stats([e['nets'][1] for e in sel])+' | hold5 '+stats([e['nets'][5] for e in sel]))
# next-day limit continuation among buyable/sealed: en close limitup share
# (need ret[en]) recompute via ev t
for lab,sel in [('buyable',[e for e in ev if not e['sealed']]),('sealed',[e for e in ev if e['sealed']]),('all',ev)]:
 cont=sum(1 for e in sel if limit[e['t']+1,e['j']])
 print(f'CONT {lab} en_close_limitup={cont}/{len(sel)}({100*cont/max(len(sel),1):.4f}%)')
print('NOTE sealed=4224 open-gap>=9.5% proxy, conservative upper bound; intraday open-board buyability unverified')
print('formal_pass=0')
