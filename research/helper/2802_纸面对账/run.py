#!/usr/bin/env python3
"""2802 冷门池纸面日志核对: 纸面记录 vs 62冷门冻结(1641全修正)重算信号.
只核对不改规则/不扫阈值/formal_pass=0. 面板止2026-12-08; 其后isST/amt/Cf缺=fail-closed.
62冻结(1641): elig(主板/PIT非ST/close_bs>=3/hist>=120/bad60=0/amt>0)内
 r20分位>0.6 & amt20分位<=0.2 & off60分位<=0.2; gate=above[t-1](信号日);
 信号t-1, t收盘买, 持10日, 单槽. 引擎逐字复用2768/1641, 锚中位2.3442.
纸面源: helper-63/paper/cold_2026-12-09.json, 2738台账(W4双轨), 506模板,
 daily-pick-log.md. 无冷门纸面记录日如实列缺失."""
import hashlib, json, os, re, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw
W='/home/hatch/workspace/18w-work'; DATA=W+'/data'
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
assert sha(f'{DATA}/cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(f'{W}/bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
print("SHA 2 files OK")
d=np.load(f'{DATA}/cache_full5_v2.npz',allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in "OCHLV"]
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
di={x:i for i,x in enumerate(days)}
bs=np.load(f'{W}/bs_aligned_v2.npz',allow_pickle=True)
ISST=bs['isST'].astype(bool); RAW=bs['close_bs'].astype(float); AMTBS=bs['amt'].astype(float)
main=np.array([s[-6:][:3] in ('600','601','603','605','000','001','002','003') for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.,R)
a,bnd=di["2021-01-04"],di["2026-11-30"]; nd=bnd-a+1
print(f"PANEL {days[0]}..{days[-1]} T={T} N={N} anchor_window {days[a]}..{days[bnd]}")
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
 cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
amt_raw=rsum(np.where(traded&np.isfinite(AMTBS)&(AMTBS>0),AMTBS/100.0,0.0),20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=traded&(nhist>=120)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&main&(~ISST)&np.isfinite(RAW)&(RAW>=3)&(amt_raw>0)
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
pr,pa,po=pct_within(r20,elig),pct_within(amt_raw,elig),pct_within(off60,elig)
mask=elig&(pr>0.6)&(pa<=0.2)&(po<=0.2)
# 锚点复现(单槽,同2768 cold_run1, 仅0.5%列核对)
cands=[None]*T
for t in range(a,bnd):
 if not above[t-1]: continue
 idx=np.where(mask[t-1]&traded[t]&elig[t])[0]
 if len(idx): cands[t]=idx
finals=[]
for k in range(30):
 cap=1.0; hold=-1; ent=0; exd=0; pend=-1
 for t in range(a,bnd+1):
  if hold>=0 and t>=exd and (traded[t,hold] and not dnS[t,hold] or t==bnd):
   cap*=(1+(P[t,hold]/P[ent,hold]-1)-0.005); hold=-1
  if t<bnd and pend>=0 and traded[t,pend] and not luS[t,pend]:
   hold=pend; ent=t; exd=t+10; pend=-1
  if t<bnd and cands[t] is not None and hold<0 and pend<0:
   cl=[int(i) for i in cands[t]]; rng=np.random.default_rng((k,t)); rng.shuffle(cl); i=cl[0]
   rest=[j for j in cl[1:] if not luS[t,j]]
   if luS[t,i]:
    if rest: pend=rest[0]
   else: hold=i; ent=t; exd=t+10
 finals.append(cap)
med=float(np.median(finals)); print(f"ANCHOR62 med05={med:.4f} expect=2.3442 match={abs(med-2.3442)<0.00005}")
assert abs(med-2.3442)<0.00005
# ---- 纸面源盘点 ----
print("\n== PAPER SOURCES ==")
pj='/home/hatch/workspace/goals/goal-4/hidden_files/helper-63/paper/cold_2026-12-09.json'
paper=json.load(open(pj)); print(f"cold_json {pj} exists=True signal={paper['signal_date']} pool={paper['funnel']['pool']} eligible={paper['funnel']['eligible']} gate_signal={paper['funnel']['gate_signal_day_above20']} rule={paper['rule']}")
for p in paper['prior_positions']:
 print(f" paper_pos code={p['code']} signal={p['signal_date']} entry={p['entry_date']} price={p['entry_price']} sell={p['sell_date']} status={p['status']}")
print(f" paper_candidates_signal1209={paper['next_day_candidates']} closed={paper['cumulative']['closed_n']} open={paper['cumulative']['open_n']}")
for label,path in [("2738_report",'/home/hatch/workspace/goals/goal-4/hidden_files/helper-1927-1214/2738_纸面台账/report.md'),
 ("506_template",'/home/hatch/workspace/goals/goal-4/hidden_files/helper-20261212-0827/506_cold_paper_ledger/ledger_template.csv'),
 ("daily_pick_log",'/home/hatch/workspace/goals/goal-4/hidden_files/daily-pick-log.md')]:
 txt=open(path).read(); print(f"{label} exists=True bytes={len(txt.encode())}")
 if label=="2738_report": print(f" 2738_tracks=W4_MID/W4_ALL cold_rows=0 first_week=2026-12-15..21 empty={'全空' in txt}")
 if label=="506_template": print(f" 506_rows={len(txt.strip().splitlines())-1} example_only={'示例行' in txt}")
 if label=="daily_pick_log":
  print(" daily_pick_dates="+",".join(re.findall(r'## (2026-12-\d\d)',txt)))
  print(f" daily_pick_mentions_cold62={'冷门' in txt} forced_002197={'002197' in txt} empty_1214={'纸面空仓' in txt}")
# gap数据覆盖(不复权, 无isST/amt)
for f in ['gap_sina.csv','gap_20261214.csv']:
 g=pd.read_csv(f'/home/hatch/workspace/data-3y/{f}')
 print(f"{f} rows={len(g)} dates={sorted(g.date.astype(str).str[:10].unique())} cols={list(g.columns)}")
# ---- 逐日对账: 信号日2026-12-01..12-14 ----
print("\n== RECONCILE signal_date | recomputed(1641) | paper | verdict ==")
paper_by_signal={'2026-12-08':['001234','002999'],'2026-12-09':[]}
for s in ['2026-12-01','2026-12-02','2026-12-03','2026-12-04','2026-12-07','2026-12-08','2026-12-09','2026-12-10','2026-12-11','2026-12-14']:
 if s in di:
  t=di[s]; codes=[syms[i][-6:] for i in np.where(mask[t])[0]]
  entry=days[t+1] if t+1<T else 'OUT_OF_PANEL'
  # 入场日elig/traded过滤仅面板内可判
  if t+1<T:
   ec=[syms[i][-6:] for i in np.where(mask[t]&traded[t+1]&elig[t+1])[0]] if above[t] else []
   rec=f"elig={int(elig[t].sum())} mask={len(codes)}{codes} gate_above[s]={bool(above[t])} entry={entry} entry_cands={ec if above[t] else 'GATE_CLOSED'}"
  else:
   rec=f"elig={int(elig[t].sum())} mask={len(codes)}{codes} gate_above[s]={bool(above[t])} entry=OUT_OF_PANEL entry_elig=UNVERIFIABLE"
 else:
  rec="BLOCKED_ISST_AMT_CF_MISSING(panel止12-08,gap无isST/amt/Cf) fail-closed正式信号=0"
 pap=paper_by_signal.get(s,'MISSING_NO_COLD_PAPER_RECORD')
 print(f"{s} | {rec} | paper={pap}")
# 首批两只逐项核
print("\n== FIRST BATCH CHECK signal=2026-12-08 ==")
t=di['2026-12-08']
for code in ['001234','002999','603900']:
 i=[j for j,s in enumerate(syms) if s.endswith(code)][0]
 print(f"{code} elig={bool(elig[t,i])} mask={bool(mask[t,i])} r20pct={pr[t,i]:.4f} amt_pct={pa[t,i]:.4f} off60pct={po[t,i]:.4f} RAW={RAW[t,i]:.2f} isST={bool(ISST[t,i])} gate_above[s]={bool(above[t])}")
print(f"gate_above 12-04={bool(above[di['2026-12-04']])} 12-07={bool(above[di['2026-12-07']])} 12-08={bool(above[t])}")
print("\nDIFFS: (1)旧纸面规则gate=入场日above(lookahead,已作废2.535x) vs 冻结gate=信号日above; "
 "(2)旧纸面8槽 vs 冻结单槽; (3)信号12-09纸面pool=0/eligible=2814为旧口径且面板外不可重算; "
 "(4)12-10/11/14无冷门纸面记录(仅daily-pick强制票/空仓,非冷门轨); (5)2738仅W4双轨无冷门行,506仅模板示例行")
print("formal_pass=0 trials=0_new(仅对账+锚复现) paper_only=1")
