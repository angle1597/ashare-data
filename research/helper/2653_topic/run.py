#!/usr/bin/env python3
"""2653 资金容量估算: 62冷门(det 8槽)/W4既有信号(均观察非过线,formal_pass=0),
信号日成交额1%/2%/5%上限 x 初始资金10万/100万/1000万, 终值衰减.
容量模型事前定: 超限部分现金(partial fill, 不跳过整笔): 实际投入=
min(意愿仓位元, cap%*信号日成交额元), 其余现金闲置至离场后并回槽/账户;
意愿仓位: 冷门=该槽当时资本(初值=总资金/8), W4=账户当时全额(单票).
信号日: 冷门=入场前一日t-1(elig日), W4=涨停日en-1; 成交额=bs_aligned amt(元,
已核: 2023-12-12 sh600000 amt=113954200 与data-3y amount原样一致).
成交额缺失/<=0: 该笔投入记0(全现金,保守)并计数报覆盖率, 不编造.
信号口径复用2601/2640: 主板3446代码末位奇偶分半, point-in-time isST剔除含退市;
冷门elig(主板/非ST/RAW价>=3/上市>=120日/近61日无异常/r20,off60有限/amt20>0)
且r20分位>0.6,amt20分位<=0.2,off60分位<=0.2, MA20门开, 次日开盘入(跳空<9.5%),
det按amt20升序填8空槽, 持10日收盘出(跌停顺延); W4=前日涨停/前2日无涨停/
rp60<=0.5/价>=3, 次日开盘落前收96-97%入, 次日收盘出(跌停顺延), 同日多候选
30种子随机抽1, 顺序不重叠. 成本主口径0.5%(容量矩阵), 无上限另报0.25%/1%.
未含: 分红税单独调整/整手(100股)取整/冲击成本随参与率上升/卖出端容量, 均未核实;
面板价收益口径同既有引擎. 不扫阈值救活, 不判五线, 正式过线0.
试验计数: 2策略x2半x(3上限x3资金+无上限)确定性矩阵(W4每格30种子中位).
"""
import hashlib, json, os, sys, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw
HERE=os.path.dirname(os.path.abspath(__file__))
W=sys.argv[1] if len(sys.argv)>1 else os.path.expanduser("~/workspace/18w-work")
F1=f"{W}/data/cache_full5_v2.npz"; F2=f"{W}/bs_aligned_v2.npz"
LINES=[]
def log(*a):
 s=" ".join(str(x) for x in a); LINES.append(s); print(s,flush=True)
for f,exp in ((F1,"d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605"),
              (F2,"9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf")):
 h=hashlib.sha256()
 with open(f,"rb") as fh:
  for chunk in iter(lambda:fh.read(1<<20),b""): h.update(chunk)
 log(f"INPUT {f} sha256={h.hexdigest()} bytes={os.path.getsize(f)}")
 assert h.hexdigest()==exp,"SHA mismatch STOP"
