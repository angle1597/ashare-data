#!/usr/bin/env python3
"""4318 连续涨停炸板次日表现统计(主板非ST, 含成本; formal_pass=0, 只统计不作买入信号)。
背景: 4232连板(>=2板)次日开盘封死26.5666%买不进, 可买子集hold1均值-1.4165%(扣0.5%)。
本项问: 连板后先出现炸板日, 其次日开盘可买子集表现如何(与4232同引擎对照)。
写死定义(面板H/C口径, 沿4232的9.8%涨停近似):
 涨停日: 收盘涨幅 C[t]/C[t-1]-1>=9.8% 且当日有成交(V>0); 连板数=截至该日连续涨停天数。
 炸板日t: 前一日连板数 streak[t-1]>=2, 且当日触及涨停价近似 H[t]/C[t-1]-1>=9.8%,
          但收盘未封 C[t]/C[t-1]-1<9.8%; 资格(PIT,t日): 主板面板内、t有成交、非ST(isST[t]=0)、C[t]>=3。
次日可买性(4224/4232封死口径): en=t+1, 开盘封涨停 O[en]/C[t]-1>=9.5% 记封死买不进(保守上界);
 严格一字=主口径且(H-L)[en]/C[t]<=0.1%。可买子集=非封死。
收益(T+1可执行): en开盘买, en+1/en+5收盘卖(hold1/hold5), net=C[ex]/O[en]-1-cost,
 主成本往返0.5%, 三档0.25%/0.5%/1.0%。naive=含封死假装买; sealed=封死子集假装买(不可得,仅对照)。
周t: 可买子集net按入场日en所在ISO周(周一为键)取周内事件均值, t=mean/(std(ddof=1)/sqrt(n_weeks))。
两段: 信号日2021-2023 / 2024-2026(至2026-11-30)。窗口信号日2021-01-04..2026-11-30, trial_count=1,
 不扫阈值、不跑五线/分半、不报过线。
未核实: 涨停价为9.8%近似(真实涨停价=昨收x1.10按分取整, 面板复权/除权/新股无涨跌幅期未逐笔对账);
 H触及只知日线最高价, 炸板次数/回封/封单/盘中顺序无数据; 次日封死竞价排队与盘中开板可买性未核实;
 出场日停牌以面板收盘价计、未建模顺延卖出; 滑点/冲击未核实。"""
import warnings, hashlib
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from collections import defaultdict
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
print(f'PANEL T={T} N={N} {days[0]}..{days[-1]} signal_window=2021-01-04..2026-11-30 trial_count=1 main_cost_roundtrip=0.5% cost_grid=0.25%/0.5%/1.0%')
print('DEF limitup_close_ret>=9.8%; blast_day t: streak[t-1]>=2 & H[t]/C[t-1]-1>=9.8%(touch) & C[t]/C[t-1]-1<9.8%(not_sealed) & traded & nonST & C[t]>=3')
print('DEF sealed_next en=t+1 O[en]/C[t]-1>=9.5%(4224/4232); oneword +(H-L)[en]/C[t]<=0.1%; buyable=not sealed')
print('HOLD en open buy, sell en+1/en+5 close, net=gross-cost; weekly_t by ISO week of en, weekly event-mean')
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
ret=np.full((T,N),np.nan); ret[1:]=C[1:]/C[:-1]-1
hret=np.full((T,N),np.nan); hret[1:]=H[1:]/C[:-1]-1
limit=(ret>=0.098)&traded
streak=np.zeros((T,N),dtype=int)
for t in range(T):
 streak[t]=np.where(limit[t],(streak[t-1]+1 if t>0 else 1),0)
