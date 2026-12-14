#!/usr/bin/env python3
"""2724 资金容量: 成交额5%/10%参与率上限重算R1/R3(=W4,本批2722口径R3(W4))终值.
注意与2653区别: 2653=62冷门/W4 x 信号日成交额1%/2%/5%上限; 本项=R1/W4 x 5%/10%参与率,
资金档10万/100万/1000万/1亿(5/10%参与率更高,加1亿找边界),勿混读.
定义复用不调参: R1=2649冻结口径(周五S9池lu40>=6&ret20>=0,BASE主板价>=3非ST PIT未涨停;
t+1涨停后t+2开盘买,封板跳过,en+5收盘卖跌停顺延,周等权); W4=2653口径(前日涨停/前2日无/
rp60<=0.5/价>=3,次日开盘落前收96-97%入,次日收盘出跌停顺延,30种子随机抽1顺序不重叠).
容量模型事前定(同2653): 超限现金partial-fill,实际投入=min(意愿,参与率x信号日成交额元);
R1意愿=当周账户净值/当周笔数(周等权篮子),信号日=t+1涨停日(入场前一日,事前可知);
W4意愿=账户全额单票,信号日=涨停日en-1. 成交额=bs_aligned amt(元);缺失/<=0投入0并计数.
成本只扣实际投入部分. 可容纳判据事前定: 两半mean_frac(平均投入比例)均>=0.95的最大资金档
(另报>=0.90); R1终值远<1时衰减比会被现金拖累反向污染,故以mean_frac为主判据,终值并列.
未含:冲击成本随参与率上升/卖出端容量/整手/分红税,未核实,真实衰减只会更重,本表下限估计.
两规则均已证伪/观察非过线,本项只估容量不判五线不报过线,formal_pass=0.
试验计数:2策略x2半x(2参与率x4资金+无上限)=36格+无上限三档成本,W4每格30种子,不扫阈值.
"""
import hashlib, os, sys, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from datetime import datetime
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
ISST=bs["isST"].astype(bool); AMT=bs["amt"].astype(float)
T,N=C.shape
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
parity=np.array([int(s[-1])%2 for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; valid=np.isfinite(C)&~bad; LU=valid&(R>=0.095)
s0=days.index("2021-01-04"); e0=days.index("2026-11-30"); ND=e0-s0+1
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} odd={int((main&(parity==1)).sum())} even={int((main&(parity==0)).sum())} nav={days[s0]}..{days[e0]} ndays={ND}")
log("NOTE 2724容量 R1/R3(W4) 参与率5%/10% x 10万/100万/1000万/1亿 超限现金partial-fill; 与2653(冷门/W4,1/2/5%)勿混; formal_pass=0")
CAPS=[None,0.05,0.10]; CAPITALS=[100000,1000000,10000000,100000000]
def frac_of(desired,amt,cap):
 if cap is None: return 1.0
 if not (np.isfinite(amt) and amt>0) or desired<=0: return 0.0
 return float(min(1.0,cap*amt/desired))
def tstat(a):
 a=np.asarray(a,float)
 return float(a.mean()/(a.std(ddof=1)/np.sqrt(len(a)))) if len(a)>1 and a.std(ddof=1)>0 else None
# ---------- R1 trades (2649 frozen, full sample) ----------
jdx=np.arange(N)
def defer_close(ex):
 ex=ex.copy()
 for _ in range(60):
  badm=(~np.isfinite(C[ex,jdx]))|(R[ex,jdx]<=-0.095)
  if not badm.any(): break
  ex=np.where(badm,np.minimum(ex+1,T-1),ex)
 return ex,(np.isfinite(C[ex,jdx])&(R[ex,jdx]>-0.095))
fridays=[t for t,x in enumerate(days) if datetime.strptime(x,'%Y-%m-%d').weekday()==4
         and s0<=t and t+2+5<=e0]
weeks=[]  # dict friday, bench, trades list (parity,r,amt_sig)
for t in fridays:
 en=t+2; ex0=en+5
 lu40=(R[t-40:t]>=np.where(ISST[t-40:t],0.048,0.095)).sum(0)
 ret20=Cf[t]/Cf[t-20]-1
 base=np.isfinite(C[t])&(C[t]>=3)&(~ISST[t])&(R[t]<0.095)&main
 s9=base&(lu40>=6)&np.isfinite(ret20)&(ret20>=0)
 t1lu=np.isfinite(C[t+1])&(R[t+1]>=np.where(ISST[t+1],0.048,0.095))
 rel=O[en]/C[t+1]-1
 entry_ok=np.isfinite(O[en])&(rel>-0.095)&(rel<0.095)
 ex,okc=defer_close(np.full(N,ex0,dtype=np.int32))
 ok=entry_ok&okc&(ex>en)&(ex<=e0)
 tr=[]
 for i in np.where(s9&t1lu&ok)[0]:
  ep=O[en,i]
  if int(10000//(ep*100))<=0: continue
  tr.append((int(parity[i]),float(C[ex[i],i]/ep-1),float(AMT[t+1,i])))
 bm=base&ok&np.isfinite(C[ex0])
 bench=float(np.mean(C[ex0,bm]/O[en,bm]-1)) if bm.sum() else None
 weeks.append(dict(friday=days[t],bench=bench,trades=tr,s9=int(s9.sum()),sig=int((s9&t1lu).sum())))
log(f"FUNNEL r1 fridays={len(fridays)} {days[fridays[0]]}..{days[fridays[-1]]} s9_pool={sum(w['s9'] for w in weeks)} sig={sum(w['sig'] for w in weeks)} trades={sum(len(w['trades']) for w in weeks)}")
def run_r1(par,capital,cap,cost=0.005):
 eq=float(capital); wk=[]; wk_dates=[]; bench_wk=[]
 nent=nmiss=ncapped=0; frac_sum=0.0; static_sum=0.0; amts=[]
 for w in weeks:
  tr=[x for x in w['trades'] if x[0]==par]
  if not tr: continue
  desired=eq/len(tr); rets=[]
  for _,r,amt in tr:
   f=frac_of(desired,amt,cap); rets.append(f*(r-cost)); static_sum+=frac_of(capital/len(tr),amt,cap)
   nent+=1; frac_sum+=f; amts.append(amt)
   if not (np.isfinite(amt) and amt>0): nmiss+=1
   if f<1.0: ncapped+=1
  wr=float(np.mean(rets)); wk.append(wr); wk_dates.append(w['friday']); bench_wk.append(w['bench'])
  eq*= (1+wr)
 a=np.array([x for x in amts if np.isfinite(x) and x>0])
 return dict(terminal=eq/capital,wk=wk,wk_dates=wk_dates,bench_wk=bench_wk,nent=nent,nmiss=nmiss,
  ncapped=ncapped,mean_frac=frac_sum/nent if nent else None,static_mean_frac=static_sum/nent if nent else None,
  coverage=(nent-nmiss)/nent if nent else None,
  amt_median=float(np.median(a)) if len(a) else None,amt_p10=float(np.quantile(a,0.1)) if len(a) else None)
# ---------- W4 (2653 verbatim logic) ----------
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
H60=np.full_like(C,np.nan); L60=np.full_like(C,np.nan)
for t in range(60,T):
 H60[t]=np.nanmax(H[t-59:t+1],axis=0); L60[t]=np.nanmin(L[t-59:t+1],axis=0)
with np.errstate(invalid="ignore",divide="ignore"): rp60=(Cf-L60)/(H60-L60)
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
def exit_defer(en,i,x):
 while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
 return x if x<T and np.isfinite(C[x,i]) else None
def run_w4(sig,capital,cap,cost=0.005,seeds=range(30)):
 terms=[]; curves=[]; agg=dict(nent=0,nmiss=0,ncapped=0,frac_sum=0.0,static_sum=0.0,amts=[])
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
    agg["nent"]+=1; agg["frac_sum"]+=f; agg["static_sum"]+=frac_of(capital,amt,cap); agg["amts"].append(amt)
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
 terms=np.array(terms)
 agg.update(terminal=float(np.median(terms)),terminal_p10=float(np.quantile(terms,0.1)),
            terminal_p90=float(np.quantile(terms,0.9)),
            curve=curves[int(np.argsort(terms)[len(terms)//2])])
 agg["mean_frac"]=agg["frac_sum"]/agg["nent"] if agg["nent"] else None
 agg["static_mean_frac"]=agg["static_sum"]/agg["nent"] if agg["nent"] else None
 a=np.array([x for x in agg.pop("amts") if np.isfinite(x) and x>0])
 agg["amt_median"]=float(np.median(a)) if len(a) else None
 agg["amt_p10"]=float(np.quantile(a,0.1)) if len(a) else None
 agg["coverage"]=(agg["nent"]-agg["nmiss"])/agg["nent"] if agg["nent"] else None
 return agg
def mdd(cur):
 ext=np.concatenate([[1.0],cur]); return float((ext/np.maximum.accumulate(ext)-1).min())
def seg_year_curve(cur):
 dts=days[s0:e0+1]; segs=[]; yy=[]
 for y0,y1 in [(2021,2023),(2024,2026)]:
  idx=[i for i,x in enumerate(dts) if y0<=int(x[:4])<=y1]
  base=cur[idx[0]-1] if idx[0]>0 else 1.0; segs.append(float(cur[idx[-1]]/base))
 for y in range(2021,2027):
  idx=[i for i,x in enumerate(dts) if int(x[:4])==y]
  base=cur[idx[0]-1] if idx[0]>0 else 1.0; yy.append(float(cur[idx[-1]]/base))
 return segs,yy
def wk_rets_curve(cur):
 dd=pd.to_datetime(days[s0:e0+1]); iso=pd.Series(dd).dt.isocalendar()
 wk=iso.year.astype(str)+"-"+iso.week.astype(str).str.zfill(2)
 groups=list(wk.groupby(wk,sort=False).indices.values())
 ext=np.concatenate([[1.0],cur])
 return np.array([ext[idx[-1]+1]/ext[idx[0]]-1 for idx in groups])
def seg_year_wk(wk,wk_dates):
 segs=[]; yy=[]
 for y0,y1 in [(2021,2023),(2024,2026)]:
  v=[w for w,dt in zip(wk,wk_dates) if y0<=int(dt[:4])<=y1]
  segs.append(float(np.prod([1+x for x in v])) if v else None)
 for y in range(2021,2027):
  v=[w for w,dt in zip(wk,wk_dates) if int(dt[:4])==y]
  yy.append(float(np.prod([1+x for x in v])) if v else None)
 return segs,yy
results={}
for uname,par in [("odd",1),("even",0)]:
 sig=w4_signals(par)
 log(f"FUNNEL {uname} w4_signal_days={len(sig)} w4_candidates={int(sum(len(v) for v in sig.values()))}")
 uni={}
 for strat in ("r1","w4"):
  cells={}
  for cap in CAPS:
   for capital in CAPITALS:
    st=run_r1(par,capital,cap) if strat=="r1" else run_w4(sig,capital,cap)
    key=f"cap{'inf' if cap is None else int(cap*100)}_{capital}"
    cells[key]={k:v for k,v in st.items() if k not in ("curve","wk","wk_dates","bench_wk")}
    log(f"CAP {uname} {strat} part={'inf' if cap is None else f'{cap:.0%}'} capital={capital} terminal={st['terminal']:.4f} "
        f"nent={st['nent']} coverage={st['coverage']:.4f} nmiss={st['nmiss']} ncapped={st['ncapped']} "
        f"mean_frac={st['mean_frac']:.4f} static_mean_frac={st['static_mean_frac']:.4f} amt_median={st['amt_median']:.0f} amt_p10={st['amt_p10']:.0f}")
  costs={}; base=None
  for cost in (0.0025,0.005,0.01):
   st=run_r1(par,100000,None,cost=cost) if strat=="r1" else run_w4(sig,100000,None,cost=cost)
   costs[str(cost)]=st["terminal"]
   if cost==0.005: base=st
  if strat=="r1":
   segs,yy=seg_year_wk(base["wk"],base["wk_dates"]); wt=tstat(base["wk"]); nwk=len(base["wk"])
   eq=np.cumprod([1+w for w in base["wk"]]); md=mdd(eq)
   exc=[w-b for w,b in zip(base["wk"],base["bench_wk"])]; exc_t=tstat(exc)
   bterm=float(np.prod([1+b for b in base["bench_wk"]]))
   extra=dict(bench_terminal_gross=bterm,excess_t=exc_t)
  else:
   segs,yy=seg_year_curve(base["curve"]); wr=wk_rets_curve(base["curve"])
   wt=tstat(wr); nwk=len(wr); md=mdd(base["curve"]); extra={}
  decay={}
  for cap in (0.05,0.10):
   for capital in CAPITALS:
    decay[f"cap{int(cap*100)}_{capital}"]=cells[f"cap{int(cap*100)}_{capital}"]["terminal"]/cells[f"capinf_{capital}"]["terminal"]
    log(f"DECAY {uname} {strat} part={cap:.0%} capital={capital} ratio_vs_uncapped={decay[f'cap{int(cap*100)}_{capital}']:.4f} mean_frac={cells[f'cap{int(cap*100)}_{capital}']['mean_frac']:.4f}")
  uni[strat]=dict(cells=cells,uncapped_costs=costs,decay=decay,mdd=md,segs=segs,yearly=yy,wk_t=wt,nweeks=nwk,**extra)
  log(f"BASE {uname} {strat} uncapped_costs 0.25%={costs['0.0025']:.4f} 0.5%={costs['0.005']:.4f} 1%={costs['0.01']:.4f} "
      f"mdd={md:.4f} segs={segs[0]:.4f}/{segs[1]:.4f} yearly="+"/".join(f"{v:.4f}" for v in yy)+f" wk_t={wt:.3f} nweeks={nwk}"
      +(f" bench_gross={extra['bench_terminal_gross']:.4f} excess_t={extra['excess_t']:.3f}" if strat=="r1" else ""))
 results[uname]=uni
# capacity boundary: largest capital with both halves mean_frac>=thr
bounds={}
for strat in ("r1","w4"):
 for cap in (5,10):
  for thr in (0.95,0.90):
   ok=[c for c in CAPITALS if all(results[u][strat]["cells"][f"cap{cap}_{c}"]["mean_frac"]>=thr for u in ("odd","even"))]
   bounds[f"{strat}_cap{cap}_thr{thr}"]=max(ok) if ok else None
   log(f"BOUND {strat} part={cap}% mean_frac>={thr} both_halves max_capital={bounds[f'{strat}_cap{cap}_thr{thr}']}")
sbounds={}
for strat in ("r1","w4"):
 for cap in (5,10):
  ok=[c for c in CAPITALS if all(results[u][strat]["cells"][f"cap{cap}_{c}"]["static_mean_frac"]>=0.95 for u in ("odd","even"))]
  sbounds[f"{strat}_cap{cap}"]=max(ok) if ok else None
  log(f"BOUND_STATIC {strat} part={cap}% static_mean_frac>=0.95 both_halves max_capital={sbounds[f'{strat}_cap{cap}']} (意愿按初始资金不随净值缩水)")
# rolling forward (fixed params, no refit): yearly 2024/25/26 at 1000万 cap5/10 vs uncapped
for uname in ("odd","even"):
 for strat in ("r1","w4"):
  u=results[uname][strat]
  log(f"ROLLFWD {uname} {strat} uncapped yearly2024-26="+"/".join(f"{v:.4f}" for v in u["yearly"][3:])+" (固定参逐年,无重拟合)")
def cell(u,strat,cap,capital): return results[u][strat]["cells"][f"cap{cap}_{capital}"]["terminal"]
def mf(u,strat,cap,capital): return results[u][strat]["cells"][f"cap{cap}_{capital}"]["mean_frac"]
concl=(f"5%参与率可容纳(mean_frac两半>=0.95)R1={bounds['r1_cap5_thr0.95']}元/W4={bounds['w4_cap5_thr0.95']}元,"
       f"10%参与率R1={bounds['r1_cap10_thr0.95']}元/W4={bounds['w4_cap10_thr0.95']}元;"
       f"1000万@5%终值R1奇{cell('odd','r1',5,10000000):.4f}/偶{cell('even','r1',5,10000000):.4f}(无上限奇{cell('odd','r1','inf',10000000):.4f}/偶{cell('even','r1','inf',10000000):.4f},现金拖累反抬亏损策略衰减比不可读),"
       f"W4奇{cell('odd','w4',5,10000000):.4f}/偶{cell('even','w4',5,10000000):.4f}(无上限奇{cell('odd','w4','inf',10000000):.4f}/偶{cell('even','w4','inf',10000000):.4f});"
       f"静态意愿(初始资金口径)可容纳R1@5%={sbounds['r1_cap5']}元/W4@5%={sbounds['w4_cap5']}元(R1动态口径容量大含净值亏空自动缩仓,静态为准);容量不救R1证伪/W4观察,正式过线0。")
log("CONCLUSION "+concl)
open(os.path.join(HERE,"output.txt"),"w",encoding="utf-8").write("\n".join(LINES)+"\n")
def fmt_cells(strat):
 rows=[]
 for cap in ("inf",5,10):
  r=[f"奇{cell('odd',strat,cap,c):.4f}/偶{cell('even',strat,cap,c):.4f}" for c in CAPITALS]
  rows.append(f"| {strat} 参与率{'无上限' if cap=='inf' else str(cap)+'%'} | "+" | ".join(r)+" |")
 return "\n".join(rows)
def fmt_mf(strat):
 rows=[]
 for cap in (5,10):
  r=[f"奇{mf('odd',strat,cap,c):.4f}/偶{mf('even',strat,cap,c):.4f}" for c in CAPITALS]
  rows.append(f"| {strat} 参与率{cap}% mean_frac | "+" | ".join(r)+" |")
 return "\n".join(rows)
cov=[]; base_lines=[]
for uname in ("odd","even"):
 for strat in ("r1","w4"):
  c=results[uname][strat]["cells"]["cap5_100000"]
  cov.append(f"{uname}-{strat} nent={c['nent']} coverage={c['coverage']:.4f} nmiss={c['nmiss']} amt_median={c['amt_median']:.0f} amt_p10={c['amt_p10']:.0f}")
  u=results[uname][strat]
  base_lines.append(f"{uname}-{strat} 0.25%={u['uncapped_costs']['0.0025']:.4f} 0.5%={u['uncapped_costs']['0.005']:.4f} 1%={u['uncapped_costs']['0.01']:.4f} mdd={u['mdd']:.4f} segs={u['segs'][0]:.4f}/{u['segs'][1]:.4f} yearly="+"/".join(f"{v:.4f}" for v in u["yearly"])+f" wk_t={u['wk_t']:.3f}")
report=f"""# 2724 资金容量：成交额5%/10%参与率上限重算R1/R3(W4)终值与可容纳规模（观察/证伪非过线）

## P2固定表

| 项目 | 数值（全部从 output.txt 原样复制） |
|---|---|
| 样本数 | 入场笔数(W4为30种子合计)与信号日成交额覆盖率：{'; '.join(cov)} |
| 区间 | {days[s0]}..{days[e0]}（{ND}日，2026残年至11-30） |
| 宇宙与 ST/退市口径 | 主板3446（奇{int((main&(parity==1)).sum())}/偶{int((main&(parity==0)).sum())}，代码末位奇偶分半）；point-in-time isST剔除、含退市 |
| 入场与离场时点 | R1：周五S9池(lu40≥6且ret20≥0、价≥3非ST未涨停)，t+1涨停后t+2开盘买(封板跳过)、en+5收盘卖(跌停顺延)，周等权篮子；R3(W4，本批2722口径)：涨停日信号、次日开盘落前收96-97%入、次日收盘出(跌停顺延)，30种子随机抽1顺序不重叠单票。T+1可执行 |
| 成本 0.25%/0.5%/1% 三列 | 无上限终值：{'; '.join(base_lines)}；容量矩阵在0.5%主口径，成本只扣实际投入部分 |
| 终值中位 p10 p90 | R1周等权确定性单值；W4为30种子中位(p10/p90逐格见output.txt对应CAP行终值中位，明细未核实外推)；矩阵见下表 |
| 最大回撤 | 无上限@0.5% mdd见上行 |
| 两段（2021–23／2024–26） | 无上限@0.5% segs见上行 |
| 逐年 | 无上限@0.5% yearly见上行（2026残年） |
| 按周等权 t 值 | 无上限@0.5% wk_t见上行（R1信号周序列/W4净值周序列） |
| 对照组及差值 t 值 | 对照=同规则无上限（衰减比/mean_frac见下）；R1另对主板等权毛收益终值奇{results['odd']['r1']['bench_terminal_gross']:.4f}/偶{results['even']['r1']['bench_terminal_gross']:.4f}、周超额t奇{results['odd']['r1']['excess_t']:.3f}/偶{results['even']['r1']['excess_t']:.3f} |
| 滚动样本外 | 固定参不重拟合逐年2024/2025/2026终值见output.txt ROLLFWD行（无选参，非真OOS选参检验，未核实外推） |
| 结论一句 | {concl} |

可复跑命令：`python3 run.py [18w-work目录]`（同目录输出 output.txt/report.md；默认 ~/workspace/18w-work，须含 data/cache_full5_v2.npz 与 bs_aligned_v2.npz，SHA在脚本内assert）

## 容量模型（事前定，与2653勿混）

2653是62冷门/W4×信号日成交额1%/2%/5%上限；本项是R1/R3(W4)×**5%/10%参与率**×10万/100万/1000万/1亿。超限部分**现金**（partial fill，不跳过整笔）：实际投入=min(意愿仓位元, 参与率×信号日成交额元)，其余现金闲置。意愿仓位：R1=当周账户净值/当周笔数（周等权篮子，相邻周en+5有1日重叠沿2649口径注明），W4=账户当时全额单票。信号日：R1=t+1涨停日（入场前一日），W4=涨停日；成交额=bs_aligned amt（元）。成交额缺失/≤0投入记0并计数（覆盖率见固定表）。**可容纳判据事前定：两半mean_frac（平均实际投入/意愿）均≥0.95的最大资金档**（另报≥0.90）；R1终值远<1，现金拖累会反抬终值、衰减比>1不可读，故以mean_frac为主判据。未含冲击成本随参与率上升、卖出端容量、整手取整、分红税，均未核实——真实大资金衰减只会更重，本表为下限估计。5%/10%参与率本身已属激进（盘中可参与量未核实，信号日全天量为事后量）。

## 终值矩阵（@0.5%，奇/偶；W4为30种子中位）

| 规则/参与率 | 10万 | 100万 | 1000万 | 1亿 |
|---|---|---|---|---|
{fmt_cells('r1')}
{fmt_cells('w4')}

## 平均投入比例 mean_frac（容量主判据）

| 规则/参与率 | 10万 | 100万 | 1000万 | 1亿 |
|---|---|---|---|---|
{fmt_mf('r1')}
{fmt_mf('w4')}

## 可容纳规模（两半mean_frac判据）

- ≥0.95：R1 5%参与率 {bounds['r1_cap5_thr0.95']} 元、10% {bounds['r1_cap10_thr0.95']} 元；W4 5% {bounds['w4_cap5_thr0.95']} 元、10% {bounds['w4_cap10_thr0.95']} 元。
- ≥0.90：R1 5% {bounds['r1_cap5_thr0.9']} 元、10% {bounds['r1_cap10_thr0.9']} 元；W4 5% {bounds['w4_cap5_thr0.9']} 元、10% {bounds['w4_cap10_thr0.9']} 元。
- 静态意愿口径（意愿按初始资金、不随净值缩水，R1以此为准）：≥0.95 R1 5% {sbounds['r1_cap5']} 元、10% {sbounds['r1_cap10']} 元；W4 5% {sbounds['w4_cap5']} 元、10% {sbounds['w4_cap10']} 元（output.txt BOUND_STATIC行）。R1动态口径容量偏大含净值亏至近0后自动缩仓成分。
- 逐格ncapped/衰减比见output.txt CAP/DECAY行；衰减比>1为现金拖累砍亏损段的真实现象（尤R1），非程序错误，不作容量证据。

## 边界

R1已证伪、W4观察非过线，本项只估容量不立规则、不判五线、不报过线候选，正式过线0。试验计数：2策略×2半×（2参与率×4资金+无上限）=36格+无上限三档成本，W4每格30种子，不调参。容量结论只说「钱放得下」，不说「策略成立」。
"""
open(os.path.join(HERE,"report.md"),"w",encoding="utf-8").write(report)
print("WROTE report.md output.txt")