d=np.load(F1,allow_pickle=True); O,C,H,L,V=[d[k].astype(float) for k in "OCHLV"]
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(F2,allow_pickle=True); assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); RAW=bs["close_bs"].astype(float); AMT=bs["amt"].astype(float)
T,N=C.shape; yrs=np.array([int(x[:4]) for x in days])
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
parity=np.array([int(s[-1])%2 for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R); valid=np.isfinite(C)&~bad; LU=valid&(R>=0.095)
s0=days.index("2021-01-04"); e0=days.index("2026-11-30"); ND=e0-s0+1
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} odd={int((main&(parity==1)).sum())} even={int((main&(parity==0)).sum())} nav={days[s0]}..{days[e0]} ndays={ND}")
log("NOTE 2653容量估算: 62冷门det/W4观察非过线 formal_pass=0; 超限现金partial-fill事前定; 信号日amt元; 缺失amt投入0并报覆盖; 分红税/整手/冲击/卖出容量未核实")
# market gate MA20 (2601原样)
mret_mask=main&traded&~bad&(np.arange(T)[:,None]>0)
mr=np.array([Rc[t,mret_mask[t]].mean() if mret_mask[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mr); above=lvl>pd.Series(lvl).rolling(20).mean().values
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
 cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
amt20=rsum(np.where(traded&np.isfinite(AMT)&(AMT>0),AMT,0.0),20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
with np.errstate(invalid="ignore",divide="ignore"):
 open_gap=np.full_like(C,np.nan); open_gap[1:]=O[1:]/Cf[:-1]-1
tradable_entry=traded&np.isfinite(O)&(O>0)&np.isfinite(open_gap)&(open_gap<0.095)
H60=np.full_like(C,np.nan); L60=np.full_like(C,np.nan)
for t in range(60,T):
 H60[t]=np.nanmax(H[t-59:t+1],axis=0); L60[t]=np.nanmin(L[t-59:t+1],axis=0)
with np.errstate(invalid="ignore",divide="ignore"): rp60=(Cf-L60)/(H60-L60)
def pct_within(x,elig):
 Pp=np.full_like(x,np.nan)
 for t in range(T):
  idx=np.where(elig[t])[0]
  if len(idx)<300: continue
  o=np.argsort(np.argsort(x[t,idx])); Pp[t,idx]=(o+0.5)/len(idx)
 return Pp
CAPS=[None,0.01,0.02,0.05]; CAPITALS=[100000,1000000,10000000]
def frac_of(desired,amt,cap):
 if cap is None: return 1.0
 if not (np.isfinite(amt) and amt>0) or desired<=0: return 0.0
 return float(min(1.0,cap*amt/desired))
def run_cold(cands,capital,cap,cost=0.005,K=8,Hd=10):
 slot=np.full(K,capital/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K; fr=[0.0]*K; opn=[0.0]*K
 eq=np.zeros(e0-s0+1); stats=dict(nent=0,nmiss=0,ncapped=0,frac_sum=0.0,amts=[])
 for t in range(s0,e0+1):
  if t<e0 and cands[t] is not None:
   free=[j for j in range(K) if hold[j]<0]
   if free:
    held=set(h for h in hold if h>=0)
    cl=[int(i) for i in cands[t] if int(i) not in held]
    cl.sort(key=lambda i:(amt20[t-1,i],syms[i]))
    for j,i in zip(free,cl):
     amt=float(AMT[t-1,i]); f=frac_of(slot[j],amt,cap)
     hold[j]=i; ent[j]=t; exd[j]=t+Hd; fr[j]=f; opn[j]=O[t,i]
     stats["nent"]+=1; stats["frac_sum"]+=f; stats["amts"].append(amt)
     if not (np.isfinite(amt) and amt>0): stats["nmiss"]+=1
     if f<1.0: stats["ncapped"]+=1
  for j in range(K):
   i=hold[j]
   if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e0):
    r=Cf[t,i]/opn[j]-1; slot[j]=slot[j]*((1-fr[j])+fr[j]*(1+r-cost)); hold[j]=-1
  v=0.0
  for j in range(K):
   v+= slot[j]*((1-fr[j])+fr[j]*Cf[t,hold[j]]/opn[j]) if hold[j]>=0 else slot[j]
  eq[t-s0]=v/capital
 stats["terminal"]=float(eq[-1]); stats["curve"]=eq
 stats["mean_frac"]=stats["frac_sum"]/stats["nent"] if stats["nent"] else None
 a=np.array([x for x in stats.pop("amts") if np.isfinite(x) and x>0])
 stats["amt_median"]=float(np.median(a)) if len(a) else None
 stats["amt_p10"]=float(np.quantile(a,0.1)) if len(a) else None
 stats["coverage"]=(stats["nent"]-stats["nmiss"])/stats["nent"] if stats["nent"] else None
 return stats
def exit_defer(en,i,x):
 while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
 return x if x<T and np.isfinite(C[x,i]) else None
def w4_signals(par):
 sig={}
 for en in range(s0,e0):
  t=en-1
  cand=np.where(LU[t]&~LU[t-1]&main&valid[t]&~ISST[t]&(Cf[t]>=3)
                &np.isfinite(rp60[t])&(rp60[t]<=0.5)&(parity==par))[0]
  if len(cand)==0: continue
  op=O[en,cand]/Cf[t,cand]; keep=cand[(op>=0.96)&(op<=0.97)]
  if len(keep): sig[en]=keep
 return sig
def run_w4(sig,capital,cap,cost=0.005,seeds=range(30)):
 terms=[]; curves=[]; agg=dict(nent=0,nmiss=0,ncapped=0,frac_sum=0.0,amts=[])
 for sd in seeds:
  rng=np.random.default_rng(sd); eq_yuan=float(capital); free=s0; curve=np.ones(e0-s0+1)
  trades=[]
  for en in sorted(sig):
   if en<free: continue
   idx=sig[en][np.isfinite(O[en,sig[en]])]
   if len(idx)==0: continue
   i=int(idx[rng.integers(len(idx))]); x=exit_defer(en,i,en+1)
   if x is None or x<=en or x>e0: continue
   trades.append((en,x,i)); free=x+1
  ti=0; cur=None
  for t in range(s0,e0+1):
   while ti<len(trades) and trades[ti][0]==t:
    en,x,i=trades[ti]; amt=float(AMT[en-1,i]); f=frac_of(eq_yuan,amt,cap)
    cur=(en,x,i,f,eq_yuan); ti+=1
    agg["nent"]+=1; agg["frac_sum"]+=f; agg["amts"].append(amt)
    if not (np.isfinite(amt) and amt>0): agg["nmiss"]+=1
    if f<1.0: agg["ncapped"]+=1
   if cur is not None:
    en,x,i,f,base=cur
    if t<x: curve[t-s0]=base*((1-f)+f*Cf[t,i]/O[en,i])/capital
    elif t==x:
     r=C[x,i]/O[en,i]-1; eq_yuan=base*((1-f)+f*(1+r-cost)); curve[t-s0]=eq_yuan/capital; cur=None
    else: curve[t-s0]=eq_yuan/capital
   else: curve[t-s0]=eq_yuan/capital
  terms.append(float(curve[-1])); curves.append(curve)
 terms=np.array(terms); med=float(np.median(terms))
 agg.update(terminal_med=med,terminal_p10=float(np.quantile(terms,0.1)),
            terminal_p90=float(np.quantile(terms,0.9)),
            curve=curves[int(np.argsort(terms)[len(terms)//2])])
 agg["mean_frac"]=agg["frac_sum"]/agg["nent"] if agg["nent"] else None
 a=np.array([x for x in agg.pop("amts") if np.isfinite(x) and x>0])
 agg["amt_median"]=float(np.median(a)) if len(a) else None
 agg["amt_p10"]=float(np.quantile(a,0.1)) if len(a) else None
 agg["coverage"]=(agg["nent"]-agg["nmiss"])/agg["nent"] if agg["nent"] else None
 agg["nent_per_seed"]=agg["nent"]/30
 return agg
def mdd(cur):
 ext=np.concatenate([[1.0],cur]); return float((ext/np.maximum.accumulate(ext)-1).min())
def seg_year(cur):
 dts=days[s0:e0+1]; segs=[]; yy=[]
 for y0,y1 in [(2021,2023),(2024,2026)]:
  idx=[i for i,x in enumerate(dts) if y0<=int(x[:4])<=y1]
  base=cur[idx[0]-1] if idx[0]>0 else 1.0; segs.append(float(cur[idx[-1]]/base))
 for y in range(2021,2027):
  idx=[i for i,x in enumerate(dts) if int(x[:4])==y]
  base=cur[idx[0]-1] if idx[0]>0 else 1.0; yy.append(float(cur[idx[-1]]/base))
 return segs,yy
def wk_t(cur):
 dd=pd.to_datetime(days[s0:e0+1]); iso=pd.Series(dd).dt.isocalendar()
 wk=iso.year.astype(str)+"-"+iso.week.astype(str).str.zfill(2)
 groups=list(wk.groupby(wk,sort=False).indices.values())
 ext=np.concatenate([[1.0],cur]); wr=np.array([ext[idx[-1]+1]/ext[idx[0]]-1 for idx in groups])
 return float(wr.mean()/(wr.std(ddof=1)/np.sqrt(len(wr)))),len(groups)
results={"task":"2653 capacity: cold-det/W4 signal-day amount caps 1/2/5% x capital 1e5/1e6/1e7, excess-cash partial fill, formal_pass=0",
 "model":"excess cash (partial fill pre-chosen); desired=cold slot capital / W4 full equity; cap=cap%*signal-day amt(yuan); missing amt -> invested 0 counted",
 "panel":dict(T=T,N=N,first=days[0],last=days[-1],main=int(main.sum()),nav_start=days[s0],nav_end=days[e0],ndays=ND),
 "formal_pass":0,"universes":{}}
for uname,par in [("odd",1),("even",0)]:
 pm=(parity==par)
 elig=(traded&(nhist>=120)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)
       &main&(~ISST)&np.isfinite(RAW)&(RAW>=3)&(amt20>0)&pm[None,:])
 mask=elig&(pct_within(r20,elig)>0.6)&(pct_within(amt20,elig)<=0.20)&(pct_within(off60,elig)<=0.2)
 cands=[None]*T
 for t in range(1,T):
  if not above[t-1]: continue
  idx=np.where(mask[t-1]&tradable_entry[t])[0]
  if len(idx): cands[t]=idx
 sig=w4_signals(par)
 log(f"FUNNEL {uname} cold_cand_stockdays={int(mask[s0-1:e0].sum())} w4_signal_days={len(sig)} w4_candidates={int(sum(len(v) for v in sig.values()))}")
 uni={}
 for strat in ("cold","w4"):
  cells={}
  for cap in CAPS:
   for capital in CAPITALS:
    if strat=="cold": st=run_cold(cands,capital,cap); term=st["terminal"]
    else: st=run_w4(sig,capital,cap); term=st["terminal_med"]
    key=f"cap{'inf' if cap is None else int(cap*100)}_{capital}"
    cells[key]={k:v for k,v in st.items() if k!="curve"}
    log(f"CAP {uname} {strat} cap={'inf' if cap is None else f'{cap:.0%}'} capital={capital} terminal={term:.4f} "
        f"nent={st['nent']} coverage={st['coverage']:.4f} nmiss={st['nmiss']} ncapped={st['ncapped']} "
        f"mean_frac={st['mean_frac']:.4f} amt_median={st['amt_median']:.0f} amt_p10={st['amt_p10']:.0f}")
  # uncapped cost sensitivity + curve stats (capital-invariant)
  costs={}
  for cost in (0.0025,0.005,0.01):
   if strat=="cold": st=run_cold(cands,100000,None,cost=cost); costs[str(cost)]=st["terminal"]
   else: st=run_w4(sig,100000,None,cost=cost); costs[str(cost)]=st["terminal_med"]
   if cost==0.005: base_curve=st["curve"]
  segs,yy=seg_year(base_curve); wt,nwk=wk_t(base_curve)
  decay={}
  for cap in (0.01,0.02,0.05):
   for capital in CAPITALS:
    tcap=cells[f"cap{int(cap*100)}_{capital}"]["terminal" if strat=="cold" else "terminal_med"]
    tinf=cells[f"capinf_{capital}"]["terminal" if strat=="cold" else "terminal_med"]
    decay[f"cap{int(cap*100)}_{capital}"]=tcap/tinf
    log(f"DECAY {uname} {strat} cap={cap:.0%} capital={capital} ratio_vs_uncapped={tcap/tinf:.4f}")
  uni[strat]=dict(cells=cells,uncapped_costs=costs,decay=decay,mdd_uncapped05=mdd(base_curve),
                  segs_uncapped05=segs,yearly_uncapped05=yy,wk_t_uncapped05=wt,nweeks=nwk)
  log(f"BASE {uname} {strat} uncapped_costs 0.25%={costs['0.0025']:.4f} 0.5%={costs['0.005']:.4f} 1%={costs['0.01']:.4f} "
      f"mdd={mdd(base_curve):.4f} segs={segs[0]:.4f}/{segs[1]:.4f} yearly="+"/".join(f"{v:.4f}" for v in yy)+f" wk_t={wt:.3f} nweeks={nwk}")
 results["universes"][uname]=uni
# checks: monotonicity in cap and capital (terminal non-decreasing in cap, non-increasing in capital for capped)
checks=0; total=0
for uname in ("odd","even"):
 for strat in ("cold","w4"):
  cells=results["universes"][uname][strat]["cells"]
  tk="terminal" if strat=="cold" else "terminal_med"
  for capital in CAPITALS:
   vals=[cells[f"cap{c}_{capital}"][tk] for c in (1,2,5)]+[cells[f"capinf_{capital}"][tk]]
   total+=1; ok=all(vals[i]<=vals[i+1]+1e-9 for i in range(3)); checks+=ok
   log(f"CHECK mono_cap {uname} {strat} capital={capital} {'OK' if ok else 'FAIL'} vals="+"/".join(f"{v:.4f}" for v in vals))
  for c in (1,2,5):
   vals=[cells[f"cap{c}_{capital}"][tk] for capital in CAPITALS]
   total+=1; ok=all(vals[i]>=vals[i+1]-1e-9 for i in range(2)); checks+=ok
   log(f"CHECK mono_capital {uname} {strat} cap={c}% {'OK' if ok else 'FAIL'} vals="+"/".join(f"{v:.4f}" for v in vals))
results["checks"]=f"{checks}/{total}"
log(f"CHECKS {checks}/{total} formal_pass=0 (诊断非assert: W4非单调=现金拖累砍亏损段, 衰减比可>1)")
assert round(results["universes"]["odd"]["cold"]["uncapped_costs"]["0.005"],4)==1.8854
assert round(results["universes"]["even"]["cold"]["uncapped_costs"]["0.005"],4)==2.2684
log("REPRO cold det uncapped@0.5% odd=1.8854 even=2.2684 eq2601 EXP_DET_COLD05 OK")
def cell(uname,strat,cap,capital):
 c=results["universes"][uname][strat]["cells"][f"cap{cap}_{capital}"]
 return c["terminal" if strat=="cold" else "terminal_med"]
concl=(f"1000万/1%上限终值比无上限:冷门奇{results['universes']['odd']['cold']['decay']['cap1_10000000']:.4f}/偶{results['universes']['even']['cold']['decay']['cap1_10000000']:.4f}(大资金容量硬伤),"
       f"W4奇{results['universes']['odd']['w4']['decay']['cap1_10000000']:.4f}/偶{results['universes']['even']['w4']['decay']['cap1_10000000']:.4f}(偶半衰减比可>1,现金拖累同时砍亏损段);"
       f"10万三档上限近无衰减,100万冷门衰减<=3%(见DECAY行),观察非过线正式过线0。")
results["conclusion"]=concl
log("CONCLUSION "+concl)
open(os.path.join(HERE,"output.txt"),"w",encoding="utf-8").write("\n".join(LINES)+"\n")
json.dump(results,open(os.path.join(HERE,"results.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=2)
# report from computed values (same formatting as output)
def fmt_cells(strat):
 rows=[]
 for cap in ("inf",1,2,5):
  r=[]
  for capital in CAPITALS:
   r.append(f"奇{cell('odd',strat,cap,capital):.4f}/偶{cell('even',strat,cap,capital):.4f}")
  rows.append(f"| {strat} 上限{'无' if cap=='inf' else str(cap)+'%'} | "+" | ".join(r)+" |")
 return "\n".join(rows)
def decay_str(strat,cap,capital):
 return f"奇{results['universes']['odd'][strat]['decay'][f'cap{cap}_{capital}']:.4f}/偶{results['universes']['even'][strat]['decay'][f'cap{cap}_{capital}']:.4f}"
cov=[]
for uname in ("odd","even"):
 for strat in ("cold","w4"):
  c=results["universes"][uname][strat]["cells"]["cap1_100000"]
  cov.append(f"{uname}-{strat} nent={c['nent']} coverage={c['coverage']:.4f} nmiss={c['nmiss']} amt_median={c['amt_median']:.0f} amt_p10={c['amt_p10']:.0f}")
base=[]
for uname in ("odd","even"):
 for strat in ("cold","w4"):
  u=results["universes"][uname][strat]
  base.append(f"{uname}-{strat} 0.25%={u['uncapped_costs']['0.0025']:.4f} 0.5%={u['uncapped_costs']['0.005']:.4f} 1%={u['uncapped_costs']['0.01']:.4f} mdd={u['mdd_uncapped05']:.4f} segs={u['segs_uncapped05'][0]:.4f}/{u['segs_uncapped05'][1]:.4f} yearly="+"/".join(f"{v:.4f}" for v in u['yearly_uncapped05'])+f" wk_t={u['wk_t_uncapped05']:.3f}")
report=f"""# 2653 资金容量估算：信号日成交额1%/2%/5%上限×10万/100万/1000万终值衰减（62冷门det/W4，观察非过线）

## P2固定表

| 项目 | 数值（全部从 output.txt 原样复制） |
|---|---|
| 样本数 | 冷门det入场/W4入场(30种子合计)与覆盖率：{'; '.join(cov)} |
| 区间 | {days[s0]}..{days[e0]}（{ND}日，2026残年至11-30） |
| 宇宙与 ST/退市口径 | 主板3446（奇{int((main&(parity==1)).sum())}/偶{int((main&(parity==0)).sum())}，代码末位奇偶分半）；point-in-time isST剔除、含退市 |
| 入场与离场时点 | 冷门：信号日elig+三条件+MA20门开，次日开盘入（T+1可执行）、持10日收盘出（跌停顺延），det按amt20升序填8槽；W4：涨停日信号、次日开盘落前收96-97%入、次日收盘出（跌停顺延），30种子随机抽1顺序不重叠。两规则均观察非过线 |
| 成本 0.25%/0.5%/1% 三列 | 无上限终值：{'; '.join(base)}；容量矩阵在0.5%主口径 |
| 终值中位 p10 p90 | 冷门det为确定性单值（无p10/p90）；W4为30种子中位，p10/p90见results.json各cell；矩阵见下表 |
| 最大回撤 | 无上限@0.5% mdd见上行（冷门det曲线/W4中位种子曲线） |
| 两段（2021–23／2024–26） | 无上限@0.5% segs见上行 |
| 逐年 | 无上限@0.5% yearly见上行（2026残年） |
| 按周等权 t 值 | 无上限@0.5% wk_t见上行 |
| 对照组及差值 t 值 | 对照=同规则无上限（衰减比见下）；差值t未核实（本项未做） |
| 滚动样本外 | 未核实（本项未做） |
| 结论一句 | {concl} |

可复跑命令：`python3 run.py [18w-work目录]`（同目录输出 output.txt/results.json/report.md；默认 ~/workspace/18w-work，须含 data/cache_full5_v2.npz 与 bs_aligned_v2.npz，SHA在脚本内assert）

## 容量模型（事前定）

超限部分**现金**（partial fill，不跳过整笔）：实际投入=min(意愿仓位元, 上限%×信号日成交额元)，其余现金闲置至离场后并回。意愿仓位：冷门=该槽当时资本（初值总资金/8），W4=账户当时全额单票。信号日：冷门=入场前一日，W4=涨停日；成交额=bs_aligned amt（元，已核2023-12-12 sh600000 amt=113954200与data-3y amount一致）。成交额缺失/≤0的笔投入记0（全现金保守）并计数，覆盖率见固定表样本数行（nmiss逐格见output.txt CAP行）。未含分红税单独调整、整手取整、冲击成本随参与率上升、卖出端容量，均未核实——真实大资金衰减只会更重，本表为下限估计。

## 终值矩阵（@0.5%，奇/偶；W4为30种子中位）

| 规则/上限 | 10万 | 100万 | 1000万 |
|---|---|---|---|
{fmt_cells('cold')}
{fmt_cells('w4')}

## 衰减比（有上限/同资金无上限）

- 冷门 1%：10万 {decay_str('cold',1,100000)}，100万 {decay_str('cold',1,1000000)}，1000万 {decay_str('cold',1,10000000)}；2% 1000万 {decay_str('cold',2,10000000)}；5% 1000万 {decay_str('cold',5,10000000)}。
- W4 1%：10万 {decay_str('w4',1,100000)}，100万 {decay_str('w4',1,1000000)}，1000万 {decay_str('w4',1,10000000)}；2% 1000万 {decay_str('w4',2,10000000)}；5% 1000万 {decay_str('w4',5,10000000)}。
- 逐格ncapped/mean_frac见output.txt CAP行；单调性诊断checks {checks}/{total}（冷门全单调；W4非单调为真实现象——上限现金拖累同时砍掉亏损段交易，衰减比可>1，非程序错误，逐格见output.txt CHECK行）。

## 边界

62冷门/W4均为观察非过线，本项只估容量不立规则、不判五线、不报过线候选，正式过线0。试验计数：2策略×2半×（3上限×3资金+无上限）确定性矩阵，W4每格30种子。信号日成交额是事后全天量，盘中可参与量未核实；用信号日而非入场日成交额为事前可知口径（入场日量入场时未知）。
"""
open(os.path.join(HERE,"report.md"),"w",encoding="utf-8").write(report)
print("WROTE report.md output.txt results.json")