elig=traded&(~isST)&(C>=3)
win=np.array(['2021-01-04'<=x<='2026-11-30' for x in days])
# 锚点: 4232连板>=2原始事件(elig口径)应=18018
anchor=int((win[:,None]&elig&(streak>=2)).sum())
print(f'ANCHOR lianban_ge2_raw_elig={anchor} vs4232=18018 diff={anchor-18018:+d}')
# 漏斗: 连板后一日候选 -> 续封/炸板/未触及未封 -> 资格过滤
prev2=np.zeros((T,N),bool); prev2[1:]=streak[:-1]>=2
cand=win[:,None]&prev2&traded
cont_seal=cand&(ret>=0.098)
blast_raw=cand&(hret>=0.098)&(ret<0.098)
no_touch=cand&(hret<0.098)&(ret<0.098)
blast=blast_raw&elig
print(f'FUNNEL after_lianban_candidates={int(cand.sum())} continue_sealed_close={int(cont_seal.sum())}({100*cont_seal.sum()/cand.sum():.4f}%) blast_raw={int(blast_raw.sum())}({100*blast_raw.sum()/cand.sum():.4f}%) no_touch_no_seal={int(no_touch.sum())}({100*no_touch.sum()/cand.sum():.4f}%) blast_elig_nonST_pricege3={int(blast.sum())} blast_excluded_by_elig={int(blast_raw.sum()-blast.sum())}')
for lab,lo,hi in [('prev_streak2',2,2),('prev_streak3',3,3),('prev_streak4',4,4),('prev_streak_ge5',5,999)]:
 m=blast.copy(); m[1:]&= (streak[:-1]>=lo)&(streak[:-1]<=hi); m[0]=False
 print(f'FUNNEL {lab}_blast_elig={int(m.sum())}')
# 事件
ev=[]; no_entry=0
for t in range(1,T-1):
 if not win[t]: continue
 for j in np.where(blast[t])[0]:
  en=t+1
  if not (np.isfinite(O[en,j]) and O[en,j]>0 and traded[en,j]):
   no_entry+=1; continue
  gap=O[en,j]/C[t,j]-1
  sealed=gap>=0.095
  oneword=sealed and np.isfinite(H[en,j]) and np.isfinite(L[en,j]) and (H[en,j]-L[en,j])/C[t,j]<=0.001
  gross={}
  for h in (1,5):
   ex=en+h
   gross[h]=float(C[ex,j]/O[en,j]-1) if ex<T and np.isfinite(C[ex,j]) and C[ex,j]>0 else np.nan
  ev.append(dict(t=t,j=int(j),en=en,prev_streak=int(streak[t-1,j]),gap=float(gap),
                 sealed=bool(sealed),oneword=bool(oneword),sealed98=bool(gap>=0.098),
                 blast_close_ret=float(ret[t,j]),blast_hret=float(hret[t,j]),
                 gross=gross,year=days[t][:4],seg='2021-2023' if days[t]<='2023-12-31' else '2024-2026'))
n=len(ev); ns=sum(e['sealed'] for e in ev); no=sum(e['oneword'] for e in ev); n98=sum(e['sealed98'] for e in ev)
print(f'EVENTS blast_elig_raw={int(blast.sum())} no_entry_nextday={no_entry} events={n} signal_days={len(set(e["t"] for e in ev))} range={days[ev[0]["t"]]}..{days[ev[-1]["t"]]}')
print(f'BUYABLE sealed={ns} sealed_share%={100*ns/n:.4f} oneword={no} oneword_share%={100*no/n:.4f} sealed98={n98} sealed98_share%={100*n98/n:.4f} buyable={n-ns} buyable_share%={100*(n-ns)/n:.4f}')
def stats(a):
 a=np.array([x for x in a if np.isfinite(x)])
 if len(a)==0: return 'n=0'
 return f'n={len(a)} mean%={100*a.mean():+.4f} median%={100*np.median(a):+.4f} win%={100*(a>0).mean():.2f} p10%={100*np.percentile(a,10):+.4f} p90%={100*np.percentile(a,90):+.4f}'
def nets(sel,h,cost=0.005): return [e['gross'][h]-cost for e in sel]
buy=[e for e in ev if not e['sealed']]
print('BLASTDAY close_ret% '+stats([e['blast_close_ret'] for e in ev])+' | hret% '+stats([e['blast_hret'] for e in ev]))
for lab,sel in [('naive_all',ev),('buyable',buy),('sealed_hypothetical',[e for e in ev if e['sealed']]),('oneword_hypothetical',[e for e in ev if e['oneword']])]:
 for h in (1,5):
  print(f'RET {lab} hold{h} net0.5% '+stats(nets(sel,h)))
# 三档成本(可买子集)
for h in (1,5):
 print(f'COST buyable hold{h} gross '+stats([e["gross"][h] for e in buy]))
 for cost in (0.0025,0.005,0.01):
  print(f'COST buyable hold{h} cost={100*cost:.2f}% '+stats(nets(buy,h,cost)))
