#!/usr/bin/env python3
"""2747 W4中盘时间聚集诊断: 冻结2742修正口径, 只做描述统计, 不调参不选层, 纸面only.
基底: 2742_中盘CAP修正__run.py (CAP_new=close_bs[s-1]*liqaShare[s], pubDate<s PIT;
合格宇宙 main&valid&~isST&Cf>=3; 三分位PIT切点; W4信号首板涨停>=9.5%/s-1未涨停/
rp60<=0.5; 次日开盘落前收[0.96,0.97]买; 单槽1万整手同日多信号种子0-29随机抽1;
再下一日收盘卖, 跌停/停牌顺延; 主判成本0.5%, 三档成本并列).
本项新增(全部描述性, 无新参数/阈值扫描):
 1) 中盘83候选按入场年/月分布(含每百交易日密度, 集中度HHI, 滚动20/60交易日聚集峰值);
 2) 同日多信号天数与冲突率(候选层超额 + 单槽逐种子未执行分解: 同日未抽中/槽位占用);
 3) 单槽种子0-29终值离散(min/p10/中位/p90/max等)与抽样导致的五线判定稳定性
    (逐种子过线份额/种子bootstrap2000次重算L1-L4/留一法LOSO/逐种子L5重抽p10分布);
 4) 候选间隔天数分布(入场日间隔/候选间隔, 交易日与自然日; 逐种子执行间隔与槽位利用率).
五线映射同2722/2742: L1中位>1.44, L2两段(2021-23/2024-26)中位均>1, L3种子p10>1,
L4中位-同档随机对照>0.2, L5交易因子重抽p10>1. 奇偶分半=代码末位(不换分半).
定级: 本项为时间聚集诊断, 不产生过线判定; 中盘为事后选层且2741多重校正未过,
formal_pass=0, 降级观察, 纸面only, 不报过线, 不动真钱不下单.
试验数: 1冻结规则x(全样本+奇半+偶半)x3成本 + 种子bootstrap2000 + LOSO30 +
逐种子因子重抽500/种子; 不扫阈值不换分半不调参数. 累计已试精确数未核实.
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
print(f"PANEL {days[0]}..{days[-1]} T={T} N={N} SHA3=OK")
# ---- PIT liqaShare + CAP_new (同2742) ----
fin=pd.read_csv(f'{DATA}/fin_bs.csv.gz',usecols=['code','pubDate','statDate','liqaShare'])
fin=fin[fin.liqaShare>0].copy(); fin['sym']=fin.code.str.replace('.','',regex=False)
fin=fin.sort_values(['pubDate','statDate']); sym_idx={s:i for i,s in enumerate(syms)}
liqa=np.full((T,N),np.nan)
day_ord=np.array([datetime.strptime(x,'%Y-%m-%d').toordinal() for x in days]); n_fin=0
for code,pub,liq in zip(fin.sym,fin.pubDate,fin.liqaShare):
 i=sym_idx.get(code)
 if i is None: continue
 po=datetime.strptime(str(pub)[:10],'%Y-%m-%d').toordinal()
 t=int(np.searchsorted(day_ord,po,side='right'))
 if t>=T: continue
 liqa[t,i]=liq; n_fin+=1
for t in range(1,T):
 m=~np.isfinite(liqa[t]); liqa[t,m]=liqa[t-1,m]
CAP=np.full((T,N),np.nan); CAP[1:]=close_bs[:-1]*liqa[1:]
def tertile(elig,cap):
 tert=np.full(N,-1,dtype=int); cuts=None
 ok=elig&np.isfinite(cap)&(cap>0)
 if ok.sum()>=30:
  q1,q2=np.quantile(cap[ok],[1/3,2/3]); cuts=(float(q1),float(q2))
  tert[ok&(cap<=q1)]=0; tert[ok&(cap>q1)&(cap<=q2)]=1; tert[ok&(cap>q2)]=2
 return tert,cuts
Hx=pd.DataFrame(H).rolling(60,min_periods=1).max().values
Lx=pd.DataFrame(L).rolling(60,min_periods=1).min().values
RP60=(Cf-Lx)/np.maximum(Hx-Lx,1e-12)
a,bnd=di["2021-01-04"],di["2026-11-30"]
m_=main&np.isfinite(C)&(np.nan_to_num(V)>0)&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
ew_eq=np.cumprod(1+mret[a:bnd+1]); print(f"W4 window entry {days[a]}..{days[bnd]} EW={ew_eq[-1]:.4f} fin_rows_used={n_fin}")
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
print(f"FUNNEL W4候选={len(cand_base)} 入场日={len(set(c[0] for c in cand_base))} (2742应为247/186)")
TERT=np.full((T,N),-1,dtype=np.int8); cs=[];cl=[]
for s in range(a-1,bnd):
 elig=main&valid[s]&~isST[s]&(Cf[s]>=3)
 tert,cuts=tertile(elig,CAP[s]); TERT[s]=tert
 if cuts: cs.append(cuts[0]/1e8); cl.append(cuts[1]/1e8)
print(f"CUT median_yi small_max={np.median(cs):.2f} large_min={np.median(cl):.2f} (2742应为36.46/99.15)")
cand_all=[(en,i,x,int(TERT[en-1,i])) for en,i,x in cand_base]
cnt=Counter(c[3] for c in cand_all)
print(f"FUNNEL 已分档 small={cnt[0]} mid={cnt[1]} large={cnt[2]} unclassified={cnt[-1]} (2742应为111/83/47/6)")
mid=[c for c in cand_all if c[3]==1]
mid_days=sorted(set(c[0] for c in mid))
print(f"FUNNEL 中盘候选={len(mid)} 入场日={len(mid_days)} 首={days[mid_days[0]]} 末={days[mid_days[-1]]} (2742应为83/70)")
assert len(cand_base)==247 and len(mid)==83 and len(mid_days)==70
def ev_ret(en,i,x,cost=0.005):
 px=O[en,i]; sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
 return f*(Cf[min(x,bnd),i]/px-1-cost)
# ================= 1) 年/月分布 =================
win_days=list(range(a,bnd+1))
td_year=Counter(days[t][:4] for t in win_days); td_moy=Counter(days[t][5:7] for t in win_days)
td_ym=Counter(days[t][:7] for t in win_days)
cand_year=Counter(days[c[0]][:4] for c in mid); day_year=Counter(days[t][:4] for t in mid_days)
cand_moy=Counter(days[c[0]][5:7] for c in mid); cand_ym=Counter(days[c[0]][:7] for c in mid)
print("\n== 年分布 (入场日口径; ev=事件层净收益0.5%成本, 描述性) ==")
for y in sorted(td_year):
 ev=np.array([ev_ret(en,i,x) for en,i,x,_ in mid if days[en][:4]==y])
 print(f"YEAR {y} 交易日={td_year[y]} 候选={cand_year.get(y,0)} 份额={cand_year.get(y,0)/len(mid):.4f} "
  f"入场日={day_year.get(y,0)} 候选/入场日={cand_year.get(y,0)/max(day_year.get(y,0),1):.4f} "
  f"候选/百交易日={100*cand_year.get(y,0)/td_year[y]:.4f} ev_n={len(ev)} "
  f"ev_mean={ev.mean():.4f} ev_med={np.median(ev):.4f} ev_win={np.mean(ev>0):.4f}" if len(ev) else
  f"YEAR {y} 交易日={td_year[y]} 候选=0 入场日=0")
print("== 月份(1-12合并)分布 ==")
for mo in [f"{k:02d}" for k in range(1,13)]:
 print(f"MOY {mo} 交易日={td_moy[mo]} 候选={cand_moy.get(mo,0)} 份额={cand_moy.get(mo,0)/len(mid):.4f} "
  f"候选/百交易日={100*cand_moy.get(mo,0)/td_moy[mo]:.4f}")
print("== 年-月矩阵 (行=年, 列=01..12) ==")
for y in sorted(td_year):
 row=[cand_ym.get(f"{y}-{k:02d}",0) for k in range(1,13)]
 print(f"YM {y} {row} 合计={sum(row)} 有候选月={sum(1 for v in row if v>0)} 单月最大={max(row)}")
ym_all=[cand_ym.get(k,0) for k in sorted(td_ym)]
def hhi(counts):
 p=np.array(counts,dtype=float)/sum(counts); return float((p**2).sum())
for name,counts in [('年',[cand_year.get(y,0) for y in sorted(td_year)]),
 ('月份合并',[cand_moy.get(f"{k:02d}",0) for k in range(1,13)]),('年-月',ym_all)]:
 h=hhi(counts); print(f"CONC {name} HHI={h:.4f} 有效组数={1/h:.4f} 组数={len(counts)} 最大份额={max(counts)/sum(counts):.4f} 零候选组={sum(1 for v in counts if v==0)}")
print(f"CONC 2022+2026候选={cand_year['2022']+cand_year['2026']} 份额={(cand_year['2022']+cand_year['2026'])/len(mid):.4f} "
 f"2023+2024候选={cand_year['2023']+cand_year['2024']} 份额={(cand_year['2023']+cand_year['2024'])/len(mid):.4f}")
print(f"YM 最大单月候选={max(ym_all)} 月份={[k for k in sorted(td_ym) if cand_ym.get(k,0)==max(ym_all)]} "
 f"窗口月数={len(td_ym)} 有候选月={sum(1 for v in ym_all if v>0)}")
# 滚动聚集峰值: 以每个交易日为窗首, 窗内候选数
en_arr=np.array(sorted(c[0] for c in mid))
for Wd in (20,60,120):
 cnts=np.array([int(((en_arr>=t)&(en_arr<t+Wd)).sum()) for t in win_days])
 j=int(np.argmax(cnts))
 print(f"BURST 滚动{Wd}交易日 候选数 max={cnts.max()} 窗首={days[win_days[j]]} 中位={np.median(cnts):.4f} "
  f"p90={np.percentile(cnts,90):.4f} 均值={cnts.mean():.4f} 占全部候选={cnts.max()/len(mid):.4f}")
# ================= 2) 同日多信号与冲突 =================
per_day=Counter(c[0] for c in mid); mult=Counter(per_day.values())
multi_days=[t for t in mid_days if per_day[t]>=2]
excess=len(mid)-len(mid_days); in_multi=sum(per_day[t] for t in multi_days)
print("\n== 同日多信号 (候选层) ==")
print(f"SAMEDAY 每入场日候选数分布={dict(sorted(mult.items()))} 入场日={len(mid_days)} 候选={len(mid)}")
print(f"SAMEDAY 多信号日(>=2)={len(multi_days)} 占入场日={len(multi_days)/len(mid_days):.4f} "
 f"多信号日候选={in_multi} 占候选={in_multi/len(mid):.4f} 超额候选(83-70)={excess} 超额率={excess/len(mid):.4f} "
 f"单日最大={max(per_day.values())}")
print(f"SAMEDAY 多信号日按年={dict(sorted(Counter(days[t][:4] for t in multi_days).items()))}")
for t in multi_days:
 codes=[syms[i] for en,i,x,_ in mid if en==t]
 print(f"  MULTI {days[t]} n={per_day[t]} codes={codes}")
# ================= 单槽模拟 (同2742 run, 加冲突分解记账, RNG调用序不变) =================
wk_idx=[]; _wk={}
for i in range(a,bnd+1):
 dt=pd.Timestamp(days[i]); _wk.setdefault((dt.isocalendar()[0],dt.isocalendar()[1]),[]).append(i)
wk_idx=np.array([v[-1] for v in _wk.values()])
ew_w=np.diff(np.log(np.concatenate([[1.],ew_eq[wk_idx-a]])))
def by_(parity=None):
 by={}
 for en,i,x,tert in mid:
  if parity is not None and int(syms[i][-1])%2!=parity: continue
  by.setdefault(en,[]).append((i,x))
 return by
def run(by,cost,seed,aa=None,bb=None):
 aa=a if aa is None else aa; bb=bnd if bb is None else bb
 rng=np.random.default_rng(seed); cap=1.0; eq=np.ones(bb-aa+1); cur=None; free=-1; facs=[]; entries=[]
 trades=[]  # (en,x_clamped)
 for t in range(aa,bb+1):
  if cur and t>=cur[2]:
   i,en,x,px,f=cur; r=Cf[x,i]/px-1; cap*=(1+f*(r-cost)); facs.append(1+f*(r-cost)); free=x; cur=None
  if cur is None and t>free and t in by and t<bb:
   lst=by[t]; i,x=lst[int(rng.choice(len(lst)))]; px=O[t,i]
   sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
   cur=(i,t,min(x,bb),px,f); entries.append(t); trades.append((t,min(x,bb)))
  eq[t-aa]=cap*(1+cur[4]*(Cf[t,cur[0]]/cur[3]-1)) if cur else cap
 if cur:
  i,en,x,px,f=cur; r=Cf[bb,i]/px-1; facs.append(1+f*(r-cost)); eq[-1]=cap*(1+f*(r-cost))
 return eq,facs,entries,trades
def conflict_decomp(by,trades):
 """逐候选归类: 执行 / 同日未抽中(当日有交易开始) / 槽位占用(当日无交易开始且在某交易占用期en..x内) / 其他."""
 starts=set(en for en,_ in trades); occ=set()
 for en,x in trades: occ.update(range(en,x+1))
 n_exec=len(trades); n_same=0; n_slot=0; n_other=0
 for en,lst in by.items():
  if en in starts: n_same+=len(lst)-1
  elif en in occ: n_slot+=len(lst)
  else: n_other+=len(lst)
 return n_exec,n_same,n_slot,n_other
def random_ctrl(entries,parity=None):
 pools={}
 for en in set(entries):
  s=en-1
  pool=np.where(main&valid[s]&~isST[s]&(Cf[s]>=3)&np.isfinite(O[en])&(O[en]>0))[0]
  pool=np.array([i for i in pool if TERT[s,i]==1])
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
def qstats(v):
 v=np.array(v,dtype=float)
 return dict(n=len(v),min=round(float(v.min()),4),p10=round(float(np.percentile(v,10)),4),
  p25=round(float(np.percentile(v,25)),4),med=round(float(np.median(v)),4),
  p75=round(float(np.percentile(v,75)),4),p90=round(float(np.percentile(v,90)),4),
  max=round(float(v.max()),4),mean=round(float(v.mean()),4),sd=round(float(v.std(ddof=1)),4))
SEGS=dict(seg21_23=("2021-01-04","2023-12-29"),seg24_26=("2024-01-02","2026-11-30"))
res={}
for gname,parity in [('mid_full',None),('mid_odd',1),('mid_even',0)]:
 by=by_(parity); cand=sum(len(v) for v in by.values())
 terms={}; facs_by_seed=[]; eqs=[]; ntrs=[]; conflicts=[]; util=[]; exec_gaps=[]; idle_gaps=[]
 for cost in (0.0025,0.005,0.01):
  terms[cost]=np.array([run(by,cost,sd)[0][-1] for sd in range(30)])
 for sd in range(30):
  eq,facs,entries,trades=run(by,0.005,sd); eqs.append(eq); facs_by_seed.append(facs); ntrs.append(len(facs))
  conflicts.append(conflict_decomp(by,trades))
  util.append(sum(x-en+1 for en,x in trades)/(bnd-a+1))
  for (en1,x1),(en2,x2) in zip(trades,trades[1:]):
   exec_gaps.append(en2-en1); idle_gaps.append(en2-x1-1)
 seg_terms={k:np.array([run(by,0.005,sd,di[s],di[e])[0][-1] for sd in range(30)]) for k,(s,e) in SEGS.items()}
 _,_,entries0,_=run(by,0.005,0); rc=random_ctrl(entries0,parity)
 # 池化重抽L5 (同2742: 每种子500次, rng 20261211 顺序消耗)
 rng=np.random.default_rng(20261211); pooled=[]
 for facs in facs_by_seed:
  f=np.array(facs); idx=rng.integers(0,len(f),size=(500,len(f))); pooled.append(np.prod(f[idx],axis=1))
 pooled=np.concatenate(pooled); boot_p10=round(float(np.percentile(pooled,10)),4)
 # 逐种子L5: 每种子自身因子重抽500次p10 (rng 2747+seed 独立)
 per_seed_boot=[]
 for sd,facs in enumerate(facs_by_seed):
  f=np.array(facs); r2=np.random.default_rng(2747+sd)
  idx=r2.integers(0,len(f),size=(500,len(f))); per_seed_boot.append(float(np.percentile(np.prod(f[idx],axis=1),10)))
 per_seed_boot=np.array(per_seed_boot)
 t05=terms[0.005]
 lines=dict(L1=bool(np.median(t05)>1.44),L2=bool(np.median(seg_terms['seg21_23'])>1 and np.median(seg_terms['seg24_26'])>1),
  L3=bool(np.percentile(t05,10)>1),L4=bool(np.median(t05)-rc>0.2),L5=bool(boot_p10>1))
 dd=float(np.median([(eq/np.maximum.accumulate(eq)-1).min() for eq in eqs]))
 print(f"\n== {gname} 候选={cand} 入场日={len(by)} 单槽笔数中位={np.median(ntrs):.0f} 笔数范围={min(ntrs)}..{max(ntrs)} ==")
 print(f"SEEDTERM cost025 med={np.median(terms[0.0025]):.4f} | cost05 {qstats(t05)} | cost10 med={np.median(terms[0.01]):.4f}")
 print(f"SEEDTERM 逐种子终值(0.5%)={[round(float(v),4) for v in t05]}")
 print(f"SEEDTERM max/min={t05.max()/t05.min():.4f} IQR={np.percentile(t05,75)-np.percentile(t05,25):.4f} "
  f"CV={t05.std(ddof=1)/t05.mean():.4f} 种子>1.44份额={np.mean(t05>1.44):.4f} >=2份额={np.mean(t05>=2):.4f} <=1份额={np.mean(t05<=1):.4f}")
 _vc=Counter(round(float(v),4) for v in t05)
 print(f"SEEDTERM distinct终值数={len(_vc)} 最频值计数={_vc.most_common(3)}")
 print(f"SEEDHALF 种子0-14 med={np.median(t05[:15]):.4f} p10={np.percentile(t05[:15],10):.4f} | "
  f"种子15-29 med={np.median(t05[15:]):.4f} p10={np.percentile(t05[15:],10):.4f} (诊断, 非奇偶分半)")
 print(f"SEG seg21_23 med={np.median(seg_terms['seg21_23']):.4f} 逐种子>1份额={np.mean(seg_terms['seg21_23']>1):.4f} | "
  f"seg24_26 med={np.median(seg_terms['seg24_26']):.4f} 逐种子>1份额={np.mean(seg_terms['seg24_26']>1):.4f}")
 print(f"LINES {lines} pass={sum(lines.values())}/5 rand_ctrl={rc} incr={np.median(t05)-rc:.4f} boot_p10_pooled={boot_p10} dd_med={dd:.4f}")
 print(f"L5逐种子重抽p10 {qstats(per_seed_boot)} >1份额={np.mean(per_seed_boot>1):.4f}")
 # 种子bootstrap: 30种子有放回重抽2000次, 联合重算L1-L4 (L4对照固定rc, L5见逐种子分布)
 rb=np.random.default_rng(2747); idx=rb.integers(0,30,size=(2000,30))
 med_b=np.median(t05[idx],axis=1); p10_b=np.percentile(t05[idx],10,axis=1)
 s1_b=np.median(seg_terms['seg21_23'][idx],axis=1); s2_b=np.median(seg_terms['seg24_26'][idx],axis=1)
 L1b,L2b,L3b,L4b=med_b>1.44,(s1_b>1)&(s2_b>1),p10_b>1,(med_b-rc)>0.2
 print(f"SEEDBOOT2000 L1过={L1b.mean():.4f} L2过={L2b.mean():.4f} L3过={L3b.mean():.4f} L4过={L4b.mean():.4f} "
  f"L1-L4全过={np.mean(L1b&L2b&L3b&L4b):.4f} med的p5/p95={np.percentile(med_b,5):.4f}/{np.percentile(med_b,95):.4f} "
  f"p10的p5/p95={np.percentile(p10_b,5):.4f}/{np.percentile(p10_b,95):.4f}")
 # LOSO留一法
 loso_med=[];loso_p10=[];loso_pass=0
 for k in range(30):
  keep=[j for j in range(30) if j!=k]
  mm=np.median(t05[keep]); pp=np.percentile(t05[keep],10); loso_med.append(mm); loso_p10.append(pp)
  if mm>1.44 and pp>1 and np.median(seg_terms['seg21_23'][keep])>1 and np.median(seg_terms['seg24_26'][keep])>1 and mm-rc>0.2:
   loso_pass+=1
 print(f"LOSO med范围={min(loso_med):.4f}..{max(loso_med):.4f} p10范围={min(loso_p10):.4f}..{max(loso_p10):.4f} L1-L4全过={loso_pass}/30")
 cf=np.array(conflicts,dtype=float)
 print(f"CONFLICT 逐种子分解中位 执行={np.median(cf[:,0]):.1f} 同日未抽中={np.median(cf[:,1]):.1f} "
  f"槽位占用={np.median(cf[:,2]):.1f} 其他={np.median(cf[:,3]):.1f} 合计应={cand} 校验={all(sum(r)==cand for r in conflicts)}")
 print(f"CONFLICT 未执行率中位={np.median((cf[:,1]+cf[:,2]+cf[:,3])/cand):.4f} "
  f"同日未抽中率中位={np.median(cf[:,1]/cand):.4f} 槽位占用率中位={np.median(cf[:,2]/cand):.4f} "
  f"执行率中位={np.median(cf[:,0]/cand):.4f} 执行率范围={np.min(cf[:,0]/cand):.4f}..{np.max(cf[:,0]/cand):.4f}")
 print(f"CONFLICT 分解逐种子范围 执行={int(cf[:,0].min())}..{int(cf[:,0].max())} 同日未抽中={int(cf[:,1].min())}..{int(cf[:,1].max())} "
  f"槽位占用={int(cf[:,2].min())}..{int(cf[:,2].max())} 其他={int(cf[:,3].min())}..{int(cf[:,3].max())}")
 print(f"SLOT 利用率(占用交易日/窗口)中位={np.median(util):.4f} 范围={min(util):.4f}..{max(util):.4f} 窗口交易日={bnd-a+1}")
 print(f"EXECGAP 执行入场间隔(交易日, 30种子池化n={len(exec_gaps)}) {qstats(exec_gaps)}")
 print(f"IDLE 退出到下次入场空闲交易日(池化n={len(idle_gaps)}) {qstats(idle_gaps)} 空闲=0份额={np.mean(np.array(idle_gaps)==0):.4f}")
 res[gname]=dict(cand=cand,entrydays=len(by),ntr_med=float(np.median(ntrs)),
  term05=qstats(t05),med025=round(float(np.median(terms[0.0025])),4),med10=round(float(np.median(terms[0.01])),4),
  seg={k:round(float(np.median(v)),4) for k,v in seg_terms.items()},rand_ctrl=rc,
  incr=round(float(np.median(t05)-rc),4),boot_p10=boot_p10,dd=round(dd,4),lines=lines,
  lines_pass=int(sum(lines.values())),
  seedboot=dict(L1=round(float(L1b.mean()),4),L2=round(float(L2b.mean()),4),L3=round(float(L3b.mean()),4),
   L4=round(float(L4b.mean()),4),joint_L1L4=round(float(np.mean(L1b&L2b&L3b&L4b)),4)),
  loso_pass_L1L4=loso_pass,
  conflict_med=dict(exec=float(np.median(cf[:,0])),same_day=float(np.median(cf[:,1])),
   slot=float(np.median(cf[:,2])),other=float(np.median(cf[:,3]))))
# 全样本逐年/周t (P2表, 同2742口径)
by=by_(None); yrs={}
for y in range(2021,2027):
 ds=[i for i,x in enumerate(days) if x.startswith(str(y)) and a<=i<=bnd]
 yrs[str(y)]=round(float(np.median([run(by,0.005,sd,ds[0],ds[-1])[0][-1] for sd in range(30)])),4)
eqs=[run(by,0.005,sd)[0] for sd in range(30)]; ts=[];ts0=[]
for eq in eqs:
 w=np.diff(np.log(np.concatenate([[1.],eq[wk_idx-a]])))
 for arr,acc in ((w-ew_w,ts),(w,ts0)):
  acc.append(arr.mean()/(arr.std(ddof=1)/np.sqrt(len(arr))) if arr.std()>0 else 0)
ev=np.array([ev_ret(en,i,x) for en,i,x,_ in mid])
print(f"\nFULL yearly={yrs} weeks={len(wk_idx)} wk_t_vsEW={np.median(ts):.3f} wk_t_vs0={np.median(ts0):.3f} EW={ew_eq[-1]:.4f}")
print(f"FULL ev_n={len(ev)} ev_mean={ev.mean():.4f} ev_med={np.median(ev):.4f} ev_win={np.mean(ev>0):.4f}")
# ================= 4) 候选间隔分布 =================
gaps_td=np.diff(mid_days); gaps_cal=np.diff([day_ord[t] for t in mid_days])
cand_sorted=sorted(c[0] for c in mid); gaps_cand=np.diff(cand_sorted)
print("\n== 间隔分布 ==")
print(f"GAP 入场日间隔交易日(n={len(gaps_td)}) {qstats(gaps_td)}")
print(f"GAP 入场日间隔自然日(n={len(gaps_cal)}) {qstats(gaps_cal)}")
print(f"GAP 候选间隔交易日含同日0(n={len(gaps_cand)}) {qstats(gaps_cand)} =0份额={np.mean(gaps_cand==0):.4f}")
for th in (2,5,10,20,60):
 print(f"GAP 入场日间隔<={th}交易日份额={np.mean(gaps_td<=th):.4f} >{th}份额={np.mean(gaps_td>th):.4f}")
order=np.argsort(-gaps_td)[:5]
for j in order:
 print(f"GAP 最长间隔 {days[mid_days[j]]} -> {days[mid_days[j+1]]} 交易日={gaps_td[j]} 自然日={gaps_cal[j]}")
# 复现断言 vs 2742
f=res['mid_full']
assert f['term05']['med']==2.583 and f['term05']['p10']==2.2528 and f['term05']['p90']==2.9436, f['term05']
assert f['rand_ctrl']==0.9108 and f['boot_p10']==1.4466 and yrs=={'2021':1.3267,'2022':1.1382,'2023':1.2327,'2024':1.091,'2025':1.3794,'2026':1.0063}
print("REPLICA vs2742 中盘 med/p10/p90/rand/boot/yearly 逐值一致 OK")
print("formal_pass=0 (时间聚集诊断不产生过线判定; 事后选层+2741多重校正未过, 降级观察纸面only)")
print("DONE")
with open(f'{OUT}/results.json','w') as fh:
 json.dump(dict(meta=dict(task='2747 W4中盘时间聚集',formal_pass=0,
  trials='1 frozen rule x (full+odd+even) x 3 costs + seedboot2000 + LOSO30 + per-seed boot500; no scan; cumulative trials 未核实'),
  groups=res,yearly=yrs),fh,indent=2,ensure_ascii=False)