# 周t(可买, 主成本; 及三档hold1)
def weekly_t(sel,h,cost=0.005):
 wk=defaultdict(list)
 for e in sel:
  v=e['gross'][h]-cost
  if not np.isfinite(v): continue
  ts=pd.Timestamp(days[e['en']]); key=(ts-pd.Timedelta(days=int(ts.weekday()))).strftime('%Y-%m-%d')
  wk[key].append(v)
 wv=np.array([np.mean(wk[k]) for k in sorted(wk)])
 t=float(wv.mean()/(wv.std(ddof=1)/np.sqrt(len(wv)))) if len(wv)>1 and wv.std(ddof=1)>0 else float('nan')
 return len(wv),t,float(wv.mean()),float(wv.std(ddof=1))
for h in (1,5):
 nw,t,wm,ws=weekly_t(buy,h)
 print(f'WEEKLY buyable hold{h} net0.5% n_weeks={nw} weekly_t={t:+.4f} weekly_mean%={100*wm:+.4f} weekly_std%={100*ws:.4f}')
for cost in (0.0025,0.005,0.01):
 nw,t,wm,ws=weekly_t(buy,1,cost)
 print(f'WEEKLY buyable hold1 cost={100*cost:.2f}% n_weeks={nw} weekly_t={t:+.4f}')
# 两段
for seg in ('2021-2023','2024-2026'):
 sel=[e for e in ev if e['seg']==seg]; s=sum(e['sealed'] for e in sel); o=sum(e['oneword'] for e in sel)
 sb=[e for e in sel if not e['sealed']]
 print(f'SEG {seg} n={len(sel)} sealed={s}({100*s/len(sel):.4f}%) oneword={o}({100*o/len(sel):.4f}%) buyable={len(sb)}')
 for h in (1,5):
  nw,t,wm,ws=weekly_t(sb,h)
  print(f'RET seg{seg}_buyable hold{h} net0.5% '+stats(nets(sb,h))+f' weekly_t={t:+.4f} n_weeks={nw}')
# 分前连板档
for lab,lo,hi in [('prev_streak2',2,2),('prev_streak3',3,3),('prev_streak4',4,4),('prev_streak_ge5',5,999)]:
 sel=[e for e in ev if lo<=e['prev_streak']<=hi]; s=sum(e['sealed'] for e in sel)
 sb=[e for e in sel if not e['sealed']]
 print(f'STREAK {lab} n={len(sel)} sealed={s}({100*s/max(len(sel),1):.4f}%) buyable={len(sb)}')
 for h in (1,5):
  print(f'RET {lab}_buyable hold{h} net0.5% '+stats(nets(sb,h)))
# 炸板日收盘涨幅分档(描述)
for lab,lo,hi in [('blastclose_lt0',-9,0),('blastclose_0_5',0,0.05),('blastclose_5_9.8',0.05,0.098)]:
 sel=[e for e in ev if lo<=e['blast_close_ret']<hi]; s=sum(e['sealed'] for e in sel)
 sb=[e for e in sel if not e['sealed']]
 print(f'BLASTCLOSE {lab} n={len(sel)} share%={100*len(sel)/n:.4f} sealed_share%={100*s/max(len(sel),1):.4f} buyable={len(sb)} hold1 '+stats(nets(sb,1))+' | hold5 '+stats(nets(sb,5)))
# 逐年
for y in sorted(set(e['year'] for e in ev)):
 sel=[e for e in ev if e['year']==y]; s=sum(e['sealed'] for e in sel)
 sb=[e for e in sel if not e['sealed']]
 print(f'YEAR {y} n={len(sel)} sealed_share%={100*s/len(sel):.4f} buyable={len(sb)} hold1 '+stats(nets(sb,1))+' | hold5 '+stats(nets(sb,5)))
# 次日收盘续板占比
for lab,sel in [('buyable',buy),('sealed',[e for e in ev if e['sealed']]),('all',ev)]:
 cont=sum(1 for e in sel if limit[e['en'],e['j']])
 print(f'CONT {lab} en_close_limitup={cont}/{len(sel)}({100*cont/max(len(sel),1):.4f}%)')
print('NOTE 对照4232: 连板>=2次日封死26.5666% 一字13.1054% 可买hold1均值-1.4165%中位-2.5821%胜率40.42% hold5均值-3.6791%(扣0.5%); 本项为连板后炸板日的次日, 样本与4232不同日定义, 只对照不合并')
print('NOTE 未核实: 涨停价9.8%近似vs真实昨收x1.10分取整/复权除权/新股无涨跌幅期; H触及不知炸板次数回封封单盘中顺序; 次日封死竞价排队/盘中开板可买性; 出场停牌顺延卖出; 滑点冲击')
print('NOTE 只统计不作买入信号, 不报过线、不跑五线/奇偶分半')
print('formal_pass=0')
